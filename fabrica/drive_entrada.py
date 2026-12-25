"""Drive -> repositório, sem chave permanente (VISUAL-004 fase 2).
O Actions se autentica no Google por Workload Identity Federation (token OIDC de curta duração) e chega aqui com GOOGLE_ACCESS_TOKEN.
Pastas no Drive (ids em variáveis do Actions, não segredos):
  DRIVE_ENTRADA_ID    = fundador solta aqui   -> ficha 'pendente' (revisão antes de publicar)
  DRIVE_APROVADAS_ID  = fundador solta aqui   -> ficha 'aprovada' (autoriza publicar)
  DRIVE_PROCESSADAS_ID= OPCIONAL (exige permissão de edição). Sem ela: acesso SOMENTE LEITURA, nada é movido nem apagado
Nome do arquivo: FV4_<tema>_<NN>.<ext> (o mesmo da fila de prompts). Tema vem do nome; sem tema reconhecido = fica na pasta e entra no relatório."""
import os, json, re, urllib.request, urllib.parse
API = "https://www.googleapis.com/drive/v3/"
EXT = (".jpg", ".jpeg", ".png", ".webp")

def _req(url, metodo="GET", dados=None, bruto=False):
    r = urllib.request.Request(url, method=metodo, data=dados, headers={"Authorization": "Bearer " + os.environ["GOOGLE_ACCESS_TOKEN"], "Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=60) as f: b = f.read()
    return b if bruto else (json.loads(b) if b else {})

def listar(pasta):
    q = urllib.parse.quote(f"'{pasta}' in parents and trashed=false")
    return _req(f"{API}files?q={q}&fields=files(id,name,mimeType,size,md5Checksum)&pageSize=200&supportsAllDrives=true&includeItemsFromAllDrives=true").get("files", [])

def tema_do_nome(nome):
    m = re.match(r"FV4_([a-z0-9-]+)_\d+", nome); return m.group(1) if m else None

def ficha(nome, aprovada):
    t = tema_do_nome(nome)
    return dict(tema=t, finalidade="biblioteca_tematica", origem="fundador (Gemini) via Drive", licenca="autorizada_fundador",
                ilustrativa=True, estado="aprovada" if aprovada else "pendente", descricao=nome)

def mover(fid, de, para):
    _req(f"{API}files/{fid}?addParents={para}&removeParents={de}&supportsAllDrives=true", "PATCH", b"{}")

def rodada(destino="midia/entrada"):
    os.makedirs(destino, exist_ok=True); rel = {"copiadas": [], "ignoradas": []}
    pr = os.environ.get("DRIVE_PROCESSADAS_ID")  # opcional: sem ela a leitura é só-leitura e a deduplicação é pelo nome já existente em midia/entrada
    for var, aprov in (("DRIVE_ENTRADA_ID", False), ("DRIVE_APROVADAS_ID", True)):
        pasta = os.environ.get(var)
        if not pasta: continue
        for f in listar(pasta):
            n = f["name"]
            if not n.lower().endswith(EXT) or not tema_do_nome(n): rel["ignoradas"].append(n); continue
            if os.path.exists(os.path.join(destino, n)): rel["ignoradas"].append(n + " (já existe: não sobrescreve)"); continue
            open(os.path.join(destino, n), "wb").write(_req(f"{API}files/{f['id']}?alt=media&supportsAllDrives=true", bruto=True))
            json.dump(ficha(n, aprov), open(os.path.join(destino, n + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            (mover(f["id"], pasta, pr) if pr else None); rel["copiadas"].append(n)
    print(json.dumps(rel, ensure_ascii=False, indent=1)); return rel
if __name__ == "__main__": rodada()
