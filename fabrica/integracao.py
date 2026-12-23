"""Fluxo ponta a ponta: solicitação (arquivo JSON na caixa de entrada) -> validação -> família visual -> peça -> controle -> armazenamento -> catálogo -> retorno ao solicitante.
O solicitante lê somente <raiz>/retorno/<id>.json. Se a Fábrica falhar, o retorno traz estado 'falhou' + fallback=true e o solicitante segue com a arte institucional."""
import os, json, glob, sqlite3, shutil, datetime, traceback
from . import motor
from .armazenamento import escolher
def agora(): return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
class Catalogo:
    def __init__(s,raiz):
        s.c=sqlite3.connect(os.path.join(raiz,"catalogo.sqlite"),timeout=60)
        s.c.execute("""create table if not exists materiais(id_material text,id_solicitacao text,versao int,departamento text,tipo text,estado_estagio text,
          publicavel int,sintetico int,url_principal text,manifesto text,criado text,substituido_por text,primary key(id_material))""")
        s.c.commit()
    def registrar(s,man,urls,publicavel):
        v=1+s.c.execute("select count(*) from materiais where id_solicitacao=?",(man["id_solicitacao"],)).fetchone()[0]
        if v>1: s.c.execute("update materiais set estado_estagio='substituido',substituido_por=? where id_solicitacao=? and estado_estagio!='substituido'",(man["id_material"],man["id_solicitacao"]))
        s.c.execute("insert or replace into materiais values(?,?,?,?,?,?,?,?,?,?,?,null)",(man["id_material"],man["id_solicitacao"],v,man["departamento"],man["tipo"],"disponivel_para_integracao" if man["estado_validacao"]=="aprovado" else "em_validacao",
            1 if publicavel else 0,1 if man["dados_sinteticos"] else 0,next(iter(urls.values()),None),json.dumps(man,ensure_ascii=False),agora())); s.c.commit(); return v
def processar_arquivo(caminho,raiz,armazenamento=None):
    armazenamento=armazenamento or escolher(os.path.join(raiz,"publico"))
    req=json.load(open(caminho,encoding="utf-8")); os.makedirs(os.path.join(raiz,"retorno"),exist_ok=True)
    ret={"id_solicitacao":req.get("id"),"recebido_em":agora(),"fabrica_versao":motor.VERSAO_MOTOR}
    try:
        saida=os.path.join(raiz,"trabalho"); man,st=motor.produzir(req,saida)
        if man is None: raise RuntimeError("solicitação em processamento por outro executor")
        urls={}
        for a in man["arquivos"]:
            if not a["validacao"]["aprovado"]: continue
            chave=f'm/{man["id_material"]}/{os.path.basename(a["arquivo"])}'
            urls[a["arquivo"]],_=armazenamento.put(chave,os.path.join(saida,a["arquivo"]))
        publicavel=bool(req.get("publicavel",False)) and req["autorizacao"] in("aprovado_automatico","homologado") and not man["dados_sinteticos"]
        v=Catalogo(raiz).registrar(man,urls,publicavel)
        ret.update(estado=("entregue" if man["estado_validacao"]=="aprovado" else "reprovado"),resultado=st,id_material=man["id_material"],versao=v,
          publicavel=publicavel,estado_publicacao="nao_publicado",armazenamento=armazenamento.nome,
          arquivos=[{"formato":a["formato"],"largura":a["largura"],"altura":a["altura"],"sha256":a["sha256"],"url":urls.get(a["arquivo"]),"aprovado":a["validacao"]["aprovado"]} for a in man["arquivos"]],
          dados_sinteticos=man["dados_sinteticos"],fallback=False)
    except Exception as ex:
        ret.update(estado="falhou",erro=str(ex)[:300],fallback=True,orientacao="usar arte institucional do solicitante; a Fábrica tentará de novo na próxima rodada")
    json.dump(ret,open(os.path.join(raiz,"retorno",f'{req.get("id","sem-id")}.json'),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
    return ret
def rodada(raiz):
    ent=os.path.join(raiz,"entrada"); os.makedirs(ent,exist_ok=True); os.makedirs(os.path.join(raiz,"processadas"),exist_ok=True); r=[]
    for f in sorted(glob.glob(os.path.join(ent,"*.json"))):
        ret=processar_arquivo(f,raiz); r.append(ret)
        if ret["estado"]!="falhou": shutil.move(f,os.path.join(raiz,"processadas",os.path.basename(f)))
    return r
