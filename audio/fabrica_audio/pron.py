"""Dicionário fonético institucional central (dados/dicionario_fonetico.json), reutilizável por todos os motores.
Grafia PROBATUX; pronúncia PROBÁTUS. A adaptação atua só na camada de síntese (nunca no texto escrito)."""
import json, os, re
try:
    from num2words import num2words
except Exception:
    num2words = None

CAMINHO = os.path.join(os.path.dirname(__file__), "..", "dados", "dicionario_fonetico.json")
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
ROM = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}
ORD = {1: "primeiro", 2: "segundo", 3: "terceiro", 4: "quarto", 5: "quinto", 6: "sexto", 7: "sétimo", 8: "oitavo", 9: "nono"}

def carregar(caminho=None):
    with open(caminho or CAMINHO, encoding="utf-8") as f:
        return json.load(f)

def entradas(d, usar_candidatas=True):
    """Lista (texto, fala, status). Candidatas só entram em amostras para avaliação ou se liberadas."""
    out = []
    for sec in ("marca", "bancas", "siglas", "orgaos_localidades", "termos_estrangeiros"):
        for e in d.get(sec, []):
            if e["status"] == "candidata" and not usar_candidatas:
                continue
            out.append((e["texto"], e.get("fala", e["texto"]), e["status"]))
    return out

def romano(s):
    t = 0
    for i, c in enumerate(s):
        v = ROM[c]
        t += -v if i + 1 < len(s) and ROM[s[i + 1]] > v else v
    return t

def _card(n):
    return num2words(n, lang="pt_BR").replace(",", "") if num2words else str(n)

def _ordinal(n):
    return ORD.get(n) or _card(n)

def _hora(h, m):
    return _card(h) + (" e " + _card(m) if m else "")

def preparar_fala(texto, siglas=True, dic=None, usar_candidatas=True, variante=None):
    """variante: dict texto->fala que substitui entradas (para amostras A/B de pronúncia candidata)."""
    d = dic or carregar()
    t = texto
    ent = entradas(d, usar_candidatas)
    if variante:
        ent = [(a, variante.get(a, b), s) for a, b, s in ent]
    for a, b, s in sorted(ent, key=lambda x: -len(x[0])):
        if a in ("PROBATUX",):
            t = re.sub(r"\bprobatux\b", b, t, flags=re.I)
        elif siglas or s != "tecnica":
            t = re.sub(r"(?<![\w/])" + re.escape(a) + r"(?![\w])", b, t)
    t = re.sub(r"\bart(?:igos?|s?\.?)\s*(\d+)º?", lambda m: "artigo " + _ordinal(int(m.group(1))) if int(m.group(1)) <= 9 else "artigo " + _card(int(m.group(1))), t, flags=re.I)
    t = re.sub(r"§\s*(\d+)º?", lambda m: "parágrafo " + _ordinal(int(m.group(1))), t)
    t = re.sub(r"\binc(?:iso|\.)\s+([IVXLCDM]+)\b", lambda m: "inciso " + _card(romano(m.group(1))), t)
    t = re.sub(r"\b[Ll]ei\s+n?º?\s*(\d{1,2})\.(\d{3})/(\d{4})", lambda m: "Lei " + _card(int(m.group(1) + m.group(2))) + " de " + _card(int(m.group(3))), t)
    t = re.sub(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b", lambda m: _card(int(m.group(1))) + " de " + MESES[int(m.group(2)) - 1] + " de " + _card(int(m.group(3))) if 1 <= int(m.group(2)) <= 12 else m.group(0), t)
    t = re.sub(r"\b(\d{1,2})h(\d{2})?\b", lambda m: _hora(int(m.group(1)), int(m.group(2) or 0)), t)
    t = re.sub(r"R\$\s*(\d{1,3}(?:\.\d{3})*|\d+),(\d{2})", lambda m: _card(int(m.group(1).replace(".", ""))) + " reais" + (" e " + _card(int(m.group(2))) + " centavos" if m.group(2) != "00" else ""), t)
    t = re.sub(r"R\$\s*(\d{1,3}(?:\.\d{3})*|\d+)", lambda m: _card(int(m.group(1).replace(".", ""))) + " reais", t)
    t = re.sub(r"(\d+)\s*%", lambda m: _card(int(m.group(1))) + " por cento", t)
    t = re.sub(r"\b(\d{1,4})\b", lambda m: _card(int(m.group(1))), t)
    return re.sub(r"[ \t]+", " ", t).strip()

def ssml(fala):
    """Camada SSML (Azure e compatíveis): envolve a fala preparada. Fonemas IPA podem ser acrescentados por entrada."""
    from xml.sax.saxutils import escape
    return '<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="pt-BR">' + escape(fala) + "</speak>"


def ssml_voz(fala, voz, lang="pt-BR", ritmo=None):
    """SSML completo para Azure: escolhe a voz e (opcional) o ritmo. A contagem de cobrança do Azure é pelos caracteres do texto."""
    from xml.sax.saxutils import escape
    corpo = escape(fala)
    if ritmo:
        corpo = f'<prosody rate="{ritmo}">{corpo}</prosody>'
    return ('<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="%s">'
            '<voice name="%s">%s</voice></speak>') % (lang, voz, corpo)
