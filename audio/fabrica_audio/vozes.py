"""Amostras curtas de vozes candidatas por linha (Azure F0), para escolha do fundador. Texto autoral de teste.
Chaves só por ambiente. Passa pela trava de franquia. Nenhuma voz é homologada por este script."""
import json, os, sys, tempfile, urllib.request
from . import audio, motores, pron
from .multimotor import Franquias, Guardado, LimiteInterno

PREF_F = ["Francisca", "Thalita", "Brenda", "Elza", "Giovanna", "Leila", "Leticia", "Manuela", "Yara", "Valerie"]
PREF_M = ["Antonio", "Donato", "Fabio", "Humberto", "Julio", "Nicolau"]

TEXTOS = {
 "aula": "Vamos revisar um ponto que cai muito em prova. O inciso segundo do artigo quinto diz que ninguém será obrigado a fazer ou deixar de fazer alguma coisa senão em virtude de lei. Para o cidadão, vale o que a lei não proíbe. Para a administração pública, só vale o que a lei autoriza. Guarde essa diferença.",
 "noticiario": "Atenção, concurseiro. A Probatux informa: o edital de teste desta amostra prevê prova objetiva e redação, com inscrições abertas até o dia vinte e dois de dezembro. Confira sempre o edital oficial da banca, como Cebraspe, Vunesp ou FGV, antes de se inscrever.",
 "lei_seca": "Artigo quinto, inciso sessenta e três, da Constituição Federal: o preso será informado de seus direitos, entre os quais o de permanecer calado, sendo-lhe assegurada a assistência da família e de advogado.",
}
DIALOGO = [("A", "Hoje o assunto é presunção de inocência. O que diz a Constituição?"),
           ("B", "O artigo quinto, inciso cinquenta e sete, diz que ninguém será considerado culpado até o trânsito em julgado de sentença penal condenatória."),
           ("A", "Então o réu pode ser preso antes?"),
           ("B", "Pode, mas por prisão cautelar, que exige fundamentação. Não é antecipação de pena.")]

def lista_vozes():
    url = f"https://{os.environ['AZURE_SPEECH_REGION']}.tts.speech.microsoft.com/cognitiveservices/voices/list"
    req = urllib.request.Request(url, headers={"Ocp-Apim-Subscription-Key": os.environ["AZURE_SPEECH_KEY"]})
    with urllib.request.urlopen(req, timeout=60) as r:
        v = json.load(r)
    return sorted(x["ShortName"] for x in v if x.get("Locale") == "pt-BR" and "Neural" in x["ShortName"] and "Dragon" not in x["ShortName"] and "Multilingual" not in x["ShortName"])

def escolher(disp, prefs, n):
    out = []
    for p in prefs:
        for d in disp:
            if d.startswith(f"pt-BR-{p}Neural") and d not in out:
                out.append(d)
    return out[:n]

def _fala(g, turnos, vozes, rotulo, pasta):
    with tempfile.TemporaryDirectory() as tmp:
        segs = []
        for i, (loc, txt) in enumerate(turnos):
            p = os.path.join(tmp, f"{i}.wav"); g.sintetizar(pron.preparar_fala(txt), vozes[loc], p); segs.append(p)
        bruto = os.path.join(tmp, "b.wav"); audio.montar(segs, bruto)
        mp3 = os.path.join(pasta, rotulo + ".mp3")
        audio.normalizar(bruto, mp3, {"album": "Amostras de voz Probatux", "comment": "Voz gerada por inteligência artificial"})
    return mp3

def main(saida, estado, dados):
    cfg = json.load(open(os.path.join(dados, "motores_franquias.json")))
    os.makedirs(saida, exist_ok=True)
    g = Guardado(motores.Azure(), Franquias(estado, cfg), "azure-f0")
    disp = lista_vozes()
    f, m = escolher(disp, PREF_F, 5), escolher(disp, PREF_M, 4)
    mono = (f[:2] + m[:2])[:4]
    chave = {"disponiveis_pt_BR": disp, "monologo": {}, "dialogo": {}}
    try:
        for linha, rot in (("aula", "Aula e Bizu"), ("noticiario", "Noticiário e Radar"), ("lei_seca", "Lei seca")):
            for i, v in enumerate(mono, 1):
                _fala(g, [("A", TEXTOS[linha])], {"A": v}, f"{rot} - Voz {i}", saida)
                chave["monologo"][f"{rot} - Voz {i}"] = v
        pares = list(zip(f[:3], (m + m)[:3]))
        for i, (a, b) in enumerate(pares, 1):
            _fala(g, DIALOGO, {"A": a, "B": b}, f"Podcast em dupla - Opção {i}", saida)
            chave["dialogo"][f"Podcast em dupla - Opção {i}"] = [a, b]
        parou = None
    except (LimiteInterno, RuntimeError) as e:
        parou = str(e); print("PARADO:", parou)
    chave["parou"] = parou
    json.dump(chave, open(os.path.join(saida, "chave.json"), "w"), ensure_ascii=False, indent=1)
    return 0 if not parou else 2

if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2], sys.argv[3]))
