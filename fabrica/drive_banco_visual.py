"""Banco Visual Permanente: traz a árvore da pasta do Drive e roda a importação incremental (somente LEITURA no Drive).
Pasta-mãe (id em DRIVE_BANCO_VISUAL_ID): uma subpasta por lote ('01 — Economia…', 'Lote 07 — …'), com subpastas livres dentro (recursivo).
Usa as permissões que já existem (conta de serviço/WIF somente leitura): não cria pasta, não copia arquivo no Drive e não ativa compartilhamento.
Lote novo, arquivo novo ou manifesto novo = aparece sozinho na próxima rodada; nenhuma linha de código muda. Originais NÃO vão para o repositório."""
import os, re, sys, json, tempfile, shutil, hashlib, re
from urllib.parse import quote
from . import drive_entrada as d, banco_visual as bv

CAMPOS = "nextPageToken,files(id,name,mimeType,size,md5Checksum,sha256Checksum,modifiedTime)"


def listar_todos(pasta):
    """Lista COMPLETA (com paginação) de uma pasta."""
    itens, tok = [], None
    while True:
        q = quote(f"'{pasta}' in parents and trashed=false")
        url = f"{d.API}files?q={q}&fields={quote(CAMPOS)}&pageSize=200&supportsAllDrives=true&includeItemsFromAllDrives=true" + (f"&pageToken={quote(tok)}" if tok else "")
        r = d._req(url); itens += r.get("files", []); tok = r.get("nextPageToken")
        if not tok: return itens


def baixar_arvore(pasta_id, destino, inv):
    """Espelha a árvore (subpastas incluídas). Confere sha256/md5 do Drive com os bytes baixados. `inv` acumula o inventário."""
    os.makedirs(destino, exist_ok=True)
    for f in listar_todos(pasta_id):
        n, mt = f["name"].replace("/", "-"), f.get("mimeType", "")
        if mt == "application/vnd.google-apps.folder":
            baixar_arvore(f["id"], os.path.join(destino, n), inv); continue
        if mt == "application/vnd.google-apps.spreadsheet":   # manifesto em Planilha Google -> CSV
            open(os.path.join(destino, n + ".csv"), "wb").write(d._req(f"{d.API}files/{f['id']}/export?mimeType={quote('text/csv')}", bruto=True)); continue
        ehimg = n.lower().endswith(d.EXT)
        if not (ehimg or n.lower().endswith((".json", ".csv", ".txt"))): continue
        dados = d._req(f"{d.API}files/{f['id']}?alt=media&supportsAllDrives=true", bruto=True)
        if ehimg:
            ok = None
            if f.get("sha256Checksum"): ok = hashlib.sha256(dados).hexdigest() == f["sha256Checksum"]
            elif f.get("md5Checksum"): ok = hashlib.md5(dados).hexdigest() == f["md5Checksum"]
            inv.append({"arquivo": n, "drive_id": f["id"], "bytes": len(dados), "conferido_no_drive": ok})
            if ok is False: inv[-1]["erro"] = "bytes baixados não conferem com o checksum do Drive; arquivo descartado"; continue
        open(os.path.join(destino, n), "wb").write(dados)


def _pasta_lote(tmp, n):
    for d in sorted(os.listdir(tmp)):
        if bv.lote_de(d) == n: return os.path.join(tmp, d)
    return tmp


def rodada(raiz_id, estado="pendente", so_lote=None, r2=None):
    rels = []
    so_lote = bv.lote_de(so_lote) if so_lote else None          # '3', '03' e 'Lote 3' valem o mesmo lote
    for sub in listar_todos(raiz_id):
        if sub.get("mimeType") != "application/vnd.google-apps.folder": continue
        n = bv.lote_de(sub["name"])
        if not n or (so_lote and n != so_lote): continue
        tmp = tempfile.mkdtemp(prefix="bv-"); inv = []
        try:
            baixar_arvore(sub["id"], os.path.join(tmp, sub["name"].replace("/", "-")), inv)
            for rel in bv.processar_acervo(tmp, estado_padrao=estado, r2=r2, so_lote=n):
                rel["inventario_drive"] = {"arquivos_de_imagem_encontrados": len(inv), "bytes_originais": sum(i["bytes"] for i in inv),
                                           "divergentes_do_checksum": [i for i in inv if i.get("erro")]}
                rels.append(rel)
                json.dump(rel, open(os.path.join("midia/banco-visual/relatorios", f"lote-{n}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)   # guarda o inventário do Drive junto do relatório do lote
                sem = rel.get("arquivos_sem_manifesto") or []
                if sem:       # nomes genéricos sem manifesto: folhas de contato para identificação semântica (ver fabrica/folha_de_contato.py)
                    from .folha_de_contato import folhas
                    try: folhas(sem, _pasta_lote(tmp, n), f"midia/banco-visual/folhas/lote-{n}")
                    except Exception as e: rel.setdefault("avisos", []).append(f"folha de contato: {e}")
        finally: shutil.rmtree(tmp, ignore_errors=True)
    return rels


def consolidar(rels):
    """Números do relatório final da ordem A05-R1."""
    soma = lambda k: sum(len(r.get(k, [])) for r in rels)
    return {"lotes": len(rels), "imagens_encontradas": sum(r["inventario_drive"]["arquivos_de_imagem_encontrados"] for r in rels if "inventario_drive" in r),
            "importadas_agora": soma("importadas"), "importadas_total": soma("importadas") + soma("ja_importadas"), "ja_importadas": soma("ja_importadas"), "duplicadas": soma("duplicadas"), "excecoes": soma("excecoes"),
            "integridade": soma("integridade"), "invalidas": soma("invalidas"), "ausentes": [a for r in rels for a in r.get("ausentes", [])],
            "arquivos_sem_manifesto": soma("arquivos_sem_manifesto"), "bytes_originais_no_drive": sum(r["inventario_drive"]["bytes_originais"] for r in rels if "inventario_drive" in r)}


def consolidado_do_disco(pasta="midia/banco-visual/relatorios"):
    """Relatórios de TODOS os lotes já processados (uma rodada de um lote só não apaga o consolidado dos outros)."""
    out = []
    for f in sorted(os.listdir(pasta)):
        if re.match(r"^lote-\d+\.json$", f):
            r = json.load(open(os.path.join(pasta, f), encoding="utf-8"))
            r.setdefault("inventario_drive", {"arquivos_de_imagem_encontrados": r.get("arquivos_na_pasta", 0), "bytes_originais": 0})
            out.append(r)
    return out


if __name__ == "__main__":
    from .armazenamento import R2
    modo = os.environ.get("BV_MODO", "homologacao")          # homologacao = catálogo e variantes, SEM enviar ao R2; producao = envia (exige autorização)
    r2 = R2.do_ambiente() if modo == "producao" else None
    estado = os.environ.get("BV_ESTADO") or ("aprovada" if modo == "homologacao" else "pendente")
    r = rodada(os.environ["DRIVE_BANCO_VISUAL_ID"], estado, os.environ.get("BV_LOTE") or None, r2)
    if not r: raise SystemExit("nenhum lote processado (confira o campo lote); consolidado mantido")
    r = consolidado_do_disco(); resumo = consolidar(r); os.makedirs("midia/banco-visual/relatorios", exist_ok=True)
    json.dump(resumo, open("midia/banco-visual/relatorios/consolidado.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(resumo, ensure_ascii=False, indent=1))
