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
