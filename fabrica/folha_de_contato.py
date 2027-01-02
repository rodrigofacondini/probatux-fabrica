"""Folha de contato dos arquivos SEM manifesto (nomes genéricos, ex.: 'Imagem ChatGPT …png'): uma imagem com miniaturas numeradas + sha256 curto,
para identificar o assunto de cada arquivo olhando poucas folhas em vez de dezenas de imagens.
Uso:  python3 -m fabrica.folha_de_contato midia/banco-visual/relatorios/lote-03.json <pasta_do_lote> [--saida folhas/] [--por-folha 12]
Depois de identificar, grave um manifesto complementar em midia/banco-visual/complementos/lote-03-identificacao.json (mesmo formato dos manifestos:
{"registros": [{"identificador": "BV-SOC-016", "sha256": "...", "assunto_principal": "...", "legenda": "...", "texto_alternativo": "...", "origem": "Imagem ilustrativa gerada por IA", "status": "DEPOSITADO"}]})
e rode a importação de novo: só esses arquivos entram (o resto é idempotente)."""
import os, sys, json, argparse
from PIL import Image, ImageDraw


def folhas(itens, pasta, saida, por_folha=12, largura=420):
    os.makedirs(saida, exist_ok=True); cols = 4; altura = int(largura * 9 / 16); rot = 34; feitas = []
    for k in range(0, len(itens), por_folha):
        lote = itens[k:k + por_folha]; linhas = (len(lote) + cols - 1) // cols
        fo = Image.new("RGB", (cols * largura, linhas * (altura + rot)), (24, 28, 40)); d = ImageDraw.Draw(fo)
        for i, it in enumerate(lote):
            x, y = (i % cols) * largura, (i // cols) * (altura + rot)
            try: im = Image.open(os.path.join(pasta, it["arquivo"])).convert("RGB"); im.thumbnail((largura - 6, altura)); fo.paste(im, (x + 3, y))
            except Exception: d.text((x + 8, y + 8), "ilegível", fill=(255, 120, 120))
            d.text((x + 6, y + altura + 4), f"#{k + i + 1}  {os.path.basename(it['arquivo'])[-12:-4]}  {it.get('bytes', 0) // 1000} KB" + ("  DUP " + it['duplicata_de'] if it.get('duplicata_de') else ""), fill=(235, 235, 235))
        caminho = os.path.join(saida, f"folha-{k // por_folha + 1:02d}.jpg"); fo.save(caminho, quality=72); feitas.append(caminho)
    return feitas


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("relatorio"); ap.add_argument("pasta"); ap.add_argument("--saida", default="midia/banco-visual/folhas"); ap.add_argument("--por-folha", type=int, default=12)
    a = ap.parse_args(); rel = json.load(open(a.relatorio, encoding="utf-8"))
    print("\n".join(folhas(rel["arquivos_sem_manifesto"], a.pasta, a.saida, a.por_folha)))
