"""Leitura dos manifestos REAIS do Banco Visual Permanente (ordem A05-R1).

Os 11 lotes chegaram com manifestos JSON de formatos diferentes (lista em `imagens`, `itens`, `registros`, `catalogo`,
`fotografias` ou a própria raiz; campos `identificador`/`id`, `assunto`/`assunto_principal`/`destino`/`patrimonio`, etc.).
Este módulo traduz qualquer um deles para UM registro canônico, sem código novo a cada lote:

  id, arquivo(s), titulo, legenda, alt, assuntos, entidades, locais, geografia, categoria, tipo_imagem (+ motivo),
  credito, licenca (+ url), fonte, fonte_url, autor, restricoes, sha256 (+ sha256_drive), drive_id, status, depositado, versao.

Regras editoriais (A05-R1):
- A ausência do campo `tipo` NÃO autoriza classificar como IA. A classe sai da ORIGEM declarada, do crédito/licença e das referências:
    origem declara geração por IA/sintética ............................ ilustracao_ia
    foto real com autor + fonte (link) + licença reconhecida ........... fotografia_documental (registro real do objeto/local;
                                                                          a PND a rebaixa para "ilustrativa" quando a foto não é do fato)
    foto real, mas sem crédito/fonte/licença verificáveis ............. origem_indeterminada (pendente, revisão humana)
    nada declarado ..................................................... origem_indeterminada
- Só entra o que está DEPOSITADO no Drive e não está retido/bloqueado/pendente. O resto vira relatório (ausentes, retidos).
"""
import re, json, os
from .banco_visual_texto import sem_acento, chave, slug, lista

LISTAS = ("imagens", "itens", "registros", "catalogo", "fotografias")
GENERICAS = re.compile(r"nenhuma|gen[eé]ric|fict[ií]ci|ilustrativ[oa]s?\b|n[aã]o identificad|cen[aá]rio|contexto ilustrativo|sem institui", re.I)

# licença declarada -> (chave aceita pelo catálogo, observação de uso)
def licenca_chave(t):
    s = sem_acento(str(t or "")).lower()
    if not s.strip(): return None
    if re.search(r"\bcc0\b|cc-?zero|publicdomain/zero", s): return "cc0"
    if re.search(r"public domain|dominio publico|dominio-publico|pdm", s): return "dominio_publico"
    if "gfdl" in s or "free documentation" in s: return "gfdl"                       # exige anexar o texto da licença: revisão humana
    if re.search(r"cc[ -]?by[ -]?sa|by-sa", s): return "cc_by_sa"
    if re.search(r"cc[ -]?by|attribution", s): return "cc_by"
    if re.search(r"\bogl\b|open government licen[cs]e", s): return "ogl"
    if re.search(r"godl|government open data", s): return "godl"
    if re.search(r"gerad|sintetic|nao se atribui|propria|probatux", s): return "propria"
    return "desconhecida"

def _txt(v): return re.sub(r"\s+", " ", str(v)).strip() if v not in (None, "") else ""

def _primeiro(r, *ks):
    for k in ks:
        v = r.get(k)
        if v not in (None, "", [], {}): return v
    return None

def _itens_texto(v):
    """String 'A; B' ou lista -> lista limpa, sem frases genéricas ('Nenhuma instituição real identificada...')."""
    out = []
    for x in lista(v):
        x = _txt(x)
        if x and not GENERICAS.search(x): out.append(x)
    return out

def _partes_nome(t):
    """'Supremo Tribunal Federal — STF' -> ['Supremo Tribunal Federal — STF', 'Supremo Tribunal Federal', 'STF'] (sigla também casa na seleção)."""
    t = _txt(t)
    if not t: return []
    ps = [t] + [p.strip() for p in re.split(r"\s+[—–-]\s+|\s*\(|\)", t) if p.strip()]
    return lista(ps)

def _drive_id(r):
    d = r.get("drive")
    if isinstance(d, dict): return d.get("id") or _id_de_url(d.get("url"))
    for k in ("drive_id", "drive_file_id", "id_drive"):
        if r.get(k): return r[k]
    for k in ("drive", "drive_url", "url_drive"):
        i = _id_de_url(r.get(k))
        if i: return i
    return None

def _id_de_url(u):
    m = re.search(r"/d/([A-Za-z0-9_-]{15,})", str(u or ""))
    return m.group(1) if m else None

def _licenca_texto(r):
    return _primeiro(r, "licenca", "licenca_fotografia")

def classificar(origem, licenca_txt, credito, fonte_url, ia_declarada=False):
    """-> (tipo_imagem, motivo). NUNCA assume IA pela falta de um campo."""
    o = sem_acento(_txt(origem)).lower()
    if re.search(r"gerad[oa]s? por ia|gerad[oa]s? por inteligencia|\bia\b.*(gerad|sintet)|sintetic|geracao original por ia|recriacao ilustrativa gerada", o) or ia_declarada:
        return "ilustracao_ia", "origem declara imagem gerada por IA/sintética"
    foto_real = bool(re.search(r"fotografia (real|documental)|documental|foto real|fotografia catalogada", o)) and "nao documental" not in o
    lic = licenca_chave(licenca_txt)
    if foto_real and credito and fonte_url and lic not in (None, "desconhecida", "propria"):
        return "fotografia_documental", "fotografia real com autoria, fonte (link) e licença declaradas"
    if foto_real:
        faltam = [n for n, v in (("crédito", credito), ("link da fonte", fonte_url), ("licença reconhecida", lic not in (None, "desconhecida", "propria"))) if not v]
        return "origem_indeterminada", "foto declarada como real, mas faltam: " + ", ".join(faltam)
    return "origem_indeterminada", "manifesto não declara se é fotografia real ou imagem gerada por IA"

def _estado_deposito(r):
    """(depositado:bool, motivo_se_nao). Lê os vários vocabulários de status dos manifestos."""
    st = " ".join(_txt(r.get(k)) for k in ("status", "status_drive", "status_producao")).lower()
    s = sem_acento(st)
    if re.search(r"retid|bloquead|rejeitad|nao recomendad|substituid", s): return False, "retido/bloqueado/não recomendado: " + st
    if re.search(r"pendente", s) and not re.search(r"depositad[ao]", s.replace("pendente de", "")): return False, "pendente: " + st
    if r.get("arquivo_previsto") and not r.get("arquivo"): return False, "só existe arquivo previsto (não depositado)"
    if not _drive_id(r) and not _primeiro(r, "arquivo", "arquivo_drive", "nome_arquivo"): return False, "sem arquivo nem id no Drive"
    return True, None

def _versao_de(nome, man):
    """Número para ordenar versões: R02 > R01, CP06 > CP05, versao 'R2'."""
    n = 0
    for pat in (r"R(\d+)", r"CP(\d+)"):
        for m in re.finditer(pat, nome or "", re.I): n = max(n, int(m.group(1)))
    m = re.search(r"(\d+)", str(man.get("versao") or "")) or re.search(r"(\d+)", str(man.get("checkpoint") or ""))
    return max(n, int(m.group(1)) if m else 0)

def ler(caminho):
    """Manifesto JSON -> (cabecalho, [registros canônicos], ausentes[{id, assunto, motivo}]). Aceita lista na raiz."""
    d = json.loads(open(caminho, "rb").read().decode("utf-8-sig"))
    raiz = d if isinstance(d, dict) else {"_lista": d}
    linhas = d if isinstance(d, list) else next((d[k] for k in LISTAS if isinstance(d.get(k), list) and d[k]), [])
    cab = {k: v for k, v in raiz.items() if not isinstance(v, (list, dict)) or k in ("contagens",)}
    cab["_versao"] = _versao_de(os.path.basename(caminho), raiz)
    ausentes = []
    for k in ("matriz_pendente", "assuntos_pendentes"):
        for p in (raiz.get(k) or []):
            if isinstance(p, dict): ausentes.append({"id": p.get("identificador") or p.get("id"), "assunto": p.get("assunto_principal"), "motivo": p.get("impedimento") or p.get("status")})
    if isinstance(raiz.get("pendentes"), list):
        for p in raiz["pendentes"]:
            ausentes.append({"id": p if isinstance(p, str) else p.get("identificador"), "assunto": None, "motivo": "pendente no manifesto"})
    regs = [canonico(r, cab) for r in linhas if isinstance(r, dict) and (r.get("identificador") or r.get("id"))]
    hist = raiz.get("historico_preservado") or []
    for h in hist:
        if isinstance(h, dict):
            c = canonico(h, cab); c["historica"] = True; c["substituida_por"] = h.get("arquivo_recomendado"); regs.append(c)
    return cab, regs, ausentes

def canonico(r, cab=None):
    cab = cab or {}
    idn = _txt(_primeiro(r, "identificador", "id"))
    licenca_txt = _licenca_texto(r)
    lic_url = _primeiro(r, "url_licenca", "termos")
    autor = _txt(_primeiro(r, "autor"))
    fonte = _txt(_primeiro(r, "fonte", "fonte_original", "credito_fonte"))
    fonte_url = _primeiro(r, "pagina", "url_fonte_original", "url_ficha_licenca", "url") or None
    if isinstance(fonte_url, str) and "drive.google" in fonte_url: fonte_url = None
    titulo_orig = _txt(_primeiro(r, "titulo_original", "obra"))
    credito = _txt(_primeiro(r, "credito_publicacao", "credito_recomendado", "credito"))
    origem = _txt(_primeiro(r, "origem", "origem_documental"))
    ia_tipo = _primeiro(r, "tipo_imagem", "tipo")
    tipo_decl = None
    if ia_tipo:
        t = chave(ia_tipo)
        tipo_decl = "fotografia_documental" if "document" in t else "fotografia_ilustrativa" if ("foto" in t and "ilustr" in t) else "ilustracao_ia" if ("ia" in t.split("_") or "gerad" in t or "sintet" in t) else None
    tipo, motivo = classificar(origem, licenca_txt, credito or (f"{autor}" if autor else ""), fonte_url)
    if tipo_decl and tipo == "origem_indeterminada": tipo, motivo = tipo_decl, "tipo declarado no manifesto"
    binario = _primeiro(r, "original", "url_obtida", "url_binario_original", "url_arquivo_baixado", "versao")
    if (tipo == "origem_indeterminada" and "nao declara" in sem_acento(motivo) and (credito or autor) and fonte_url and binario
            and licenca_chave(licenca_txt) not in (None, "desconhecida", "propria", "gfdl")):
        tipo, motivo = "fotografia_documental", "origem inferida: autoria + fonte + licença reconhecida + link do arquivo original em repositório de fotografias"
    if tipo == "fotografia_documental" and not credito:
        credito = ", ".join(x for x in (f"{titulo_orig} — {autor}" if titulo_orig else autor, fonte, f"{_txt(licenca_txt)} ({lic_url})" if lic_url else _txt(licenca_txt)) if x)
    if tipo == "ilustracao_ia": credito = credito if credito and "IA" in credito else "Probatux Academy / Imagem ilustrativa gerada por IA"
    lic = licenca_chave(licenca_txt) if tipo != "ilustracao_ia" else "propria"
    # --- assuntos, entidades, lugares ---
    assunto = _txt(_primeiro(r, "assunto_principal", "assunto", "destino", "patrimonio", "instituicao", "edificio"))
    palavras = lista(_primeiro(r, "palavras_chave", "assuntos_palavras_chave") or [])
    assuntos = lista([assunto] + list(r.get("assuntos_relacionados") or []) + (r["assuntos"] if isinstance(r.get("assuntos"), list) else []) + [r.get("categoria"), r.get("classificacao")])
    entidades = []
    for k in ("instituicao", "orgao", "edificio", "patrimonio", "destino", "pais_ou_organizacao"): entidades += _partes_nome(r.get(k)) if isinstance(r.get(k), str) else []
    for k in ("instituicoes", "instituicoes_localidades"): entidades += _itens_texto(r.get(k))
    locais = []
    geo = {}
    for alvo, ks in (("municipio", ("municipio", "municipio_referencia", "cidade", "cidade_regiao")), ("uf", ("uf", "estado")), ("regiao", ("regiao",)),
                     ("pais", ("pais",)), ("continente", ("continente",))):
        v = _txt(_primeiro(r, *ks))
        if v and not GENERICAS.search(v): geo[alvo] = v
    if "pais" not in geo and r.get("pais_ou_organizacao"): geo["pais"] = _txt(r["pais_ou_organizacao"])
    loc = _txt(_primeiro(r, "localizacao", "localidade", "local_representado"))
    if loc and not GENERICAS.search(loc): locais.append(loc)
    if loc and "," in loc and not geo.get("municipio"):
        p = [x.strip() for x in loc.split(",")]
        if len(p) == 2 and len(p[1]) == 2: geo["municipio"], geo["uf"] = p
    locais += list(geo.values())
    dep, porque = _estado_deposito(r)
    arquivo = _txt(_primeiro(r, "arquivo", "nome_arquivo", "arquivo_recomendado") if not r.get("historica") else r.get("nome_arquivo"))
    dims = r.get("dimensoes")
    if isinstance(dims, dict): w, h = dims.get("largura_px"), dims.get("altura_px")
    elif isinstance(dims, list) and len(dims) == 2: w, h = dims
    else: w, h = _primeiro(r, "largura_px", "largura"), _primeiro(r, "altura_px", "altura")
    return {
        "id": idn, "arquivo": arquivo, "arquivo_drive": _txt(r.get("arquivo_drive")) or None,
        "titulo": assunto or idn, "legenda": _txt(_primeiro(r, "legenda", "legenda_descritiva")), "alt": _txt(_primeiro(r, "texto_alternativo", "alt")),
        "assuntos": assuntos, "palavras_chave": palavras, "entidades": lista(entidades), "locais": lista(locais), "geografia": geo,
        "categoria": _txt(r.get("categoria")), "tipo_imagem": tipo, "tipo_motivo": motivo, "origem_declarada": origem,
        "credito": credito, "autor": autor or None, "licenca": lic, "licenca_texto": _txt(licenca_txt) or None, "licenca_url": lic_url,
        "fonte": fonte or None, "fonte_url": fonte_url,
        "restricoes": _txt(_primeiro(r, "condicoes_restricoes", "condicoes_e_restricoes", "condicoes_restricoes_utilizacao", "restricoes_utilizacao", "restricoes", "condicoes", "condicoes")),
        "sha256": _primeiro(r, "sha256"), "sha256_drive": r.get("sha256_drive"), "drive_id": _drive_id(r), "bytes": _primeiro(r, "bytes", "tamanho_bytes", "tamanho_drive_bytes"),
        "largura": w, "altura": h, "status_origem": _txt(_primeiro(r, "status", "status_drive")), "depositado": dep, "motivo_nao_depositado": porque,
        "versao_manifesto": cab.get("_versao", 0), "historica": bool(r.get("historica")),
    }

def mesclar(lotes):
    """Vários manifestos do mesmo lote (CP01..CP06, R01/R02, parcial): para cada id vence a versão mais nova que esteja DEPOSITADA;
    registro histórico só entra como versão alternativa. `lotes` = [(nome_manifesto, cab, regs, ausentes)]."""
    por_id, versoes, ausentes = {}, {}, {}
    for nome, cab, regs, aus in sorted(lotes, key=lambda t: (t[1].get("_versao", 0), t[0])):
        for a in aus:
            if a.get("id"): ausentes[a["id"]] = {**a, "manifesto": nome}
        for r in regs:
            versoes.setdefault(r["id"], []).append({"manifesto": nome, "arquivo": r["arquivo"], "sha256": r.get("sha256"), "status": r["status_origem"], "historica": r["historica"]})
            if r["historica"]: continue
            ant = por_id.get(r["id"])
            if ant is None or r["depositado"] or not ant["depositado"]: por_id[r["id"]] = {**r, "_manifesto": nome}
    for i in list(ausentes):
        if i in por_id and por_id[i]["depositado"]: del ausentes[i]           # foi entregue numa versão posterior
    return por_id, versoes, ausentes

def lacunas_de_sequencia(ids):
    """Números faltando dentro de cada prefixo (BV-POL-001..050): ids previstos pelos manifestos mas sem registro."""
    por = {}
    for i in ids:
        m = re.match(r"^(.*?)-(\d+)$", i)
        if m: por.setdefault(m.group(1), set()).add(int(m.group(2)))
    out = []
    for p, ns in por.items():
        for n in range(1, max(ns) + 1):
            if n not in ns: out.append(f"{p}-{n:03d}")
    return sorted(out)
