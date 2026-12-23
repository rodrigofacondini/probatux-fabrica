"""Fábrica Visual Probatux — motor de artes. Fila SQLite + render Chromium + validação + manifesto.
Radar/PND só leem a saída; se a Fábrica cair, eles usam fallback (ver fallback())."""
import json, hashlib, os, sqlite3, subprocess, tempfile, datetime, re, shutil
from PIL import Image
from . import templates as T
from .tokens import contraste, MARINHO, PETROLEO, DOURADO, MARFIM, GRAFITE

RAIZ=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS=os.path.join(RAIZ,"assets","fontes")
VERSAO_MOTOR="0.2.0"

def sha(b): return hashlib.sha256(b).hexdigest()
def agora(): return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")

def contrato_ok(req):
    obrig=["id","departamento","tipo","formato","dados","origem_dados","autorizacao"]
    falta=[k for k in obrig if k not in req]
    if falta: raise ValueError("solicitação sem campos: "+",".join(falta))
    if req["tipo"] not in T.TEMPLATES: raise ValueError("tipo desconhecido: "+req["tipo"])
    if req.get("familia",T.PADRAO.get(req["tipo"],"padrao")) not in T.FAMILIAS[req["tipo"]]: raise ValueError("família desconhecida: "+str(req.get("familia")))
    for f in req["formato"]:
        if f not in T.FORMATOS: raise ValueError("formato desconhecido: "+f)

class Fila:
    def __init__(s,db):
        s.c=sqlite3.connect(db,timeout=60,check_same_thread=False)
        s.c.execute("create table if not exists pedidos(chave text primary key,id text,estado text,tentativas int default 0,erro text,manifesto text,atualizado text)")
        s.c.commit()
    def chave(s,req): return sha(json.dumps(req,sort_keys=True,ensure_ascii=False).encode())
    def reservar(s,k,id_,espera=120,vencimento=600):
        """Reserva atômica: só um processo/thread gera uma solicitação. Retorna True se este chamador deve gerar."""
        import time
        t0=time.time()
        while True:
            cur=s.c.execute("insert or ignore into pedidos(chave,id,estado,tentativas,atualizado) values(?,?,'processando',1,?)",(k,id_,agora()))
            s.c.commit()
            if cur.rowcount==1: return True
            est,at=s.c.execute("select estado,atualizado from pedidos where chave=?",(k,)).fetchone()
            if est in("validado","reprovado"): return False
            if est=="falhou":
                if s.c.execute("update pedidos set estado='processando',tentativas=tentativas+1,atualizado=? where chave=? and estado='falhou'",(agora(),k)).rowcount==1:
                    s.c.commit(); return True
            if est=="processando":
                idade=(datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(at)).total_seconds()
                if idade>vencimento and s.c.execute("update pedidos set atualizado=?,tentativas=tentativas+1 where chave=? and atualizado=?",(agora(),k,at)).rowcount==1:
                    s.c.commit(); return True   # processo anterior morreu: retoma
            if time.time()-t0>espera: raise TimeoutError("solicitação em processamento por outro executor")
            time.sleep(0.3)
    def estado(s,k):
        r=s.c.execute("select estado,manifesto from pedidos where chave=?",(k,)).fetchone(); return r
    def set(s,k,id_,estado,erro=None,man=None,inc=False):
        s.c.execute("insert into pedidos(chave,id,estado,tentativas,erro,manifesto,atualizado) values(?,?,?,?,?,?,?) on conflict(chave) do update set estado=?,erro=?,manifesto=coalesce(?,manifesto),tentativas=tentativas+?,atualizado=?",
          (k,id_,estado,1 if inc else 0,erro,man,agora(),estado,erro,man,1 if inc else 0,agora())); s.c.commit()

def _render(jobs, tmp):
    jf=os.path.join(tmp,"jobs.json"); rf=os.path.join(tmp,"res.json")
    json.dump(jobs,open(jf,"w"))
    r=subprocess.run(["node",os.path.join(RAIZ,"fabrica","render.js"),jf,rf],capture_output=True,text=True,
        env={**os.environ,"NODE_PATH":os.environ.get("NODE_PATH","")}, timeout=300)
    if r.returncode: raise RuntimeError("render falhou: "+r.stderr[-400:])
    return json.load(open(rf))

def _norm(s): return re.sub(r"\s+"," ",s).strip().lower()

def textos_esperados(d):
    out=[]
    for k,v in d.items():
        if k in ("campos",): out+= [x for par in v for x in par]
        elif k=="alternativas": out+= [t for _,t in v]+[l for l,_ in v]
        elif k=="itens": out+=list(v)
        elif k=="pontos": out+=list(v)
        elif isinstance(v,(str,int,float)) and k not in ("comentario","imagem_arquivo"): out.append(str(v))
    return out

def produzir(req, saida, fila=None, forcar=False):
    """Gera todas as variações pedidas. Idempotente: repetição devolve o manifesto existente."""
    contrato_ok(req); os.makedirs(saida,exist_ok=True)
    fila=fila or Fila(os.path.join(saida,"fila.sqlite"))
    k=fila.chave(req)
    ex=fila.estado(k)
    if ex and ex[0]=="validado" and not forcar: return json.loads(ex[1]),"reaproveitado"
    os.makedirs(os.path.join(saida,"arquivos"),exist_ok=True)
    if forcar: fila.set(k,req["id"],"falhou")
    if not fila.reservar(k,req["id"]):
        ex=fila.estado(k); return (json.loads(ex[1]) if ex and ex[1] else None),("reaproveitado" if ex and ex[0]=="validado" else "reprovado")
    tmp=tempfile.mkdtemp()
    try:
        jobs=[];meta=[]
        for f in req["formato"]:
            w,h=T.FORMATOS[f]
            for variante in req.get("variantes",["padrao"]):
                kw={}
                if "escuro" in req: kw["escuro"]=req["escuro"]
                if "fundo" in req: kw["fundo"]=req["fundo"]
                if variante=="gabarito": kw["gabarito"]=True
                fn=T.FAMILIAS[req["tipo"]][req.get("familia",T.PADRAO.get(req["tipo"],"padrao"))]
                htm=fn(req["dados"],w,h,**kw).replace("FONTS","file://"+FONTS)
                nome=f'{req["id"]}__{f}' + ("" if variante=="padrao" else "__"+variante) + "__"+k[:6]
                hp=os.path.join(tmp,nome+".html"); open(hp,"w").write(htm)
                out=os.path.join(saida,"arquivos",nome+".png")
                jobs.append({"html":hp,"out":out,"w":w,"h":h}); meta.append((nome,f,w,h,variante))
        res=_render(jobs,tmp)
        itens=[]
        for (nome,f,w,h,var),r in zip(meta,res):
            v=validar(req,r,w,h)
            b=open(r["out"],"rb").read()
            itens.append({"arquivo":"arquivos/"+nome+".png","formato":f,"largura":w,"altura":h,"variante":var,
                "tamanho_bytes":len(b),"sha256":sha(b),"validacao":v})
        ok=all(i["validacao"]["aprovado"] for i in itens)
        man={"id_material":"FV-"+k[:12],"id_solicitacao":req["id"],"departamento":req["departamento"],"tipo":req["tipo"],
             "template":req["tipo"]+"@"+VERSAO_MOTOR,"versao":VERSAO_MOTOR,"gerado_em":agora(),
             "origem_dados":req["origem_dados"],"dados_sinteticos":req.get("sintetico",False),
             "autorizacao_editorial":req["autorizacao"],"estado_publicacao":"nao_publicado",
             "licenca":"material próprio (templates e fontes OFL); sem mídia de terceiros","creditos":[],
             "texto_alternativo":req.get("alt",""),"custo_efetivo_brl":0.0,
             "estado_validacao":"aprovado" if ok else "reprovado","arquivos":itens}
        fila.set(k,req["id"],"validado" if ok else "reprovado",None if ok else "validação",json.dumps(man,ensure_ascii=False))
        return man,("gerado" if ok else "reprovado")
    except Exception as ex_:
        fila.set(k,req["id"],"falhou",str(ex_)[:300]); raise
    finally: shutil.rmtree(tmp,ignore_errors=True)

def validar(req,r,w,h):
    im=Image.open(r["out"]); testes={}
    testes["dimensoes"]=(im.size==(w,h))
    testes["sem_estouro_de_texto"]=(len(r["overflow"])==0)
    texto=_norm(r["text"]); falt=[t for t in textos_esperados(req["dados"]) if _norm(t) not in texto and not _norm(t).startswith("http")]
    testes["texto_igual_aos_dados"]=(len(falt)==0)
    testes["fontes_institucionais"]=any("Archivo" in f for f in r["fonts"]) and any("Inter" in f for f in r["fonts"])
    testes["contraste_wcag_aa"]=all(contraste(a,b)>=4.5 for a,b in [(MARFIM,MARINHO),(GRAFITE,MARFIM),(DOURADO,MARINHO),(PETROLEO,MARFIM)])
    testes["sem_codigo_interno_acp"]=("ACP-" not in r["text"])
    return {"aprovado":all(testes.values()),"testes":testes,"estouros":r["overflow"],"textos_ausentes":falt}

def fallback(req, saida):
    """Quando a Fábrica está indisponível: devolve caminho da arte institucional estática (nunca bloqueia publicação)."""
    p=os.path.join(RAIZ,"assets","fallback_"+req.get("formato",["feed"])[0]+".png")
    return p if os.path.exists(p) else None
