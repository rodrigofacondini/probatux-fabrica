"""Pesquisa complementar de fotografias em fontes externas (ordem A04, item 4), a partir de uma MATÉRIA.
Só modalidades gratuitas, só licenças de uso comercial, nada baixa sem licença legível, nada vai ao público sem aprovação humana.

Fontes: Wikimedia Commons, Openverse (sem chave), Pixabay, Pexels, Unsplash (chaves gratuitas por variável de ambiente; sem chave = fonte pulada),
e ACERVOS INSTITUCIONAIS listados em midia/fontes_institucionais.json — só entram depois de conferidos (campo 'verificada': true, com a URL da evidência).
Fotografia jornalística NÃO é presumida livre por estar na internet: exige licença declarada na própria página (ex.: link creativecommons.org/licenses/by/...).

Uso:  from fabrica.fontes_externas import buscar_para_materia;  buscar_para_materia({"titulo":..., "entidades":[...], "assuntos":[...]})
      python3 -m fabrica.fontes_externas '<json da matéria>' [--baixar]
"""
import os, re, json, html, urllib.request
from . import bancos
from .banco_visual import slug, sem_acento, lista

REG_INSTITUCIONAL = os.path.join(os.path.dirname(__file__), "..", "midia", "fontes_institucionais.json")
CONDICOES = {  # resumo das condições de uso conferidas na documentação pública de cada fonte (revisar a cada ano)
    "wikimedia": "Commons: cada arquivo tem sua licença; aceitar CC0/PD/CC BY; recusar SA/ND/NC; crédito e link obrigatórios; User-Agent identificável.",
    "openverse": "Agregador: repassa a licença da fonte original; filtrar cc0/pdm/by; exibir crédito e link. Sem chave há limite baixo de chamadas.",
    "pixabay": "Licença Pixabay: uso comercial livre, sem atribuição obrigatória (recomendada); proibido revender a imagem sem alteração. Chave gratuita; cache máx. 24 h das URLs.",
    "pexels": "Licença Pexels: uso comercial livre, atribuição recomendada; proibido revender sem alteração. Chave gratuita (200 req/h).",
    "unsplash": "Licença Unsplash: uso comercial livre; exige chave (Demo: 50 req/h), atribuição exibida e acionar o endpoint de download ao usar.",
}


def licenca_da_pagina(html_txt):
    """Licença que a PÁGINA declara por link Creative Commons. Devolve ('cc_by'|'cc0'|None, url). Sem declaração explícita = None (não presumir)."""
    for m in re.finditer(r'creativecommons\.org/(licenses|publicdomain)/([a-z\-]+)/([0-9.]+)?[^"\'\s<>]*', html_txt or "", re.I):
        kind, tipo = m.group(1).lower(), m.group(2).lower()
        if kind == "publicdomain" and tipo in ("zero", "mark"): return "cc0", m.group(0)
        if kind == "licenses" and tipo == "by": return "cc_by", m.group(0)   # 'by-sa', 'by-nc', 'by-nd' não casam (o grupo seria 'by-sa'...)
    return None, None


def acervos_institucionais():
    try: return [f for f in json.load(open(REG_INSTITUCIONAL, encoding="utf-8")).get("fontes", []) if f.get("verificada") and f.get("evidencia_url")]
    except (OSError, ValueError): return []


def candidata_institucional(url_pagina, url_imagem, credito, largura=None, altura=None, titulo=None, http=None):
    """Valida UMA foto de acervo institucional: domínio no registro verificado + licença declarada na página. Devolve candidata ou None."""
    dom = re.sub(r"^https?://([^/]+).*", r"\1", url_pagina or "").lower()
    if not any(dom == f["dominio"] or dom.endswith("." + f["dominio"]) for f in acervos_institucionais()): return None
    pag = (http or (lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": bancos.UA}), timeout=30).read().decode("utf-8", "ignore")))(url_pagina)
    lic, url = licenca_da_pagina(pag)
    if not lic or not credito: return None
    return dict(banco="institucional:" + dom, id=slug(url_pagina)[-40:], url=url_imagem, pagina=url_pagina, licenca=lic, licenca_url=url, credito=credito, titulo=titulo, largura=largura, altura=altura)


def consultas(materia, maximo=4):
    """Consultas da mais específica (entidade + assunto) à mais geral. Só termos da própria matéria: nada de palavra de editoria."""
    ent = lista(materia.get("entidades")); ass = lista(materia.get("assuntos")); q = []
    for e in ent[:2]:
        for a in ass[:1] or [""]: q.append(f"{e} {a}".strip())
    q += [" ".join(ass[:2])] if ass else []
    if not q and materia.get("titulo"): q.append(re.sub(r"[^\w\s]", " ", materia["titulo"])[:80])
    out, vistos = [], set()
    for x in q:
        if x and slug(x) not in vistos: vistos.add(slug(x)); out.append(x)
    return out[:maximo]


def _pertinencia(c, materia):
    """0..1: quanto do texto da candidata (título/tags) toca as entidades e assuntos da matéria."""
    alvo = slug(" ".join(filter(None, [c.get("titulo"), c.get("pagina")])))
    termos = [slug(t) for t in lista(materia.get("entidades")) + lista(materia.get("assuntos"))]
    if not termos or not alvo: return 0.0
    return sum(1 for t in termos if t and t in alvo) / len(termos)


def buscar_para_materia(materia, bancos_usar=None, por_banco=5, baixar=False, pasta="midia/candidatas", buscador=None):
    """Retorna candidatas ordenadas por pertinência (maior primeiro). Pertinência 0 = descartada (não há 'imagem qualquer').
    Com baixar=True grava em `pasta` com ficha estado='pendente' (aprovação humana antes de qualquer publicação)."""
    buscador = buscador or bancos.buscar
    achadas, erros, vistos = [], [], set()
    for q in consultas(materia):
        ok, er = buscador(slug(materia.get("tema") or "materia"), q, por_banco=por_banco, bancos=bancos_usar)
        erros += er
        for c in ok:
            k = (c["banco"], c["id"])
            if k in vistos: continue
            vistos.add(k); c = dict(c, consulta=q, pertinencia=round(_pertinencia(c, materia), 3)); achadas.append(c)
    uteis = sorted([c for c in achadas if c["pertinencia"] > 0], key=lambda c: (-c["pertinencia"], -(c.get("largura") or 0)))
    if baixar:
        for c in uteis:
            c["arquivo"] = bancos.baixar(c, slug(materia.get("tema") or "materia"), pasta, finalidade="noticia_real", fato_real=bool(materia.get("fato_real")),
                                         extra=dict(alt=c.get("titulo"), assuntos=lista(materia.get("assuntos")), entidades=lista(materia.get("entidades")), id_conteudo=materia.get("id_conteudo")))
    return dict(consultas=consultas(materia), candidatas=uteis, descartadas_sem_pertinencia=len(achadas) - len(uteis), erros=erros,
                condicoes={b: CONDICOES[b] for b in (bancos_usar or bancos.BANCOS) if b in CONDICOES})


if __name__ == "__main__":
    import sys
    r = buscar_para_materia(json.loads(sys.argv[1]), baixar="--baixar" in sys.argv)
    print(json.dumps(r, ensure_ascii=False, indent=1))
