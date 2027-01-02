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

LOTES = {  # número do lote -> (nome, tema padrão do catálogo). Lote novo fora desta tabela é aceito (tema = nome da pasta).
    "01": ("Economia, Finanças e Trabalho", "economia-financas-trabalho"),
    "02": ("Política, Administração Pública e Justiça", "politica-administracao-justica"),
    "03": ("Segurança, Sociedade e Educação", "seguranca-sociedade-educacao"),
    "04": ("Saúde, Ciência e Meio Ambiente", "saude-ciencia-meio-ambiente"),
    "05": ("Mundo, Tecnologia e Infraestrutura", "mundo-tecnologia-infraestrutura"),
    "06": ("Instituições e Prédios Públicos", "instituicoes-predios-publicos"),
    "07": ("Capitais Brasileiras", "capitais-brasileiras"),
    "08": ("Turismo e Patrimônio Brasileiro", "turismo-patrimonio-brasileiro"),
    "09": ("Instituições Internacionais", "instituicoes-internacionais"),
    "10": ("Turismo e Patrimônio Mundial", "turismo-patrimonio-mundial"),
    "11": ("Defesa e Geopolítica", "defesa-geopolitica"),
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


from .banco_visual_texto import sem_acento, chave, slug, lista


def tipo_normalizado(v):
    """Tipo declarado -> classe editorial. Campo vazio NÃO vira IA: vira 'origem_indeterminada' (A05-R1)."""
    t = chave(v)
    if not t: return "origem_indeterminada"
    if "indetermin" in t or "desconhec" in t: return "origem_indeterminada"
    if "emblema" in t or "brasao" in t: return "emblema_institucional"
    if "document" in t or "jornalis" in t or "registro" in t: return "fotografia_documental"
    if t in ("ia", "ai") or "gerad" in t or "artific" in t or "ilustracao" in t or "digital" in t or "sintet" in t or "original" in t: return "ilustracao_ia"
    if "foto" in t: return "fotografia_ilustrativa"
    return "origem_indeterminada"


def lote_de(v, pasta=""):
    """Número do lote a partir de: 'Lote 03', '03 — Segurança...', 3, 'PA-DG-BANCO-VISUAL-007'. Sem número = None (o nome da pasta-mãe vale)."""
    for s in (str(v if v is not None else ""), os.path.basename(os.path.abspath(pasta)) if pasta else ""):
        s = s.strip()
        m = re.match(r"^(?:lote[\s_-]*)?0*(\d{1,2})(?!\d)", s, re.I) or re.search(r"banco-visual-0*(\d{1,3})(?!\d)", s, re.I) or re.search(r"lote[\s_-]*0*(\d{1,2})(?!\d)", s, re.I)
        if m and 1 <= int(m.group(1)) <= 99: return "%02d" % int(m.group(1))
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


EXT_IMG = (".jpg", ".jpeg", ".png", ".webp")
LICENCAS_REVISAO = ("gfdl", "desconhecida", None)   # exigem decisão humana (texto da licença a anexar, termos próprios): ficam PENDENTES


def id_midia_de(idn):
    return idn if str(idn).upper().startswith("BV-") else "BV-" + re.sub(r"[^A-Za-z0-9._-]+", "-", str(idn))


def normalizar(r, lote_pasta, pasta, estado_padrao):
    """Linha de manifesto simples (CSV/JSON plano) -> metadados normalizados (ainda sem validar arquivo)."""
    n_lote = lote_de(r.get("lote"), pasta) or lote_pasta
    nome_lote, tema_lote = LOTES.get(n_lote, (None, None))
    tema = slug(r.get("categoria")) if r.get("categoria") and not lote_de(r.get("categoria")) else (tema_lote or "banco-visual")
    idn = str(r.get("id") or os.path.splitext(str(r.get("arquivo") or ""))[0]).strip()
    titulo = re.sub(r"\s+", " ", str(r.get("titulo") or "")).strip()
    desc = re.sub(r"\s+", " ", str(r.get("descricao") or "")).strip()
    estado = chave(r.get("estado")) if r.get("estado") else ""
    estado = {"aprovada": "aprovada", "aprovado": "aprovada", "pendente": "pendente", "rejeitada": "rejeitada", "rejeitado": "rejeitada"}.get(estado, estado_padrao)
    return dict(id_original=idn, arquivo=r.get("arquivo"), lote=n_lote, tema=tema, titulo=titulo, legenda=desc or titulo,
                alt=str(r.get("alt") or desc or titulo).strip(), assuntos=lista(r.get("assuntos")), entidades=lista(r.get("entidades")),
                palavras_chave=lista(r.get("_bruto", {}).get("palavras_chave")) if "palavras_chave" in r.get("_bruto", {}) else [],
                tipo_imagem=tipo_normalizado(r.get("tipo")), credito=str(r.get("credito") or "Probatux Academy").strip(), licenca="propria", estado=estado)


def _importar(m, arq, est, cat, rel, saida, r2, slots):
    """Valida, deduplica, gera variantes e cataloga UM ativo. m = metadados canônicos (ver normalizar / manifestos_bv.canonico)."""
    idn = m["id_original"]; idm = id_midia_de(idn)
    probs = []
    if not arq: probs.append("arquivo não encontrado na pasta do lote")
    if not m.get("titulo"): probs.append("título ausente")
    if not (m.get("assuntos") or m.get("entidades") or m.get("palavras_chave")): probs.append("sem assuntos nem entidades (a seleção semântica não teria como usar a imagem)")
    if m.get("lote") is None: probs.append("lote não identificado (manifesto ou nome da pasta)")
    if m.get("estado") == "rejeitada": probs.append("marcada como rejeitada no manifesto")
    if probs: rel["invalidas"].append({"id": idn, "problemas": probs}); return
    conteudo = open(arq, "rb").read(); sha = hashlib.sha256(conteudo).hexdigest()
    esperado = {h for h in (m.get("sha256"), m.get("sha256_drive")) if h}
    if esperado and sha not in esperado:
        rel["integridade"].append({"id": idn, "arquivo": os.path.basename(arq), "sha256_arquivo": sha, "sha256_manifesto": sorted(esperado),
                                   "motivo": "conteúdo diferente do declarado no manifesto; ativo NÃO importado até conferência"}); return
    try: dh = dhash(arq)
    except Exception as e: rel["invalidas"].append({"id": idn, "problemas": [f"arquivo corrompido ou formato inválido: {type(e).__name__}"]}); return
    ant = est.get(idn)
    if ant:
        if ant["sha256"] != sha: rel["conflitos"].append({"id": idn, "motivo": "mesmo id com conteúdo diferente: use um id novo (versão) no manifesto"}); return
        reg = cat.get(idm, {})
        if m["estado"] == "aprovada" and reg.get("estado") != "aprovada": pass   # promoção: segue para reprocessar
        elif r2 is not None and reg.get("estado") == "aprovada" and not reg.get("publicada"):
            m["estado"] = "aprovada"; rel.setdefault("publicadas_no_r2", []).append(idn)   # aprovado em homologação e ainda fora do R2: publica agora (pendentes e exceções nunca entram)
        else: rel["ja_importadas"].append(idn); return
    else:
        dup = next((o for o, v in est.items() if v["sha256"] == sha), None)
        if dup: rel["duplicadas"].append({"id": idn, "igual_a": dup, "tipo": "identica"}); return
        quase = next(((o, dist(dh, v["dhash"])) for o, v in est.items() if v.get("dhash") and dist(dh, v["dhash"]) <= MIN_DHASH_DIST), None)
        if quase: rel["duplicadas"].append({"id": idn, "igual_a": quase[0], "tipo": "quase_identica", "distancia": quase[1]}); return
    excecao = None
    if m["tipo_imagem"] == "origem_indeterminada": excecao = "classificação editorial indeterminada: " + (m.get("tipo_motivo") or "origem não declarada")
    elif m.get("licenca") in LICENCAS_REVISAO: excecao = "licença exige decisão humana: " + str(m.get("licenca_texto") or m.get("licenca"))
    if excecao and m["estado"] == "aprovada": m["estado"] = "pendente"
    if excecao: rel["excecoes"].append({"id": idn, "tipo_imagem": m["tipo_imagem"], "motivo": excecao})
    largura = Image.open(arq).size[0]
    sl = list(slots) if largura >= 1600 else ["noticia_card", "noticia_og"] if largura >= 1200 else ["noticia_card"]
    meta = dict(id_midia=idm, tema=m["tema"], finalidade="banco_visual_permanente", origem="Banco Visual Permanente (Probatux)",
                licenca=m["licenca"] if m.get("licenca") in portal.LICENCAS_OK else ("propria" if m["tipo_imagem"] == "ilustracao_ia" else m.get("licenca")),
                credito=m["credito"], ilustrativa=m["tipo_imagem"] != "fotografia_documental", estado=m["estado"], slots=sl,
                tipo_imagem=m["tipo_imagem"], alt=m["alt"], legenda=m["legenda"], assuntos=m["assuntos"], entidades=m["entidades"], palavras_chave=m["palavras_chave"],
                locais=m.get("locais") or [], geografia=m.get("geografia") or {}, autor=m.get("autor"), fonte=m.get("fonte"), fonte_url=m.get("fonte_url"),
                licenca_url=m.get("licenca_url"), licenca_texto=m.get("licenca_texto"), restricoes=m.get("restricoes"), classificacao_motivo=m.get("tipo_motivo"),
                versao_alternativa_de=m.get("versao_alternativa_de"), drive_id=m.get("drive_id"), lote=m["lote"], id_original=idn,
                origem_banco="banco_visual_permanente", fato_real=False, sha256=sha, dhash=dh, descricao=m["titulo"], aceitar_pequena=False)
    reg = portal.processar(arq, saida, r2, cat, meta=meta)
    if reg.get("problemas"): rel["invalidas"].append({"id": idn, "problemas": reg["problemas"]}); return
    cat[reg["id_midia"]] = reg
    est[idn] = {"sha256": sha, "dhash": dh, "lote": m["lote"], "id_midia": reg["id_midia"], "estado": reg["estado"], "tipo_imagem": m["tipo_imagem"], "atualizado_em": reg["processada_em"]}
    (rel["promovidas"] if ant else rel["importadas"]).append(idn)


def _novo_relatorio(n_lote, man, linhas):
    return {"lote": n_lote, "nome_lote": LOTES.get(n_lote, (None,))[0], "manifesto": man, "linhas": linhas, "gerado_em": datetime.datetime.utcnow().isoformat() + "Z",
            "importadas": [], "promovidas": [], "ja_importadas": [], "duplicadas": [], "conflitos": [], "invalidas": [], "integridade": [], "excecoes": [],
            "arquivos_sem_manifesto": [], "ausentes": [], "nao_depositadas": [], "versoes_alternativas": [], "reconciliadas_por_hash": []}


def _fechar(rel, est, cat, estado_arq, arq_catalogo, relatorio_dir, saida, r2, nome):
    for d in (os.path.dirname(estado_arq), os.path.dirname(arq_catalogo), relatorio_dir): os.makedirs(d or ".", exist_ok=True)
    json.dump(est, open(estado_arq, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
    json.dump(cat, open(arq_catalogo, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if r2: portal.publicar_indices(cat, r2, saida)
    rel["resumo"] = {k: len(v) for k, v in rel.items() if isinstance(v, list)}
    rel["armazenamento"] = medir(cat, saida)
    json.dump(rel, open(os.path.join(relatorio_dir, nome), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def processar_lote(pasta, saida="midia/banco-visual/saida", estado_padrao="pendente", r2=None, estado_arq="midia/banco-visual/estado.json",
                   arq_catalogo="midia/catalogo.json", relatorio_dir="midia/banco-visual/relatorios", manifesto=None, slots=SLOTS_PADRAO):
    """Formato simples (um CSV/JSON plano por lote). Para os manifestos reais dos lotes use processar_acervo."""
    pasta = os.path.abspath(pasta)
    n_lote = lote_de(os.path.basename(pasta)) or lote_de(pasta)
    man = manifesto or achar_manifesto(pasta)
    linhas = ler_manifesto(man)
    est = json.load(open(estado_arq, encoding="utf-8")) if os.path.exists(estado_arq) else {}
    cat = json.load(open(arq_catalogo, encoding="utf-8")) if os.path.exists(arq_catalogo) else {}
    rel = _novo_relatorio(n_lote, os.path.basename(man), len(linhas))
    ids_lote = set()
    for r in linhas:
        m = normalizar(r, n_lote, pasta, estado_padrao)
        idn = m["id_original"]
        if not idn or idn in ids_lote: rel["invalidas"].append({"id": idn, "problemas": ["id ausente ou repetido no manifesto"]}); continue
        ids_lote.add(idn)
        arq = os.path.join(pasta, m["arquivo"] or "") if m["arquivo"] else None
        if not arq or not os.path.isfile(arq):
            cand = [f for f in os.listdir(pasta) if os.path.splitext(f)[0].lower() == idn.lower() and f.lower().endswith(EXT_IMG)]
            arq = os.path.join(pasta, cand[0]) if cand else None
        _importar(m, arq, est, cat, rel, saida, r2, slots)
    ids_manifesto = {(r.get("arquivo") or "").lower() for r in linhas}
    rel["arquivos_sem_manifesto"] = sorted(f for f in os.listdir(pasta) if f.lower().endswith(EXT_IMG) and f.lower() not in ids_manifesto
                                           and not any(os.path.splitext(f)[0].lower() == str(r.get("id") or "").lower() for r in linhas))
    _fechar(rel, est, cat, estado_arq, arq_catalogo, relatorio_dir, saida, r2, f"lote-{n_lote or 'x'}.json")
    return rel


def _hashes_txt(pasta):
    """Listas '<sha256> <arquivo>' (ex.: BV-INS-SHA256-IA-R01.txt) achadas na árvore do lote -> {arquivo: sha256}."""
    out = {}
    for d, _, fs in os.walk(pasta):
        for f in fs:
            if f.lower().endswith(".txt") and "sha256" in f.lower():
                for l in open(os.path.join(d, f), encoding="utf-8", errors="ignore"):
                    m = re.match(r"^\s*([0-9a-f]{64})\s+\*?(.+?)\s*$", l)
                    if m: out[m.group(2)] = m.group(1)
    return out


def _sha_arquivo(c):
    h = hashlib.sha256()
    with open(c, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""): h.update(bloco)
    return h.hexdigest()


def _achar_arquivo(reg, por_nome, por_id, por_sha):
    """Acha o arquivo do registro: nome do manifesto (arquivo, arquivo_drive), prefixo do id (BV-XXX-NNN-*.ext) ou HASH do conteúdo
    (arquivos com nome genérico, como 'Imagem ChatGPT …png', são reconhecidos pelo sha256 do manifesto)."""
    for nome in (reg.get("arquivo"), reg.get("arquivo_drive")):
        if nome and nome.lower() in por_nome: return por_nome[nome.lower()], "nome"
    for h in (reg.get("sha256"), reg.get("sha256_drive")):
        if h and h in por_sha: return por_sha[h], "hash"
    c = por_id.get(reg["id"].lower())
    if c: return c, "prefixo_do_id"
    return None, None


def _indexar(raiz, com_hash=True):
    """Todos os arquivos de imagem da árvore (subpastas incluídas). Devolve (lista, por_nome, por_id, por_sha)."""
    arqs = []
    for d, _, fs in os.walk(raiz):
        for f in sorted(fs):
            if f.lower().endswith(EXT_IMG): arqs.append(os.path.join(d, f))
    por_nome, por_id, por_sha = {}, {}, {}
    for c in arqs:
        n = os.path.basename(c).lower(); por_nome.setdefault(n, c)
        m = re.match(r"^(bv-[a-z]+-\d+)(?:-|\.|$)", n)
        if m: por_id.setdefault(m.group(1), c)
        if com_hash: por_sha.setdefault(_sha_arquivo(c), c)
    return arqs, por_nome, por_id, por_sha


def processar_acervo(raiz, saida="midia/banco-visual/saida", estado_padrao="pendente", r2=None, estado_arq="midia/banco-visual/estado.json",
                     arq_catalogo="midia/catalogo.json", relatorio_dir="midia/banco-visual/relatorios", slots=SLOTS_PADRAO, so_lote=None, complementos=None, complementos_dir="midia/banco-visual/complementos"):
    """Importa o acervo INTEIRO (ou um lote) a partir da árvore de pastas do Banco Visual Permanente, com os manifestos REAIS.
    - recursivo: subpastas (ex.: 'Versão editorial — imagens ilustrativas IA') entram; manifestos de vários checkpoints/versões são mesclados;
    - só importa o que está depositado, fora de retido/bloqueado/pendente (pendente com arquivo presente é reconhecido pelo HASH);
    - classificação editorial por origem declarada/crédito/licença (nunca 'IA' por falta de campo);
    - sem manifesto de um arquivo: vai a 'arquivos_sem_manifesto' (ou é identificado em `complementos`, manifestos complementares)."""
    from . import manifestos_bv as mb
    raiz = os.path.abspath(raiz)
    est = json.load(open(estado_arq, encoding="utf-8")) if os.path.exists(estado_arq) else {}
    cat = json.load(open(arq_catalogo, encoding="utf-8")) if os.path.exists(arq_catalogo) else {}
    lotes = {}   # número -> pasta do lote (primeiro nível com número)
    for n in sorted(os.listdir(raiz)):
        d = os.path.join(raiz, n)
        if os.path.isdir(d) and lote_de(n): lotes[lote_de(n)] = d
    if not lotes and lote_de(os.path.basename(raiz)): lotes[lote_de(os.path.basename(raiz))] = raiz
    rels = []
    complementos = dict(complementos or {})
    cdir = complementos_dir        # identificação semântica feita por revisão (manifestos complementares: lote-03-*.json, mesmo formato dos manifestos)
    if os.path.isdir(cdir):
        for f in sorted(os.listdir(cdir)):
            n = lote_de(re.sub(r"^lote[-_ ]*", "", f, flags=re.I))
            if n and f.lower().endswith(".json"): complementos.setdefault(n, []).append(os.path.join(cdir, f))
    for n_lote, pasta in sorted(lotes.items()):
        if so_lote and n_lote != so_lote: continue
        mans = []
        for d, _, fs in os.walk(pasta):
            for f in sorted(fs):
                if f.lower().endswith(".json") and not f.lower().endswith(".json.json"):
                    caminho = os.path.join(d, f)
                    try: cab, regs, aus = mb.ler(caminho)
                    except Exception as e: mans.append(None); continue
                    mans.append((f, cab, regs, aus))
        mans = [x for x in mans if x]
        for c in (complementos or {}).get(n_lote, []):
            cab, regs, aus = mb.ler(c); mans.append((os.path.basename(c), cab, regs, aus))
        por_id, versoes, ausentes = mb.mesclar(mans)
        arqs, por_nome, por_id_arq, por_sha = _indexar(pasta)
        rel = _novo_relatorio(n_lote, ", ".join(sorted({m[0] for m in mans})), len(por_id))
        rel["arquivos_na_pasta"] = len(arqs)
        usados = set()
        por_hash_registro = {h: i for i, r0 in por_id.items() for h in (r0.get('sha256'), r0.get('sha256_drive')) if h for i in [i]}
        for idn, r in sorted(por_id.items()):
            arq, como = _achar_arquivo(r, por_nome, por_id_arq, por_sha)
            if not r["depositado"] and not (arq and como == "hash" and not re.search(r"retid|bloquead|rejeit|substituid|nao recomend", sem_acento((r["status_origem"] or "") + " " + (r.get("motivo_nao_depositado") or "")).lower())):
                rel["nao_depositadas"].append({"id": idn, "assunto": r["titulo"], "motivo": r["motivo_nao_depositado"]}); continue
            if not r["depositado"]: rel["reconciliadas_por_hash"].append({"id": idn, "arquivo": os.path.basename(arq), "status_no_manifesto": r["status_origem"]})
            m = {**r, "id_original": idn, "lote": n_lote, "tema": LOTES.get(n_lote, (None, slug(os.path.basename(pasta))))[1], "estado": estado_padrao, "arquivo": r["arquivo"]}
            if arq: usados.add(arq)
            _importar(m, arq, est, cat, rel, saida, r2, slots)
        for c in arqs:                        # arquivos da pasta que nenhum registro reivindicou
            if c in usados: continue
            n = os.path.basename(c)
            alt = re.match(r"^(bv-[a-z]+-\d+)-.*-ia\.(png|jpg|jpeg|webp)$", n, re.I)
            sha_c = _sha_arquivo(c); dup = por_hash_registro.get(sha_c)
            rel["arquivos_sem_manifesto"].append({"arquivo": os.path.relpath(c, pasta), "bytes": os.path.getsize(c), "sha256": sha_c, "candidato_id": alt.group(1).upper() if alt else None,
                                                  **({"duplicata_de": dup, "motivo": "mesmo conteúdo de um registro já importado"} if dup else {})})
        hashes_txt = _hashes_txt(pasta)
        for c in [a for a in arqs if a not in usados]:                 # versão editorial IA de um ativo que já tem foto (subpasta 'imagens ilustrativas IA')
            n = os.path.basename(c)
            mi = re.match(r"^(bv-[a-z]+-\d+)-.*-ia\.(?:png|jpg|jpeg|webp)$", n, re.I)
            if not mi or not os.path.dirname(os.path.relpath(c, pasta)): continue      # só subpastas (a raiz do lote é regida pelo manifesto)
            base = por_id.get(mi.group(1).upper())
            if base and re.search(r"retid|bloquead|rejeit", sem_acento((base['status_origem'] or '') + ' ' + (base.get('motivo_nao_depositado') or '')).lower()): continue
            sha_c = _sha_arquivo(c)
            if hashes_txt and hashes_txt.get(n) and hashes_txt[n] != sha_c:
                rel["integridade"].append({"id": mi.group(1).upper(), "arquivo": n, "sha256_arquivo": sha_c, "sha256_manifesto": [hashes_txt[n]], "motivo": "SHA256 da lista diferente do arquivo; NÃO importado"}); continue
            if not base: rel["arquivos_sem_manifesto"] = [x for x in rel["arquivos_sem_manifesto"] if x["arquivo"] != os.path.relpath(c, pasta)] + [{"arquivo": os.path.relpath(c, pasta), "candidato_id": mi.group(1).upper(), "motivo": "sem registro do ativo base"}]; continue
            tem_foto = base["depositado"]
            ent = list(base["entidades"]); nome = base["titulo"]
            idv = base["id"] + ("-IA" if tem_foto else "")
            legenda = f"Imagem ilustrativa gerada por IA: {nome}. Não é fotografia do local."
            mv = {**base, "id_original": idv, "arquivo": n, "arquivo_drive": None, "sha256": hashes_txt.get(n) if hashes_txt else None, "sha256_drive": None, "drive_id": None,
                  "tipo_imagem": "ilustracao_ia", "tipo_motivo": "arquivo '-ia' na subpasta de imagens ilustrativas IA, com lista SHA256-IA", "origem_declarada": "Imagem ilustrativa gerada por IA",
                  "credito": "Probatux Academy / Imagem ilustrativa gerada por IA", "autor": None, "fonte": None, "fonte_url": None, "licenca": "propria", "licenca_texto": None, "licenca_url": None,
                  "legenda": legenda, "alt": f"Ilustração gerada por IA representando {nome}.", "restricoes": "Ilustração gerada por IA; não apresentar como fotografia nem como registro do local ou de evento.",
                  "versao_alternativa_de": base["id"] if tem_foto else None, "lote": n_lote, "tema": LOTES.get(n_lote, (None, slug(os.path.basename(pasta))))[1], "estado": estado_padrao}
            usados.add(c)
            rel["arquivos_sem_manifesto"] = [x for x in rel["arquivos_sem_manifesto"] if x["arquivo"] != os.path.relpath(c, pasta)]
            _importar(mv, c, est, cat, rel, saida, r2, slots)
        rel["ausentes"] = [{**a} for a in ausentes.values() if not any(x.get("candidato_id") == a["id"] for x in rel["arquivos_sem_manifesto"]) and a["id"] not in est]
        rel["lacunas_de_sequencia"] = [i for i in mb.lacunas_de_sequencia(list(por_id)) if i not in {a["id"] for a in rel["ausentes"]}]
        rel["versoes_alternativas"] = [{"id": i, "versoes": v} for i, v in versoes.items() if len(v) > 1]
        _fechar(rel, est, cat, estado_arq, arq_catalogo, relatorio_dir, saida, r2, f"lote-{n_lote}.json")
        rels.append(rel)
    return rels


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
