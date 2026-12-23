"""Biblioteca/seleção de mídia de terceiros com controle de licença. Nada entra sem licença registrada e política aprovada.
Política v1: automático só CC0/Domínio público/CC BY (com crédito impresso). CC BY-SA, CC BY-ND, NC e 'todos os direitos reservados' => bloqueado.
Imagens de órgãos públicos NÃO são presumidas livres: exigem licença explícita registrada (ex.: CC BY 3.0 BR da Agência Brasil, quando a página declarar)."""
import sqlite3, hashlib, json, os, re, time, urllib.request, urllib.parse
UA="ProbatuxFabricaVisual/0.2 (uso institucional; contato via probatux.academy)"
LIC_OK={"cc0","pdm","pd","public domain","cc-by-2.0","cc-by-2.5","cc-by-3.0","cc-by-4.0","cc by 2.0","cc by 2.5","cc by 3.0","cc by 4.0","cc by"}
LIC_ATRIB={"cc-by-2.0","cc-by-2.5","cc-by-3.0","cc-by-4.0","cc by 2.0","cc by 2.5","cc by 3.0","cc by 4.0","cc by"}
def norm_lic(l): return re.sub(r"\s+"," ",(l or "").strip().lower()).replace("creative commons ","cc ")
def licenca_ok(l):
    n=norm_lic(l)
    if any(x in n for x in ("-sa","-nd","-nc"," sa "," nd "," nc ")): return False
    return n in LIC_OK or n.startswith("cc by ") and not any(x in n for x in("sa","nd","nc"))
def exige_credito(l): n=norm_lic(l); return n not in("cc0","pdm","pd","public domain")

class Biblioteca:
    def __init__(s,pasta):
        os.makedirs(os.path.join(pasta,"arquivos"),exist_ok=True); s.pasta=pasta
        s.c=sqlite3.connect(os.path.join(pasta,"midia.sqlite"),timeout=60)
        s.c.execute("""create table if not exists midia(id text primary key,fonte text,url_origem text,url_pagina text,autor text,titulo text,licenca text,
          licenca_url text,uso_comercial int,exige_credito int,sha256 text unique,arquivo text,largura int,altura int,tags text,registrado_em text,estado text)""")
        s.c.commit()
    def registrar(s,dados:dict,conteudo:bytes):
        """dados: fonte,url_origem,url_pagina,autor,titulo,licenca,licenca_url,tags. Retorna (id,estado)."""
        h=hashlib.sha256(conteudo).hexdigest()
        r=s.c.execute("select id,estado from midia where sha256=?",(h,)).fetchone()
        if r: return r[0],"duplicada"
        ok=licenca_ok(dados.get("licenca"))
        mid="M-"+h[:12]; arq=None;L=A=None
        if ok:
            arq=os.path.join("arquivos",mid+".jpg"); open(os.path.join(s.pasta,arq),"wb").write(conteudo)
            from PIL import Image; L,A=Image.open(os.path.join(s.pasta,arq)).size
        s.c.execute("insert into midia values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,datetime('now'),?)",(mid,dados.get("fonte"),dados.get("url_origem"),dados.get("url_pagina"),dados.get("autor"),dados.get("titulo"),
           dados.get("licenca"),dados.get("licenca_url"),1 if ok else 0,1 if exige_credito(dados.get("licenca")) else 0,h,arq,L,A,",".join(dados.get("tags",[])),"aprovada" if ok else "bloqueada_licenca"))
        s.c.commit(); return mid,("aprovada" if ok else "bloqueada_licenca")
    def credito(s,mid):
        r=s.c.execute("select autor,titulo,licenca,fonte from midia where id=?",(mid,)).fetchone()
        return f"{r[0] or 'autor não informado'} / {r[3]} ({r[2]})"
    def caminho(s,mid):
        r=s.c.execute("select arquivo from midia where id=? and estado='aprovada'",(mid,)).fetchone()
        if not r: raise PermissionError("mídia sem licença aprovada")
        return os.path.join(os.path.abspath(s.pasta),r[0])
    def buscar_local(s,palavras):
        q=" ".join(palavras).lower()
        return [r[0] for r in s.c.execute("select id from midia where estado='aprovada'") if any(p in (s.c.execute("select tags||' '||titulo from midia where id=?",(r[0],)).fetchone()[0] or "").lower() for p in palavras)]

def _get(u,tent=3):
    for i in range(tent):
        try:
            rq=urllib.request.Request(u,headers={"User-Agent":UA}); return urllib.request.urlopen(rq,timeout=40).read()
        except Exception as ex:
            if "429" in str(ex): time.sleep(8*(i+1)); continue
            if i==tent-1: raise
            time.sleep(2)
    raise RuntimeError("limite de tentativas (429) em "+u[:60])
def buscar_commons(termo,limite=5):
    """Wikimedia Commons (API oficial). Devolve candidatos com licença declarada em extmetadata."""
    q=urllib.parse.urlencode({"action":"query","generator":"search","gsrsearch":termo+" filetype:bitmap","gsrnamespace":6,"gsrlimit":limite,"prop":"imageinfo",
        "iiprop":"url|extmetadata|size|mime","iiurlwidth":1600,"format":"json"})
    d=json.loads(_get("https://commons.wikimedia.org/w/api.php?"+q)); out=[]
    for p in (d.get("query",{}).get("pages",{}) or {}).values():
        ii=(p.get("imageinfo") or [{}])[0]; m=ii.get("extmetadata",{})
        if not ii.get("mime","").startswith("image/jpeg"): continue
        out.append({"fonte":"Wikimedia Commons","url_origem":ii.get("thumburl") or ii.get("url"),"url_pagina":ii.get("descriptionurl"),
          "autor":re.sub("<[^>]+>","",m.get("Artist",{}).get("value","")).strip(),"titulo":p.get("title"),
          "licenca":m.get("LicenseShortName",{}).get("value",""),"licenca_url":m.get("LicenseUrl",{}).get("value",""),"tags":termo.split(),"largura":ii.get("width")})
    return out
def buscar_openverse(termo,limite=5):
    q=urllib.parse.urlencode({"q":termo,"license_type":"commercial","page_size":limite})
    d=json.loads(_get("https://api.openverse.org/v1/images/?"+q))
    return [{"fonte":"Openverse/"+r.get("source",""),"url_origem":r["url"],"url_pagina":r.get("foreign_landing_url"),"autor":r.get("creator"),"titulo":r.get("title"),
      "licenca":("CC "+r["license"].upper()+" "+(r.get("license_version") or "")).strip() if r.get("license") not in("cc0","pdm") else r["license"],"licenca_url":r.get("license_url"),"tags":termo.split()} for r in d.get("results",[])]
def baixar(c): return _get(c["url_origem"])
