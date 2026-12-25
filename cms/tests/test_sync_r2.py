import unittest, os, sys, json, threading, tempfile, shutil, hashlib, datetime, re
from http.server import BaseHTTPRequestHandler, HTTPServer
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__))
import sync_drive, r2_estado, fixtures as F
def servidor(handler):
    s = HTTPServer(('127.0.0.1', 0), handler); threading.Thread(target=s.serve_forever, daemon=True).start(); return s
class TestAssinatura(unittest.TestCase):
    def test_vetor_aws_get_object(self):  # exemplo oficial da documentação AWS SigV4 (GET Object com Range), regiao us-east-1
        t = datetime.datetime(2013,5,24,0,0,0,tzinfo=datetime.timezone.utc)
        hd, cr = r2_estado.assinar('GET', 'https://examplebucket.s3.amazonaws.com/test.txt', b'', 'AKIAIOSFODNN7EXAMPLE', 'wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY', regiao='us-east-1', agora=t)
        self.assertIn('Credential=AKIAIOSFODNN7EXAMPLE/20130524/us-east-1/s3/aws4_request', hd['Authorization'])
        self.assertTrue(re.search(r'Signature=[0-9a-f]{64}', hd['Authorization']))
        self.assertTrue(cr.startswith('GET\n/test.txt\n\n'))
class TestSync(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp(); self.arq = {}
        def put(i, nome, conteudo, mime='application/octet-stream', pai='P1'): self.arq[i] = {'id': i, 'name': nome, 'mimeType': mime, 'pai': pai, 'c': conteudo, 'md5Checksum': hashlib.md5(conteudo).hexdigest()}
        self.put = put; me = self
        class H(BaseHTTPRequestHandler):
            def log_message(s, *a): pass
            def do_GET(s):
                if s.headers.get('Authorization') != 'Bearer tok': s.send_response(401); s.end_headers(); return
                from urllib.parse import urlparse, parse_qs
                u = urlparse(s.path); q = parse_qs(u.query)
                if u.path == '/files':
                    pai = re.search(r"'([^']+)' in parents", q['q'][0]).group(1)
                    fs = [{k: v for k, v in a.items() if k not in ('pai','c')} for a in me.arq.values() if a['pai'] == pai]
                    for f in fs:
                        if f['mimeType'].endswith('folder'): f.pop('md5Checksum', None)
                    s.send_response(200); s.end_headers(); s.wfile.write(json.dumps({'files': fs}).encode())
                else:
                    a = me.arq[u.path.split('/')[-1]]; s.send_response(200); s.end_headers(); s.wfile.write(a['c'])
        self.srv = servidor(H); sync_drive.BASE = 'http://127.0.0.1:%d' % self.srv.server_port
    def tearDown(self): self.srv.shutdown(); shutil.rmtree(self.t)
    def test_baixa_so_cms_json_e_midias_referenciadas(self):
        self.put('a', 'ep.cms.json', json.dumps({'midia': {'audio': 'ep.mp3'}, 'categoria': 'podcast'}).encode()); self.put('b', 'ep.mp3', b'AUDIO'); self.put('c', 'rascunho.docx', b'x'); self.put('d', 'solto.mp3', b'y')
        self.put('f', 'sub', b'', 'application/vnd.google-apps.folder'); self.arq['f'].pop('md5Checksum'); self.put('g', 'n.cms.json', json.dumps({'midia': {}}).encode(), pai='f')
        r = sync_drive.sincronizar([{'id': 'P1', 'categoria': 'podcast'}], os.path.join(self.t, 'e'), 'tok', os.path.join(self.t, 'c.json'))
        self.assertEqual(sorted(r['baixados']), ['podcast/ep.cms.json', 'podcast/ep.mp3', 'podcast/n.cms.json'])
        self.assertFalse(os.path.exists(os.path.join(self.t, 'e/podcast/rascunho.docx'))); self.assertFalse(os.path.exists(os.path.join(self.t, 'e/podcast/solto.mp3')))
        r2 = sync_drive.sincronizar([{'id': 'P1', 'categoria': 'podcast'}], os.path.join(self.t, 'e'), 'tok', os.path.join(self.t, 'c.json')); self.assertEqual(r2['baixados'], []); self.assertEqual(len(r2['inalterados']), 3)
    def test_sem_token_valido_falha(self):
        with self.assertRaises(Exception): sync_drive.sincronizar([{'id': 'P1', 'categoria': 'x'}], self.t, 'errado')
    def test_midia_ausente_vira_aviso(self):
        self.put('a', 'x.cms.json', json.dumps({'midia': {'capa': 'nao.png'}}).encode()); r = sync_drive.sincronizar([{'id': 'P1', 'categoria': 'noticia'}], os.path.join(self.t, 'e'), 'tok'); self.assertTrue(any('nao.png' in a for a in r['avisos']))
class TestR2(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp(); self.obj = {}; me = self
        class H(BaseHTTPRequestHandler):
            def log_message(s, *a): pass
            def _auth(s):
                if not s.headers.get('Authorization', '').startswith('AWS4-HMAC-SHA256 Credential=AK/'): s.send_response(403); s.end_headers(); return False
                return True
            def do_PUT(s):
                if not s._auth(): return
                n = int(s.headers['Content-Length']); me.obj[s.path.split('?')[0].lstrip('/')] = s.rfile.read(n); s.send_response(200); s.end_headers()
            def do_GET(s):
                if not s._auth(): return
                p, _, q = s.path.partition('?')
                if 'list-type=2' in q:
                    b = p.strip('/'); pref = re.search(r'prefix=([^&]*)', q).group(1); from urllib.parse import unquote; pref = unquote(pref)
                    ks = [k[len(b) + 1:] for k in me.obj if k.startswith(b + '/') and k[len(b) + 1:].startswith(pref)]
                    x = '<ListBucketResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/">' + ''.join('<Contents><Key>%s</Key><ETag>"%s"</ETag></Contents>' % (k, hashlib.md5(me.obj[b + '/' + k]).hexdigest()) for k in ks) + '</ListBucketResult>'
                    s.send_response(200); s.end_headers(); s.wfile.write(x.encode())
                else: s.send_response(200); s.end_headers(); s.wfile.write(me.obj[p.lstrip('/')])
        self.srv = servidor(H)
        self.env = {'R2_ACCESS_KEY_ID': 'AK', 'R2_SECRET_ACCESS_KEY': 'SK', 'R2_BUCKET_PUBLICO': 'pub', 'R2_BUCKET_ESTADO': 'est', 'R2_ENDPOINT': 'http://127.0.0.1:%d' % self.srv.server_port}
    def tearDown(self): self.srv.shutdown(); shutil.rmtree(self.t)
    def test_sobe_publico_e_estado_separados_e_nunca_privado(self):
        s = os.path.join(self.t, 'saida')
        for p, c in {'publico/catalogo/x.json': b'{}', 'publico/m/a.png': b'png', 'privado/pago.pdf': b'PAGO', 'quarentena/q.json': b'q', 'estado/ledger.json': b'{}'}.items():
            os.makedirs(os.path.dirname(os.path.join(s, p)), exist_ok=True); open(os.path.join(s, p), 'wb').write(c)
        r = r2_estado.subir(s, self.env); self.assertEqual(r['enviados'], 2)
        self.assertEqual(sorted(k for k in self.obj if k.startswith('pub/')), ['pub/cms/catalogo/x.json', 'pub/cms/m/a.png']); self.assertEqual(list(k for k in self.obj if k.startswith('est/')), ['est/estado/ledger.json'])
        self.assertFalse([k for k in self.obj if 'pago' in k or 'q.json' in k])
        r = r2_estado.subir(s, self.env); self.assertEqual(r, {'enviados': 0, 'inalterados': 2})
        d = os.path.join(self.t, 'novo'); self.assertEqual(r2_estado.baixar(d, self.env), 1); self.assertTrue(os.path.exists(os.path.join(d, 'ledger.json')))
    def test_piloto_usa_prefixos_proprios_e_verifica(self):
        s = os.path.join(self.t, 'saida'); os.makedirs(os.path.join(s, 'publico/catalogo')); os.makedirs(os.path.join(s, 'estado'))
        open(os.path.join(s, 'publico/catalogo/x.json'), 'wb').write(b'{}'); open(os.path.join(s, 'estado/ledger.json'), 'wb').write(b'{}')
        e = dict(self.env, CMS_PILOTO='1'); r2_estado.subir(s, e)
        self.assertEqual(sorted(self.obj), ['est/estado-piloto/ledger.json', 'pub/cms-piloto/catalogo/x.json'])
        ok, n, div = r2_estado.verificar(s, e); self.assertTrue(ok); self.assertEqual(n, 1)
        self.obj['pub/cms-piloto/catalogo/x.json'] = b'adulterado'; ok, n, div = r2_estado.verificar(s, e); self.assertFalse(ok); self.assertEqual(len(div), 1)
    def test_credencial_ruim_e_recusada(self):
        e = dict(self.env, R2_ACCESS_KEY_ID='XX')
        with self.assertRaises(Exception): r2_estado.subir(self.t, e) if False else r2_estado.R2('pub', e).listar('cms/')
if __name__ == '__main__': unittest.main()
