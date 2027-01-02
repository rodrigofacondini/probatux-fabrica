import os, json, tempfile, unittest
from fabrica import substituicoes as S

class T(unittest.TestCase):
    def test_homologacao_nao_publica_e_producao_so_sobe_o_aprovado(self):
        class R:
            def __init__(s): s.puts = []
            def put(s, k, p): s.puts.append(k)
            def url(s, k): return "https://x/" + k
        d = tempfile.mkdtemp(); k = dict(saida=d + "/s", estado_arq=d + "/e.json", arq_catalogo=d + "/c.json", relatorio_dir=d + "/r")
        r = S.importar(**k); cat = json.load(open(d + "/c.json"))
        self.assertEqual(len(r["importadas"]), 22); self.assertEqual(len(r["sem_substituta"]), 0)
        self.assertFalse(any(v.get("publicada") for v in cat.values()))
        self.assertEqual(cat["BV-POL-037"]["tipo_imagem"], "ilustracao_ia")
        r2 = R(); S.importar(r2=r2, **k); cat = json.load(open(d + "/c.json"))
        pub = {x for x, v in cat.items() if v.get("publicada")}
        self.assertEqual(len(pub), 15); self.assertFalse(pub & {"BV-INS-025", "BV-INS-026", "BV-INS-030", "BV-INS-031", "BV-INS-032", "BV-INS-046", "BV-INS-047"})
        self.assertTrue(all("BV-INS-025" not in x for x in r2.puts))

    def test_emblemas_tem_classe_propria(self):
        d = tempfile.mkdtemp()
        S.importar(saida=d + "/s", estado_arq=d + "/e.json", arq_catalogo=d + "/c.json", relatorio_dir=d + "/r")
        cat = json.load(open(d + "/c.json"))
        for k in ("BV-INS-038", "BV-INS-041", "BV-INS-049"): self.assertEqual(cat[k]["tipo_imagem"], "emblema_institucional")
