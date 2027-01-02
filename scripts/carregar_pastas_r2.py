#!/usr/bin/env python3
"""Carrega PDFs de kits que estão como ARQUIVOS/PASTAS no Drive (somente leitura) para o bucket PRIVADO de estado do R2,
sob kits/<slug>/<chave>.pdf, com chave = sha1(slug + NUL + 'drive:' + idDoArquivo)[:20]. Nada é copiado no Drive nem regenerado.
Entradas: "slug:pasta:ID" (varre subpastas) ou "slug:arquivo:ID". Planilha XLSX só entra por "arquivo" explícito (guardada sem conversão, .xlsx; recusada se o pacote estiver corrompido ou tiver macro, vínculo externo ou conexão). Idempotente (com ":substitui:<idAntigo>" a planilha nova sobrescreve o objeto da chave antiga). Logs: só contagens; inventário (nomes, ids, páginas, sha256) em JSON cifrado.
Uso: GOOGLE_ACCESS_TOKEN=... R2_*=... python3 scripts/carregar_pastas_r2.py "slug:pasta:ID,..." saida.json"""
import os, sys, json, re, hashlib, io, zipfile, urllib.request, urllib.error, urllib.parse, importlib.util
raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sp = importlib.util.spec_from_file_location('r2', os.path.join(raiz, 'cms', 'r2_estado.py')); r2m = importlib.util.module_from_spec(sp); sp.loader.exec_module(r2m)
try:
    from pypdf import PdfReader
except Exception:
    PdfReader = None
API = 'https://www.googleapis.com/drive/v3/files'
def chave(slug, fid): return hashlib.sha1((slug + '\0drive:' + fid).encode('utf-8')).hexdigest()[:20]
def get(url, token, raw=False):
    req = urllib.request.Request(url, headers={'Authorization': 'Bearer ' + token})
    with urllib.request.urlopen(req, timeout=300) as r: b = r.read()
    return b if raw else json.loads(b)
def meta(fid, token):
    return get(f'{API}/{fid}?supportsAllDrives=true&fields=id,name,mimeType,size', token)
def filhos(pasta, token):
    tok = None
    while True:
        q = urllib.parse.quote(f"'{pasta}' in parents and trashed=false")
        u = f'{API}?q={q}&pageSize=200&supportsAllDrives=true&includeItemsFromAllDrives=true&fields=nextPageToken,files(id,name,mimeType,size)' + (f'&pageToken={tok}' if tok else '')
        d = get(u, token)
        for f in d.get('files', []): yield f
        tok = d.get('nextPageToken')
        if not tok: break
def varrer(pasta, token, prefixo=''):
    for f in filhos(pasta, token):
        if f['mimeType'] == 'application/vnd.google-apps.folder': yield from varrer(f['id'], token, prefixo + f['name'] + '/')
        else: f['pasta'] = prefixo; yield f
XLSX = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
def xlsx_ok(dados):
    # Integridade do pacote e ausência de macro, vínculo externo, conexão de dados ou objeto embutido (o conteúdo original não é alterado).
    try:
        z = zipfile.ZipFile(io.BytesIO(dados))
        if z.testzip() is not None: return False
        return not any(re.search(r'vbaProject|externalLinks/|connections\.xml|embeddings/|activeX/', n) for n in z.namelist())
    except Exception: return False
def existe(bucket, key):
    try: bucket._do('HEAD', key); return True
    except urllib.error.HTTPError as e:
        if e.code == 404: return False
        raise
def main():
    token = os.environ['GOOGLE_ACCESS_TOKEN']; bucket = r2m.R2(os.environ.get('R2_BUCKET_ESTADO', 'probatux-cms-estado'))
    inv = []; novos = exist = sem = nao_pdf = erro = 0
    for par in sys.argv[1].split(','):
        slug, tipo, fid = par.split(':', 2)
        fid, _, subs = fid.partition(':substitui:')  # só XLSX por arquivo: grava a versão nova SOBRE a chave do arquivo antigo (sem objeto duplicado)
        try: arquivos = list(varrer(fid, token)) if tipo == 'pasta' else [dict(meta(fid, token), pasta='')]
        except urllib.error.HTTPError as e:
            sem += 1; inv.append({'slug': slug, 'alvo': fid, 'sem_acesso': e.code}); continue
        for f in arquivos:
            reg = {'slug': slug, 'id': f['id'], 'nome': f['name'], 'pasta': f['pasta'], 'mime': f['mimeType'], 'bytes': int(f.get('size') or 0)}
            if f['mimeType'] == XLSX and tipo == 'arquivo':
                k = f"kits/{slug}/{chave(slug, subs or f['id'])}.xlsx"; reg['chave'] = chave(slug, subs or f['id'])
                try: dados = get(f"{API}/{f['id']}?alt=media&supportsAllDrives=true", token, raw=True)
                except urllib.error.HTTPError as e: erro += 1; reg['erro'] = e.code; inv.append(reg); continue
                reg['sha256'] = hashlib.sha256(dados).hexdigest(); reg['bytes'] = len(dados); reg['xlsx_ok'] = xlsx_ok(dados)
                if not reg['xlsx_ok']: erro += 1
                elif existe(bucket, k) and not subs: exist += 1
                else: bucket.por(k, dados, XLSX); novos += 1
                inv.append(reg); continue
            if f['mimeType'] != 'application/pdf': nao_pdf += 1; inv.append(reg); continue
            k = f"kits/{slug}/{chave(slug, f['id'])}.pdf"; reg['chave'] = chave(slug, f['id'])
            try:
                dados = get(f"{API}/{f['id']}?alt=media&supportsAllDrives=true", token, raw=True)
            except urllib.error.HTTPError as e:
                erro += 1; reg['erro'] = e.code; inv.append(reg); continue
            reg['sha256'] = hashlib.sha256(dados).hexdigest(); reg['bytes'] = len(dados)
            if PdfReader:
                try:
                    lt = PdfReader(io.BytesIO(dados)); reg['paginas'] = len(lt.pages)
                    txt = '\n'.join((p.extract_text() or '') for p in lt.pages)
                    reg['caracteres'] = len(txt.strip())
                    reg['unidades'] = [l.strip()[:110] for l in txt.split('\n') if re.match(r'^(unidade|[A-Za-z]{2,5}-\d{2}\s*[—–-])', l.strip(), re.I)][:80]
                except Exception: reg['pdf_ok'] = False
            if existe(bucket, k): exist += 1
            else: bucket.por(k, dados, 'application/pdf'); novos += 1
            inv.append(reg)
    json.dump(inv, open(sys.argv[2], 'w'), ensure_ascii=False)
    print(f'::notice title=carga-pastas::novos={novos} ja_existiam={exist} alvos_sem_acesso={sem} nao_pdf={nao_pdf} erros={erro}')
if __name__ == '__main__': main()
