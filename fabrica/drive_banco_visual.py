"""Banco Visual Permanente: traz lotes da pasta do Drive e roda a importação incremental (somente LEITURA no Drive).
Pasta-mãe (id em DRIVE_BANCO_VISUAL_ID): uma subpasta por lote ('Lote 01 — ...'), cada uma com as imagens e o manifesto (CSV/JSON ou Planilha Google).
Lote novo = nova subpasta; nenhuma linha de código muda. Originais NÃO são copiados para o repositório (só o catálogo)."""
import os, sys, json, tempfile, shutil
from . import drive_entrada as d, banco_visual as bv
from urllib.parse import quote

def baixar_lote(pasta_id, destino):
    for f in d.listar(pasta_id):
        n, mt = f["name"], f.get("mimeType", "")
        if mt == "application/vnd.google-apps.folder": continue
        if mt == "application/vnd.google-apps.spreadsheet":   # manifesto em Planilha Google -> CSV
            open(os.path.join(destino, "manifesto.csv"), "wb").write(d._req(f"{d.API}files/{f['id']}/export?mimeType={quote('text/csv')}", bruto=True)); continue
        if not n.lower().endswith(d.EXT + (".csv", ".json")): continue
        open(os.path.join(destino, n), "wb").write(d._req(f"{d.API}files/{f['id']}?alt=media&supportsAllDrives=true", bruto=True))

def rodada(raiz_id, estado="pendente", so_lote=None, r2=None):
    rels = []
    for sub in d.listar(raiz_id):
        if sub.get("mimeType") != "application/vnd.google-apps.folder": continue
        n = bv.lote_de(sub["name"])
        if not n or (so_lote and n != so_lote): continue
        tmp = os.path.join(tempfile.mkdtemp(prefix="bv-"), sub["name"].replace("/", "-")); os.makedirs(tmp)
        try:
            baixar_lote(sub["id"], tmp)
            rels.append(bv.processar_lote(tmp, estado_padrao=estado, r2=r2))
        except FileNotFoundError as e: rels.append({"lote": n, "erro": str(e)})
        finally: shutil.rmtree(os.path.dirname(tmp), ignore_errors=True)
    return rels

if __name__ == "__main__":
    from .armazenamento import R2
    r = rodada(os.environ["DRIVE_BANCO_VISUAL_ID"], os.environ.get("BV_ESTADO", "pendente"), os.environ.get("BV_LOTE") or None, R2.do_ambiente())
    print(json.dumps([x.get("resumo") or x for x in r], ensure_ascii=False, indent=1))
