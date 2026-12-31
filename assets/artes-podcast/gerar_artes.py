import math
MAR="#14263D"; PET="#176C69"; OUR="#D2B478"; MARF="#F5F4EF"; GRA="#26313D"
def base(acento, motif, ang=135):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720" width="1280" height="720">
<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#1c3556"/><stop offset=".55" stop-color="{MAR}"/><stop offset="1" stop-color="#0b1626"/></linearGradient>
<radialGradient id="glow" cx="{acento[0]}" cy="{acento[1]}" r=".55"><stop offset="0" stop-color="{OUR}" stop-opacity=".55"/><stop offset=".45" stop-color="{OUR}" stop-opacity=".12"/><stop offset="1" stop-color="{OUR}" stop-opacity="0"/></radialGradient>
<radialGradient id="glow2" cx=".12" cy=".95" r=".6"><stop offset="0" stop-color="{PET}" stop-opacity=".65"/><stop offset="1" stop-color="{PET}" stop-opacity="0"/></radialGradient>
<linearGradient id="marble" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#c9c6ba"/><stop offset=".35" stop-color="{MARF}"/><stop offset=".7" stop-color="#dcd9cc"/><stop offset="1" stop-color="#a9a699"/></linearGradient>
<linearGradient id="gold" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f0dcae"/><stop offset=".5" stop-color="{OUR}"/><stop offset="1" stop-color="#9b7f46"/></linearGradient>
<linearGradient id="pet" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#23918d"/><stop offset="1" stop-color="#0e4543"/></linearGradient>
<filter id="sh" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy="14" stdDeviation="14" flood-color="#000" flood-opacity=".5"/></filter>
<filter id="bl"><feGaussianBlur stdDeviation="3"/></filter>
<pattern id="grid" width="64" height="64" patternUnits="userSpaceOnUse" patternTransform="rotate(30)"><path d="M0 0H64M0 0V64" stroke="{OUR}" stroke-opacity=".07" stroke-width="1"/></pattern>
<radialGradient id="vig" cx=".5" cy=".5" r=".75"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".55"/></radialGradient>
</defs>
<rect width="1280" height="720" fill="url(#bg)"/><rect width="1280" height="720" fill="url(#grid)"/>
<rect width="1280" height="720" fill="url(#glow2)"/><rect width="1280" height="720" fill="url(#glow)"/>
{motif}
<rect width="1280" height="720" fill="url(#vig)"/>
</svg>'''

def stars(cx,cy,r,a0,a1,n,sz=5):
    o=""
    for i in range(n):
        a=math.radians(a0+(a1-a0)*i/(n-1)); x=cx+r*math.cos(a); y=cy+r*math.sin(a)
        pts=" ".join(f"{x+(sz if k%2==0 else sz*.4)*math.cos(math.radians(-90+k*36)):.1f},{y+(sz if k%2==0 else sz*.4)*math.sin(math.radians(-90+k*36)):.1f}" for k in range(10))
        o+=f'<polygon points="{pts}" fill="url(#gold)" opacity=".9"/>'
    return o

def constitucional():
    m='<circle cx="640" cy="330" r="270" fill="none" stroke="url(#gold)" stroke-opacity=".35" stroke-width="2"/><circle cx="640" cy="330" r="236" fill="{PET}" fill-opacity=".18"/>'.replace("{PET}",PET)
    m+=stars(640,330,300,200,340,13,6)
    g='<g filter="url(#sh)">'
    g+=f'<polygon points="250,300 640,138 1030,300" fill="url(#marble)"/><polygon points="300,290 640,152 980,290" fill="{PET}" fill-opacity=".35"/>'
    g+='<rect x="250" y="300" width="780" height="30" fill="url(#marble)"/><rect x="250" y="330" width="780" height="8" fill="url(#gold)"/>'
    for i in range(6):
        x=292+i*128
        g+=f'<rect x="{x}" y="338" width="62" height="232" fill="url(#marble)"/>'
        for k in range(1,5): g+=f'<line x1="{x+k*12.4}" y1="344" x2="{x+k*12.4}" y2="566" stroke="#8d8a7e" stroke-opacity=".45" stroke-width="2"/>'
        g+=f'<rect x="{x-8}" y="334" width="78" height="14" fill="url(#marble)"/><rect x="{x-8}" y="562" width="78" height="14" fill="url(#marble)"/>'
    for i,(x,w,y) in enumerate([(220,840,576),(190,900,600),(160,960,624)]):
        g+=f'<rect x="{x}" y="{y}" width="{w}" height="24" fill="url(#marble)"/><rect x="{x}" y="{y+22}" width="{w}" height="3" fill="url(#gold)"/>'
    g+='</g>'
    return m+g
def cog(cx,cy,ro,ri,n,fill,op,rot=0):
    pts=[]
    for i in range(n):
        a=2*math.pi*i/n+math.radians(rot); w=math.pi/n
        for da,r in ((-w*.55,ri),(-w*.3,ro),(w*.3,ro),(w*.55,ri)): pts.append((cx+r*math.cos(a+da),cy+r*math.sin(a+da)))
    return f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x,y in pts)}" fill="{fill}" fill-opacity="{op}"/><circle cx="{cx}" cy="{cy}" r="{ri*.45}" fill="{MAR}"/>'
def administrativo():
    m=cog(880,350,300,250,16,"url(#gold)",.28,5)+cog(1010,560,150,120,12,"url(#pet)",.7,0)
    m+=f'<circle cx="880" cy="350" r="300" fill="none" stroke="{OUR}" stroke-opacity=".3" stroke-width="2"/>'
    g='<g filter="url(#sh)">'
    g+='<rect x="120" y="250" width="150" height="330" fill="url(#pet)"/><rect x="270" y="330" width="470" height="250" fill="url(#marble)"/><rect x="250" y="316" width="510" height="22" fill="url(#gold)"/>'
    for r in range(7):
        for c in range(2): g+=f'<rect x="{138+c*66}" y="{274+r*42}" width="44" height="26" fill="{MAR}" fill-opacity=".75"/>'
    for r in range(4):
        for c in range(8): g+=f'<rect x="{292+c*56}" y="{358+r*52}" width="38" height="32" fill="{MAR}" fill-opacity=".72"/><rect x="{292+c*56}" y="{358+r*52}" width="38" height="5" fill="{OUR}" fill-opacity=".6"/>'
    g+=f'<rect x="100" y="580" width="680" height="18" fill="{GRA}"/><rect x="100" y="598" width="680" height="3" fill="url(#gold)"/>'
    g+='<g transform="rotate(-8 920 560)"><rect x="840" y="480" width="150" height="190" rx="6" fill="url(#marble)"/>'+"".join(f'<rect x="858" y="{506+i*26}" width="{114-(i%3)*20}" height="8" fill="{GRA}" fill-opacity=".45"/>' for i in range(5))+f'<circle cx="948" cy="636" r="16" fill="url(#gold)"/></g>'
    return m+g+'</g>'
def penal():
    m=f'<circle cx="640" cy="360" r="290" fill="{PET}" fill-opacity=".16"/><circle cx="640" cy="360" r="290" fill="none" stroke="{OUR}" stroke-opacity=".3" stroke-width="2"/>'
    g='<g filter="url(#sh)">'
    g+='<polygon points="628,170 652,170 660,570 620,570" fill="url(#gold)"/><rect x="520" y="570" width="240" height="30" rx="4" fill="url(#gold)"/><rect x="560" y="552" width="160" height="22" fill="url(#gold)"/>'
    g+='<rect x="330" y="222" width="620" height="18" rx="9" fill="url(#gold)"/><circle cx="640" cy="196" r="34" fill="url(#gold)"/><circle cx="640" cy="196" r="14" fill="'+MAR+'"/>'
    for cx,dy in ((350,0),(930,0)):
        g+=f'<line x1="{cx}" y1="240" x2="{cx-90}" y2="{420+dy}" stroke="url(#gold)" stroke-width="4"/><line x1="{cx}" y1="240" x2="{cx+90}" y2="{420+dy}" stroke="url(#gold)" stroke-width="4"/><line x1="{cx}" y1="240" x2="{cx}" y2="{420+dy}" stroke="url(#gold)" stroke-width="3"/>'
        g+=f'<path d="M{cx-120} {420+dy} Q{cx} {520+dy} {cx+120} {420+dy} Z" fill="url(#gold)"/><ellipse cx="{cx}" cy="{420+dy}" rx="120" ry="10" fill="#f0dcae"/>'
    g+='</g>'
    return m+g
def processual():
    m=f'<circle cx="760" cy="330" r="280" fill="none" stroke="{OUR}" stroke-opacity=".3" stroke-width="2"/><circle cx="760" cy="330" r="250" fill="{PET}" fill-opacity=".16"/>'
    g='<g filter="url(#sh)">'
    # pilha de autos (esquerda)
    for i,(w,y,c) in enumerate([(360,560,"url(#pet)"),(340,516,"url(#marble)"),(350,472,"url(#pet)"),(330,428,"url(#marble)")]):
        g+=f'<rect x="{120+ (i%2)*12}" y="{y}" width="{w}" height="44" rx="5" fill="{c}"/><rect x="{120+(i%2)*12}" y="{y+16}" width="{w}" height="3" fill="url(#gold)"/>'
    g+=f'<rect x="150" y="410" width="90" height="22" rx="5" fill="url(#gold)"/>'
    # bloco e martelo
    g+=f'<ellipse cx="780" cy="590" rx="250" ry="34" fill="{GRA}"/><rect x="530" y="540" width="500" height="50" fill="{GRA}"/><ellipse cx="780" cy="540" rx="250" ry="34" fill="url(#gold)"/><ellipse cx="780" cy="536" rx="200" ry="22" fill="#f0dcae" fill-opacity=".55"/>'
    g+='<g transform="rotate(-34 800 330)"><rect x="745" y="300" width="300" height="34" rx="16" fill="url(#gold)" transform="translate(-60 80) rotate(55 745 300) translate(-190 -250)" opacity="0"/>'
    g+=f'<rect x="770" y="170" width="190" height="96" rx="14" fill="url(#gold)"/><rect x="760" y="186" width="16" height="64" rx="6" fill="#9b7f46"/><rect x="954" y="186" width="16" height="64" rx="6" fill="#9b7f46"/><rect x="852" y="262" width="26" height="320" rx="10" fill="url(#marble)"/></g>'
    g+='</g>'
    return m+g
if __name__=="__main__":
    for nome,motif,ac in (("constitucional",constitucional(),(.5,.45)),("administrativo",administrativo(),(.7,.45)),("penal",penal(),(.5,.5)),("processual-penal",processual(),(.6,.45))):
        open(f"{nome}.svg","w").write(base(ac,motif))
    open("sheet.html","w").write("<body style='margin:0;display:grid;grid-template-columns:1fr 1fr;background:#222'>"+"".join(f"<img src='{n}.svg' style='width:100%'>" for n in ("constitucional","administrativo","penal","processual-penal"))+"</body>")
