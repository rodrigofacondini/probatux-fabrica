#!/usr/bin/env python3
"""Inventaria ZIPs do Drive (somente leitura) sem duplicá-los no Drive nem no repositório.
Baixa cada ZIP para o disco TEMPORÁRIO do executor, lê nomes/tamanhos/CRC/páginas e apaga o ZIP. Não grava conteúdo.
Uso: GOOGLE_ACCESS_TOKEN=... python3 scripts/inventariar_drive_zips.py "slug:fileId,slug:fileId" saida.json
Logs: só contagens (repositório público)."""
import json, os, sys, tempfile, urllib.request, urllib.error, importlib.util
spec = importlib.util.spec_from_file_location('inv', os.path.join(os.path.dirname(__file__), 'inventariar-zip.py'))
inv = importlib.util.module_from_spec(spec); spec.loader.exec_module(inv)

def baixar(file_id, destino, token):
    req = urllib.request.Request(f'https://www.googleapis.com/drive/v3/files/{file_id}?alt=media&supportsAllDrives=true', headers={'Authorization': 'Bearer ' + token})
    with urllib.request.urlopen(req, timeout=300) as r, open(destino, 'wb') as f:
        while True:
            b = r.read(1 << 20)
            if not b: break
            f.write(b)

def main():
    pares = [p.split(':', 1) for p in sys.argv[1].split(',') if ':' in p]
    token = os.environ['GOOGLE_ACCESS_TOKEN']; saida = {}; ok = sem_acesso = 0
    for slug, fid in pares:
        with tempfile.TemporaryDirectory() as d:
            z = os.path.join(d, 'k.zip')
            try:
                baixar(fid, z, token)
                saida[slug] = inv.inventariar(slug, z); saida[slug]['kit_drive_id'] = fid; ok += 1
            except urllib.error.HTTPError as e:
                saida[slug] = {'slug': slug, 'lido': False, 'motivo': f'http_{e.code}', 'kit_drive_id': fid}; sem_acesso += 1
    json.dump(saida, open(sys.argv[2], 'w'), ensure_ascii=False, indent=1)
    print(json.dumps({'lidos': ok, 'sem_acesso': sem_acesso}))

if __name__ == '__main__':
    main()
