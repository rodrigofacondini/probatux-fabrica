import unittest, json
from unittest import mock
from fabrica import bancos
class T(unittest.TestCase):
    def test_licencas(self):
        self.assertEqual(bancos.licenca_aceita("CC0"), "cc0"); self.assertEqual(bancos.licenca_aceita("CC BY 4.0"), "cc_by")
        self.assertEqual(bancos.licenca_aceita("by"), "cc_by")
        for ruim in ("CC BY-NC 4.0", "CC BY-SA 4.0", "CC BY-ND", "", None, "All rights reserved"): self.assertIsNone(bancos.licenca_aceita(ruim), ruim)
    def test_wikimedia_filtra_sa(self):
        resp = {"query": {"pages": {"1": {"pageid": 1, "title": "A", "imageinfo": [{"url": "u", "thumburl": "t", "width": 3000, "height": 2000, "descriptionurl": "p", "extmetadata": {"LicenseShortName": {"value": "CC BY 4.0"}, "Artist": {"value": "<a>Fulano</a>"}}}]},
                "2": {"pageid": 2, "title": "B", "imageinfo": [{"url": "u", "width": 3000, "height": 2000, "extmetadata": {"LicenseShortName": {"value": "CC BY-SA 4.0"}}}]}}}}
        with mock.patch.object(bancos, "_get", return_value=resp):
            r = bancos._wikimedia("x", 5)
        self.assertEqual(len(r), 1); self.assertEqual(r[0]["credito"], "Fulano")
    def test_sem_chave_nao_busca(self):
        with mock.patch.dict("os.environ", {}, clear=True): self.assertEqual(bancos._pixabay("x", 3), [])
    def test_baixar_gera_ficha_pendente(self):
        import tempfile, os
        c = dict(banco="pexels", id="1", url="u", pagina="p", licenca="pexels", credito="Ana", titulo="t")
        with mock.patch.object(bancos, "_get", return_value=b"\xff\xd8abc"), tempfile.TemporaryDirectory() as d:
            n = bancos.baixar(c, "tribunais", d)
            m = json.load(open(os.path.join(d, n + ".json")))
        self.assertEqual(m["estado"], "pendente"); self.assertTrue(m["ilustrativa"])
if __name__ == "__main__": unittest.main()

class TDrive(unittest.TestCase):
    def test_nome_e_ficha(self):
        from fabrica import drive_entrada as d
        self.assertEqual(d.tema_do_nome("FV4_tribunais_01.jpg"), "tribunais"); self.assertIsNone(d.tema_do_nome("foto.jpg"))
        self.assertEqual(d.ficha("FV4_podcast_02.jpg", False)["estado"], "pendente"); self.assertEqual(d.ficha("FV4_podcast_02.jpg", True)["estado"], "aprovada")
