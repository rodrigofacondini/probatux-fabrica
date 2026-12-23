"""Identidade visual homologada (Manual de identidade visual Probatux Academy, 02/12/2026)."""
MARINHO="#14263D"; PETROLEO="#176C69"; DOURADO="#D2B478"; MARFIM="#F5F4EF"; GRAFITE="#26313D"
AVISO="Material preparatório independente, sem vínculo oficial com órgãos ou bancas organizadoras."

def _lum(h):
    c=[int(h[i:i+2],16)/255 for i in (1,3,5)]
    c=[x/12.92 if x<=0.03928 else ((x+0.055)/1.055)**2.4 for x in c]
    return 0.2126*c[0]+0.7152*c[1]+0.0722*c[2]
def contraste(a,b):
    la,lb=sorted((_lum(a),_lum(b)),reverse=True); return (la+0.05)/(lb+0.05)

# Símbolo aprovado: viewBox 120x120; X = M26 26 L94 94; check = M22 64 L44 86 L97 22; traço 15.
def simbolo(x,check,size):
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 120 120" fill="none" stroke-linecap="round" stroke-linejoin="round">'
            f'<path d="M26 26 L94 94" stroke="{x}" stroke-width="15"/><path d="M22 64 L44 86 L97 22" stroke="{check}" stroke-width="15"/></svg>')

import os, re
_MARCA=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),"assets","marca")
def logo(escuro, size=60, wm=28):
    """Logo horizontal OFICIAL (SVG original do Drive, 03_LOGO), embutido sem redesenho. `size` = altura do símbolo (120 u.) em px."""
    f="probatux-logo-horizontal-fundo-%s.svg"%("escuro" if escuro else "claro")
    svg=open(os.path.join(_MARCA,f),encoding="utf-8").read()
    h=size*1.5; w=h*640/180
    svg=svg.replace('width="640" height="180" viewBox="0 0 640 180"','width="%d" height="%d" viewBox="0 0 640 180"'%(w,h),1)
    return '<div class="logo" style="line-height:0">'+svg+'</div>'
