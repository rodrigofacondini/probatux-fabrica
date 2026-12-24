"""Catálogo de episódios: sonda arquivos (ffprobe + sha256), gera IDs estáveis e reconcilia com o catálogo existente."""
import hashlib, json, subprocess, uuid, datetime, os

NS = uuid.UUID("6f1c2f0e-7a0b-5c55-9a52-507261626174")  # namespace Probatux (fixo)

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

def sondar(path):
    """Duração, codec e formato reais. Falha se o arquivo não decodifica."""
    r = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", path],
                       capture_output=True, text=True)
    if r.returncode:
        raise ValueError("ffprobe falhou: " + r.stderr[:200])
    d = json.loads(r.stdout)
    s = [x for x in d["streams"] if x["codec_type"] == "audio"]
    if not s:
        raise ValueError("sem faixa de áudio")
    dec = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "null", "-"], capture_output=True, text=True)
    return {"duracao_s": float(d["format"]["duration"]), "codec": s[0]["codec_name"],
            "formato_real": d["format"]["format_name"], "decodificacao_integral_ok": dec.returncode == 0 and not dec.stderr.strip()}

def episodio_id(drive_id):
    return str(uuid.uuid5(NS, "probatux:audio:" + drive_id))

def titulo_de_arquivo(nome):
    t = os.path.splitext(nome)[0].replace("_", " ").strip()
    return t[:1].upper() + t[1:]

REFERENCIAS = {"Direito Administrativo": "referencia_qualidade", "Direito Penal": "referencia_qualidade"}
ART5 = ("Artigo_5", "Armadilhas_e_exceções_do_Artigo_Quinto")

def reconciliar(catalogo, novos, agora=None):
    """catalogo: dict do catálogo L002. novos: lista de dicts {drive_id, arquivo_original, disciplina, caminho, bytes, ...sonda}.
    Devolve catálogo 1.1 sem perder nenhum episódio existente; duplicatas por drive_id e sha256 são ignoradas."""
    agora = agora or datetime.datetime.now(datetime.timezone.utc).isoformat()
    vistos_id = {a["drive_id"] for a in catalogo["arquivos"]}
    vistos_sha = {a["sha256"] for a in catalogo["arquivos"]}
    saida = {k: v for k, v in catalogo.items() if k != "arquivos"}
    saida["versao_contrato"] = "audio-catalogo-1.1"
    saida["reconciliado_em"] = agora
    eps, add, dup = [], [], []
    for a in catalogo["arquivos"]:
        e = dict(a)
        e["historico_estado_anterior"] = {"estado_revisao": a.get("estado_revisao"), "estado_direitos": a.get("estado_direitos")}
        eps.append(_normaliza(e))
    for n in novos:
        if n["drive_id"] in vistos_id or n["sha256"] in vistos_sha:
            dup.append(n["drive_id"]); continue
        e = {"drive_id": n["drive_id"], "arquivo_original": n["arquivo_original"], "caminho": n["caminho"],
             "url_reservada": n.get("url_reservada"), "sha256": n["sha256"], "bytes": n["bytes"],
             "episodio_id": episodio_id(n["drive_id"]), "disciplina": n["disciplina"],
             "assunto": titulo_de_arquivo(n["arquivo_original"]), "titulo": titulo_de_arquivo(n["arquivo_original"]),
             "origem": "acervo NotebookLM em pasta definitiva (Fábrica de Áudio, reconciliação)",
             "duracao_s": n["duracao_s"], "codec": n["codec"], "formato_real": n["formato_real"],
             "decodificacao_integral_ok": n["decodificacao_integral_ok"], "vinculos_pedagogicos": [],
             "alteracao_bytes": False, "situacao": "presente"}
        eps.append(_normaliza(e)); add.append(e["episodio_id"]); vistos_id.add(n["drive_id"]); vistos_sha.add(n["sha256"])
    saida["arquivos"] = eps
    saida["resumo"] = {"episodios": len(eps), "horas": round(sum(e["duracao_s"] for e in eps) / 3600, 2),
                       "adicionados": len(add), "duplicatas_ignoradas": len(dup),
                       "por_disciplina": _cont(eps)}
    return saida

def _cont(eps):
    c = {}
    for e in eps:
        c[e["disciplina"]] = c.get(e["disciplina"], 0) + 1
    return c

def _normaliza(e):
    e.setdefault("linha", "Probatux em 5 Minutos")
    e.setdefault("capa", None)
    e["estado_editorial"] = "finalizado"   # A01 §5: arquivo em pasta definitiva = finalizado
    e["estado_publicacao"] = "nao_publicado"  # publicação pública/comercial é outro estado
    e["publicavel"] = False
    e["classe_qualidade"] = "referencia_qualidade" if e["disciplina"] in REFERENCIAS or any(k in e["arquivo_original"] for k in ART5) else "acervo"
    for k in ("estado_revisao", "estado_direitos"):
        e.pop(k, None)
    return e
