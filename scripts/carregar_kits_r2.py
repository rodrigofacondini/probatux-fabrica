#!/usr/bin/env python3
"""Carrega os PDFs dos ZIPs de kit (somente leitura no Drive) para o bucket PRIVADO de estado do R2, sob kits/<slug>/<chave>.pdf.
O ZIP original não é alterado nem duplicado no Drive; cada PDF é gravado uma vez (idempotente: pula o que já existe).
chave = sha1(slug + NUL + caminho no ZIP)[:20]: o nome do arquivo não aparece no R2 nem nos logs. Logs: só contagens.
Uso: GOOGLE_ACCESS_TOKEN=... R2_* =... python3 scripts/carregar_kits_r2.py "slug:idDrive,slug:idDrive" """
import os, sys, zipfile, hashlib, tempfile, urllib.request, urllib.error, importlib.util
raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sp = importlib.util.spec_from_file_location('r2', os.path.join(raiz, 'cms', 'r2_estado.py')); r2m = importlib.util.module_from_spec(sp); sp.loader.exec_module(r2m)

def chave(slug, caminho): return hashlib.sha1((slug + '\0' + caminho).encode('utf-8')).hexdigest()[:20]

def baixar(fid, destino, token):
    req = urllib.request.Request(f'https://www.googleapis.com/drive/v3/files/{fid}?alt=media&supportsAllDrives=true', headers={'Authorization': 'Bearer ' + token})
    with urllib.request.urlopen(req, timeout=300) as r, open(destino, 'wb') as f:
        while True:
            b = r.read(1 << 20)
            if not b: break
            f.write(b)

def existe(bucket, key):
    try: bucket._do('HEAD', key); return True
    except urllib.error.HTTPError as e:
        if e.code == 404: return False
        raise

def carregar(slug, caminho_zip, bucket):
    novos = existentes = 0
    with zipfile.ZipFile(caminho_zip) as z:
        for i in z.infolist():
            if i.is_dir() or not i.filename.lower().endswith('.pdf'): continue
            k = f'kits/{slug}/{chave(slug, i.filename)}.pdf'
            if existe(bucket, k): existentes += 1; continue
            bucket.por(k, z.read(i), 'application/pdf'); novos += 1
    return novos, existentes

def main():
    token = os.environ['GOOGLE_ACCESS_TOKEN']; bucket = r2m.R2(os.environ.get('R2_BUCKET_ESTADO', 'probatux-cms-estado'))
    tot_n = tot_e = sem = 0
    for par in sys.argv[1].split(','):
        slug, fid = par.split(':', 1)
        with tempfile.TemporaryDirectory() as d:
            z = os.path.join(d, 'k.zip')
            try: baixar(fid, z, token)
            except urllib.error.HTTPError as e: sem += 1; print(f'::warning::acesso negado ou ausente ({e.code}) para um kit'); continue
            n, e = carregar(slug, z, bucket); tot_n += n; tot_e += e
    print(f'::notice title=carga-kits::novos={tot_n} ja_existiam={tot_e} kits_sem_acesso={sem}')

if __name__ == '__main__':
    main()
