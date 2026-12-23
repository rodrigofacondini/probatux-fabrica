import os, sys, json, glob
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fabrica import video
R=sys.argv[1] if len(sys.argv)>1 else "saida/v02"; A=R+"/trabalho/arquivos/"; V=R+"/videos/"; os.makedirs(V,exist_ok=True)
def f(pref,fmt,var=""): 
    g=glob.glob(f"{A}{pref}__{fmt}{('__'+var) if var else ''}__*.png"); g=[x for x in g if ("gabarito" in x)==(var=="gabarito")]; return g[0]
L=[("V2-VIDEO-concurso-real-vertical",[(f("V2-RADAR-impacto-40fca28ccf0958f9","story"),8)],(1080,1920),"REAL (Radar, não publicável)"),
 ("V2-VIDEO-concurso-real-vertical-2",[(f("V2-RADAR-59f0bb152ae988e9","story"),8)],(1080,1920),"REAL (Radar, não publicável)"),
 ("V2-VIDEO-noticia-foto-vertical",[(f("V2-TESTE-noticia-foto-01","story"),7)],(1080,1920),"SINTÉTICO"),
 ("V2-VIDEO-noticia-foto-horizontal",[(f("V2-TESTE-noticia-foto-01","horizontal"),7)],(1920,1080),"SINTÉTICO"),
 ("V2-VIDEO-questao-resolvida-vertical",[(f("V2-TESTE-questao-01","story"),7),(f("V2-TESTE-questao-01","story","gabarito"),5)],(1080,1920),"SINTÉTICO"),
 ("V2-VIDEO-bizu-quadrado",[(f("V2-TESTE-bizu-01","quadrado"),7)],(1080,1080),"SINTÉTICO"),
 ("V2-VIDEO-comercial-horizontal",[(f("V2-TESTE-produto-pmsp-01","horizontal"),8)],(1920,1080),"Kit PM-SP (preço planejado, não publicado)"),
 ("V2-VIDEO-comercial-vertical",[(f("V2-TESTE-produto-pmsp-01","story"),8)],(1080,1920),"Kit PM-SP (preço planejado, não publicado)")]
res=[]
for nome,cenas,(w,h),nota in L:
    mp4=V+nome+".mp4"; video.montar(cenas,mp4,w=w,h=h); s=video.sonda(mp4)
    res.append({"id":nome,"arquivo":os.path.basename(mp4),"resolucao":f"{w}x{h}","duracao_s":round(float(s["format"]["duration"]),1),"tamanho_kb":int(s["format"]["size"])//1024,"dados":nota,"audio":"sem áudio (narração é de outra frente)"})
json.dump(res,open(V+"manifesto-videos-v02.json","w"),ensure_ascii=False,indent=1)
for r in res: print(r["id"],r["resolucao"],r["duracao_s"],r["tamanho_kb"],"KB")
