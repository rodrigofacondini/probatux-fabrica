import os, json, tempfile, unittest, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image
from fabrica import portal

class FakeR2:
    def __init__(s): s.puts = []
    def put(s, k, p): s.puts.append(k)
    def url(s, k): return "https://x/" + k

def img(d, nome, meta, size=(1600, 1000)):
    p = os.path.join(d, nome); Image.effect_noise(size, 60).convert("RGB").save(p)
    json.dump(meta, open(p + ".json", "w"), ensure_ascii=False); return p
OK = dict(tema="tribunais", finalidade="destaque", origem="teste", licenca="propria", estado="aprovada", slots=["noticia_destaque", "noticia_card"])

class T(unittest.TestCase):
    def test_aprovada_publica_e_dimensiona(self):
        d = tempfile.mkdtemp(); r2 = FakeR2(); p = img(d, "a.png", OK)
        r = portal.processar(p, d + "/o", r2, {})
        self.assertTrue(r["publicada"]); self.assertEqual(len(r2.puts), 2)
        self.assertEqual(Image.open(d + "/o/" + r["variantes"]["noticia_card"]["arquivo"]).size, (640, 360))
    def test_pendente_nao_vai_ao_publico(self):
        d = tempfile.mkdtemp(); r2 = FakeR2(); p = img(d, "a.png", dict(OK, estado="pendente"))
        r = portal.processar(p, d + "/o", r2, {}); self.assertFalse(r["publicada"]); self.assertEqual(r2.puts, [])
    def test_licenca_ruim_e_metadado_ausente(self):
        d = tempfile.mkdtemp(); r2 = FakeR2()
        self.assertTrue(portal.processar(img(d, "a.png", dict(OK, licenca="todos_direitos_reservados")), d + "/o", r2, {})["problemas"])
        m = dict(OK); m.pop("origem"); self.assertTrue(portal.processar(img(d, "b.png", m), d + "/o", r2, {})["problemas"]); self.assertEqual(r2.puts, [])
    def test_pequena_e_corrompida(self):
        d = tempfile.mkdtemp()
        self.assertTrue(portal.validar(img(d, "p.png", OK, (300, 200)), OK))
        c = os.path.join(d, "c.png"); open(c, "wb").write(b"nao e imagem"); self.assertTrue(portal.validar(c, OK))
    def test_duplicata_nao_sobe_de_novo(self):
        d = tempfile.mkdtemp(); r2 = FakeR2(); p = img(d, "a.png", OK); cat = {}
        r = portal.processar(p, d + "/o", r2, cat); cat[r["id_midia"]] = r; n = len(r2.puts)
        r2b = portal.processar(p, d + "/o", r2, cat); self.assertTrue(r2b.get("duplicada_de")); self.assertEqual(len(r2.puts), n)
    def test_ilustrativa_por_padrao(self):
        d = tempfile.mkdtemp(); self.assertTrue(portal.processar(img(d, "a.png", OK), d + "/o", None, {})["ilustrativa"])
if __name__ == "__main__": unittest.main()


class TIndice(unittest.TestCase):
    def test_indice_publico_so_aprovadas(self):
        from fabrica import portal
        cat = {"A": {"id_midia": "A", "publicada": True, "estado": "aprovada", "tema": "x", "variantes": {"s": {"url": "u"}}},
               "B": {"id_midia": "B", "publicada": False, "estado": "pendente", "tema": "x", "variantes": {"s": {"url": "v"}}}}
        ids = [i["id_midia"] for i in portal.indice_publico(cat)["itens"]]
        self.assertEqual(ids, ["A"])

    def test_indice_usa_base_atual(self):
        from fabrica import portal
        cat = {"A": {"id_midia": "A", "publicada": True, "estado": "aprovada", "tema": "x", "variantes": {"s": {"url": "https://velho/k", "chave": "m/k"}}}}
        self.assertEqual(portal.indice_publico(cat, lambda k: "https://novo/" + k)["itens"][0]["variantes"]["s"], "https://novo/m/k")
