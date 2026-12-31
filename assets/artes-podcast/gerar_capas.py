"""Capas por episodio (piloto adm-11, adm-19, adm-29). Vetorial, sem IA, sem fotos, sem brasoes."""
import csv, sys, html
from gerar_artes import base, cog, MAR, PET, OUR, MARF, GRA

def titulo(txt, y0=470):
    # texto de destaque grande, ate 2 linhas, alinhado a esquerda
    palavras=txt.split(); linhas=[]; cur=""
    for p in palavras:
        if len(cur)+len(p)+1>(11 if len(txt)<=16 else 16) and cur: linhas.append(cur); cur=p
        else: cur=(cur+" "+p).strip()
    linhas.append(cur)
    n=len(linhas); y=y0+ (2-n)*30
    o=f'<rect x="70" y="{y-76}" width="14" height="{n*84+10}" fill="url(#gold)"/>'
    for i,l in enumerate(linhas):
        o+=f'<text x="106" y="{y+i*84}" font-family="Archivo,Inter,Arial,sans-serif" font-weight="800" font-size="76" fill="{MARF}" letter-spacing="1">{html.escape(l)}</text>'
    return o+f'<text x="106" y="{y+n*84-8}" font-family="Inter,Arial,sans-serif" font-weight="600" font-size="30" fill="{OUR}" letter-spacing="4">DIREITO ADMINISTRATIVO</text>'

def doc(x,y,w,h,rot=0):
    g=f'<g transform="rotate({rot} {x+w/2} {y+h/2})" filter="url(#sh)"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="url(#marble)"/>'
    for i in range(6): g+=f'<rect x="{x+28}" y="{y+34+i*30}" width="{w-56-(i%3)*30}" height="9" fill="{GRA}" fill-opacity=".4"/>'
    return g+f'<rect x="{x}" y="{y}" width="{w}" height="14" rx="6" fill="url(#gold)"/></g>'

def motivo_falso():  # adm-11
    g=doc(760,90,300,380,-6)
    g+=f'<g transform="rotate(-16 930 320)"><rect x="800" y="260" width="300" height="110" rx="12" fill="none" stroke="#c8453b" stroke-width="10"/><text x="950" y="340" text-anchor="middle" font-family="Archivo,Arial,sans-serif" font-weight="900" font-size="82" fill="#c8453b">NULO</text></g>'
    g+=f'<circle cx="1090" cy="150" r="46" fill="url(#pet)"/><path d="M1068 150l16 18 30-38" stroke="{MARF}" stroke-width="10" fill="none" stroke-linecap="round" stroke-linejoin="round" transform="translate(0 0)" opacity="0"/><path d="M1070 130l40 40M1110 130l-40 40" stroke="{MARF}" stroke-width="10" stroke-linecap="round"/>'
    return g

def prazo5():  # adm-19
    g=f'<g filter="url(#sh)"><rect x="740" y="100" width="340" height="380" rx="18" fill="url(#marble)"/><rect x="740" y="100" width="340" height="90" rx="18" fill="url(#pet)"/><rect x="740" y="160" width="340" height="30" fill="url(#pet)"/>'
    g+=f'<circle cx="810" cy="100" r="14" fill="{GRA}"/><circle cx="1010" cy="100" r="14" fill="{GRA}"/>'
    g+=f'<text x="910" y="400" text-anchor="middle" font-family="Archivo,Arial,sans-serif" font-weight="900" font-size="230" fill="{MAR}">5</text></g>'
    return g

def cofifoob():  # adm-29
    letras="COFIFOOB"; g=""
    w=104; x0=640
    for i,c in enumerate(letras):
        x=x0+(i%4)*(w+14); y=130+(i//4)*(w+34)
        fill="url(#gold)" if i%2==0 else "url(#pet)"; tc=MAR if i%2==0 else MARF
        g+=f'<g filter="url(#sh)"><rect x="{x}" y="{y}" width="{w}" height="{w+14}" rx="14" fill="{fill}"/><text x="{x+w/2}" y="{y+w-6}" text-anchor="middle" font-family="Archivo,Arial,sans-serif" font-weight="900" font-size="82" fill="{tc}">{c}</text></g>'
    return g

CAPAS={"adm-11":motivo_falso,"adm-19":prazo5,"adm-29":cofifoob}
def svg(idep,texto):
    m=cog(930,330,320,268,16,"url(#gold)",.2,5)+cog(1090,560,140,112,12,"url(#pet)",.55,0)
    return base((.72,.45),m+CAPAS[idep]()+titulo(texto)).replace("</defs>","</defs>",1)

if __name__=="__main__":
    saida=sys.argv[1]
    for r in csv.DictReader(open(sys.argv[2],encoding="utf-8")):
        if r["id_episodio"] in CAPAS:
            open(f'{saida}/CAPA_{r["id_episodio"]}.svg',"w",encoding="utf-8").write(svg(r["id_episodio"],r["texto_curto_capa"]))

# ---- versao quadrada 1:1 (miniatura do site e podcast_capa 1400x1400) ----
def titulo_q(txt):
    palavras=txt.split(); linhas=[]; cur=""
    for p in palavras:
        if len(cur)+len(p)+1>13 and cur: linhas.append(cur); cur=p
        else: cur=(cur+" "+p).strip()
    linhas.append(cur)
    n=len(linhas); y=1010-(n-1)*60
    o=f'<rect x="440" y="{y-150}" width="400" height="10" rx="5" fill="url(#gold)"/>'
    for i,l in enumerate(linhas):
        o+=f'<text x="640" y="{y+i*128}" text-anchor="middle" font-family="Archivo,Inter,Arial,sans-serif" font-weight="800" font-size="{118 if len(l)<=13 else 100}" fill="{MARF}">{html.escape(l)}</text>'
    return o

def svg_q(idep,texto):
    s=base((.5,.4),cog(640,430,560,470,16,"url(#gold)",.18,5)+
        f'<g transform="translate(640 410) scale(1.55) translate(-910 -290)">{CAPAS[idep]()}</g>'+titulo_q(texto))
    s=s.replace('viewBox="0 0 1280 720" width="1280" height="720"','viewBox="0 0 1280 1280" width="1400" height="1400"')
    return s.replace('height="720"','height="1280"')

# ================= v2 quadrada (1:1): motivos nativos, folga, titulo auto-ajustado =================
RED="#c0504a"
def _lin(x,y,w,n,gap=34,op=.4):
    return "".join(f'<rect x="{x}" y="{y+i*gap}" width="{w-(i%3)*38}" height="11" rx="5" fill="{GRA}" fill-opacity="{op}"/>' for i in range(n))
def m_adm11():
    g=f'<g transform="rotate(-6 640 420)" filter="url(#sh)"><rect x="410" y="120" width="460" height="580" rx="12" fill="url(#marble)"/><rect x="410" y="120" width="460" height="18" rx="8" fill="url(#gold)"/>{_lin(450,190,380,10,36)}</g>'
    g+=f'<g transform="rotate(-16 650 500)"><rect x="410" y="420" width="480" height="170" rx="16" fill="none" stroke="{RED}" stroke-width="14"/><text x="650" y="548" text-anchor="middle" font-family="Archivo,Arial,sans-serif" font-weight="900" font-size="130" fill="{RED}">NULO</text></g>'
    return g
def m_adm19():
    return (f'<g filter="url(#sh)"><rect x="390" y="110" width="500" height="590" rx="26" fill="url(#marble)"/><rect x="390" y="110" width="500" height="140" rx="26" fill="url(#pet)"/><rect x="390" y="200" width="500" height="50" fill="url(#pet)"/>'
            f'<circle cx="500" cy="110" r="20" fill="{GRA}"/><circle cx="780" cy="110" r="20" fill="{GRA}"/>'
            f'<text x="640" y="600" text-anchor="middle" font-family="Archivo,Arial,sans-serif" font-weight="900" font-size="370" fill="{MAR}">5</text></g>')
def m_adm29():
    g=""; w=156; gp=20; x0=640-(4*w+3*gp)/2
    for i,c in enumerate("COFIFOOB"):
        x=x0+(i%4)*(w+gp); y=210+(i//4)*(w+gp+6)
        f="url(#gold)" if i%2==0 else "url(#pet)"; t=MAR if i%2==0 else MARF
        g+=f'<g filter="url(#sh)"><rect x="{x}" y="{y}" width="{w}" height="{w+6}" rx="20" fill="{f}"/><text x="{x+w/2}" y="{y+w-14}" text-anchor="middle" font-family="Archivo,Arial,sans-serif" font-weight="900" font-size="124" fill="{t}">{c}</text></g>'
    return g
def m_adm14():
    g=f'<g filter="url(#sh)"><rect x="400" y="120" width="440" height="560" rx="12" fill="url(#marble)"/><rect x="400" y="120" width="440" height="18" rx="8" fill="url(#gold)"/>{_lin(440,190,360,5,36)}{_lin(440,390,360,5,36,.12)}</g>'
    g+=f'<g transform="rotate(-24 790 560)" filter="url(#sh)"><rect x="640" y="500" width="300" height="130" rx="20" fill="url(#pet)"/><rect x="640" y="500" width="130" height="130" rx="20" fill="url(#marble)"/></g>'
    return g
def m_adm20():
    g=""
    for k,(n,arrow) in enumerate(((1,False),(2,False),(2,True))):
        x=210+k*290
        g+=f'<g filter="url(#sh)"><rect x="{x}" y="190" width="250" height="400" rx="22" fill="url(#marble)"/><rect x="{x}" y="190" width="250" height="16" rx="8" fill="url(#gold)"/></g>'
        if arrow:
            g+=f'<circle cx="{x+125}" cy="310" r="42" fill="url(#pet)"/><circle cx="{x+125}" cy="470" r="42" fill="url(#gold)"/><path d="M{x+125} 360v60m-20-20l20 22 20-22" stroke="{MAR}" stroke-width="12" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
        else:
            for j in range(n):
                cx=x+125 if n==1 else x+78+j*94
                g+=f'<circle cx="{cx}" cy="390" r="{52 if n==1 else 36}" fill="{"url(#gold)" if n==1 else "url(#pet)"}"/>'
    return g
def m_adm28():
    g=f'<g filter="url(#sh)"><rect x="410" y="130" width="460" height="150" rx="22" fill="url(#pet)"/><rect x="410" y="520" width="460" height="150" rx="22" fill="url(#gold)"/>'
    g+=f'<rect x="540" y="350" width="200" height="130" rx="14" fill="url(#marble)"/><rect x="540" y="338" width="90" height="26" rx="8" fill="url(#marble)"/></g>'
    g+=f'<path d="M470 470V330m-26 24l26-28 26 28M810 330v140m-26-24l26 28 26-28" stroke="{OUR}" stroke-width="14" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
    return g
M2={"adm-11":(m_adm11,(.62,.35),(520,380)),"adm-19":(m_adm19,(.4,.4),(760,420)),"adm-29":(m_adm29,(.5,.3),(640,400)),
    "adm-14":(m_adm14,(.55,.45),(700,360)),"adm-20":(m_adm20,(.5,.4),(560,430)),"adm-28":(m_adm28,(.45,.5),(720,400))}

def titulo_q2(txt):
    for f in (124,108,94,84):
        mc=int(1100/(f*0.66)); lin=[]; cur=""
        for p in txt.split():
            if len(cur)+len(p)+1>mc and cur: lin.append(cur); cur=p
            else: cur=(cur+" "+p).strip()
        lin.append(cur)
        if len(lin)<=(2 if f>94 else 3) and max(map(len,lin))<=mc: break
    o=f'<rect x="490" y="800" width="300" height="10" rx="5" fill="url(#gold)"/>'
    for i,l in enumerate(lin):
        o+=f'<text x="640" y="{890+f*0.8+i*(f+10)-f*0.6:.0f}" text-anchor="middle" font-family="Archivo,Inter,Arial,sans-serif" font-weight="800" font-size="{f}" fill="{MARF}">{html.escape(l)}</text>'
    return o

def svg_q2(idep,texto):
    fn,ac,cg=M2[idep]
    chao='<ellipse cx="640" cy="730" rx="300" ry="26" fill="#000" fill-opacity=".28" filter="url(#bl)"/>'
    s=base(ac,cog(cg[0],cg[1],540,450,16,"url(#gold)",.16,idep.__hash__()%20)+cog(1120,1150,170,136,12,"url(#pet)",.5,0)+chao+fn()+titulo_q2(texto))
    s=s.replace('viewBox="0 0 1280 720" width="1280" height="720"','viewBox="0 0 1280 1280" width="1400" height="1400"')
    return s.replace('height="720"','height="1280"')

# ================= lote adm-11..29 (motivos restantes) =================
def _doc(x=410,y=120,w=460,h=580,rot=0,n=10,op=.4):
    return (f'<g transform="rotate({rot} {x+w/2} {y+h/2})" filter="url(#sh)"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="url(#marble)"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="18" rx="8" fill="url(#gold)"/>{_lin(x+40,y+70,w-80,n,36,op)}</g>')
def _stamp(txt,cx,cy,fs=100,w=470,rot=-14):
    return (f'<g transform="rotate({rot} {cx} {cy})"><rect x="{cx-w/2}" y="{cy-fs*0.85}" width="{w}" height="{fs*1.3}" rx="16" fill="none" stroke="{RED}" stroke-width="13"/>'
            f'<text x="{cx}" y="{cy+fs*0.28}" text-anchor="middle" font-family="Archivo,Arial,sans-serif" font-weight="900" font-size="{fs}" fill="{RED}">{txt}</text></g>')
def _check(cx,cy,r=62,f="url(#pet)"):
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{f}" filter="url(#sh)"/><path d="M{cx-r*.45} {cy}l{r*.3} {r*.35} {r*.6}-{r*.75}" stroke="{MARF}" stroke-width="{r*.2}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
def m_adm12():
    g=f'<g filter="url(#sh)"><rect x="620" y="150" width="40" height="540" rx="12" fill="url(#gold)"/><rect x="500" y="660" width="280" height="36" rx="10" fill="url(#gold)"/><rect x="330" y="200" width="620" height="26" rx="13" fill="url(#gold)" transform="rotate(-6 640 213)"/>'
    g+=f'<g transform="rotate(-6 640 213)"><path d="M320 226L250 440h160z M960 226L890 440h140z" fill="none" stroke="{OUR}" stroke-width="6"/><path d="M240 440q90 70 180 0z" fill="url(#gold)"/><path d="M890 440q80 70 160 0z" fill="url(#gold)"/></g></g>'
    return g+_check(330,380,58)+f'<g transform="translate(940 340) scale(.5)"><rect x="-90" y="-110" width="180" height="230" rx="10" fill="url(#marble)"/>{_lin(-60,-70,120,4,36)}</g>'
def m_adm13():
    g=_doc()+f'<rect x="440" y="300" width="400" height="120" rx="14" fill="{OUR}" fill-opacity=".95" stroke="{PET}" stroke-width="10"/>'
    for i in range(5): g+=f'<circle cx="{430+i*105}" cy="610" r="{26 if i==1 else 20}" fill="{"url(#gold)" if i==1 else "url(#pet)"}"/>'
    return g
def m_adm15():
    g=_doc(330,150,380,500,-6,8)
    g+=f'<g filter="url(#sh)" transform="translate(850 420)"><path d="M-110 -200h220M-110 200h220" stroke="url(#gold)" stroke-width="26" stroke-linecap="round"/><path d="M-90 -190q0 130 90 190q-90 60 -90 190h180q0-130 -90-190q90-60 90-190z" fill="url(#marble)" fill-opacity=".9"/><path d="M-60 170q60-60 120 0z" fill="url(#gold)"/><path d="M-50 -170h100q-10 70 -50 100q-40-30 -50-100z" fill="url(#gold)" fill-opacity=".55"/></g>'
    return g
def m_adm16():
    return _doc()+_stamp("CASSADO",640,470,84,430)
def m_adm17():
    g=_doc(410,120,460,580,-4,10)
    g+=f'<g transform="rotate(8 700 520)" filter="url(#sh)"><rect x="560" y="400" width="250" height="210" rx="14" fill="url(#gold)"/><rect x="578" y="418" width="214" height="174" rx="8" fill="none" stroke="{MAR}" stroke-width="5" stroke-dasharray="16 12"/></g>'
    return g
def m_adm18():
    g=_doc(330,150,400,500,-4,8)+_check(330,190,64)
    g+=f'<path d="M760 420q150 -20 190 -150m0 0l-70 12m70-12l12 68" stroke="{OUR}" stroke-width="22" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
    return g
def m_adm21():
    g=f'<g filter="url(#sh)"><rect x="700" y="150" width="280" height="530" rx="20" fill="url(#pet)"/><rect x="730" y="180" width="220" height="470" rx="12" fill="none" stroke="{MARF}" stroke-opacity=".35" stroke-width="6"/><circle cx="920" cy="430" r="20" fill="url(#gold)"/></g>'
    g+=f'<g transform="rotate(-30 420 380)" filter="url(#sh)"><rect x="300" y="270" width="250" height="120" rx="20" fill="url(#gold)"/><rect x="400" y="380" width="40" height="270" rx="16" fill="url(#marble)"/></g>'
    return g
def m_adm22():
    g=f'<g filter="url(#sh)"><path d="M300 560V200M300 200l-40 50m40-50l40 50" fill="none" stroke="url(#gold)" stroke-width="30" stroke-linecap="round" stroke-linejoin="round"/>'
    g+=f'<path d="M780 600V430M780 430Q780 330 640 250M780 430Q780 330 920 250M640 250l10 56m-10-56l54 18M920 250l-10 56m10-56l-54 18" fill="none" stroke="url(#pet)" stroke-width="30" stroke-linecap="round" stroke-linejoin="round"/>'
    g+=f'<circle cx="300" cy="600" r="34" fill="url(#gold)"/><circle cx="780" cy="640" r="34" fill="url(#pet)"/></g>'
    return g
def m_adm23():
    g=_doc(410,120,460,580,0,0)
    for i in range(4): g+=f'<circle cx="470" cy="{225+i*92}" r="16" fill="url(#gold)"/><rect x="510" y="{216+i*92}" width="{300-(i%2)*70}" height="18" rx="9" fill="{GRA}" fill-opacity=".45"/>'
    g+=f'<circle cx="640" cy="600" r="78" fill="none" stroke="{RED}" stroke-width="16"/><path d="M585 545l110 110" stroke="{RED}" stroke-width="16" stroke-linecap="round"/>'
    return g
def m_adm24():
    g=f'<g filter="url(#sh)">'
    for i in range(5): g+=f'<rect x="{760+i*42}" y="170" width="22" height="500" rx="8" fill="url(#marble)"/>'
    g+=f'<rect x="740" y="250" width="214" height="22" rx="8" fill="url(#marble)"/><rect x="740" y="540" width="214" height="22" rx="8" fill="url(#marble)"/></g>'
    g+=f'<path d="M230 420h360m0 0l-70-70m70 70l-70 70" stroke="url(#gold)" stroke-width="40" fill="none" stroke-linecap="round" stroke-linejoin="round" filter="url(#sh)"/>'
    return g
def m_adm25():
    g=f'<g filter="url(#sh)"><rect x="500" y="130" width="280" height="560" rx="52" fill="{GRA}"/><rect x="620" y="690" width="40" height="30" fill="{GRA}"/>'
    for i,c in enumerate((RED,OUR,"#2f9a6a")): g+=f'<circle cx="640" cy="{235+i*150}" r="58" fill="{c}"/>'
    return g+'</g>'
def m_adm26():
    g=f'<g filter="url(#sh)"><rect x="210" y="250" width="330" height="330" rx="28" fill="url(#pet)"/><rect x="250" y="290" width="250" height="250" rx="16" fill="none" stroke="{MARF}" stroke-opacity=".3" stroke-width="6"/><circle cx="1030" cy="415" r="90" fill="url(#gold)"/></g>'
    g+=f'<path d="M570 415h300m0 0l-70-70m70 70l-70 70" stroke="url(#gold)" stroke-width="44" fill="none" stroke-linecap="round" stroke-linejoin="round" filter="url(#sh)"/>'
    return g
def m_adm27():
    g=f'<g filter="url(#sh)">'
    for r,c in ((290,"url(#marble)"),(220,"url(#pet)"),(150,"url(#marble)"),(80,"url(#pet)")): g+=f'<circle cx="540" cy="430" r="{r}" fill="{c}"/>'
    g+=f'<circle cx="540" cy="430" r="28" fill="url(#gold)"/></g>'
    g+=f'<path d="M1000 170L760 300" stroke="url(#gold)" stroke-width="22" stroke-linecap="round"/><path d="M760 300l36-6m-36 6l14 30" stroke="url(#gold)" stroke-width="22" stroke-linecap="round"/><path d="M1000 170l20-30m-20 30l30 10m-30-10l-6 34" stroke="{OUR}" stroke-width="14" stroke-linecap="round"/>'
    return g
for k,(fn,ac,cg) in {"adm-12":(m_adm12,(.5,.4),(700,400)),"adm-13":(m_adm13,(.4,.4),(600,380)),"adm-15":(m_adm15,(.6,.4),(660,420)),"adm-16":(m_adm16,(.5,.35),(560,420)),
 "adm-17":(m_adm17,(.55,.45),(720,380)),"adm-18":(m_adm18,(.4,.35),(600,430)),"adm-21":(m_adm21,(.6,.4),(560,400)),"adm-22":(m_adm22,(.5,.45),(660,430)),
 "adm-23":(m_adm23,(.45,.4),(700,380)),"adm-24":(m_adm24,(.5,.45),(580,420)),"adm-25":(m_adm25,(.5,.4),(680,400)),"adm-26":(m_adm26,(.55,.4),(640,430)),"adm-27":(m_adm27,(.4,.4),(600,420))}.items():
    M2[k]=(fn,ac,cg)
TEXTOS={"adm-11":"MOTIVO FALSO ANULA O ATO","adm-12":"PRESUNÇÃO RELATIVA","adm-13":"OBJETO DO ATO","adm-14":"COMO A ADMINISTRAÇÃO DESFAZ ATOS","adm-15":"CADUCIDADE DA AUTORIZAÇÃO",
 "adm-16":"ALVARÁ CASSADO","adm-17":"CONVALIDAÇÃO DO ATO","adm-18":"REVOGAÇÃO DE ATO VÁLIDO","adm-19":"PRAZO DE 5 ANOS","adm-20":"SIMPLES, COMPLEXO OU COMPOSTO","adm-21":"JUDICIÁRIO E MÉRITO",
 "adm-22":"VINCULADO X DISCRICIONÁRIO","adm-23":"TIPICIDADE LIMITA A PUNIÇÃO","adm-24":"LIMITES DA AUTOEXECUTORIEDADE","adm-25":"ATO SEM FORMA ESCRITA","adm-26":"IMPERATIVIDADE DO ATO",
 "adm-27":"DESVIO DE FINALIDADE","adm-28":"DELEGAÇÃO E AVOCAÇÃO","adm-29":"ELEMENTOS DO ATO"}

# textos do lote v2 (CSV da Audio); pilotos 11/19/29 mantem o texto aprovado
import csv as _csv
def textos_csv(caminho):
    t={}
    for r in _csv.DictReader(open(caminho,encoding="utf-8")): t[r["id_episodio"]]=r["texto_curto_capa"].upper()
    for k in ("adm-11","adm-19","adm-29"): t[k]=TEXTOS[k]
    return t
