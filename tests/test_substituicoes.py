import os, json, tempfile, unittest
from fabrica import substituicoes as S

class T(unittest.TestCase):
    def test_entram_pendentes_e_nada_vai_ao_r2(self):
        d = tempfile.mkdtemp()
        r = S.importar(saida=d + "/s", estado_arq=d + "/e.json", arq_catalogo=d + "/c.json", relatorio_dir=d + "/r")
        cat = json.load(open(d + "/c.json"))
        self.assertEqual(len(r["importadas"]), 15); self.assertEqual(len(r["sem_substituta"]), 7)
        self.assertTrue(all(v["estado"] == "pendente" and not v.get("publicada") for v in cat.values()))
        self.assertEqual(cat["BV-POL-037"]["tipo_imagem"], "ilustracao_ia")

    def test_emblemas_tem_classe_propria(self):
        d = tempfile.mkdtemp()
        S.importar(saida=d + "/s", estado_arq=d + "/e.json", arq_catalogo=d + "/c.json", relatorio_dir=d + "/r")
        cat = json.load(open(d + "/c.json"))
        for k in ("BV-INS-038", "BV-INS-041", "BV-INS-049"): self.assertEqual(cat[k]["tipo_imagem"], "emblema_institucional")
