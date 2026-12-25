#!/usr/bin/env python3
"""Sincroniza as pastas de ENTRADA do Drive (somente leitura) para entrada/<categoria>/ do motor do CMS.
Autenticação: GOOGLE_ACCESS_TOKEN (token de curta duração emitido pelo Workload Identity Federation no Actions; nenhuma chave permanente).
Só baixa *.cms.json e as mídias que eles referenciam (nada mais sai do Drive). Incremental por md5. Nunca apaga nada no Drive.
Uso: sync_drive.py --pastas pastas-drive.json --saida entrada [--cache estado/sync-cache.json]"""
import json, os, sys, argparse, hashlib, urllib.request, urllib.parse
BASE = os.environ.get('DRIVE_API_BASE', 'https://www.googleapis.com/drive/v3')
def req(url, tok):
    r = urllib.request.Request(url, headers={'Authorization': 'Bearer ' + tok}); return urllib.request.urlopen(r, timeout=60).read()
def listar(pasta, tok, prof=0):
    out, pg = [], None
    while True:
        q = {'q': "'%s' in parents and trashed=false" % pasta, 'fields': 'nextPageToken,files(id,name,mimeType,md5Checksum,size)', 'pageSize': '1000', 'supportsAllDrives': 'true', 'includeItemsFromAllDrives': 'true'}
        if pg: q['pageToken'] = pg
        d = json.loads(req(BASE + '/files?' + urllib.parse.urlencode(q), tok)); out += d.get('files', []); pg = d.get('nextPageToken')
        if not pg: break
    return out
def sincronizar(pastas, saida, tok, cache_path=None):
    cache = json.load(open(cache_path)) if cache_path and os.path.exists(cache_path) else {}
    rel = {'baixados': [], 'inalterados': [], 'avisos': [], 'conflitos': []}; nomes = {}
    def varre(pasta_id, cat, prof):
        fs = listar(pasta_id, tok); por_nome = {f['name']: f for f in fs if f['mimeType'] != 'application/vnd.google-apps.folder'}
        for f in fs:
            if f['mimeType'] == 'application/vnd.google-apps.folder':
                if prof < 3: varre(f['id'], cat, prof + 1)
        for nome, f in sorted(por_nome.items()):
            if not nome.endswith('.cms.json'): continue
            if 'md5Checksum' not in f: rel['avisos'].append('ignorado (não é arquivo binário): ' + nome); continue
            dest = os.path.join(saida, cat); os.makedirs(dest, exist_ok=True)
            corpo = req('%s/files/%s?alt=media&supportsAllDrives=true' % (BASE, f['id']), tok)
            try: meta = json.loads(corpo)
            except Exception: rel['avisos'].append('JSON inválido: ' + nome); continue
            alvo = [(nome, f, corpo)]
            for tipo, mn in (meta.get('midia') or {}).items():
                m = por_nome.get(mn)
                if not m: rel['avisos'].append('%s: mídia %s não está na mesma pasta do Drive' % (nome, mn)); continue
                alvo.append((mn, m, None))
            for n, ff, c in alvo:
                k = os.path.join(cat, n)
                if k in nomes and nomes[k] != ff['id']: rel['conflitos'].append(k); continue
                nomes[k] = ff['id']; p = os.path.join(saida, k)
                if cache.get(ff['id']) == ff.get('md5Checksum') and os.path.exists(p): rel['inalterados'].append(k); continue
                if c is None: c = req('%s/files/%s?alt=media&supportsAllDrives=true' % (BASE, ff['id']), tok)
                if ff.get('md5Checksum') and hashlib.md5(c).hexdigest() != ff['md5Checksum']: rel['avisos'].append('md5 divergente: ' + n); continue
                open(p, 'wb').write(c); cache[ff['id']] = ff.get('md5Checksum'); rel['baixados'].append(k)
    for p in pastas: varre(p['id'], p['categoria'], 0)
    if cache_path: os.makedirs(os.path.dirname(cache_path) or '.', exist_ok=True); json.dump(cache, open(cache_path, 'w'))
    return rel
if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--pastas', required=True); ap.add_argument('--saida', required=True); ap.add_argument('--cache')
    a = ap.parse_args(); tok = os.environ.get('GOOGLE_ACCESS_TOKEN')
    if not tok: sys.exit('GOOGLE_ACCESS_TOKEN ausente (emitido pelo WIF no workflow)')
    r = sincronizar(json.load(open(a.pastas))['pastas'], a.saida, tok, a.cache); print(json.dumps({k: len(v) for k, v in r.items()}))
    if os.environ.get('CMS_LOG_DETALHE') == '1':   # repositório público: por padrão só contagens nos logs
        for av in r['avisos'] + r['conflitos']: print('AVISO', av, file=sys.stderr)
