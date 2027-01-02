"""Abastecimento de imagens do portal (VISUAL-004).
Fluxo: imagem + sidecar .json  ->  validar  ->  otimizar (webp por slot)  ->  publicar no R2 (só aprovadas)  ->  catálogo.
Regras: nada pendente/rejeitado vai ao armazenamento público; chave imutável (hash do conteúdo): sem sobrescrita; duplicata não sobe de novo;
imagem ilustrativa/sintética recebe selo no catálogo e nunca é marcada como registro jornalístico."""
import os, io, json, hashlib, datetime
from PIL import Image, ImageOps

# slots do portal: (largura, altura). Mobile = variante própria, não só redução.
SLOTS = {
 "home_hero": (1920, 800), "home_hero_mobile": (750, 900),
 "noticia_destaque": (1200, 675), "noticia_card": (640, 360), "noticia_og": (1200, 630),
 "concurso_card": (640, 360), "concurso_topo": (1600, 500),
 "podcast_capa": (1400, 1400), "podcast_disciplina": (1280, 720), "aula_capa": (1280, 720), "bizu_capa": (1080, 1080),
 "produto_capa": (1200, 1200), "banner_largo": (1920, 600), "banner_mobile": (750, 600),
 "institucional_topo": (1920, 700), "area_aluno_topo": (1600, 400)}
ESTADOS = ("pendente", "em_validacao", "aprovada", "rejeitada", "substituida")
# Transparência visual (ordem A04): o leitor sempre sabe o que está vendo. IA nunca vira registro fotográfico.
TIPOS_IMAGEM = ("fotografia_documental", "fotografia_ilustrativa", "ilustracao_ia", "origem_indeterminada", "emblema_institucional")
ROTULOS_TIPO = {"fotografia_documental": "Fotografia documental", "fotografia_ilustrativa": "Fotografia ilustrativa",
                "ilustracao_ia": "Imagem ilustrativa gerada por inteligência artificial", "origem_indeterminada": "Imagem de origem ainda não determinada", "emblema_institucional": "Emblema institucional"}
OBRIG = ("tema", "finalidade", "origem", "licenca", "estado")
LICENCAS_OK = ("propria", "institucional", "cc0", "dominio_publico", "cc_by", "cc_by_sa", "ogl", "godl", "gerada_gratis", "autorizada_fundador", "gfdl", "desconhecida")
MIN_LADO = 540  # cobre slots de card 640x360 com upscale máximo ~18%

def sha(b): return hashlib.sha256(b).hexdigest()

def validar(caminho, meta):
    """Retorna lista de problemas (vazia = ok)."""
    p = []
    for k in OBRIG:
        if not meta.get(k): p.append(f"metadado ausente: {k}")
    if meta.get("estado") not in ESTADOS: p.append("estado inválido")
    if meta.get("licenca") not in LICENCAS_OK: p.append("licença não aceita para uso comercial automático")
    if meta.get("licenca") in ("cc_by", "cc_by_sa", "ogl", "godl") and not meta.get("credito"): p.append("licença com atribuição exige crédito")
    if t_ind := (meta.get("tipo_imagem") == "origem_indeterminada" and meta.get("estado") == "aprovada"): p.append("origem indeterminada não pode ser aprovada (revisão humana primeiro)")
    if meta.get("licenca") in ("gfdl", "desconhecida") and meta.get("estado") == "aprovada": p.append("licença que exige decisão humana não pode ser aprovada automaticamente")
    if meta.get("banco") and not meta.get("fonte_url"): p.append("foto de banco exige link da fonte")
    t = meta.get("tipo_imagem")
    if t is not None and t not in TIPOS_IMAGEM: p.append(f"tipo_imagem inválido: {t}")
    if t == "ilustracao_ia" and meta.get("fato_real"): p.append("imagem gerada por IA não pode representar fato real")
    if t == "fotografia_documental" and not (meta.get("credito") and meta.get("fonte_url")): p.append("fotografia documental exige crédito e link da fonte")
    for s in meta.get("slots", []):
        if s not in SLOTS: p.append(f"slot desconhecido: {s}")
    try:
        im = Image.open(caminho); im.verify(); im = Image.open(caminho)
        if min(im.size) < MIN_LADO and not meta.get("aceitar_pequena"): p.append(f"imagem pequena ({im.size[0]}x{im.size[1]}; mínimo {MIN_LADO}px no menor lado)")
    except Exception as e: p.append(f"arquivo corrompido ou formato inválido: {type(e).__name__}")
    return p

def otimizar(caminho, slot, qualidade=82):
    w, h = SLOTS[slot]
    im = ImageOps.exif_transpose(Image.open(caminho)).convert("RGB")
    im = ImageOps.fit(im, (w, h), Image.LANCZOS, centering=(0.5, 0.4))   # corte levemente acima do centro (rostos/horizonte)
    b = io.BytesIO(); im.save(b, "WEBP", quality=qualidade, method=6)
    return b.getvalue()

CAMPOS_BV = ("tipo_imagem", "alt", "legenda", "assuntos", "entidades", "palavras_chave", "lote", "id_original", "origem_banco", "fato_real", "sha256", "dhash",
             "locais", "geografia", "autor", "fonte", "licenca_texto", "restricoes", "classificacao_motivo", "versao_alternativa_de", "drive_id")

def processar(caminho, saida, r2=None, catalogo=None, meta=None):
    """caminho = imagem; metadados em <caminho>.json (ou `meta`, já em memória). Devolve registro do catálogo.
    meta['id_midia'] preserva o identificador original (Banco Visual Permanente); sem ele, IM-<hash>."""
    meta = meta if meta is not None else json.load(open(caminho + ".json", encoding="utf-8"))
    problemas = validar(caminho, meta)
    h = sha(open(caminho, "rb").read())[:12]
    reg = {"id_midia": meta.get("id_midia") or "IM-" + h, "arquivo_origem": os.path.basename(caminho), "tema": meta.get("tema"), "finalidade": meta.get("finalidade"),
           "origem": meta.get("origem"), "fonte_url": meta.get("fonte_url"), "licenca_url": meta.get("licenca_url"), "licenca": meta.get("licenca"), "credito": meta.get("credito"), "ilustrativa": bool(meta.get("ilustrativa", True)),
           "id_conteudo": meta.get("id_conteudo"), "orgao": meta.get("orgao"), "carreira": meta.get("carreira"), "estado": meta.get("estado"), "problemas": problemas, "variantes": {}, "publicada": False,
           "processada_em": datetime.datetime.utcnow().isoformat() + "Z"}
    for k in CAMPOS_BV:
        if meta.get(k) is not None: reg[k] = meta[k]
    if "tipo_imagem" not in reg: reg["tipo_imagem"] = "fotografia_ilustrativa" if meta.get("banco") else "ilustracao_ia" if meta.get("licenca") == "gerada_gratis" else "fotografia_ilustrativa"
    cat = catalogo if catalogo is not None else {}
    if reg["id_midia"] in cat and cat[reg["id_midia"]].get("publicada"):
        reg["duplicada_de"] = reg["id_midia"]; return reg           # dedup: mesmo conteúdo não sobe de novo
    if problemas: reg["estado"] = "rejeitada" if meta.get("estado") == "aprovada" else reg["estado"]; return reg
    os.makedirs(saida, exist_ok=True)
    for s in meta.get("slots") or ["noticia_destaque"]:
        dados = otimizar(caminho, s); nome = f"{reg['id_midia']}__{s}.webp"
        open(os.path.join(saida, nome), "wb").write(dados)
        chave = f"m/portal/{meta['tema']}/{nome}"                    # imutável: id = hash do conteúdo
        reg["variantes"][s] = {"arquivo": nome, "chave": chave, "bytes": len(dados), "dimensoes": list(SLOTS[s])}
        if r2 and meta["estado"] == "aprovada":                       # só aprovada vai ao armazenamento público
            r2.put(chave, os.path.join(saida, nome)); reg["variantes"][s]["url"] = r2.url(chave)
    reg["publicada"] = bool(r2 and meta["estado"] == "aprovada")
    return reg

def rodada(entrada, saida, r2=None, arq_catalogo="midia/catalogo.json"):
    cat = json.load(open(arq_catalogo, encoding="utf-8")) if os.path.exists(arq_catalogo) else {}
    for f in sorted(os.listdir(entrada)):
        if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp")) and os.path.exists(os.path.join(entrada, f + ".json")):
            r = processar(os.path.join(entrada, f), saida, r2, cat); cat[r["id_midia"]] = r if not r.get("duplicada_de") else cat[r["id_midia"]]
            print(r["id_midia"], r["estado"], "publicada" if r["publicada"] else "NÃO publicada", r["problemas"] or "")
    os.makedirs(os.path.dirname(arq_catalogo), exist_ok=True)
    json.dump(cat, open(arq_catalogo, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if r2: publicar_indices(cat, r2, saida)
    return cat

def indice_publico(cat, url=None):
    """Visão pública do catálogo: SÓ aprovadas e publicadas, sem metadados internos. Consumida por Engenharia, Radar, Concursos e Áudio."""
    itens = []
    for r in cat.values():
        if r.get("publicada") and r.get("estado") == "aprovada":
            itens.append({k: r.get(k) for k in ("id_midia", "tema", "finalidade", "ilustrativa", "licenca", "licenca_url", "credito", "fonte_url", "id_conteudo", "orgao", "carreira",
                                                 "tipo_imagem", "alt", "legenda", "assuntos", "entidades", "palavras_chave", "lote", "id_original", "origem_banco", "fato_real",
                                                 "locais", "geografia", "autor", "fonte", "licenca_texto", "versao_alternativa_de")}
                         | {"rotulo_tipo": ROTULOS_TIPO.get(r.get("tipo_imagem"))}
                         | {"variantes": {s: (url(v["chave"]) if url else v["url"]) for s, v in r["variantes"].items() if v.get("url")}})
    return {"versao": 1, "gerado_em": datetime.datetime.utcnow().isoformat() + "Z", "itens": sorted(itens, key=lambda x: x["id_midia"])}

def publicar_indices(cat, r2, saida):
    """Índices são os únicos objetos mutáveis (cache curto); imagens seguem imutáveis."""
    pub = indice_publico(cat, r2.url); os.makedirs(saida, exist_ok=True)
    por_tema = {}
    for i in pub["itens"]: por_tema.setdefault(i["tema"], []).append(i)
    por_orgao = {}
    for i in pub["itens"]:
        if i.get("orgao"): por_orgao.setdefault(i["orgao"], []).append(i)
    arqs = {f"m/indice/orgao/{o}.json": {"versao": 1, "orgao": o, "itens": v} for o, v in por_orgao.items()} | {"m/catalogo-publico.json": pub} | {f"m/indice/{t}.json": {"versao": 1, "tema": t, "itens": v} for t, v in por_tema.items()}
    for chave, doc in arqs.items():
        f = os.path.join(saida, chave.replace("/", "__")); json.dump(doc, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1); r2.put(chave, f)

if __name__ == "__main__":
    import sys
    from fabrica.armazenamento import R2
    usar = os.environ.get("R2_BUCKET") and "--sem-r2" not in sys.argv
    rodada("midia/entrada", "midia/saida", R2.do_ambiente() if usar else None)
