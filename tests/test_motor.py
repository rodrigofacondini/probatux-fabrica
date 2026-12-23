import os, sys, json, tempfile, shutil, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fabrica import motor, templates as T
from fabrica.pilotos import pilotos

class Testes(unittest.TestCase):
    def setUp(self): self.d=tempfile.mkdtemp()
    def tearDown(self): shutil.rmtree(self.d,ignore_errors=True)
    def test_execucao_normal_e_repeticao(self):
        p=pilotos[0]; m,st=motor.produzir(p,self.d); self.assertEqual(st,"gerado"); self.assertEqual(m["estado_validacao"],"aprovado")
        m2,st2=motor.produzir(p,self.d); self.assertEqual(st2,"reaproveitado"); self.assertEqual(m["id_material"],m2["id_material"])
    def test_contrato_invalido(self):
        with self.assertRaises(ValueError): motor.produzir({"id":"x"},self.d)
        p=dict(pilotos[0]); p["formato"]=["inexistente"]
        with self.assertRaises(ValueError): motor.produzir(p,self.d)
    def test_texto_alterado_e_reprovado(self):
        # validador deve acusar texto ausente se o render divergir dos dados
        p=json.loads(json.dumps(pilotos[0])); 
        v=motor.validar(p,{"out":os.path.join(self.d,"x.png"),"overflow":[],"fonts":["Archivo 800","Inter 400"],"text":"nada"},10,10) if False else None
        from PIL import Image; Image.new("RGB",(10,10)).save(os.path.join(self.d,"x.png"))
        v=motor.validar(p,{"out":os.path.join(self.d,"x.png"),"overflow":[],"fonts":["Archivo 800","Inter 400"],"text":"nada"},10,10)
        self.assertFalse(v["aprovado"]); self.assertTrue(v["textos_ausentes"])
    def test_estouro_reprova(self):
        from PIL import Image; Image.new("RGB",(10,10)).save(os.path.join(self.d,"x.png"))
        txt=" ".join(motor.textos_esperados(pilotos[0]["dados"]))
        v=motor.validar(pilotos[0],{"out":os.path.join(self.d,"x.png"),"overflow":["titulo"],"fonts":["Archivo 800","Inter 400"],"text":txt},10,10)
        self.assertFalse(v["testes"]["sem_estouro_de_texto"])
    def test_falha_de_render_registrada_e_recuperavel(self):
        orig=motor._render
        motor._render=lambda *a,**k:(_ for _ in ()).throw(RuntimeError("falha simulada"))
        try:
            with self.assertRaises(RuntimeError): motor.produzir(pilotos[1],self.d)
        finally: motor._render=orig
        f=motor.Fila(os.path.join(self.d,"fila.sqlite")); self.assertEqual(f.estado(f.chave(pilotos[1]))[0],"falhou")
        m,st=motor.produzir(pilotos[1],self.d); self.assertEqual(st,"gerado")  # retentativa recupera
    def test_fallback_sem_fabrica(self):
        self.assertIsNone(motor.fallback({"formato":["feed"]},self.d))  # sem arte de fallback => chamador usa a sua própria, nunca bloqueia
    def test_contraste_paleta(self):
        from fabrica.tokens import contraste
        self.assertGreaterEqual(contraste("#F5F4EF","#14263D"),4.5)
    def test_nenhum_codigo_acp(self):
        for p in pilotos: self.assertNotIn("ACP-",json.dumps(p["dados"]))
if __name__=="__main__": unittest.main()
