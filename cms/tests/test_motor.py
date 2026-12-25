import unittest, tempfile, os, json, shutil, sys, datetime
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__))
from motor import CMS, jload
import fixtures as F
class T(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp(); self.e = os.path.join(self.t, 'entrada'); self.s = os.path.join(self.t, 'saida'); os.makedirs(self.e)
        self.now = datetime.datetime(2026,12,25,12,0,tzinfo=datetime.timezone.utc)
    def tearDown(self): shutil.rmtree(self.t)
    def cms(self): return CMS(self.e, self.s, agora_fn=lambda: self.now)
    def cat(self, p): return jload(os.path.join(self.s, 'publico', p))
    def test_piloto_completo(self):
        F.piloto(self.e); r = self.cms().processar()
        self.assertEqual(len(r['publicado']), 4, r); self.assertEqual(r['erros'], [])
        pod = self.cat('data/podcast.json'); self.assertEqual(pod['versao'], 'podcast 0.1'); i = pod['itens'][0]
        self.assertTrue(i['arquivo_audio_url'].startswith('/m/') and i['capa_url'].startswith('/m/'))
        self.assertTrue(os.path.isfile(os.path.join(self.s, 'publico', i['arquivo_audio_url'].lstrip('/'))))
        self.assertEqual(self.cat('feed/noticias.json')['itens'][0]['publicavel'], True)
        self.assertEqual(self.cat('catalogo/indice.json')['categorias']['material_gratuito']['total'], 1)
    def test_idempotencia_e_atualizacao_sem_duplicar(self):
        F.piloto(self.e); self.cms().processar(); a = open(os.path.join(self.s,'publico/data/podcast.json')).read()
        r = self.cms().processar(); self.assertEqual(len(r['inalterado']), 4); self.assertEqual(r['publicado'], [])
        self.assertEqual(open(os.path.join(self.s,'publico/data/podcast.json')).read(), a)
        F.cms(self.e, 'podcast', 'podcast-piloto-001', titulo='Episódio piloto do CMS (corrigido)', midia={'capa': 'capa-ep.png', 'audio': 'ep-piloto.wav'}, dados={'materia': 'Direito Constitucional', 'duracao_s': 1})
        r = self.cms().processar(); pod = self.cat('data/podcast.json')
        self.assertEqual(len(pod['itens']), 1); self.assertIn('corrigido', pod['itens'][0]['titulo']); self.assertEqual(self.cms().ledger['podcast/podcast-piloto-001']['versao'], 2)
    def test_indice_estavel_sem_mudanca(self):
        F.piloto(self.e); self.cms().processar(); a = open(os.path.join(self.s, 'publico/catalogo/indice.json')).read()
        self.now = datetime.datetime(2026,12,25,13,0,tzinfo=datetime.timezone.utc); self.cms().processar()
        self.assertEqual(open(os.path.join(self.s, 'publico/catalogo/indice.json')).read(), a)
    def test_reversao(self):
        F.piloto(self.e); self.cms().processar()
        F.cms(self.e, 'podcast', 'podcast-piloto-001', titulo='Versão dois do episódio', midia={'capa': 'capa-ep.png', 'audio': 'ep-piloto.wav'}, dados={'materia': 'X'}); c = self.cms(); c.processar()
        c.reverter('podcast/podcast-piloto-001'); self.assertEqual(self.cat('data/podcast.json')['itens'][0]['titulo'], 'Episódio piloto do CMS')
    def test_pnd_nao_publicavel_fica_fora(self):
        F.cms(self.e, 'noticia', 'noticia-pnd-001', autorizacao={'publicavel': False, 'fluxo': 'pnd-publicacao-liberada'})
        F.cms(self.e, 'noticia', 'noticia-pnd-002', autorizacao={'publicavel': True, 'fluxo': 'pnd-publicacao-liberada'}, dados={'pnd_etapa': 'silenciosa'})
        F.cms(self.e, 'noticia', 'noticia-pnd-003', autorizacao={'publicavel': True, 'fluxo': 'qualquer-coisa'})
        r = self.cms().processar(); self.assertEqual(r['publicado'], []); self.assertEqual(len(r['aguardando']), 1); self.assertEqual(len(r['quarentena']), 2)
        self.assertEqual(self.cat('feed/noticias.json')['itens'], [])
    def test_estado_programado_e_em_producao(self):
        F.cms(self.e, 'bizu', 'bizu-futuro-1', estado='programado', autorizacao={'publicavel': True, 'fluxo': 'editorial-aprovado', 'programado_para': '2026-12-26T08:00:00Z'})
        F.cms(self.e, 'bizu', 'bizu-agora-01', estado='programado', autorizacao={'publicavel': True, 'fluxo': 'editorial-aprovado', 'programado_para': '2026-12-25T08:00:00Z'})
        F.cms(self.e, 'bizu', 'bizu-prod-001', estado='em_producao')
        r = self.cms().processar(); self.assertEqual(r['publicado'], ['bizu/bizu-agora-01']); self.assertEqual(len(r['aguardando']), 2)
        self.now = datetime.datetime(2026,12,26,9,0,tzinfo=datetime.timezone.utc); r = self.cms().processar(); self.assertIn('bizu/bizu-futuro-1', r['publicado'])
    def test_preparatorio_comercial(self):
        d = {'concurso': 'PM-SP', 'estado_disponibilidade': 'a_venda', 'preco_centavos': 5990, 'checkout_url': 'https://pay.hotmart.com/F108800873T', 'condicoes': 'Acesso digital; ver política de reembolso.'}
        F.cms(self.e, 'preparatorio', 'prep-ok-0001', dados=d)
        F.cms(self.e, 'preparatorio', 'prep-sem-checkout', dados=dict(d, checkout_url=''))
        F.cms(self.e, 'preparatorio', 'prep-preco-errado', dados=dict(d, preco_centavos=1234))
        F.cms(self.e, 'preparatorio', 'prep-host-errado', dados=dict(d, checkout_url='https://evil.example/pay'))
        F.cms(self.e, 'preparatorio', 'prep-teste-checkout', dados={'concurso': 'X', 'estado_disponibilidade': 'teste', 'preco_centavos': 4990, 'checkout_url': 'https://pay.hotmart.com/A'})
        r = self.cms().processar(); self.assertEqual(r['publicado'], ['preparatorio/prep-ok-0001']); self.assertEqual(len(r['erros']), 4)
    def test_pago_nunca_vai_para_publico(self):
        F.pdf(os.path.join(self.e, 'aula_.pdf')) if False else None
        os.makedirs(os.path.join(self.e, 'aula')); F.pdf(os.path.join(self.e, 'aula', 'kit.pdf'))
        F.cms(self.e, 'aula', 'aula-paga-0001', autorizacao={'publicavel': True, 'fluxo': 'editorial-aprovado'}, midia={'documento': 'kit.pdf'}, dados={'acesso_documento': 'pago'})
        F.cms(self.e, 'area_aluno', 'area-doc-0001', autorizacao={'publicavel': True, 'fluxo': 'editorial-aprovado'})
        r = self.cms().processar(); self.assertEqual(len(r['publicado']), 2)
        pubfiles = [f for _, _, fs in os.walk(os.path.join(self.s, 'publico')) for f in fs]
        self.assertFalse([f for f in pubfiles if f.endswith('.pdf')], pubfiles)
        self.assertFalse((self.cat('catalogo/aula.json') or {}).get('itens'))
        self.assertTrue(os.path.isdir(os.path.join(self.s, 'privado')))
    def test_validacao_midia_e_duplicidade(self):
        os.makedirs(os.path.join(self.e, 'podcast')); open(os.path.join(self.e, 'podcast', 'x.exe'), 'wb').write(b'MZ')
        F.cms(self.e, 'podcast', 'pod-exe-0001', midia={'audio': 'x.exe'}); F.cms(self.e, 'podcast', 'pod-sem-audio', midia={})
        F.cms(self.e, 'podcast', 'pod-ausente-1', midia={'audio': 'nao-existe.mp3'}); F.cms(self.e, 'bizu', 'Id Inválido!')
        F.cms(self.e, 'bizu', 'bizu-a-000001', titulo='Mesmo título'); F.cms(self.e, 'bizu', 'bizu-b-000001', titulo='Mesmo título', nome='bizu-b')
        r = self.cms().processar(); self.assertEqual(len(r['erros']), 4, r['erros']); self.assertEqual(len(r['publicado']), 1)
        r2 = self.cms().processar(); self.assertEqual(r2['publicado'], [])
    def test_categoria_nova_sem_codigo(self):
        pol = json.load(open(os.path.join(os.path.dirname(__file__), '..', 'politica.json'))); pol['categorias']['simulado'] = {'destino': 'catalogo/simulado.json', 'fluxos_autorizados': ['editorial-aprovado'], 'midia': ['documento']}
        pf = os.path.join(self.t, 'pol.json'); json.dump(pol, open(pf, 'w'))
        F.cms(self.e, 'simulado', 'simulado-0001', autorizacao={'publicavel': True, 'fluxo': 'editorial-aprovado'})
        r = CMS(self.e, self.s, politica=pf, agora_fn=lambda: self.now).processar(); self.assertEqual(r['publicado'], ['simulado/simulado-0001']); self.assertEqual(len(self.cat('catalogo/simulado.json')['itens']), 1)
    def test_arquivar_retira_do_catalogo(self):
        F.piloto(self.e); self.cms().processar()
        F.cms(self.e, 'material_gratuito', 'material-piloto-001', estado='arquivado', midia={'documento': 'resumo.pdf'}); self.cms().processar()
        self.assertEqual(self.cat('catalogo/material_gratuito.json')['itens'], [])
    def test_retirada_em_execucao_limpa_grava_catalogo_vazio(self):
        F.piloto(self.e); self.cms().processar()
        F.cms(self.e, 'material_gratuito', 'material-piloto-001', estado='arquivado', midia={'documento': 'resumo.pdf'}); self.cms().processar()
        import shutil; s2 = self.s + '2'; shutil.copytree(os.path.join(self.s, 'estado'), os.path.join(s2, 'estado'))   # CI: saída nova, só o estado restaurado
        CMS(self.e, s2).processar()
        self.assertEqual(json.load(open(os.path.join(s2, 'publico', 'catalogo', 'material_gratuito.json')))['itens'], [])
if __name__ == '__main__': unittest.main()
