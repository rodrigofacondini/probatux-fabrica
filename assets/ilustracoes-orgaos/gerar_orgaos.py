"""Ilustracoes institucionais por orgao (vetorial, sem foto, sem brasao/logo, sem pessoas). Formato 1280x720."""
import sys, math
MAR="#14263D"; PET="#176C69"; OUR="#D2B478"; MARF="#F5F4EF"; GRA="#26313D"
def cena(corpo, ceu=("#1d3b63","#6d9bc2","#f2d9a8")):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720" width="1280" height="720">
<defs>
<linearGradient id="ceu" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{ceu[0]}"/><stop offset=".62" stop-color="{ceu[1]}"/><stop offset="1" stop-color="{ceu[2]}"/></linearGradient>
<linearGradient id="chao" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2d6a5f"/><stop offset="1" stop-color="#173f3d"/></linearGradient>
<linearGradient id="agua" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5b8fb4"/><stop offset="1" stop-color="#1f4a6e"/></linearGradient>
<linearGradient id="vid" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#27425f"/><stop offset="1" stop-color="#0f2236"/></linearGradient>
<linearGradient id="bco" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#d9d6cb"/></linearGradient>
<linearGradient id="conc" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#5d6469"/><stop offset=".5" stop-color="#7f868a"/><stop offset="1" stop-color="#454b4f"/></linearGradient>
<filter id="bl"><feGaussianBlur stdDeviation="6"/></filter>
</defs>
<rect width="1280" height="720" fill="url(#ceu)"/>
<g opacity=".5" fill="#fff"><ellipse cx="220" cy="130" rx="150" ry="22"/><ellipse cx="330" cy="150" rx="110" ry="16"/><ellipse cx="1000" cy="90" rx="170" ry="20"/></g>
{corpo}
</svg>'''

def congresso():
    g='<rect x="0" y="540" width="1280" height="180" fill="url(#chao)"/>'
    g+='<ellipse cx="640" cy="560" rx="620" ry="22" fill="#000" opacity=".25" filter="url(#bl)"/>'
    # base horizontal baixa (placa de vidro)
    g+=f'<rect x="130" y="496" width="1020" height="46" fill="url(#vid)"/><rect x="110" y="486" width="1060" height="14" fill="url(#bco)"/>'
    g+="".join(f'<rect x="{150+i*40}" y="500" width="3" height="40" fill="#000" opacity=".3"/>' for i in range(25))
    # torres gemeas (esquerda do centro)
    for x in (452,538):
        g+=f'<rect x="{x}" y="90" width="84" height="408" fill="url(#conc)"/><rect x="{x}" y="90" width="84" height="8" fill="#a9afb2"/>'
        g+="".join(f'<rect x="{x+8}" y="{112+i*26}" width="68" height="3" fill="#2d3236" opacity=".6"/>' for i in range(15))
    g+=''
    # cupula do Senado (esquerda): meia esfera branca + rampa
    g+='<path d="M220 490a122 112 0 0 1 244 0z" fill="url(#bco)"/><path d="M220 490a122 112 0 0 1 60-96" fill="none" stroke="#fff" stroke-width="4" opacity=".7"/>'
    g+='<polygon points="140,540 330,484 360,484 190,540" fill="#f4f2ea"/>'
    # tigela da Camara (direita): prato invertido
    g+='<path d="M690 436h440q-20 62 -220 62t-220-62z" fill="url(#bco)"/><ellipse cx="910" cy="436" rx="220" ry="10" fill="#ecebe4"/>'
    g+='<rect x="880" y="498" width="60" height="0" fill="#fff"/>'
    # gramado em declive e bandeira
    g+='<path d="M0 600q640 -40 1280 0v120H0z" fill="#1d5148" opacity=".9"/>'
    g+=f'<rect x="1010" y="300" width="5" height="190" fill="{GRA}"/><rect x="1015" y="304" width="58" height="36" fill="{OUR}"/>'
    return cena(g)

def stf():
    g='<rect x="0" y="540" width="1280" height="180" fill="#b8b2a3"/><rect x="0" y="540" width="1280" height="14" fill="#d5cfc0"/>'
    g+='<ellipse cx="640" cy="548" rx="560" ry="18" fill="#000" opacity=".22" filter="url(#bl)"/>'
    g+='<rect x="330" y="300" width="640" height="240" fill="url(#vid)"/>'
    g+="".join(f'<rect x="{330+i*40}" y="300" width="4" height="240" fill="#7fa3c2" opacity=".35"/>' for i in range(17))
    g+="".join(f'<rect x="330" y="{340+i*48}" width="640" height="3" fill="#7fa3c2" opacity=".3"/>' for i in range(5))
    g+="".join(f'<rect x="{330+i*128}" y="300" width="10" height="240" fill="#2a3138"/>' for i in range(6))
    # laje larga e fina, balanço generoso
    g+='<path d="M70 236H1210L1150 296H130z" fill="url(#bco)"/><rect x="70" y="228" width="1140" height="12" fill="#fff"/>'
    # colunas esculpidas: finas no alto e com pe aberto em curva
    for lado in (-1,1):
        x0=640+lado*500; xb=640+lado*(560)
        g+=f'<path d="M{x0-14} 296H{x0+14}Q{x0+lado*6} 470 {xb+lado*40} 540H{xb-lado*60}Q{x0-lado*4} 470 {x0-14} 296z" fill="url(#bco)"/>'
    g+='<rect x="230" y="540" width="820" height="10" fill="#e9e5d8"/><rect x="200" y="550" width="880" height="12" fill="#ddd8c9"/>'
    # estatua da Justica: figura sentada de pedra clara, venda e espada no colo
    g+='<g><rect x="168" y="520" width="150" height="24" fill="#8f8a80"/><path d="M200 520V440q0-18 18-18h36q16 0 16 18v80z" fill="#cfc9bb"/><circle cx="236" cy="396" r="21" fill="#d8d2c4"/><rect x="214" y="388" width="44" height="9" fill="#4b5560"/><path d="M212 430h50l20 38h-90z" fill="#bdb7a8"/><rect x="190" y="462" width="104" height="6" fill="#59616b" transform="rotate(-10 240 465)"/></g>'
    return cena(g)

def itamaraty():
    g='<rect x="0" y="480" width="1280" height="240" fill="url(#agua)"/><rect x="0" y="470" width="1280" height="14" fill="#cfc8b8"/>'
    g+='<rect x="780" y="150" width="500" height="250" fill="#b9ac8e"/><rect x="780" y="150" width="500" height="10" fill="#d9ceb4"/>'
    g+="".join(f'<rect x="780" y="{175+i*28}" width="500" height="2" fill="#8f836a" opacity=".5"/>' for i in range(8))
    g+='<rect x="110" y="250" width="1020" height="220" fill="url(#vid)"/>'
    g+="".join(f'<rect x="110" y="{290+i*45}" width="1020" height="3" fill="#7fa3c2" opacity=".3"/>' for i in range(4))
    # fachada de arcos pontiagudos em concreto: parede com vaos em arco
    n=13; w=1020/n
    g+='<rect x="100" y="226" width="1040" height="246" fill="#c8bda3"/>'
    for i in range(n):
        x0=110+i*w+13; x1=110+(i+1)*w-13; xm=(x0+x1)/2
        g+=f'<path d="M{x0} 470V312Q{x0} 262 {xm} 238Q{x1} 262 {x1} 312V470z" fill="url(#vid)"/>'
    g+='<rect x="100" y="470" width="1040" height="6" fill="#a89c82"/>'
    g+='<g transform="translate(0 940) scale(1 -1)" opacity=".38"><rect x="100" y="228" width="1040" height="244" fill="#cfd9e3"/></g>'
    g+='<g fill="#2f7a4c" opacity=".85"><ellipse cx="150" cy="565" rx="90" ry="18"/><ellipse cx="540" cy="612" rx="70" ry="14"/><ellipse cx="1060" cy="585" rx="110" ry="20"/></g>'
    g+='<g fill="#fff"><circle cx="540" cy="605" r="7"/><circle cx="1050" cy="576" r="7"/></g>'
    return cena(g)

def planalto():
    g='<rect x="0" y="520" width="1280" height="200" fill="url(#chao)"/>'
    g+='<ellipse cx="640" cy="528" rx="560" ry="16" fill="#000" opacity=".25" filter="url(#bl)"/>'
    g+='<rect x="200" y="270" width="880" height="250" fill="url(#vid)"/>'
    g+="".join(f'<rect x="200" y="{270+i*62}" width="880" height="4" fill="#7fa3c2" opacity=".4"/>' for i in range(5))
    g+="".join(f'<rect x="{200+i*55}" y="270" width="3" height="250" fill="#7fa3c2" opacity=".25"/>' for i in range(17))
    g+='<path d="M110 236H1170L1120 272H160z" fill="url(#bco)"/><rect x="110" y="228" width="1060" height="12" fill="#fff"/>'
    n=8
    for i in range(n):
        x=190+i*(900/(n-1))
        g+=f'<path d="M{x-9} 272H{x+9}Q{x+4} 470 {x+52} 524H{x-52}Q{x-4} 470 {x-9} 272z" fill="url(#bco)"/>'
    g+='<polygon points="150,524 540,524 620,500 250,500" fill="#d9d4c5" opacity="0"/>'
    g+='<polygon points="470,524 620,524 700,478 560,478" fill="#e6e1d2"/><polygon points="560,478 700,478 700,470 560,470" fill="#cfc9b8"/>'
    g+='<g>'+"".join(f'<circle cx="{60+i*47}" cy="{640+(i%3)*14}" r="9" fill="{c}" opacity=".9"/>' for i,c in zip(range(26),("#f2d9a8","#e8e8e8","#d2b478","#e4eef5")*7))+'</g>'
    return cena(g)

ORGAOS={"planalto":planalto,"congresso":congresso,"stf":stf,"itamaraty":itamaraty}
if __name__=="__main__":
    for n,f in ORGAOS.items(): open(f"{sys.argv[1]}/{n}.svg","w",encoding="utf-8").write(f())
