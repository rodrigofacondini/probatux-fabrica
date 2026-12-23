import os, sys, json, tempfile, shutil, unittest, threading, copy
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fabrica import motor, integracao, midia, adaptador_radar, armazenamento
from fabrica.pilotos import pilotos
RADAR="/mnt/project-files/radar/Probatux-Radar-v1.2/integracao/concursos_v1_1.json"
def req(id_="T-1"):
    r=copy.deepcopy(pilotos[0]); r["id"]=id_; return r
class T(unittest.TestCase):
    def setUp(s): s.d=tempfile.mkdtemp()
    def tearDown(s): shutil.rmtree(s.d,ignore_errors=True)
    def test_concorrencia_gera_uma_vez(s):
        r=req("T-conc"); res=[]
        def run(): res.append(motor.produzir(r,os.path.join(s.d,"w"))[1])
        ts=[threading.Thread(target=run) for _ in range(6)]; [t.start() for t in ts]; [t.join() for t in ts]
        s.assertEqual(res.count("gerado"),1); s.assertEqual(res.count("reaproveitado"),5)
    def test_versionamento_preserva_anterior(s):
        os.makedirs(os.path.join(s.d,"entrada"))
        r=req("T-ver"); json.dump(r,open(os.path.join(s.d,"entrada","a.json"),"w"))
        a=integracao.processar_arquivo(os.path.join(s.d,"entrada","a.json"),s.d)
        r2=copy.deepcopy(r); r2["dados"]["status"]="Encerra em breve"; json.dump(r2,open(os.path.join(s.d,"entrada","b.json"),"w"))
        b=integracao.processar_arquivo(os.path.join(s.d,"entrada","b.json"),s.d)
        s.assertEqual((a["versao"],b["versao"]),(1,2)); s.assertNotEqual(a["id_material"],b["id_material"])
        c=integracao.Catalogo(s.d).c
        s.assertEqual(c.execute("select estado_estagio from materiais where id_material=?",(a["id_material"],)).fetchone()[0],"substituido")
        for x in a["arquivos"]: s.assertTrue(os.path.exists(x["url"].replace("file://","")))  # versão antiga preservada
    def test_falha_devolve_fallback_e_nao_levanta(s):
        orig=motor._render; motor._render=lambda *a,**k:(_ for _ in ()).throw(RuntimeError("falha simulada"))
        try:
            os.makedirs(os.path.join(s.d,"entrada")); json.dump(req("T-fal"),open(os.path.join(s.d,"entrada","f.json"),"w"))
            r=integracao.processar_arquivo(os.path.join(s.d,"entrada","f.json"),s.d)
        finally: motor._render=orig
        s.assertEqual(r["estado"],"falhou"); s.assertTrue(r["fallback"])
        r=integracao.processar_arquivo(os.path.join(s.d,"entrada","f.json"),s.d); s.assertEqual(r["estado"],"entregue")  # recuperação
    def test_armazenamento_indisponivel(s):
        class Quebrado:
            nome="quebrado"
            def put(self,*a): raise OSError("storage fora do ar")
        os.makedirs(os.path.join(s.d,"entrada")); json.dump(req("T-sto"),open(os.path.join(s.d,"entrada","s.json"),"w"))
        r=integracao.processar_arquivo(os.path.join(s.d,"entrada","s.json"),s.d,armazenamento=Quebrado())
        s.assertEqual(r["estado"],"falhou"); s.assertTrue(r["fallback"])
    def test_sintetico_nunca_publicavel(s):
        os.makedirs(os.path.join(s.d,"entrada")); r=req("T-sin"); r.update(sintetico=True,publicavel=True,autorizacao="aprovado_automatico")
        json.dump(r,open(os.path.join(s.d,"entrada","x.json"),"w")); ret=integracao.processar_arquivo(os.path.join(s.d,"entrada","x.json"),s.d)
        s.assertFalse(ret["publicavel"]); s.assertEqual(ret["estado_publicacao"],"nao_publicado")
    def test_licencas(s):
        for ok in("CC0","CC BY 4.0","Public domain","CC BY 3.0 BR","pdm"): s.assertTrue(midia.licenca_ok(ok),ok)
        for no in("CC BY-SA 4.0","CC BY-NC 2.0","CC BY-ND 4.0","","All rights reserved","CC BY-NC-SA 3.0"): s.assertFalse(midia.licenca_ok(no),no)
        b=midia.Biblioteca(os.path.join(s.d,"m")); from PIL import Image; import io; im=io.BytesIO(); Image.new("RGB",(8,8),"red").save(im,"JPEG")
        m,e=b.registrar(dict(fonte="x",licenca="CC BY-SA 4.0"),im.getvalue()); s.assertEqual(e,"bloqueada_licenca")
        with s.assertRaises(PermissionError): b.caminho(m)
        m2,e2=b.registrar(dict(fonte="x",licenca="CC BY 4.0",autor="A",titulo="t"),im.getvalue()); s.assertEqual(e2,"duplicada")  # dedup por hash
    def test_radar_nao_inventa(s):
        c=next(x for x in json.load(open(RADAR))["concursos"] if x["id"]=="40fca28ccf0958f9")
        sol=adaptador_radar.para_solicitacao(c); chaves=[k for k,_ in sol["dados"]["campos"]]
        s.assertNotIn("Prova",chaves); s.assertNotIn("Inscrições até",chaves); s.assertEqual(sol["autorizacao"],"teste_interno_nao_publicar")
    def test_r2_so_com_credenciais(s):
        for k in("R2_ACCOUNT_ID","R2_ACCESS_KEY_ID","R2_SECRET_ACCESS_KEY","R2_BUCKET","R2_PUBLIC_BASE_URL"): os.environ.pop(k,None)
        s.assertIsNone(armazenamento.R2.do_ambiente()); s.assertEqual(armazenamento.escolher(s.d).nome,"local")
        r=armazenamento.R2("conta","AKID","SEGREDO","bkt","https://cdn.exemplo.test"); h=r._assina("PUT","/bkt/x.png","0"*64,"image/png")
        s.assertIn("AWS4-HMAC-SHA256 Credential=AKID/",h["Authorization"]); s.assertNotIn("SEGREDO",json.dumps(h))
if __name__=="__main__": unittest.main()
