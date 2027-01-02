import os, json, tempfile, unittest
from fabrica import substituicoes as S

class T(unittest.TestCase):
    def test_entram_pendentes_e_nada_vai_ao_r2(self):
        d = tempfile.mkdtemp()
        r = S.importar(saida=d + "/s", estado_arq=d + "/e.json", arq_catalogo=d + "/c.json", relatorio_dir=d + "/r")
        cat = json.load(open(d + "/c.json"))
        self.assertEqual(len(r["importadas"]), 22); self.assertEqual(len(r["sem_substituta"]), 0)
        self.assertTrue(all(v["estado"] == "pendente" and not v.get("publicada") for v in cat.values()))
        self.assertEqual(cat["BV-POL-037"]["tipo_imagem"], "ilustracao_ia")
        self.assertEqual(cat["BV-INS-025"]["tipo_imagem"], "ilustracao_ia")
