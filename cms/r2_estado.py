#!/usr/bin/env python3
"""Cloudflare R2 (API S3) para o CMS — sem dependências. Dois buckets:
  R2_BUCKET_PUBLICO  : catálogos e mídias públicas, prefixo cms/   (servido ao site)
  R2_BUCKET_ESTADO   : ledger/versões/histórico (PRIVADO, nunca público)
Nunca sobe privado/ nem quarentena/. Nunca apaga objeto. Uso: r2_estado.py baixar <dir_estado> | subir <saida>
Env: R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY, R2_BUCKET_PUBLICO, R2_BUCKET_ESTADO, (R2_ENDPOINT só em teste)"""
import os, sys, hmac, hashlib, datetime, urllib.request, urllib.parse, urllib.error, mimetypes, re, xml.etree.ElementTree as ET
def _h(k, m): return hmac.new(k, m.encode(), hashlib.sha256).digest()
def assinar(metodo, url, corpo, ak, sk, regiao='auto', agora=None, ctype=None):
    u = urllib.parse.urlparse(url); t = agora or datetime.datetime.now(datetime.timezone.utc); amz = t.strftime('%Y%m%dT%H%M%SZ'); dia = t.strftime('%Y%m%d')
    ph = hashlib.sha256(corpo).hexdigest(); hd = {'host': u.netloc, 'x-amz-content-sha256': ph, 'x-amz-date': amz}
    if ctype: hd['content-type'] = ctype
    ks = sorted(hd); ch = ''.join('%s:%s\n' % (k, hd[k]) for k in ks); sh = ';'.join(ks)
    q = '&'.join('%s=%s' % (urllib.parse.quote(k, safe='-_.~'), urllib.parse.quote(v, safe='-_.~')) for k, v in sorted(urllib.parse.parse_qsl(u.query, keep_blank_values=True)))
    cr = '\n'.join([metodo, urllib.parse.quote(urllib.parse.unquote(u.path), safe='/-_.~'), q, ch, sh, ph])
    esc = '%s/%s/s3/aws4_request' % (dia, regiao); sts = '\n'.join(['AWS4-HMAC-SHA256', amz, esc, hashlib.sha256(cr.encode()).hexdigest()])
    k = _h(_h(_h(_h(('AWS4' + sk).encode(), dia), regiao), 's3'), 'aws4_request'); sig = hmac.new(k, sts.encode(), hashlib.sha256).hexdigest()
    hd['Authorization'] = 'AWS4-HMAC-SHA256 Credential=%s/%s, SignedHeaders=%s, Signature=%s' % (ak, esc, sh, sig)
    hd.pop('host'); return hd, cr
class R2:
    def __init__(self, bucket, env=os.environ):
        self.b = bucket; self.ak = env['R2_ACCESS_KEY_ID']; self.sk = env['R2_SECRET_ACCESS_KEY']
        self.ep = env.get('R2_ENDPOINT') or 'https://%s.r2.cloudflarestorage.com' % env['R2_ACCOUNT_ID']
    def _u(self, key='', q=''): return '%s/%s/%s%s' % (self.ep, self.b, urllib.parse.quote(key, safe='/-_.~'), ('?' + q) if q else '')
    def _do(self, m, key='', q='', corpo=b'', ctype=None):
        url = self._u(key, q); hd, _ = assinar(m, url, corpo, self.ak, self.sk, ctype=ctype)
        r = urllib.request.Request(url, data=corpo if m in ('PUT', 'POST') else None, method=m, headers=hd); return urllib.request.urlopen(r, timeout=120)
    def listar(self, prefixo):
        out, tok = [], None
        while True:
            q = 'list-type=2&prefix=' + urllib.parse.quote(prefixo, safe='')
            if tok: q += '&continuation-token=' + urllib.parse.quote(tok, safe='')
            x = ET.fromstring(self._do('GET', '', q).read().decode()); ns = {'s': x.tag.split('}')[0].strip('{')}
            for c in x.findall('s:Contents', ns): out.append((c.find('s:Key', ns).text, c.find('s:ETag', ns).text.strip('"')))
            t = x.find('s:NextContinuationToken', ns)
            if t is None: break
            tok = t.text
        return out
    def obter(self, key): return self._do('GET', key).read()
    def por(self, key, dados, ctype): self._do('PUT', key, corpo=dados, ctype=ctype or 'application/octet-stream')
def prefixos(env):
    pil = env.get('CMS_PILOTO') == '1'   # piloto grava em prefixos próprios; nunca toca o catálogo real
    return ('cms-piloto/', 'estado-piloto/') if pil else ('cms/', 'estado/')
def limpar_piloto(env=os.environ):
    # apaga SOMENTE os prefixos de piloto (cms-piloto/, estado-piloto/); recusa rodar fora do modo piloto
    if env.get('CMS_PILOTO') != '1': raise SystemExit('recusado: limpeza só vale para o piloto (CMS_PILOTO=1)')
    pp, pe = prefixos(env); n = 0
    for bucket, pref in ((env['R2_BUCKET_PUBLICO'], pp), (env['R2_BUCKET_ESTADO'], pe)):
        assert pref in ('cms-piloto/', 'estado-piloto/')
        r = R2(bucket, env)
        for k, _ in r.listar(pref): r._do('DELETE', k); n += 1
    return {'apagados': n}
def baixar(estado_dir, env=os.environ):
    r = R2(env['R2_BUCKET_ESTADO'], env); n = 0; _, pe = prefixos(env)
    for k, _ in r.listar(pe):
        p = os.path.join(estado_dir, k[len(pe):]); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(r.obter(k)); n += 1
    return n
def verificar(saida, env=os.environ):
    """Baixa de volta tudo que está no prefixo e compara com o local (sha256). Retorna (ok, total, divergentes)."""
    pub = R2(env['R2_BUCKET_PUBLICO'], env); pp, _ = prefixos(env); base = os.path.join(saida, 'publico'); div = []; n = 0
    for raiz, _, fs in os.walk(base):
        for f in fs:
            p = os.path.join(raiz, f); key = pp + os.path.relpath(p, base).replace(os.sep, '/'); n += 1
            if hashlib.sha256(pub.obter(key)).hexdigest() != hashlib.sha256(open(p, 'rb').read()).hexdigest(): div.append(key)
    return (not div and n > 0), n, div
def subir(saida, env=os.environ):
    pub = R2(env['R2_BUCKET_PUBLICO'], env); est = R2(env['R2_BUCKET_ESTADO'], env); pp, pe = prefixos(env); ja = dict(pub.listar(pp)); up = 0; pul = 0
    for raiz, _, fs in os.walk(os.path.join(saida, 'publico')):
        for f in fs:
            p = os.path.join(raiz, f); key = pp + os.path.relpath(p, os.path.join(saida, 'publico')).replace(os.sep, '/'); b = open(p, 'rb').read()
            if ja.get(key) == hashlib.md5(b).hexdigest(): pul += 1; continue
            pub.por(key, b, mimetypes.guess_type(p)[0]); up += 1
    for raiz, _, fs in os.walk(os.path.join(saida, 'estado')):
        for f in fs:
            p = os.path.join(raiz, f); est.por(pe + os.path.relpath(p, os.path.join(saida, 'estado')).replace(os.sep, '/'), open(p, 'rb').read(), 'application/json')
    return {'enviados': up, 'inalterados': pul}
if __name__ == '__main__':
    if len(sys.argv) == 2 and sys.argv[1] == 'limpar-piloto': print(limpar_piloto()); sys.exit(0)
    if len(sys.argv) < 3 or sys.argv[1] not in ('baixar', 'subir', 'verificar'): sys.exit(__doc__)
    if sys.argv[1] == 'verificar':
        ok, n, div = verificar(sys.argv[2]); print({'ok': ok, 'objetos': n, 'divergentes': len(div)}); sys.exit(0 if ok else 1)
    print(baixar(sys.argv[2]) if sys.argv[1] == 'baixar' else subir(sys.argv[2]))
