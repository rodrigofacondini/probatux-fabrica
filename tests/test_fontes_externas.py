import os, sys, json, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from fabrica import fontes_externas as fe, bancos

class T(unittest.TestCase):
    def test_licenca_da_pagina_so_aceita_declaracao_explicita(self):
        self.assertEqual(fe.licenca_da_pagina('<a href="https://creativecommons.org/licenses/by/3.0/br/">CC</a>')[0], "cc_by")
        self.assertEqual(fe.licenca_da_pagina('<a href="http://creativecommons.org/publicdomain/zero/1.0/">')[0], "cc0")
        for ruim in ("by-sa/4.0", "by-nc/4.0", "by-nd/2.0", "by-nc-sa/3.0"):
            self.assertIsNone(fe.licenca_da_pagina(f'<a href="https://creativecommons.org/licenses/{ruim}/">')[0], ruim)
        self.assertIsNone(fe.licenca_da_pagina("<p>Foto: Fulano. Todos os direitos reservados.</p>")[0])

    def test_acervo_nao_verificado_nao_entra(self):
        self.assertEqual(fe.acervos_institucionais(), [])
        self.assertIsNone(fe.candidata_institucional("https://agenciabrasil.ebc.com.br/x", "https://i/x.jpg", "Autor", http=lambda u: '<a href="https://creativecommons.org/licenses/by/3.0/">'))

    def test_acervo_verificado_exige_licenca_na_pagina_e_credito(self):
        orig = fe.acervos_institucionais
        fe.acervos_institucionais = lambda: [{"dominio": "exemplo.gov.br", "verificada": True, "evidencia_url": "https://exemplo.gov.br/termos"}]
        try:
            ok = '<a href="https://creativecommons.org/licenses/by/4.0/">'
            self.assertEqual(fe.candidata_institucional("https://exemplo.gov.br/f/1", "https://i/1.jpg", "Agência X", http=lambda u: ok)["licenca"], "cc_by")
            self.assertIsNone(fe.candidata_institucional("https://exemplo.gov.br/f/1", "https://i/1.jpg", "Agência X", http=lambda u: "sem licença"))
            self.assertIsNone(fe.candidata_institucional("https://exemplo.gov.br/f/1", "https://i/1.jpg", "", http=lambda u: ok))
            self.assertIsNone(fe.candidata_institucional("https://outro.com/f/1", "https://i/1.jpg", "A", http=lambda u: ok))
        finally: fe.acervos_institucionais = orig

    def test_consultas_usam_so_termos_da_materia(self):
        q = fe.consultas({"titulo": "x", "entidades": ["Banco Central"], "assuntos": ["taxa Selic"]})
        self.assertEqual(q[0], "Banco Central taxa Selic"); self.assertNotIn("economia", " ".join(q).lower())

    def test_descarta_candidata_sem_pertinencia_e_ordena(self):
        def busca(tema, q, por_banco=5, bancos=None):
            return [dict(banco="wikimedia", id="1", titulo="Sede do Banco Central em Brasília", pagina="https://c/1", licenca="cc0", largura=2000),
                    dict(banco="openverse", id="2", titulo="Paisagem de montanha", pagina="https://c/2", licenca="cc0", largura=4000)], []
        r = fe.buscar_para_materia({"tema": "economia", "entidades": ["Banco Central"], "assuntos": ["Selic"]}, buscador=busca)
        self.assertEqual([c["id"] for c in r["candidatas"]], ["1"]); self.assertEqual(r["descartadas_sem_pertinencia"], 1)

    def test_baixar_grava_pendente_e_sem_chave_nao_busca(self):
        self.assertEqual(bancos._unsplash("x", 3), [])
        d = tempfile.mkdtemp(); orig = bancos._get
        bancos._get = lambda *a, **k: b"\xff\xd8\xff"
        try:
            n = bancos.baixar(dict(banco="unsplash", id="u1", url="https://x/u.jpg", pagina="https://unsplash.com/p/u1", licenca="unsplash", credito="Fulano", titulo="t", download_ping="https://api/dl"),
                              "economia", d, extra=dict(assuntos=["selic"]))
            m = json.load(open(os.path.join(d, n + ".json")))
            self.assertEqual(m["estado"], "pendente"); self.assertEqual(m["tipo_imagem"], "fotografia_ilustrativa"); self.assertEqual(m["origem_banco"], "externo:unsplash"); self.assertTrue(m["download_ping"])
        finally: bancos._get = orig

if __name__ == "__main__": unittest.main()
