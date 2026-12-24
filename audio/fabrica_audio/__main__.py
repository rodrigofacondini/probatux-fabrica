import argparse, json, os, sys
from .fila import Fila
from . import pipeline

def hom_nomes(d):
    return pipeline.carregar_homologacao(os.path.join(d, "homologacao.json")).get("motores", [])

def main(a=None):
    ap = argparse.ArgumentParser("fabrica_audio")
    sp = ap.add_subparsers(dest="cmd", required=True)
    e = sp.add_parser("enfileirar"); e.add_argument("pedido_json"); e.add_argument("--motor", required=True)
    r = sp.add_parser("rodar"); r.add_argument("--max", type=int, default=10); r.add_argument("--teste", action="store_true")
    sp.add_parser("status")
    ap.add_argument("--dados", default=os.environ.get("AUDIO_DADOS", "dados"))
    x = ap.parse_args(a)
    os.makedirs(x.dados, exist_ok=True)
    f = Fila(os.path.join(x.dados, "fila.sqlite"))
    if x.cmd == "status": print(json.dumps(f.contagem(), ensure_ascii=False)); return 0
    if x.cmd == "enfileirar":
        i, novo = f.enfileirar(json.load(open(x.pedido_json)), x.motor); print(i, "novo" if novo else "já existia"); return 0
    f.recuperar_travados(); f.reativar_aguardando(set(hom_nomes(x.dados)))
    from .motores import Fake
    motores = {"fake": Fake()}
    hom = pipeline.carregar_homologacao(os.path.join(x.dados, "homologacao.json"))
    for _ in range(x.max):
        j = f.proximo()
        if not j: break
        try:
            res = pipeline.produzir(j, motores, os.path.join(x.dados, "mp3"), hom, permitir_nao_homologado=x.teste)
            f.marcar(j["id"], res["estado"], erro=res.get("motivo"), saida=res.get("episodio"))
        except Exception as ex:
            f.falhou(j["id"], repr(ex))
    print(json.dumps(f.contagem(), ensure_ascii=False)); return 0

if __name__ == "__main__":
    sys.exit(main())
