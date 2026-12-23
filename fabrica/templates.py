import html as H
from .tokens import *

CSS = """
@font-face{font-family:Archivo;font-weight:500;src:url(FONTS/archivo-latin-500-normal.woff2)}
@font-face{font-family:Archivo;font-weight:700;src:url(FONTS/archivo-latin-700-normal.woff2)}
@font-face{font-family:Archivo;font-weight:800;src:url(FONTS/archivo-latin-800-normal.woff2)}
@font-face{font-family:Inter;font-weight:400;src:url(FONTS/inter-latin-400-normal.woff2)}
@font-face{font-family:Inter;font-weight:500;src:url(FONTS/inter-latin-500-normal.woff2)}
@font-face{font-family:Inter;font-weight:600;src:url(FONTS/inter-latin-600-normal.woff2)}
*{box-sizing:border-box;margin:0;padding:0}
body{width:%(w)spx;height:%(h)spx;overflow:hidden;font-family:Inter;position:relative}
.dark{background:radial-gradient(900px 700px at 85%% 10%%,rgba(23,108,105,.62),transparent 70%%),radial-gradient(800px 600px at 0%% 100%%,rgba(23,108,105,.34),transparent 70%%),#14263D;color:#F5F4EF}
.light{background:radial-gradient(700px 500px at 90%% 5%%,rgba(23,108,105,.14),transparent 70%%),radial-gradient(600px 500px at 5%% 100%%,rgba(210,180,120,.14),transparent 70%%),#F5F4EF;color:#26313D}
.wrap>*{flex-shrink:0}
.wrap{position:absolute;inset:0;padding:%(pad)spx;display:flex;flex-direction:column}
.pill{display:inline-block;align-self:flex-start;font-family:Archivo;font-weight:700;letter-spacing:.14em;text-transform:uppercase;font-size:%(fs_pill)spx;padding:.5em 1.1em;border-radius:99px}
.dark .pill{background:rgba(210,180,120,.16);color:#D2B478;border:1.5px solid #D2B478}
.light .pill{background:rgba(23,108,105,.1);color:#176C69;border:1.5px solid #176C69}
h1{font-family:Archivo;font-weight:800;line-height:1.06;letter-spacing:-.01em}
.card{border-radius:22px;padding:%(cardpad)spx;border:1.5px solid rgba(128,128,128,.28)}
.dark .card{background:rgba(245,244,239,.06)} .light .card{background:#fff}
.foot{margin-top:auto;font-size:%(fs_foot)spx;line-height:1.35;opacity:.82}
.gold{color:#D2B478}.teal{color:#176C69}
.row{display:flex;justify-content:space-between;gap:24px;padding:.55em 0;border-bottom:1.5px solid rgba(128,128,128,.25)}
.row b{font-family:Archivo;font-weight:700}
"""

_GRADE="url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='54' height='54'%3E%3Cpath d='M54 0H0V54' fill='none' stroke='%23F5F4EF' stroke-opacity='.07'/%3E%3C/svg%3E\")"
_ANEIS="url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='1200' height='1200'%3E%3Cg fill='none' stroke='%23D2B478' stroke-opacity='.16' stroke-width='2'%3E%3Ccircle cx='900' cy='250' r='160'/%3E%3Ccircle cx='900' cy='250' r='290'/%3E%3Ccircle cx='900' cy='250' r='430'/%3E%3Ccircle cx='900' cy='250' r='580'/%3E%3C/g%3E%3C/svg%3E\") no-repeat right top/120%% auto"
_DIAG="repeating-linear-gradient(135deg,rgba(245,244,239,.045) 0 2px,transparent 2px 46px)"
FUNDOS={"grade":"body.dark{background-image:"+_GRADE+",radial-gradient(900px 700px at 85%% 10%%,rgba(23,108,105,.55),transparent 70%%);background-color:#14263D}".replace("%%","%"),
 "aneis":"body.dark{background:"+_ANEIS.replace("%%","%")+",radial-gradient(800px 600px at 0% 100%,rgba(23,108,105,.4),transparent 70%),#14263D}",
 "diagonal":"body.dark{background:"+_DIAG+",radial-gradient(900px 700px at 15% 0%,rgba(23,108,105,.5),transparent 70%),#14263D}body.light{background:repeating-linear-gradient(135deg,rgba(20,38,61,.04) 0 2px,transparent 2px 46px),#F5F4EF}",
 "papel":"body.light{background:radial-gradient(1000px 700px at 100% 0%,rgba(210,180,120,.22),transparent 70%),#F5F4EF}"}
def e(s): return H.escape(str(s), quote=True)

def base(w,h,escuro,body,extra="",fundo="radial",img=None):
    s=min(w,h)/1080
    P=dict(w=w,h=h,pad=int(72*s) if w>=h*0.9 or True else 48,fs_pill=int(26*s),fs_foot=int(21*s),cardpad=int(34*s))
    css=(CSS%P)
    if h/w>1.7: css+=".wrap{padding-top:%dpx;padding-bottom:%dpx}"%(int(200*s),int(285*s))  # zona segura de interface (stories/reels)
    css+=FUNDOS.get(fundo,"")
    bg=f'<div style="position:absolute;inset:0;background:url({img}) center/cover;filter:saturate(.35) contrast(1.05)"></div><div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(20,38,61,.55),rgba(20,38,61,.94) 62%)"></div>' if img else ""
    return f'<!doctype html><meta charset="utf-8"><style>{css}{extra}</style><body class="{"dark" if escuro else "light"}">{bg}<div class="wrap">{body}</div></body>'

def topo(escuro,s,right=""):
    return (f'<div style="display:flex;justify-content:space-between;align-items:center">{logo(escuro,int(60*s),int(28*s))}'
            f'<div style="font-family:Archivo;font-weight:700;font-size:{int(26*s)}px;opacity:.8">{e(right)}</div></div>')

def _fit(txt,w,h,base_px,minpx=40,maxchars=None):
    n=len(txt); k=1.0
    if n>40: k=.82
    if n>70: k=.68
    if n>110: k=.56
    return max(minpx,int(base_px*k))

def t_concurso(d,w,h,escuro=True,fundo="radial"):
    s=min(w,h)/1080; fs=int(_fit(d["titulo"],w,h,96*s,int(40*s)))
    rows="".join(f'<div class="row" style="font-size:{int(30*s)}px"><span>{e(k)}</span><b>{e(v)}</b></div>' for k,v in d["campos"])
    body=(topo(escuro,s)+f'<div style="height:{int(56*s)}px"></div><span class="pill">{e(d["status"])}</span>'
     f'<h1 data-fit="titulo" style="font-size:{fs}px;margin:{int(26*s)}px 0 {int(30*s)}px;max-height:{int(330*s)}px;overflow:hidden">{e(d["titulo"])}</h1>'
     f'<div class="card" data-fit="card">{rows}</div>'
     f'<div class="foot">Fonte: {e(d["fonte"])} · conferido em {e(d["conferido_em"])}<br>{e(AVISO)}</div>')
    return base(w,h,escuro,body,fundo=fundo)

def t_noticia(d,w,h,escuro=False,fundo="radial"):
    s=min(w,h)/1080; fs=int(_fit(d["titulo"],w,h,78*s,int(38*s)))
    body=(topo(escuro,s)+f'<div style="height:{int(60*s)}px"></div><span class="pill">{e(d["categoria"])}</span>'
     f'<h1 data-fit="titulo" style="font-size:{fs}px;margin:{int(28*s)}px 0;max-height:{int(430*s)}px;overflow:hidden">{e(d["titulo"])}</h1>'
     f'<div data-fit="resumo" style="font-size:{int(34*s)}px;line-height:1.4;font-weight:500;max-height:{int(300*s)}px;overflow:hidden">{e(d["resumo"])}</div>'
     f'<div class="foot">Fonte: {e(d["fonte"])} · {e(d["data"])}<br>Ilustração institucional Probatux — não é registro fotográfico do fato.</div>')
    return base(w,h,escuro,body,fundo=fundo)

def t_questao(d,w,h,escuro=True,gabarito=False,fundo="radial"):
    s=min(w,h)/1080
    alts="".join(
      f'<div class="card" data-fit="alt{l}" style="display:flex;gap:{int(22*s)}px;align-items:flex-start;margin-bottom:{int(16*s)}px;padding:{int(20*s)}px {int(28*s)}px;font-size:{int(30*s)}px;line-height:1.3;'
      +(f'border-color:#D2B478;border-width:3px;' if gabarito and l==d["gabarito"] else '')+
      f'"><b style="font-family:Archivo;font-weight:800;color:{"#D2B478" if escuro else "#176C69"}">{l}</b><span>{e(t)}</span></div>'
      for l,t in d["alternativas"])
    fs=int(_fit(d["enunciado"],w,h,50*s,int(30*s)))
    com=(f'<div class="foot" style="opacity:1;font-size:{int(26*s)}px;margin-top:{int(14*s)}px"><b class="gold">Gabarito: {e(d["gabarito"])}.</b> {e(d["comentario"])}</div>' if gabarito else
         f'<div class="foot">Gabarito e comentário no Probatux Questões.</div>')
    body=(topo(escuro,s,d["id_publico"])+f'<div style="height:{int(36*s)}px"></div><span class="pill">{e(d["materia"])} · {e(d["assunto"])}</span>'
     f'<div data-fit="enunciado" style="font-family:Archivo;font-weight:700;font-size:{fs}px;line-height:1.2;margin:{int(24*s)}px 0;max-height:{int(330*s)}px;overflow:hidden">{e(d["enunciado"])}</div>{alts}{com}')
    return base(w,h,escuro,body,fundo=fundo)

def t_bizu(d,w,h,escuro=False,fundo="radial"):
    s=min(w,h)/1080
    body=(topo(escuro,s)+f'<div style="height:{int(60*s)}px"></div><span class="pill">Bizu · {e(d["materia"])}</span>'
     f'<h1 data-fit="titulo" style="font-size:{int(_fit(d["titulo"],w,h,84*s,int(40*s)))}px;margin:{int(28*s)}px 0;max-height:{int(300*s)}px;overflow:hidden">{e(d["titulo"])}</h1>'
     f'<div class="card" data-fit="regra" style="border-left:8px solid #176C69;font-size:{int(36*s)}px;line-height:1.4;font-weight:500"><b class="teal" style="font-family:Archivo">Regra de ouro.</b> {e(d["regra"])}</div>'
     f'<div class="foot">{e(AVISO)}</div>')
    return base(w,h,escuro,body,fundo=fundo)

def t_podcast(d,w,h,escuro=True,fundo="radial"):
    s=min(w,h)/1080
    bars="".join(f'<div style="width:{int(14*s)}px;height:{int((40+((i*37)%9)*28)*s)}px;background:#D2B478;border-radius:9px;opacity:{.5+((i*13)%5)/10}"></div>' for i in range(24))
    body=(topo(escuro,s)+f'<div style="height:{int(60*s)}px"></div><span class="pill">Probatux em 5 Minutos</span>'
     f'<h1 data-fit="titulo" style="font-size:{int(_fit(d["titulo"],w,h,88*s,int(40*s)))}px;margin:{int(28*s)}px 0;max-height:{int(330*s)}px;overflow:hidden">{e(d["titulo"])}</h1>'
     f'<div style="display:flex;align-items:center;gap:{int(8*s)}px;height:{int(300*s)}px">{bars}</div>'
     f'<div class="foot" style="font-size:{int(28*s)}px">Episódio {e(d["episodio"])} · {e(d["duracao"])}</div>')
    return base(w,h,escuro,body,fundo=fundo)

def t_produto(d,w,h,escuro=True,fundo="radial"):
    s=min(w,h)/1080; horiz=w>h*1.4
    itens="".join(f'<div style="font-size:{int(30*s)}px;margin:.35em 0">✓ {e(i)}</div>' for i in d["itens"])
    body=(topo(escuro,s)+f'<div style="height:{int((36 if horiz else 60)*s)}px"></div><span class="pill">{e(d["selo"])}</span>'
     f'<h1 data-fit="titulo" style="font-size:{int(_fit(d["titulo"],w,h,(80 if horiz else 92)*s,int(40*s)))}px;margin:{int(24*s)}px 0;max-height:{int((200 if horiz else 300)*s)}px;overflow:hidden">{e(d["titulo"])}</h1>'
     f'<div data-fit="itens">{itens}</div>'
     f'<div style="margin-top:{int(24*s)}px;font-family:Archivo;font-weight:800;font-size:{int(64*s)}px" class="gold">{e(d["preco"])}</div>'
     f'<div class="foot">{e(d["rodape"])}<br>{e(AVISO)}</div>')
    return base(w,h,escuro,body,fundo=fundo)

TEMPLATES={"concurso":t_concurso,"noticia":t_noticia,"questao":t_questao,"bizu":t_bizu,"podcast":t_podcast,"produto":t_produto}
FORMATOS={"feed":(1080,1350),"story":(1080,1920),"quadrado":(1080,1080),"share":(1200,630),"banner":(1920,600),"banner_mobile":(750,600),"capa_podcast":(3000,3000),"miniatura":(1280,720)}

# ===================== v0.2: famílias adicionais =====================
def _spacer(h): return f'<div style="height:{int(h)}px"></div>'

def t_concurso_impacto(d,w,h,escuro=True,fundo="aneis"):
    """Família 'impacto': número/data em destaque, dados secundários em chips."""
    s=min(w,h)/1080
    chips="".join(f'<span style="border:1.5px solid rgba(210,180,120,.7);border-radius:99px;padding:.4em 1em;font-size:{int(26*s)}px;margin:0 {int(12*s)}px {int(12*s)}px 0;display:inline-block"><span style="opacity:.7">{e(k)}:</span> <b>{e(v)}</b></span>' for k,v in d["campos"])
    body=(topo(escuro,s)+_spacer(60*s)+f'<span class="pill">{e(d["status"])}</span>'
      +f'<div data-fit="destaque" style="font-family:Archivo;font-weight:800;font-size:{int(190*s)}px;line-height:1.08;margin:{int(24*s)}px 0 {int(10*s)}px;color:#D2B478;max-height:{int(250*s)}px;overflow:hidden">{e(d["destaque"])}</div>'
      +f'<div style="font-family:Archivo;font-weight:700;font-size:{int(40*s)}px;opacity:.9;margin-bottom:{int(30*s)}px">{e(d["destaque_rotulo"])}</div>'
      +f'<h1 data-fit="titulo" style="font-size:{int(_fit(d["titulo"],w,h,70*s,int(36*s)))}px;max-height:{int(260*s)}px;overflow:hidden;margin-bottom:{int(28*s)}px">{e(d["titulo"])}</h1><div data-fit="chips">{chips}</div>'
      +f'<div class="foot">Fonte: {e(d["fonte"])} · conferido em {e(d["conferido_em"])}<br>{e(AVISO)}</div>')
    return base(w,h,escuro,body,fundo=fundo)

def t_edital(d,w,h,escuro=False,fundo="papel"):
    """Família 'edital': folha de documento ilustrada + dados-chave."""
    s=min(w,h)/1080
    doc=(f'<svg width="{int(150*s)}" height="{int(190*s)}" viewBox="0 0 150 190"><path d="M10 6h92l38 38v140H10z" fill="#fff" stroke="#14263D" stroke-width="5" stroke-linejoin="round"/><path d="M102 6v38h38" fill="#E9E5D8" stroke="#14263D" stroke-width="5" stroke-linejoin="round"/>'
         '<path d="M30 78h90M30 100h90M30 122h60" stroke="#14263D" stroke-opacity=".35" stroke-width="6" stroke-linecap="round"/><circle cx="108" cy="150" r="20" fill="#176C69"/><path d="M98 150l8 8 14-18" fill="none" stroke="#F5F4EF" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/></svg>')
    rows="".join(f'<div class="row" style="font-size:{int(30*s)}px"><span>{e(k)}</span><b>{e(v)}</b></div>' for k,v in d["campos"])
    body=(topo(escuro,s)+_spacer(50*s)+f'<div style="display:flex;gap:{int(34*s)}px;align-items:center">{doc}<div><span class="pill">Edital publicado</span><h1 data-fit="titulo" style="font-size:{int(_fit(d["titulo"],w,h,70*s,int(36*s)))}px;margin-top:{int(20*s)}px;max-height:{int(260*s)}px;overflow:hidden">{e(d["titulo"])}</h1></div></div>'
      +_spacer(36*s)+f'<div class="card" data-fit="card">{rows}</div><div class="foot">Fonte: {e(d["fonte"])} · conferido em {e(d["conferido_em"])}<br>{e(AVISO)}</div>')
    return base(w,h,escuro,body,fundo=fundo)

def t_retificacao(d,w,h,escuro=True,fundo="diagonal"):
    s=min(w,h)/1080
    body=(topo(escuro,s)+_spacer(60*s)+f'<div style="display:flex;align-items:center;gap:{int(20*s)}px"><span style="background:#D2B478;color:#14263D;font-family:Archivo;font-weight:800;font-size:{int(34*s)}px;padding:.35em .9em;border-radius:12px;letter-spacing:.08em">RETIFICAÇÃO</span><span style="font-size:{int(28*s)}px;opacity:.8">{e(d["data"])}</span></div>'
      +f'<h1 data-fit="titulo" style="font-size:{int(_fit(d["titulo"],w,h,76*s,int(38*s)))}px;margin:{int(30*s)}px 0;max-height:{int(300*s)}px;overflow:hidden">{e(d["titulo"])}</h1>'
      +f'<div class="card" data-fit="mudanca" style="border-left:10px solid #D2B478;font-size:{int(34*s)}px;line-height:1.4"><div style="opacity:.7;font-size:{int(24*s)}px;letter-spacing:.12em;text-transform:uppercase;font-family:Archivo;font-weight:700;margin-bottom:.4em">O que mudou</div>{e(d["mudanca"])}</div>'
      +f'<div class="foot">Fonte: {e(d["fonte"])} · conferido em {e(d["conferido_em"])}<br>Confira sempre o texto oficial da retificação.</div>')
    return base(w,h,escuro,body,fundo=fundo)

def t_noticia_foto(d,w,h,escuro=True,fundo="radial"):
    """Família 'foto': imagem licenciada (se houver) em duotone sob o título; sem imagem, cai no fundo gráfico."""
    s=min(w,h)/1080; img=d.get("imagem_arquivo")
    cred=(f'<div class="foot" style="margin-top:{int(14*s)}px;font-size:{int(18*s)}px;opacity:.75">Foto: {e(d["imagem_credito"])}</div>' if img else "")
    body=(topo(True,s)+'<div style="flex:1"></div>'+f'<span class="pill">{e(d["categoria"])}</span>'
      +f'<h1 data-fit="titulo" style="font-size:{int(_fit(d["titulo"],w,h,80*s,int(38*s)))}px;margin:{int(26*s)}px 0;max-height:{int(380*s)}px;overflow:hidden;color:#F5F4EF">{e(d["titulo"])}</h1>'
      +f'<div data-fit="resumo" style="font-size:{int(32*s)}px;line-height:1.4;font-weight:500;max-height:{int(230*s)}px;overflow:hidden;color:#F5F4EF">{e(d["resumo"])}</div>'
      +f'<div class="foot" style="margin-top:{int(22*s)}px">Fonte: {e(d["fonte"])} · {e(d["data"])}<br>{e(d["legenda_midia"])}</div>{cred}')
    return base(w,h,True,body,fundo=fundo,img=("file://"+img) if img else None)

def t_aula(d,w,h,escuro=False,fundo="papel"):
    s=min(w,h)/1080
    pts="".join(f'<div style="display:flex;gap:{int(20*s)}px;align-items:flex-start;margin:{int(14*s)}px 0;font-size:{int(32*s)}px;line-height:1.3"><span style="flex:none;width:{int(46*s)}px;height:{int(46*s)}px;border-radius:50%;background:#176C69;color:#F5F4EF;font-family:Archivo;font-weight:800;display:flex;align-items:center;justify-content:center;font-size:{int(26*s)}px">{i}</span><span>{e(t)}</span></div>' for i,t in enumerate(d["pontos"],1))
    body=(topo(escuro,s,d.get('contador') or f'Aula {d["numero"]}')+_spacer(50*s)+f'<span class="pill">{e(d["materia"])}</span>'
      +f'<h1 data-fit="titulo" style="font-size:{int(_fit(d["titulo"],w,h,86*s,int(38*s)))}px;margin:{int(26*s)}px 0;max-height:{int(280*s)}px;overflow:hidden">{e(d["titulo"])}</h1><div class="card" data-fit="pontos">{pts}</div>'
      +f'<div class="foot">{e(AVISO)}</div>')
    return base(w,h,escuro,body,fundo=fundo)

def t_sazonal(d,w,h,escuro=True,fundo="grade"):
    s=min(w,h)/1080
    body=(topo(escuro,s)+'<div style="flex:1"></div>'+f'<span class="pill">{e(d["selo"])}</span>'
      +f'<h1 data-fit="titulo" style="font-size:{int(_fit(d["titulo"],w,h,104*s,int(44*s)))}px;margin:{int(28*s)}px 0;max-height:{int(420*s)}px;overflow:hidden">{e(d["titulo"])}</h1>'
      +f'<div data-fit="texto" style="font-size:{int(36*s)}px;line-height:1.4;max-height:{int(240*s)}px;overflow:hidden">{e(d["texto"])}</div><div style="flex:1"></div><div class="foot">{e(AVISO)}</div>')
    return base(w,h,escuro,body,fundo=fundo)

def t_institucional(d,w,h,escuro=False,fundo="papel"):
    s=min(w,h)/1080
    body=(topo(escuro,s)+'<div style="flex:1"></div>'+f'<div style="font-family:Archivo;font-weight:800;font-size:{int(150*s)}px;line-height:.8;color:#176C69">“</div>'
      +f'<h1 data-fit="titulo" style="font-size:{int(_fit(d["titulo"],w,h,88*s,int(40*s)))}px;max-height:{int(520*s)}px;overflow:hidden">{e(d["titulo"])}</h1>'
      +f'<div style="margin-top:{int(24*s)}px;font-size:{int(32*s)}px;opacity:.85" data-fit="texto">{e(d["texto"])}</div><div style="flex:1"></div><div class="foot">{e(AVISO)}</div>')
    return base(w,h,escuro,body,fundo=fundo)

FAMILIAS={"concurso":{"tabela":t_concurso,"impacto":t_concurso_impacto},"edital":{"padrao":t_edital},"retificacao":{"padrao":t_retificacao},
 "noticia":{"editorial":t_noticia,"foto":t_noticia_foto},"questao":{"padrao":t_questao},"bizu":{"padrao":t_bizu},"aula":{"padrao":t_aula},
 "podcast":{"padrao":t_podcast},"produto":{"padrao":t_produto},"sazonal":{"padrao":t_sazonal},"institucional":{"padrao":t_institucional}}
PADRAO={"concurso":"tabela","noticia":"editorial"}
for _t,_f in FAMILIAS.items():
    TEMPLATES[_t]=_f[PADRAO.get(_t,"padrao")]
FORMATOS["horizontal"]=(1920,1080)
