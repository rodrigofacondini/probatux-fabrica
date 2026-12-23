"""Motor audiovisual v0.1: cenas (PNG gerados pelo motor de artes) -> MP4 com zoom lento, fusão e legendas VTT/SRT. FFmpeg puro, sem custo."""
import subprocess, os, json, hashlib
def _run(a): 
    r=subprocess.run(a,capture_output=True,text=True)
    if r.returncode: raise RuntimeError(r.stderr[-500:])
def srt(linhas,caminho,vtt=False):
    def t(x): 
        h,m,s=int(x//3600),int(x%3600//60),x%60; return f"{h:02d}:{m:02d}:{s:06.3f}".replace(".",",") if not vtt else f"{h:02d}:{m:02d}:{s:06.3f}"
    out="WEBVTT\n\n" if vtt else ""
    for i,(a,b,tx) in enumerate(linhas,1): out+=(f"{i}\n" if not vtt else "")+f"{t(a)} --> {t(b)}\n{tx}\n\n"
    open(caminho,"w",encoding="utf-8").write(out)
def montar(cenas,saida,fps=30,w=1080,h=1920,audio=None,fade=0.5,modo='cobrir'):
    """cenas: [(png, duracao_s)]"""
    ins=[];filt=[];n=len(cenas)
    for i,(p,d) in enumerate(cenas):
        ins+=["-i",p]
        pre=(f"scale={w}:-2,pad={w}:{h}:0:(oh-ih)/2:color=0x14263D,scale={int(w*1.1)}:{int(h*1.1)}" if modo=="pad" else f"scale={int(w*1.1)}:{int(h*1.1)}")
        filt.append(f"[{i}:v]{pre},zoompan=z='min(zoom+0.0004,1.08)':d={int((d+fade)*fps)}:s={w}x{h}:fps={fps},setsar=1,format=yuv420p[v{i}]")
    cur="v0";t=cenas[0][1]
    for i in range(1,n):
        filt.append(f"[{cur}][v{i}]xfade=transition=fade:duration={fade}:offset={t}[x{i}]");cur=f"x{i}";t+=cenas[i][1]
    cmd=["ffmpeg","-y","-hide_banner","-loglevel","error"]+ins
    if audio: cmd+=["-i",audio]
    cmd+=["-filter_complex",";".join(filt),"-map",f"[{cur}]"]
    if audio: cmd+=["-map",f"{n}:a","-c:a","aac","-b:a","128k","-shortest"]
    else: cmd+=["-an"]
    cmd+=["-t",str(sum(d for _,d in cenas)),"-c:v","libx264","-preset","medium","-crf","23","-movflags","+faststart","-pix_fmt","yuv420p",saida]
    _run(cmd)
def sonda(p):
    r=subprocess.run(["ffprobe","-v","error","-show_entries","stream=codec_name,width,height,duration:format=duration,size","-of","json",p],capture_output=True,text=True)
    return json.loads(r.stdout)
def audiograma(audio,png_fundo,saida,w=1080,h=1920,dur=15):
    f=(f"[0:a]showwaves=s={w}x400:mode=cline:colors=0xD2B478:rate=30,format=yuva420p[wv];"
       f"[1:v]scale={w}:{h},setsar=1[bg];[bg][wv]overlay=0:{h//2-200}:format=auto,format=yuv420p[v]")
    _run(["ffmpeg","-y","-hide_banner","-loglevel","error","-t",str(dur),"-i",audio,"-loop","1","-t",str(dur),"-i",png_fundo,"-filter_complex",f,"-map","[v]","-map","0:a","-c:v","libx264","-crf","23","-c:a","aac","-shortest","-movflags","+faststart",saida])


def de_cartoes(pasta_lote,saida,dias=None,maximo=0,audio_dir=None):
    """Compatível com Motor Orgânico (gerar_videos.py): mesmas regras de agrupamento e duração, mesma convenção de narração (<audio_dir>/<nome>.mp3|wav|m4a).
    carrossel_N: 4 s por slide; *_pergunta 8 s + *_resposta 5 s; bizu*: 7 s. Anti-duplicação: pula vídeo já existente. Cartões 1080x1350 são centralizados sobre fundo marinho."""
    import glob, re
    grupos={}
    for p in sorted(glob.glob(os.path.join(pasta_lote,"cards","*.png"))):
        st=os.path.basename(p)[:-4]; m=re.match(r"(d\d+)_(.+)$",st)
        if not m: continue
        dia,resto=m.groups()
        if dias and int(dia[1:]) not in dias: continue
        if resto.startswith("carrossel_"): grupos.setdefault((dia,"carrossel"),[]).append((int(resto.split("_")[1]),p,4))
        elif resto.endswith("_pergunta"): grupos.setdefault((dia,resto[:-9]),[]).append((0,p,8))
        elif resto.endswith("_resposta"): grupos.setdefault((dia,resto[:-9]),[]).append((1,p,5))
        elif resto.startswith("bizu"): grupos.setdefault((dia,resto),[]).append((0,p,7))
    os.makedirs(saida,exist_ok=True); feitos=[]
    for (dia,tipo),itens in sorted(grupos.items()):
        if maximo and len(feitos)>=maximo: break
        nome=f"{dia}_{tipo}"; out=os.path.join(saida,nome+".mp4")
        if os.path.exists(out): feitos.append(out); continue
        au=None
        if audio_dir:
            au=next((x for e in ("mp3","wav","m4a") for x in glob.glob(os.path.join(audio_dir,f"{nome}.{e}"))),None)
        montar([(p,d) for _,p,d in sorted(itens)],out,audio=au,modo="pad"); feitos.append(out)
    return feitos
