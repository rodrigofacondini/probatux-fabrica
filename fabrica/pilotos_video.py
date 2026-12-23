import os, sys, json, subprocess
from fabrica import video
A="saida/pilotos/arquivos/"; V="saida/pilotos/videos/"; os.makedirs(V,exist_ok=True)
vids=[("VIDEO-concurso-01",[(A+"TESTE-concurso-01__story.png",8)],"Concurso PM-SP",[(0.5,7.5,"PM-SP Soldado: edital DP-4/321/26 — confira prazos no edital oficial")]),
 ("VIDEO-concurso-02",[(A+"TESTE-concurso-02__story.png",8)],"Concurso GCM São Roque",[(0.5,7.5,"GCM São Roque — datas a confirmar no edital")]),
 ("VIDEO-noticia-01",[(A+"TESTE-noticia-01__story.png",7)],"Notícia (sintética)",[(0.5,6.5,"Exemplo sintético de teste")]),
 ("VIDEO-noticia-02",[(A+"TESTE-noticia-03__story.png",7)],"Notícia (sintética)",[(0.5,6.5,"Exemplo sintético de teste")]),
 ("VIDEO-questao-01",[(A+"TESTE-questao-01__story.png",7),(A+"TESTE-questao-01__story__gabarito.png",5)],"Questão e resolução",[(0.5,6.5,"Questão autoral de teste"),(7,11.5,"Gabarito: B")]),
 ("VIDEO-bizu-01",[(A+"TESTE-bizu-01__story.png",7)],"Bizu",[(0.5,6.5,"Faz + tempo decorrido = singular")]),
 ("VIDEO-comercial-01",[(A+"TESTE-produto-pmsp-01__story.png",8)],"Comercial Kit PM-SP (preço planejado, não publicado)",[(0.5,7.5,"Kit PM-SP 2027 — material preparatório")])]
res=[]
for nome,cenas,desc,leg in vids:
    mp4=V+nome+".mp4"; video.montar(cenas,mp4)
    video.srt(leg,V+nome+".srt"); video.srt(leg,V+nome+".vtt",vtt=True)
    s=video.sonda(mp4); res.append({"id":nome,"descricao":desc,"arquivo":mp4,"duracao_s":float(s["format"]["duration"]),"tamanho_bytes":int(s["format"]["size"]),"resolucao":"%sx%s"%(s["streams"][0]["width"],s["streams"][0]["height"]),"audio":"sem trilha (narração/trilha pendentes de licença/TTS)","sintetico":True})
# 2 audiogramas com tom SINTÉTICO (nenhum áudio real do podcast foi baixado)
for i in (1,2):
    tom=V+f"tom-sintetico-{i}.wav"
    subprocess.run(["ffmpeg","-y","-loglevel","error","-f","lavfi","-i",f"sine=frequency={220*i}:duration=12","-af","tremolo=f=3:d=0.7",tom],check=True)
    out=V+f"AUDIOGRAMA-podcast-{i:02d}.mp4"; video.audiograma(tom,A+f"TESTE-podcast-0{i}__story.png",out,dur=12)
    s=video.sonda(out); res.append({"id":f"AUDIOGRAMA-podcast-{i:02d}","descricao":"Audiograma (áudio de teste SINTÉTICO, não é o podcast)","arquivo":out,"duracao_s":float(s["format"]["duration"]),"tamanho_bytes":int(s["format"]["size"]),"resolucao":"1080x1920","audio":"tom sintético","sintetico":True})
    os.remove(tom)
json.dump(res,open(V+"manifesto-videos.json","w"),ensure_ascii=False,indent=1)
for r in res: print(r["id"],r["duracao_s"],r["resolucao"],r["tamanho_bytes"]//1024,"KB")
