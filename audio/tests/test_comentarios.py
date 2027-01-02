import unittest
from fabrica_audio import comentarios as C

class T(unittest.TestCase):
    def test_abertura_e_pronuncia(self):
        f = C.texto_falado("Duas propostas disputam o regimento.")
        self.assertTrue(f.startswith("Comentário da notícia por Probátus Academy."), f)
        self.assertIn("Duas propostas", f)
    def test_alternancia(self):
        self.assertEqual([C.voz_da_vez(i) for i in range(4)], ["F", "M", "F", "M"])
        self.assertEqual(C.VOZES, {"F": "Achernar", "M": "Charon"})
