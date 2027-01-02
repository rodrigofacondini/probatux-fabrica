import os, io, json, tempfile, unittest
from PIL import Image
from fabrica import candidatas_externas as ce

def abrir(req, timeout=0):
    b = io.BytesIO(); Image.effect_noise((1024, 683), 50 + len(req.full_url) % 20).convert("RGB").save(b, "JPEG"); b.seek(0); return b

class T(unittest.TestCase):
    def test_so_entra_autorizada_com_credito_fotografo_stf(self):
        d = tempfile.mkdtemp(); j = os.path.join(d, "c.json")
        doc = json.load(open("midia/fontes-externas/candidatas-stf-fachin-fux.json", encoding="utf-8"))
        for c in doc["candidatas"]: c.pop("autorizada_dg", None)
        doc["candidatas"][1]["autorizada_dg"] = {"ordem": "A06"}
        json.dump(doc, open(j, "w", encoding="utf-8"))
        r = ce.importar(j, saida=d + "/s", estado_arq=d + "/e.json", arq_catalogo=d + "/c2.json", relatorio_dir=d + "/r", abrir=abrir)
        self.assertEqual(len(r["importadas"]), 1); self.assertEqual(len(r["nao_autorizadas"]), len(doc["candidatas"]) - 1)
        cat = json.load(open(d + "/c2.json")); v = list(cat.values())[0]
        self.assertTrue(v["credito"].endswith("/STF")); self.assertEqual(v["tipo_imagem"], "fotografia_documental")
