import json, os, unittest
from fabrica_audio import podcasts_sync as P
CFG = json.load(open(os.path.join(os.path.dirname(__file__), "..", "dados", "podcasts_pastas.json")))

class T(unittest.TestCase):
    def test_titulo(self):
        self.assertEqual(P.titulo_de("A_vítima_pode_desistir_da_ação_penal_.m4a"), "A vítima pode desistir da ação penal?")
        self.assertEqual(P.titulo_de("Pontuação,_suspensão_e_cassação_da_CNH.m4a"), "Pontuação, suspensão e cassação da CNH")
    def test_proximo_id(self):
        self.assertEqual(P.proximo_id("con", ["con-01", "con-12", "adm-10"]), "con-13")
        self.assertEqual(P.proximo_id("ctb", ["con-01"]), "ctb-01")
    def test_planejar(self):
        f = lambda i, n, t: ({"id": i, "name": n, "size": "100", "createdTime": t, "md5Checksum": "x"}, "CTB")
        cat = {"itens": [{"id": "ctb-01", "origem_drive_id": "velho"}]}
        ach = [f("velho", "A.m4a", "1"), f("n2", "B_.m4a", "3"), f("n1", "C.m4a", "2")]
        novos, av = P.planejar(ach, cat, CFG)
        self.assertEqual([(n["id"], n["titulo"]) for n in novos], [("ctb-02", "C"), ("ctb-03", "B?")])
    def test_ja_publicados_nao_sobem(self):
        i = CFG["ja_publicados_drive_ids"][0]
        novos, _ = P.planejar([({"id": i, "name": "X.m4a", "size": "1", "createdTime": "1", "md5Checksum": "x"}, "Direito Penal")], {"itens": []}, CFG)
        self.assertEqual(novos, [])
    def test_pasta_desconhecida_avisa(self):
        novos, av = P.planejar([({"id": "z", "name": "X.m4a", "size": "1", "createdTime": "1", "md5Checksum": "x"}, "Direito do Trabalho")], {"itens": []}, CFG)
        self.assertEqual(novos[0]["id"], "direito-do-trabalho-01"); self.assertTrue(av)
