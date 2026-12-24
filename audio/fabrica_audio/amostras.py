"""Gera as amostras do benchmark às cegas com motores em nuvem (Azure F0, Gemini) com trava de franquia.
Uso (GitHub Actions): python -m fabrica_audio.amostras --motor azure|gemini --saida saida/ --estado estado/franquias.sqlite
Chaves apenas por variáveis de ambiente. Para ao primeiro limite interno ou 429; nunca tenta plano pago."""
import argparse, json, os, sys
from . import benchmark, motores
from .multimotor import Franquias, Guardado, LimiteInterno

def main(a=None):
    ap = argparse.ArgumentParser("amostras")
    ap.add_argument("--motor", required=True, choices=["azure", "gemini"])
    ap.add_argument("--saida", required=True)
    ap.add_argument("--estado", required=True)
    ap.add_argument("--dados", default="audio/dados")
    ap.add_argument("--rotulo", default=None)
    x = ap.parse_args(a)
    cfg = json.load(open(os.path.join(x.dados, "motores_franquias.json")))
    os.makedirs(os.path.dirname(x.estado) or ".", exist_ok=True)
    fr = Franquias(x.estado, cfg)
    if x.motor == "azure":
        m, chave, rot = motores.Azure(), "azure-f0", "azure-f0"
        vozes = {"A": "A", "B": "B"}
    else:
        m = motores.Gemini("gemini-3.8-flash-tts", {"A": "Kore", "B": "Puck"}, estilo="Diga em português do Brasil, em tom de professor claro e natural, ritmo calmo:")
        chave, rot, vozes = "gemini-3.8-flash-tts", "gemini-3.8-flash", {"A": "A", "B": "B"}
    g = Guardado(m, fr, chave)
    try:
        res = benchmark.gerar(g, vozes, x.saida, x.rotulo or rot)
        parou = None
    except (LimiteInterno, RuntimeError) as e:
        res, parou = {}, str(e)
        print("PARADO:", parou)
    json.dump({"resultado": res, "parou": parou, "franquias": fr.estado()}, open(os.path.join(x.saida, "relatorio.json"), "w"), indent=1, ensure_ascii=False)
    print(json.dumps(fr.estado(), ensure_ascii=False))
    return 0 if not parou else 2

if __name__ == "__main__":
    sys.exit(main())
