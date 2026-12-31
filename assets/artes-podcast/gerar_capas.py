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
