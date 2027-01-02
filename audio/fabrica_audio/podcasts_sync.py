"""Sincroniza podcasts do Drive (somente leitura) para o R2 e para o catálogo público (audio/catalogo-publico.json).
Ordem PA-DG-PODCAST-AUTOMACAO-004 (02/01/2027): toda pasta de áudio nova dentro da 00 ENTRADA é descoberta sozinha, sem código, PR ou autorização.
- Categoria = nome da pasta de primeiro nível da ENTRADA (ou do 1º nível dentro de um 'contêiner' como "Outras matérias").
- Só áudio (.m4a/.mp3). Vídeos, documentos, imagens e pastas "COM TEXTO"/"ARQUIVO DE TEXTO" (com subpastas) são ignorados e registrados.
- Título = nome original do arquivo. Nunca duplica: id do Drive (sobrevive a renomear/mover), md5 do Drive e sha256 do conteúdo.
- Nunca apaga nada; não regenera áudio; falha transitória é repetida e, se persistir, fica para a próxima rodada (nada entra no catálogo pela metade).
- Registro em R2 privado: audio/_estado/podcasts-sync.json (razão de vistos) e audio/_estado/podcasts-sync-log.json (últimas rodadas).
Uso (Actions, a partir da main): python -m fabrica_audio.podcasts_sync --dados dados --saida saida/podcasts [--seco]
Env: GOOGLE_ACCESS_TOKEN, BUCKET, ENDPOINT (+ AWS_* para o cli aws)."""
import argparse, datetime, hashlib, json, os, re, subprocess, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request

API = os.environ.get("DRIVE_API_BASE", "https://www.googleapis.com/drive/v3")
PASTA_MIME = "application/vnd.google-apps.folder"
FORMATOS = {".m4a": ("m4a", "audio/mp4"), ".mp3": ("mp3", "audio/mpeg")}
IGNORADOS_TIPO = {".mp4": "vídeo", ".mov": "vídeo", ".mkv": "vídeo", ".avi": "vídeo", ".webm": "vídeo", ".pdf": "documento", ".doc": "documento",
                  ".docx": "documento", ".txt": "documento", ".md": "documento", ".pptx": "documento", ".xlsx": "documento", ".png": "imagem",
                  ".jpg": "imagem", ".jpeg": "imagem", ".webp": "imagem", ".gif": "imagem"}

def norm(s):
    s = unicodedata.normalize("NFKD", s.lower()); s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s).strip()

def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", norm(s)).strip("-")

def titulo_de(nome):
    """Nome do arquivo -> título original. Sublinhados viram espaços; sublinhado final = interrogação (padrão dos títulos do NotebookLM)."""
    base = os.path.splitext(nome)[0]
    pergunta = base.endswith("_")
    t = re.sub(r"\s+", " ", base.strip("_").replace("_", " ")).strip()
    return t + ("?" if pergunta else "")

def proximo_id(prefixo, ids):
    n = 0
    for i in ids:
        m = re.fullmatch(re.escape(prefixo) + r"-(\d+)", i)
        if m: n = max(n, int(m.group(1)))
    return "%s-%02d" % (prefixo, n + 1)

def pasta_ignorada(nome, cfg):
    n = norm(nome)
    return any(norm(x) in n for x in cfg["ignorar_pastas"])

def com_retry(fn, tentativas=3, espera=4):
    for i in range(tentativas):
        try:
            return fn()
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError, subprocess.CalledProcessError) as e:
            if isinstance(e, urllib.error.HTTPError) and e.code in (400, 401, 403, 404): raise
            if i == tentativas - 1: raise
            time.sleep(espera * (i + 1))

def get(url, tok):
    return com_retry(lambda: urllib.request.urlopen(urllib.request.Request(url, headers={"Authorization": "Bearer " + tok}), timeout=120).read())

def listar(pasta, tok):
    out, pg = [], None
    while True:
        q = {"q": "'%s' in parents and trashed=false" % pasta, "fields": "nextPageToken,files(id,name,mimeType,md5Checksum,size,createdTime)",
             "pageSize": "1000", "supportsAllDrives": "true", "includeItemsFromAllDrives": "true"}
        if pg: q["pageToken"] = pg
        d = json.loads(get(API + "/files?" + urllib.parse.urlencode(q), tok)); out += d.get("files", []); pg = d.get("nextPageToken")
        if not pg: return out

def varrer(cfg, tok, rel):
    """Devolve [(arquivo_drive, categoria)] e registra em rel o que foi ignorado. Descobre pastas novas sozinho."""
    achados = []
    def rec(pasta, cat, prof):
        for f in listar(pasta, tok):
            if f["mimeType"] == PASTA_MIME:
                if pasta_ignorada(f["name"], cfg):
                    rel["ignorados"].append({"tipo": "pasta", "nome": f["name"], "motivo": "pasta COM TEXTO/ARQUIVO DE TEXTO (inclui subpastas)"}); continue
                if prof >= cfg["profundidade_maxima"]:
                    rel["ignorados"].append({"tipo": "pasta", "nome": f["name"], "motivo": "profundidade máxima"}); continue
                if cat is None and norm(f["name"]) in {norm(x) for x in cfg.get("conteineres", [])}:
                    rec(f["id"], None, prof + 1)          # contêiner: as subpastas é que são categorias
                else:
                    rec(f["id"], cat or f["name"], prof + 1)
            else:
                ext = os.path.splitext(f["name"])[1].lower()
                if cat is None:
                    rel["ignorados"].append({"tipo": "arquivo", "nome": f["name"], "motivo": "fora de pasta de categoria"}); continue
                if ext in FORMATOS and "md5Checksum" in f:
                    achados.append((f, cat))
                else:
                    rel["ignorados"].append({"tipo": "arquivo", "nome": f["name"], "motivo": IGNORADOS_TIPO.get(ext, "formato não suportado (%s)" % (ext or "sem extensão"))})
    rec(cfg["pasta_raiz_id"], None, 0)
    return achados

def duracao(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True)
    try:
        return round(float(r.stdout.strip()))
    except ValueError:
        return None

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""): h.update(b)
    return h.hexdigest()

def categoria_config(cfg, cat):
    """Categoria cadastrada (nome/prefixo antigos) ou derivada do nome da pasta, sem tocar em código."""
    d = cfg["disciplinas"].get(cat)
    if d: return d
    return {"disciplina": cat.strip(), "prefixo": slug(cat)[:24] or "podcast"}

def planejar(achados, catalogo, cfg, razao=None):
    """Escolhe o que é novo (id do Drive, md5 e, depois do download, sha256) e atribui ids estáveis por categoria."""
    razao = razao if razao is not None else {}
    vistos = razao.get("vistos", {})
    conhecidos = set(cfg.get("ja_publicados_drive_ids", [])) | {i.get("origem_drive_id") for i in catalogo["itens"] if i.get("origem_drive_id")} | set(vistos)
    md5s = {v["md5"] for v in vistos.values() if v.get("md5")}
    ids = [i["id"] for i in catalogo["itens"]]; novos, avisos = [], []
    for f, cat in sorted(achados, key=lambda x: (x[1], x[0]["createdTime"], x[0]["name"])):
        if f["id"] in conhecidos: continue
        if f["md5Checksum"] in md5s:
            avisos.append("conteúdo repetido (md5), ignorado: " + f["name"]); vistos[f["id"]] = {"md5": f["md5Checksum"], "estado": "duplicado_md5", "nome": f["name"]}; continue
        if int(f.get("size", 0)) > cfg["tamanho_maximo_bytes"]: avisos.append("grande demais: " + f["name"]); continue
        d = categoria_config(cfg, cat)
        nid = proximo_id(d["prefixo"], ids); ids.append(nid); md5s.add(f["md5Checksum"])
        novos.append({"id": nid, "drive": f, "disciplina": d["disciplina"], "titulo": titulo_de(f["name"]), "categoria_pasta": cat})
    return novos, avisos

def s3_get(bucket, ep, chave, destino):
    r = subprocess.run(["aws", "s3", "cp", "s3://%s/%s" % (bucket, chave), destino, "--endpoint-url", ep, "--no-progress"], capture_output=True, text=True)
    return r.returncode == 0, r.stderr[-200:]

def s3_put(bucket, ep, origem, chave, ctype, cache=None):
    cmd = ["aws", "s3", "cp", origem, "s3://%s/%s" % (bucket, chave), "--content-type", ctype, "--endpoint-url", ep, "--no-progress"]
    if cache: cmd += ["--cache-control", cache]
    com_retry(lambda: subprocess.run(cmd, check=True, capture_output=True))

def _grava(caminho, dados):
    with open(caminho, "w") as fh: json.dump(dados, fh, ensure_ascii=False, indent=1)

def main(a=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--dados", default="dados"); ap.add_argument("--saida", required=True); ap.add_argument("--seco", action="store_true")
    x = ap.parse_args(a); cfg = json.load(open(os.path.join(x.dados, "podcasts_pastas.json")))
    tok = os.environ.get("GOOGLE_ACCESS_TOKEN"); bucket = os.environ["BUCKET"]; ep = os.environ["ENDPOINT"]
    if not tok: sys.exit("sem token do Drive")
    os.makedirs(x.saida, exist_ok=True); cat_path = os.path.join(x.saida, "catalogo-publico.json")
    ok, err = s3_get(bucket, ep, "audio/catalogo-publico.json", cat_path)
    if not ok: sys.exit("catálogo atual não encontrado no R2; abortando para não sobrescrever: " + err)
    catalogo = json.load(open(cat_path)); hashes = {i["sha256"] for i in catalogo["itens"]}
    raz_path = os.path.join(x.saida, "podcasts-sync.json"); log_path = os.path.join(x.saida, "podcasts-sync-log.json")
    razao = {"vistos": {}}
    if s3_get(bucket, ep, "audio/_estado/podcasts-sync.json", raz_path)[0]: razao = json.load(open(raz_path))
    logs = []
    if s3_get(bucket, ep, "audio/_estado/podcasts-sync-log.json", log_path)[0]: logs = json.load(open(log_path))
    rel = {"quando": datetime.datetime.utcnow().isoformat() + "Z", "seco": x.seco, "publicados": [], "ignorados": [], "avisos": [], "erros": []}
    achados = varrer(cfg, tok, rel); novos, avisos = planejar(achados, catalogo, cfg, razao); rel["avisos"] += avisos
    cats_novas = sorted({n["categoria_pasta"] for n in novos if n["categoria_pasta"] not in cfg["disciplinas"]})
    if cats_novas: rel["avisos"].append("categorias descobertas automaticamente: " + ", ".join(cats_novas))
    resumo = {"no_drive": len(achados), "novos": len(novos), "ignorados": len(rel["ignorados"]), "avisos": rel["avisos"]}
    print(json.dumps(resumo, ensure_ascii=False))
    if x.seco:
        print(json.dumps({"seriam_publicados": [n["id"] + " | " + n["disciplina"] + " | " + n["titulo"] for n in novos]}, ensure_ascii=False)); return 0
    publicados = []
    for n in novos:
        f = n["drive"]; ext = os.path.splitext(f["name"])[1].lower(); sufixo, ctype = FORMATOS[ext]
        dst = os.path.join(x.saida, n["id"] + "." + sufixo)
        try:
            corpo = get("%s/files/%s?alt=media&supportsAllDrives=true" % (API, f["id"]), tok)
            with open(dst, "wb") as fh: fh.write(corpo)
            if hashlib.md5(corpo).hexdigest() != f["md5Checksum"]: raise ValueError("md5 divergente após o download")
            h = sha256(dst)
            if h in hashes:
                rel["avisos"].append("conteúdo já publicado (sha256), ignorado: " + f["name"]); razao["vistos"][f["id"]] = {"md5": f["md5Checksum"], "estado": "duplicado_sha", "nome": f["name"]}; os.remove(dst); continue
            dur = duracao(dst)
            if dur is None: raise ValueError("áudio ilegível (ffprobe)")
            chave = "audio/podcasts/aprovados/%s.%s" % (n["id"], sufixo)
            s3_put(bucket, ep, dst, chave, ctype, "public, max-age=86400")
            hashes.add(h)
            publicados.append({"chave": chave, "id": n["id"], "titulo": n["titulo"], "disciplina": n["disciplina"], "duracao_s": dur, "bytes": os.path.getsize(dst),
                               "sha256": h, "formato": ctype, "origem_drive_id": f["id"]})
            razao["vistos"][f["id"]] = {"md5": f["md5Checksum"], "estado": "publicado", "id": n["id"], "nome": f["name"]}
            rel["publicados"].append(n["id"] + " | " + n["disciplina"] + " | " + n["titulo"])
        except Exception as e:  # transitório ou arquivo ruim: não entra no catálogo; a próxima rodada tenta de novo
            rel["erros"].append({"arquivo": f["name"], "id_drive": f["id"], "erro": str(e)[:300]})
            if os.path.exists(dst): os.remove(dst)
    if publicados:
        catalogo["itens"] += publicados  # o catálogo só muda depois que os arquivos novos estão no R2
        _grava(cat_path, catalogo)
        s3_put(bucket, ep, cat_path, "audio/catalogo-publico.json", "application/json", "public, max-age=300")
    _grava(raz_path, razao)
    logs = (logs + [rel])[-60:]; _grava(log_path, logs)
    for p, k in ((raz_path, "podcasts-sync.json"), (log_path, "podcasts-sync-log.json")):
        try: s3_put(bucket, ep, p, "audio/_estado/" + k, "application/json")
        except Exception as e: print("aviso: não gravou", k, e)
    print(json.dumps({"publicados": rel["publicados"], "erros": rel["erros"]}, ensure_ascii=False))
    return 1 if rel["erros"] else 0

if __name__ == "__main__":
    sys.exit(main())
