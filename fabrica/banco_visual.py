"""Banco Visual Permanente (ordem PA-DG-PND-SANEAMENTO-ESTRUTURAL-002-A04).
Importação INCREMENTAL de lotes de imagens originais da Probatux, sem alterar código a cada lote novo.

Fluxo por lote (pasta com as imagens + um manifesto CSV/JSON):
  manifesto -> normaliza metadados -> valida arquivo -> acha duplicidade (sha256 e dHash) -> gera variantes (webp por slot)
  -> R2 (só se aprovada) -> catálogo (midia/catalogo.json) -> índice público (m/catalogo-publico.json).

Regras:
- O identificador original do manifesto é preservado (id_original) e vira id_midia = "BV-<id_original>".
- Mesmo id + mesmo conteúdo = nada a fazer (ou promoção de pendente para aprovada). Mesmo id + conteúdo diferente = conflito, não importa.
- Conteúdo já existente sob outro id (sha256) ou quase igual (dHash) = duplicidade, não importa; vai para o relatório.
- Lote novo entra PENDENTE (não publica). Só vai ao R2 com estado='aprovada' (decisão humana ou coluna 'estado' do manifesto).
- Sem tipo_imagem no manifesto, assume 'ilustracao_ia' (o rótulo mais prudente): nunca passa por fotografia.
- Originais ficam no Drive; o repositório guarda só o catálogo (JSON). As variantes vão ao R2.
Uso:  python3 -m fabrica.banco_visual <pasta_do_lote> [--estado aprovada|pendente] [--saida midia/banco-visual/saida] [--r2]
"""
import os, re, io, csv, json, hashlib, datetime, unicodedata, argparse
from PIL import Image, ImageOps
from . import portal

LOTES = {  # número do lote -> (nome, tema padrão do catálogo)
    "01": ("Economia, Finanças e Trabalho", "economia-financas-trabalho"),
    "02": ("Política, Administração Pública e Justiça", "politica-administracao-justica"),
    "03": ("Segurança, Sociedade e Educação", "seguranca-sociedade-educacao"),
    "04": ("Saúde, Ciência e Meio Ambiente", "saude-ciencia-meio-ambiente"),
    "05": ("Mundo, Tecnologia e Infraestrutura", "mundo-tecnologia-infraestrutura"),
}
ALIAS = {  # campo canônico -> nomes aceitos nas colunas do manifesto (comparação sem acento/caixa)
    "id": ("id", "id_imagem", "identificador", "codigo", "id_original", "id_arquivo"),
    "arquivo": ("arquivo", "nome_arquivo", "file", "filename", "nome_do_arquivo", "arquivo_final"),
    "titulo": ("titulo", "title", "nome_imagem"),
    "descricao": ("descricao", "description", "legenda", "resumo"),
    "alt": ("alt", "texto_alternativo", "alt_text"),
    "assuntos": ("assuntos", "assunto", "temas", "tags", "palavras_chave", "keywords", "palavras-chave"),
    "entidades": ("entidades", "instituicoes", "orgaos", "entidade", "instituicao"),
    "lote": ("lote", "batch"),
    "categoria": ("categoria", "editoria", "tema"),
    "tipo": ("tipo_imagem", "tipo", "origem_tipo", "natureza"),
    "credito": ("credito", "autor", "autoria", "creditos"),
    "licenca": ("licenca", "license"),
    "estado": ("estado", "status"),
}
MIN_DHASH_DIST = 8           # distância de Hamming (de 128 bits) até a qual duas imagens são 'quase iguais'
SLOTS_PADRAO = ("noticia_destaque", "noticia_card", "noticia_og")


def sem_acento(t):
    return "".join(c for c in unicodedata.normalize("NFD", str(t or "")) if unicodedata.category(c) != "Mn")


def chave(t):
    return re.sub(r"[^a-z0-9_]+", "_", sem_acento(t).lower()).strip("_")


def slug(t):
    return re.sub(r"[^a-z0-9]+", "-", sem_acento(t).lower()).strip("-")


def lista(v):
    if isinstance(v, (list, tuple)): itens = v
    else: itens = re.split(r"[;|,\n]", str(v or ""))
    vistos, out = set(), []
    for i in itens:
        i = re.sub(r"\s+", " ", str(i)).strip()
        if i and slug(i) not in vistos: vistos.add(slug(i)); out.append(i)
    return out


def tipo_normalizado(v):
    t = chave(v)
    if not t: return "ilustracao_ia"
    if "document" in t or "jornalis" in t or "registro" in t: return "fotografia_documental"
    if t in ("ia", "ai") or "gerad" in t or "artific" in t or "ilustracao" in t or "digital" in t or "sintet" in t or "original" in t: return "ilustracao_ia"
    if "foto" in t: return "fotografia_ilustrativa"
    return "ilustracao_ia"


def lote_de(v, pasta=""):
    for s in (str(v or ""), os.path.basename(os.path.abspath(pasta)) if pasta else ""):
        m = re.search(r"(?:lote[\s_-]*)?0?([1-5])(?!\d)", s, re.I)
        if m and ("lote" in s.lower() or s.strip().isdigit()): return "0" + m.group(1)
    return None


def ler_manifesto(caminho):
    """CSV (; ou ,), JSON (lista ou {'itens': [...]}). Devolve lista de dicts com chaves canônicas."""
    raw = open(caminho, "rb").read().decode("utf-8-sig")
    if caminho.lower().endswith(".json"):
        d = json.loads(raw); linhas = d.get("itens", d.get("imagens", [])) if isinstance(d, dict) else d
    else:
        dial = csv.Sniffer().sniff(raw[:2000], delimiters=";,\t") if raw.strip() else csv.excel
        linhas = list(csv.DictReader(io.StringIO(raw), dialect=dial))
    inv = {chave(a): c for c, als in ALIAS.items() for a in als}
    out = []
    for l in linhas:
        r = {}
        for k, v in l.items():
            c = inv.get(chave(k))
            if c and c not in r and v not in (None, ""): r[c] = v
        r["_bruto"] = {chave(k): v for k, v in l.items()}
        out.append(r)
    return out


def achar_manifesto(pasta):
    cands = [f for f in sorted(os.listdir(pasta)) if re.search(r"manifest|cataloga", f, re.I) and f.lower().endswith((".csv", ".json"))]
    if not cands: raise FileNotFoundError(f"manifesto (CSV/JSON) não encontrado em {pasta}")
    return os.path.join(pasta, cands[0])


def dhash(caminho):
    """Impressão perceptual de 128 bits: gradiente horizontal + vertical em 9x9 de cinza (robusta a reescala e recompressão)."""
    im = ImageOps.exif_transpose(Image.open(caminho)).convert("L").resize((9, 9), Image.LANCZOS)
    px = list(im.getdata()); bits = 0
    for y in range(8):
        for x in range(8):
            bits = (bits << 1) | (1 if px[y * 9 + x] > px[y * 9 + x + 1] else 0)
    for y in range(8):
        for x in range(8):
            bits = (bits << 1) | (1 if px[y * 9 + x] > px[(y + 1) * 9 + x] else 0)
    return f"{bits:032x}"


def dist(a, b):
    return bin(int(a, 16) ^ int(b, 16)).count("1")


def normalizar(r, lote_pasta, pasta, estado_padrao):
    """Linha do manifesto -> metadados normalizados (ainda sem validar arquivo)."""
    n_lote = lote_de(r.get("lote"), pasta) or lote_pasta
    nome_lote, tema_lote = LOTES.get(n_lote, (None, None))
    tema = slug(r.get("categoria")) if r.get("categoria") and not lote_de(r.get("categoria")) else (tema_lote or "banco-visual")
    idn = str(r.get("id") or os.path.splitext(str(r.get("arquivo") or ""))[0]).strip()
    assuntos = lista(r.get("assuntos")); entidades = lista(r.get("entidades"))
    titulo = re.sub(r"\s+", " ", str(r.get("titulo") or "")).strip()
    desc = re.sub(r"\s+", " ", str(r.get("descricao") or "")).strip()
    estado = chave(r.get("estado")) if r.get("estado") else ""
    estado = {"aprovada": "aprovada", "aprovado": "aprovada", "pendente": "pendente", "rejeitada": "rejeitada", "rejeitado": "rejeitada"}.get(estado, estado_padrao)
    return dict(id_original=idn, id_midia="BV-" + re.sub(r"[^A-Za-z0-9._-]+", "-", idn), arquivo=r.get("arquivo"), lote=n_lote, tema=tema,
                titulo=titulo, legenda=desc or titulo, alt=str(r.get("alt") or desc or titulo).strip(), assuntos=assuntos, entidades=entidades,
                palavras_chave=lista(r.get("_bruto", {}).get("palavras_chave")) if "palavras_chave" in r.get("_bruto", {}) else [],
                tipo_imagem=tipo_normalizado(r.get("tipo")), credito=str(r.get("credito") or "Probatux Academy").strip(),
                licenca="propria", estado=estado)


def processar_lote(pasta, saida="midia/banco-visual/saida", estado_padrao="pendente", r2=None, estado_arq="midia/banco-visual/estado.json",
                   arq_catalogo="midia/catalogo.json", relatorio_dir="midia/banco-visual/relatorios", manifesto=None, slots=SLOTS_PADRAO):
    """Importa um lote. Idempotente: rodar de novo só promove, corrige ou acrescenta. Devolve o relatório."""
    pasta = os.path.abspath(pasta)
    n_lote = lote_de(os.path.basename(pasta)) or lote_de(pasta)
    man = manifesto or achar_manifesto(pasta)
    linhas = ler_manifesto(man)
    est = json.load(open(estado_arq, encoding="utf-8")) if os.path.exists(estado_arq) else {}
    cat = json.load(open(arq_catalogo, encoding="utf-8")) if os.path.exists(arq_catalogo) else {}
    rel = {"lote": n_lote, "nome_lote": LOTES.get(n_lote, (None,))[0], "manifesto": os.path.basename(man), "linhas": len(linhas), "gerado_em": datetime.datetime.utcnow().isoformat() + "Z",
           "importadas": [], "promovidas": [], "ja_importadas": [], "duplicadas": [], "conflitos": [], "invalidas": [], "arquivos_sem_manifesto": []}
    ids_lote = set()
    for r in linhas:
        m = normalizar(r, n_lote, pasta, estado_padrao); m["_linha"] = r
        idn = m["id_original"]
        if not idn or idn in ids_lote: rel["invalidas"].append({"id": idn, "problemas": ["id ausente ou repetido no manifesto"]}); continue
        ids_lote.add(idn)
        arq = os.path.join(pasta, m["arquivo"] or "") if m["arquivo"] else None
        if not arq or not os.path.isfile(arq):
            cand = [f for f in os.listdir(pasta) if os.path.splitext(f)[0].lower() == idn.lower() and f.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))]
            arq = os.path.join(pasta, cand[0]) if cand else None
        probs = []
        if not arq: probs.append("arquivo não encontrado na pasta do lote")
        if not m["titulo"]: probs.append("título ausente")
        if not (m["assuntos"] or m["entidades"]): probs.append("sem assuntos nem entidades (a seleção semântica não teria como usar a imagem)")
        if m["lote"] is None: probs.append("lote não identificado (manifesto ou nome da pasta)")
        if m["estado"] == "rejeitada": probs.append("marcada como rejeitada no manifesto")
        if probs: rel["invalidas"].append({"id": idn, "problemas": probs}); continue
        conteudo = open(arq, "rb").read(); sha = hashlib.sha256(conteudo).hexdigest()
        try: dh = dhash(arq)
        except Exception as e: rel["invalidas"].append({"id": idn, "problemas": [f"arquivo corrompido ou formato inválido: {type(e).__name__}"]}); continue
        ant = est.get(idn)
        if ant:
            if ant["sha256"] != sha: rel["conflitos"].append({"id": idn, "motivo": "mesmo id com conteúdo diferente: use um id novo (versão) no manifesto"}); continue
            reg = cat.get(m["id_midia"], {})
            if m["estado"] == "aprovada" and reg.get("estado") != "aprovada":
                pass  # promoção: segue para reprocessar
            else: rel["ja_importadas"].append(idn); continue
        else:
            dup = next((o for o, v in est.items() if v["sha256"] == sha), None)
            if dup: rel["duplicadas"].append({"id": idn, "igual_a": dup, "tipo": "identica"}); continue
            quase = next(((o, dist(dh, v["dhash"])) for o, v in est.items() if v.get("dhash") and dist(dh, v["dhash"]) <= MIN_DHASH_DIST), None)
            if quase: rel["duplicadas"].append({"id": idn, "igual_a": quase[0], "tipo": "quase_identica", "distancia": quase[1]}); continue
        largura = Image.open(arq).size[0]
        sl = list(slots) if largura >= 1600 else ["noticia_card", "noticia_og"] if largura >= 1200 else ["noticia_card"]
        meta = dict(id_midia=m["id_midia"], tema=m["tema"], finalidade="banco_visual_permanente", origem="Banco Visual Permanente (Probatux)",
                    licenca=m["licenca"], credito=m["credito"], ilustrativa=m["tipo_imagem"] != "fotografia_documental", estado=m["estado"], slots=sl,
                    tipo_imagem=m["tipo_imagem"], alt=m["alt"], legenda=m["legenda"], assuntos=m["assuntos"], entidades=m["entidades"], palavras_chave=m["palavras_chave"],
                    lote=m["lote"], id_original=idn, origem_banco="banco_visual_permanente", fato_real=False, sha256=sha, dhash=dh, descricao=m["titulo"])
        reg = portal.processar(arq, saida, r2, cat, meta=meta)
        if reg.get("problemas"): rel["invalidas"].append({"id": idn, "problemas": reg["problemas"]}); continue
        cat[reg["id_midia"]] = reg
        est[idn] = {"sha256": sha, "dhash": dh, "lote": m["lote"], "id_midia": reg["id_midia"], "estado": reg["estado"], "atualizado_em": reg["processada_em"]}
        (rel["promovidas"] if ant else rel["importadas"]).append(idn)
    ids_manifesto = {(r.get("arquivo") or "").lower() for r in linhas}
    rel["arquivos_sem_manifesto"] = sorted(f for f in os.listdir(pasta) if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp")) and f.lower() not in ids_manifesto
                                           and not any(os.path.splitext(f)[0].lower() == str(r.get("id") or "").lower() for r in linhas))
    for d in (os.path.dirname(estado_arq), os.path.dirname(arq_catalogo), relatorio_dir): os.makedirs(d or ".", exist_ok=True)
    json.dump(est, open(estado_arq, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
    json.dump(cat, open(arq_catalogo, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if r2: portal.publicar_indices(cat, r2, saida)
    rel["resumo"] = {k: len(rel[k]) for k in ("importadas", "promovidas", "ja_importadas", "duplicadas", "conflitos", "invalidas", "arquivos_sem_manifesto")}
    rel["armazenamento"] = medir(cat, saida)
    json.dump(rel, open(os.path.join(relatorio_dir, f"lote-{n_lote or 'x'}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return rel


def medir(cat, saida):
    """Controle de armazenamento: bytes das variantes do Banco Visual (o R2 gratuito comporta 10 GB)."""
    b = sum(v.get("bytes", 0) for r in cat.values() if r.get("origem_banco") == "banco_visual_permanente" for v in r.get("variantes", {}).values())
    n = sum(1 for r in cat.values() if r.get("origem_banco") == "banco_visual_permanente")
    return {"imagens_no_catalogo": n, "bytes_variantes": b, "mb_variantes": round(b / 1e6, 2), "limite_gratuito_r2_gb": 10, "uso_do_limite_pct": round(b / 10e9 * 100, 4)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("pasta"); ap.add_argument("--estado", default="pendente", choices=("pendente", "aprovada"))
    ap.add_argument("--saida", default="midia/banco-visual/saida"); ap.add_argument("--r2", action="store_true")
    a = ap.parse_args()
    r2 = None
    if a.r2:
        from .armazenamento import R2
        r2 = R2.do_ambiente()
        if not r2: raise SystemExit("R2 não configurado (variáveis R2_*)")
    print(json.dumps(processar_lote(a.pasta, a.saida, a.estado, r2)["resumo"], ensure_ascii=False, indent=1))
