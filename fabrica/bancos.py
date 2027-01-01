"""Bancos gratuitos de imagem (VISUAL-004 fase 2).
Busca candidatas por tema, filtra só licenças de uso comercial aceitas, baixa para midia/candidatas/ com ficha .json (estado=pendente).
Nada vai ao R2 sem aprovação. Chaves (opcionais) só por variável de ambiente / segredo do Actions: PIXABAY_KEY, PEXELS_KEY, OPENVERSE_ID/OPENVERSE_SECRET.
Respeita limite: máx. N chamadas por rodada e pausa entre elas. Wikimedia exige User-Agent identificável."""
import os, json, time, hashlib, urllib.request, urllib.parse, re

UA = "ProbatuxFabricaVisual/1.0 (biblioteca editorial; contato: editorial@probatux.academy)"
PAUSA = 1.5
MAX_CHAMADAS = 20

def _get(url, headers=None, binario=False, tentativas=3):
    """GET com pausa entre chamadas e recuo em 429/503 (respeita Retry-After, máx. 60 s). Nunca insiste além de `tentativas`."""
    import urllib.error
    for i in range(tentativas):
        req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                d = r.read()
            time.sleep(PAUSA)
            return d if binario else json.loads(d)
        except urllib.error.HTTPError as e:
            if e.code in (429, 503) and i < tentativas - 1:
                try: espera = min(int(e.headers.get("Retry-After", "")), 60)
                except (TypeError, ValueError): espera = 5 * (i + 1)
                time.sleep(espera); continue
            raise

def licenca_aceita(txt):
    """Mapeia texto de licença para o vocabulário do portal; None = recusar (NC, ND, SA ou desconhecida)."""
    t = (txt or "").lower().replace("_", "-").strip()
    if t in ("cc0", "cc0 1.0", "pdm", "public domain", "dominio publico") or "public domain mark" in t: return "cc0"
    if t in ("by", "cc-by", "cc by") or re.fullmatch(r"(cc[- ])?by[- ]?\d(\.\d)?( br)?", t): return "cc_by"
    if t in ("pixabay", "pexels", "unsplash"): return t  # licença própria do banco (uso comercial sem atribuição obrigatória)
    return None

def _wikimedia(q, n):
    u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query", "generator": "search", "gsrsearch": q + " filetype:bitmap", "gsrnamespace": 6, "gsrlimit": n,
        "prop": "imageinfo", "iiprop": "url|extmetadata|size", "iiurlwidth": 2400, "format": "json"})
    out = []
    for p in (_get(u).get("query", {}).get("pages", {}) or {}).values():
        ii = (p.get("imageinfo") or [{}])[0]; m = ii.get("extmetadata", {})
        lic = licenca_aceita(m.get("LicenseShortName", {}).get("value", ""))
        if lic and "SA" not in m.get("LicenseShortName", {}).get("value", "").upper():
            out.append(dict(banco="wikimedia", id=str(p.get("pageid")), url=ii.get("thumburl") or ii.get("url"), pagina=ii.get("descriptionurl"),
                            licenca=lic, licenca_url=m.get("LicenseUrl", {}).get("value"), credito=re.sub("<[^>]+>", "", m.get("Artist", {}).get("value", "")) or None,
                            titulo=p.get("title"), largura=ii.get("width"), altura=ii.get("height")))
    return out

def _openverse(q, n):
    u = "https://api.openverse.org/v1/images/?" + urllib.parse.urlencode({"q": q, "license": "cc0,pdm,by", "page_size": n, "mature": "false"})
    h = {}
    if os.environ.get("OPENVERSE_TOKEN"): h["Authorization"] = "Bearer " + os.environ["OPENVERSE_TOKEN"]
    out = []
    for r in _get(u, h).get("results", []):
        lic = licenca_aceita(r.get("license", "") if r.get("license") != "by" or not r.get("license_version") else "by")
        if lic: out.append(dict(banco="openverse", id=r["id"], url=r["url"], pagina=r.get("foreign_landing_url"), licenca=lic, licenca_url=r.get("license_url"),
                                credito=r.get("creator"), titulo=r.get("title"), largura=r.get("width"), altura=r.get("height")))
    return out

def _pixabay(q, n):
    k = os.environ.get("PIXABAY_KEY")
    if not k: return []
    u = "https://pixabay.com/api/?" + urllib.parse.urlencode({"key": k, "q": q, "image_type": "photo", "per_page": max(n, 3), "safesearch": "true", "lang": "pt"})
    return [dict(banco="pixabay", id=str(h["id"]), url=h["largeImageURL"], pagina=h["pageURL"], licenca="pixabay", credito=h.get("user"),
                 titulo=h.get("tags"), largura=h.get("imageWidth"), altura=h.get("imageHeight")) for h in _get(u).get("hits", [])]

def _pexels(q, n):
    k = os.environ.get("PEXELS_KEY")
    if not k: return []
    u = "https://api.pexels.com/v1/search?" + urllib.parse.urlencode({"query": q, "per_page": n, "locale": "pt-BR"})
    return [dict(banco="pexels", id=str(h["id"]), url=h["src"]["large2x"], pagina=h["url"], licenca="pexels", credito=h.get("photographer"),
                 titulo=h.get("alt"), largura=h.get("width"), altura=h.get("height")) for h in _get(u, {"Authorization": k}).get("photos", [])]

def _unsplash(q, n):
    """API gratuita do Unsplash (modo Demo: 50 req/h, exige chave). Licença própria do Unsplash; atribuição sempre exibida; a 'url de download' deve ser acionada ao usar."""
    k = os.environ.get("UNSPLASH_KEY")
    if not k: return []
    u = "https://api.unsplash.com/search/photos?" + urllib.parse.urlencode({"query": q, "per_page": n, "content_filter": "high", "lang": "pt"})
    return [dict(banco="unsplash", id=h["id"], url=h["urls"]["regular"], pagina=h["links"]["html"], licenca="unsplash", credito=(h.get("user") or {}).get("name"),
                 titulo=h.get("alt_description") or h.get("description"), largura=h.get("width"), altura=h.get("height"),
                 download_ping=(h.get("links") or {}).get("download_location")) for h in _get(u, {"Authorization": "Client-ID " + k, "Accept-Version": "v1"}).get("results", [])]

BANCOS = {"wikimedia": _wikimedia, "openverse": _openverse, "pixabay": _pixabay, "pexels": _pexels, "unsplash": _unsplash}
LICENCA_PORTAL = {"cc0": "cc0", "cc_by": "cc_by", "pixabay": "cc0", "pexels": "cc0", "unsplash": "cc0"}  # licenças próprias tratadas como livres p/ uso comercial; registrar origem

def buscar(tema, consulta, por_banco=5, bancos=None):
    res, chamadas = [], 0
    for nome in (bancos or BANCOS):
        if chamadas >= MAX_CHAMADAS: break
        try: res += BANCOS[nome](consulta, por_banco)
        except Exception as e: res.append(dict(banco=nome, erro=str(e)[:120]))
        chamadas += 1
    return [r for r in res if not r.get("erro") and (r.get("largura") or 0) >= 1000], [r for r in res if r.get("erro")]

def baixar(c, tema, pasta="midia/candidatas", finalidade="noticia_real", fato_real=False, estado="pendente", slots=None, observacao=None, extra=None):
    os.makedirs(pasta, exist_ok=True)
    b = _get(c["url"], binario=True)
    h = hashlib.sha256(b).hexdigest()[:12]
    nome = f"BK_{c['banco']}_{tema}_{h}.jpg"
    open(os.path.join(pasta, nome), "wb").write(b)
    meta = dict(tema=tema, finalidade=finalidade, origem=f"{c['banco']}: {c.get('pagina')}", licenca=LICENCA_PORTAL[c["licenca"]],
                licenca_original=c["licenca"], credito=c.get("credito"), ilustrativa=not fato_real, estado=estado, banco=c["banco"], fonte_url=c.get("pagina"), licenca_url=c.get("licenca_url"), slots=slots,
                descricao=c.get("titulo"), observacao=observacao or "candidata de banco; aprovar só após conferir licença na página de origem e adequação ao fato")
    meta.update(extra or {})
    meta.setdefault("tipo_imagem", "fotografia_documental" if fato_real else "fotografia_ilustrativa")
    meta.setdefault("origem_banco", "externo:" + c["banco"])
    if c.get("download_ping"): meta["download_ping"] = c["download_ping"]   # Unsplash: acionar ao publicar (regra da API)
    if meta["licenca"] == "cc_by" and not meta["credito"]: meta["credito"] = "(autor na página de origem)"
    json.dump(meta, open(os.path.join(pasta, nome + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return nome

if __name__ == "__main__":
    import sys
    tema, consulta = sys.argv[1], " ".join(sys.argv[2:])
    ok, erros = buscar(tema, consulta)
    print(json.dumps({"candidatas": ok, "erros": erros}, ensure_ascii=False, indent=1))
