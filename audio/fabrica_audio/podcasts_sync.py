"""Sincroniza podcasts do Drive (somente leitura) para o R2 e para o catálogo público (audio/catalogo-publico.json).
Fundador autorizou (29/12/2026): o que for colocado nas pastas por disciplina da ENTRADA sobe sozinho.
Nunca apaga nada no Drive nem no R2. Não regenera áudio. Pastas em 'ignorar_pastas' ficam de fora.
Uso (no Actions, a partir da main): python -m fabrica_audio.podcasts_sync --dados dados --saida saida/podcasts [--seco]
Env: GOOGLE_ACCESS_TOKEN, BUCKET, ENDPOINT (+ AWS_* para o cli aws)."""
import argparse, hashlib, json, os, re, subprocess, sys, unicodedata, urllib.parse, urllib.request

API = os.environ.get("DRIVE_API_BASE", "https://www.googleapis.com/drive/v3")
PASTA_MIME = "application/vnd.google-apps.folder"

def titulo_de(nome):
    """Nome do arquivo -> título. Sublinhados viram espaços; sublinhado final = interrogação (padrão dos títulos do NotebookLM)."""
    base = os.path.splitext(nome)[0]
    pergunta = base.endswith("_")
    t = re.sub(r"\s+", " ", base.strip("_").replace("_", " ")).strip()
    return t + ("?" if pergunta else "")

def slug(s):
    s = unicodedata.normalize("NFKD", s.lower()); s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")

def proximo_id(prefixo, ids):
    n = 0
    for i in ids:
        m = re.fullmatch(re.escape(prefixo) + r"-(\d+)", i)
        if m: n = max(n, int(m.group(1)))
    return "%s-%02d" % (prefixo, n + 1)

def get(url, tok):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"Authorization": "Bearer " + tok}), timeout=120).read()

def listar(pasta, tok):
    out, pg = [], None
    while True:
        q = {"q": "'%s' in parents and trashed=false" % pasta, "fields": "nextPageToken,files(id,name,mimeType,md5Checksum,size,createdTime)",
             "pageSize": "1000", "supportsAllDrives": "true", "includeItemsFromAllDrives": "true"}
        if pg: q["pageToken"] = pg
        d = json.loads(get(API + "/files?" + urllib.parse.urlencode(q), tok)); out += d.get("files", []); pg = d.get("nextPageToken")
        if not pg: return out

def varrer(cfg, tok):
    """Devolve [(arquivo_drive, nome_da_pasta_de_disciplina)] sem entrar nas pastas ignoradas."""
    achados = []
    def rec(pasta, topo, prof):
        for f in listar(pasta, tok):
            if f["mimeType"] == PASTA_MIME:
                if f["name"] in cfg["ignorar_pastas"] or prof >= cfg["profundidade_maxima"]: continue
                rec(f["id"], topo or f["name"], prof + 1)
            elif topo and os.path.splitext(f["name"])[1].lower() in cfg["extensoes"] and "md5Checksum" in f:
                achados.append((f, topo))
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

def planejar(achados, catalogo, cfg):
    """Escolhe o que é novo (por id do Drive e por hash depois do download) e atribui ids por prefixo, em ordem estável."""
    conhecidos = set(cfg["ja_publicados_drive_ids"]) | {i.get("origem_drive_id") for i in catalogo["itens"] if i.get("origem_drive_id")}
    ids = [i["id"] for i in catalogo["itens"]]; novos, avisos = [], []
    for f, topo in sorted(achados, key=lambda x: (x[1], x[0]["createdTime"], x[0]["name"])):
        if f["id"] in conhecidos: continue
        d = cfg["disciplinas"].get(topo)
        if not d:
            avisos.append("pasta sem mapeamento, ignorada (não é podcast até ser listada em podcasts_pastas.json): " + topo); continue
        if int(f.get("size", 0)) > cfg["tamanho_maximo_bytes"]: avisos.append("grande demais: " + f["name"]); continue
        nid = proximo_id(d["prefixo"], ids); ids.append(nid)
        novos.append({"id": nid, "drive": f, "disciplina": d["disciplina"], "titulo": titulo_de(f["name"])})
    return novos, avisos

def main(a=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--dados", default="dados"); ap.add_argument("--saida", required=True); ap.add_argument("--seco", action="store_true")
    x = ap.parse_args(a); cfg = json.load(open(os.path.join(x.dados, "podcasts_pastas.json")))
    tok = os.environ.get("GOOGLE_ACCESS_TOKEN"); bucket = os.environ["BUCKET"]; ep = os.environ["ENDPOINT"]
    if not tok: sys.exit("sem token do Drive")
    os.makedirs(x.saida, exist_ok=True); cat_path = os.path.join(x.saida, "catalogo-publico.json")
    r = subprocess.run(["aws", "s3", "cp", "s3://%s/audio/catalogo-publico.json" % bucket, cat_path, "--endpoint-url", ep], capture_output=True, text=True)
    if r.returncode: sys.exit("catálogo atual não encontrado no R2; abortando para não sobrescrever: " + r.stderr[-200:])
    catalogo = json.load(open(cat_path)); hashes = {i["sha256"] for i in catalogo["itens"]}
    achados = varrer(cfg, tok); novos, avisos = planejar(achados, catalogo, cfg)
    print(json.dumps({"no_drive": len(achados), "novos": len(novos), "avisos": avisos}, ensure_ascii=False))
    if x.seco or not novos: return 0
    publicados = []
    for n in novos:
        f = n["drive"]; dst = os.path.join(x.saida, n["id"] + ".m4a")
        corpo = get("%s/files/%s?alt=media&supportsAllDrives=true" % (API, f["id"]), tok); open(dst, "wb").write(corpo)
        if hashlib.md5(corpo).hexdigest() != f["md5Checksum"]: print("md5 divergente, ignorado:", f["name"]); os.remove(dst); continue
        h = sha256(dst)
        if h in hashes: print("conteúdo já publicado, ignorado:", f["name"]); os.remove(dst); continue
        if duracao(dst) is None: print("áudio ilegível, ignorado:", f["name"]); os.remove(dst); continue
        chave = "audio/podcasts/aprovados/%s.m4a" % n["id"]
        subprocess.run(["aws", "s3", "cp", dst, "s3://%s/%s" % (bucket, chave), "--content-type", "audio/mp4", "--cache-control", "public, max-age=86400", "--endpoint-url", ep, "--no-progress"], check=True)
        hashes.add(h)
        publicados.append({"chave": chave, "id": n["id"], "titulo": n["titulo"], "disciplina": n["disciplina"], "duracao_s": duracao(dst), "bytes": os.path.getsize(dst),
                           "sha256": h, "formato": "audio/mp4", "origem_drive_id": f["id"]})
    if publicados:
        catalogo["itens"] += publicados  # o catálogo só muda depois que todos os arquivos novos estão no R2
        json.dump(catalogo, open(cat_path, "w"), ensure_ascii=False, indent=1)
        subprocess.run(["aws", "s3", "cp", cat_path, "s3://%s/audio/catalogo-publico.json" % bucket, "--content-type", "application/json", "--cache-control", "public, max-age=300", "--endpoint-url", ep], check=True)
    print(json.dumps({"publicados": [p["id"] + " " + p["titulo"] for p in publicados]}, ensure_ascii=False))
    return 0

if __name__ == "__main__":
    sys.exit(main())
