"""Gera o estoque de áudios a partir de pedidos JSON, usando SOMENTE motor homologado para a linha (sem fallback),
com trava de franquia. Nada é publicado: publicavel=false e estado 'aguardando conferência humana'.
Uso: python -m fabrica_audio.estoque --entrada entrada/estoque-001 --saida ../saida/estoque --estado ../estado/franquias.sqlite --dados dados"""
import argparse, glob, hashlib, json, os, sys
from . import audio, motores, pipeline
from .multimotor import Franquias, Guardado, LimiteInterno, escolher

def main(a=None):
    ap = argparse.ArgumentParser("estoque")
    ap.add_argument("--entrada", required=True); ap.add_argument("--saida", required=True)
    ap.add_argument("--estado", required=True); ap.add_argument("--dados", default="dados")
    x = ap.parse_args(a)
    D = lambda n: json.load(open(os.path.join(x.dados, n)))
    perfis, hom, cfg = D("perfis_linhas.json"), D("homologacao_linhas.json"), D("motores_franquias.json")
    os.makedirs(x.saida, exist_ok=True); os.makedirs(os.path.dirname(x.estado) or ".", exist_ok=True)
    fr = Franquias(x.estado, cfg)
    relatorio = []
    for f in sorted(glob.glob(os.path.join(x.entrada, "*.json"))):
        ped = json.load(open(f)); chave = os.path.splitext(os.path.basename(f))[0]
        fim = os.path.join(x.saida, chave + ".episodio.json")
        if os.path.exists(fim):
            ep0 = json.load(open(fim)); mp3 = os.path.join(x.saida, ep0.get("arquivo", ""))
            if ep0.get("qc_automatico") == "quarentena" and os.path.exists(mp3):  # reavalia sem sintetizar (custo zero) com a regra atual de QC
                r = audio.qc(mp3, ep0["linha"], " ".join(t["texto"] for t in ped["roteiro"]))
                ep0.update({"qc_automatico": "aprovado" if r["ok"] else "quarentena", "falhas_qc": r["falhas"], "avisos_qc": r["avisos"]})
                json.dump(ep0, open(fim, "w"), ensure_ascii=False, indent=1)
                relatorio.append({"pedido": chave, "estado": ep0["qc_automatico"], "reavaliado": True, "falhas_qc": r["falhas"], "avisos_qc": r["avisos"]}); continue
            relatorio.append({"pedido": chave, "estado": "ja_existia"}); continue
        texto = " ".join(t["texto"] for t in ped["roteiro"])
        esc = escolher(ped["linha_chave"], perfis, hom, fr, texto, disponiveis={"azure-f0"})
        if not esc:
            relatorio.append({"pedido": chave, "estado": "aguardando_motor", "motivo": "nenhum motor homologado e com franquia para a linha"}); continue
        nome, papel = esc
        voz = hom[nome][ped["linha_chave"]]["voz"]
        try:
            m = Guardado(motores.Azure(vozes={"A": voz}), fr, nome)
            job = {"pedido": json.dumps(ped, ensure_ascii=False), "motor": nome, "chave": chave}
            res = pipeline.produzir(job, {nome: m}, x.saida, {"motores": [nome]})
        except (LimiteInterno, RuntimeError) as e:
            relatorio.append({"pedido": chave, "estado": "parado", "motivo": str(e)}); print("PARADO:", e); break
        ep = res["episodio"]; ep.update({"motor": nome, "voz": voz, "papel_motor": papel, "arquivo": os.path.basename(ep["arquivo"]),
              "estado_editorial": "aguardando_conferencia_humana", "qc_automatico": res["estado"], "falhas_qc": res["qc"]["falhas"], "origem_dados": ped.get("origem_dados")})
        json.dump(ep, open(fim, "w"), ensure_ascii=False, indent=1)
        relatorio.append({"pedido": chave, "estado": res["estado"], "duracao_s": ep["duracao_s"], "falhas_qc": res["qc"]["falhas"], "motor": nome, "voz": voz})
    json.dump({"relatorio": relatorio, "franquias": fr.estado()}, open(os.path.join(x.saida, "relatorio.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(relatorio, ensure_ascii=False, indent=1)); print(json.dumps(fr.estado()["azure-f0"]))
    return 0

if __name__ == "__main__":
    sys.exit(main())
