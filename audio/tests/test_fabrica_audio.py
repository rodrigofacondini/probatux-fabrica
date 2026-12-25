import json, os, sys, tempfile, unittest, wave, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from fabrica_audio import pron, audio, catalogo, pipeline
from fabrica_audio.fila import Fila
from fabrica_audio.motores import Fake

def tom(path, dur=120, nivel=0.3, sil=None):
    sr = 24000; t = np.linspace(0, dur, int(sr * dur), endpoint=False)
    x = nivel * np.sin(2 * np.pi * 200 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 2 * t))
    if sil: x[int(sil[0] * sr):int(sil[1] * sr)] = 0
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((x * 32767).astype(np.int16).tobytes())

PEDIDO = {"linha": "Probatux em 5 Minutos", "disciplina": "Direito Constitucional", "assunto": "Artigo 5º em 3 minutos", "fonte": "teste",
          "roteiro": [{"locutor": "A" if i % 2 == 0 else "B", "texto": "Esta é a frase número %d sobre direitos e garantias fundamentais da PROBATUX." % i * 3} for i in range(30)]}

class Pron(unittest.TestCase):
    def test_marca(self): self.assertIn("Probátus", pron.preparar_fala("A PROBATUX ensina"))
    def test_artigo(self):
        self.assertIn("artigo quinto", pron.preparar_fala("art. 5º da CF"))
        self.assertIn("Constituição Federal", pron.preparar_fala("art. 5º da CF"))
    def test_inciso_romano(self): self.assertIn("sessenta e três", pron.preparar_fala("inciso LXIII"))
    def test_sigla_nao_corta_palavra(self): self.assertEqual(pron.preparar_fala("CPF e CPP"), "CPF e Código de Processo Penal")
    def test_romano(self): self.assertEqual(pron.romano("XLIX"), 49)

class QC(unittest.TestCase):
    def mp3(self, d, nome, **k):
        w = os.path.join(d, nome + ".wav"); tom(w, **k); m = os.path.join(d, nome + ".mp3"); audio.normalizar(w, m); return m
    def test_bom(self):
        with tempfile.TemporaryDirectory() as d:
            r = audio.qc(self.mp3(d, "ok", dur=150), "Probatux em 5 Minutos"); self.assertTrue(r["ok"], r)
            self.assertAlmostEqual(r["metricas"]["lufs"], -16, delta=1.0)
    def test_curto(self):
        with tempfile.TemporaryDirectory() as d:
            r = audio.qc(self.mp3(d, "c", dur=20), "Probatux em 5 Minutos")  # duração curta é aviso (ordem DG 24/12), não rejeição
            self.assertTrue(any("abaixo do esperado" in a for a in r["avisos"]))
    def test_silencio(self):
        with tempfile.TemporaryDirectory() as d:
            r = audio.qc(self.mp3(d, "s", dur=150, sil=(20, 80)), "Probatux em 5 Minutos"); self.assertFalse(r["ok"]); self.assertTrue(any("silêncio" in f for f in r["falhas"]))
    def test_corrompido_e_ausente(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x.mp3"); open(p, "wb").write(b"lixo" * 1000)
            self.assertFalse(audio.qc(p)["ok"]); self.assertFalse(audio.qc(os.path.join(d, "nada.mp3"))["ok"])
    def test_duplicado(self):
        with tempfile.TemporaryDirectory() as d:
            m = self.mp3(d, "a", dur=150); sha = audio.qc(m, "Probatux em 5 Minutos")["metricas"]["sha256"]
            r = audio.qc(m, "Probatux em 5 Minutos", conhecidos_sha=(sha,)); self.assertFalse(r["ok"]); self.assertIn("episódio duplicado", r["falhas"])
    def test_mudo(self):
        with tempfile.TemporaryDirectory() as d:
            w = os.path.join(d, "m.wav"); tom(w, dur=150, nivel=0.0); subprocess.run(["ffmpeg", "-v", "error", "-i", w, d + "/m.mp3"])
            self.assertFalse(audio.qc(d + "/m.mp3", "Probatux em 5 Minutos")["ok"])

class FilaT(unittest.TestCase):
    def test_idempotencia_retentativa_interruptor(self):
        with tempfile.TemporaryDirectory() as d:
            f = Fila(d + "/f.sqlite")
            a, n1 = f.enfileirar(PEDIDO, "fake"); b, n2 = f.enfileirar(PEDIDO, "fake")
            self.assertEqual(a, b); self.assertTrue(n1); self.assertFalse(n2)
            j = f.proximo(); f.falhou(j["id"], "erro"); self.assertEqual(f.contagem(), {"pendente": 1})
            open(d + "/PARAR_AUDIO", "w").close(); self.assertIsNone(f.proximo())
            os.remove(d + "/PARAR_AUDIO")
            for _ in range(3):
                j = f.proximo()
                if j: f.falhou(j["id"], "erro")
            self.assertEqual(f.contagem(), {"reprovado": 1})
    def test_recuperacao_de_travado(self):
        with tempfile.TemporaryDirectory() as d:
            f = Fila(d + "/f.sqlite"); f.enfileirar(PEDIDO, "fake"); f.proximo()
            f.db.execute("UPDATE jobs SET atualizado='2000-01-01T00:00:00+00:00'"); f.db.commit()
            self.assertEqual(f.recuperar_travados(), 1); self.assertEqual(f.contagem(), {"pendente": 1})

class Pipe(unittest.TestCase):
    def test_ponta_a_ponta_com_motor_fake(self):
        with tempfile.TemporaryDirectory() as d:
            f = Fila(d + "/f.sqlite"); f.enfileirar(PEDIDO, "fake"); j = f.proximo()
            r = pipeline.produzir(j, {"fake": Fake()}, d + "/mp3", {"motores": ["fake"]})
            self.assertEqual(r["estado"], "aprovado", r.get("qc")); self.assertTrue(os.path.exists(r["episodio"]["arquivo"]))
            self.assertFalse(r["episodio"]["publicavel"]); self.assertTrue(r["episodio"]["voz_ia"])
    def test_sem_homologacao_nao_gera(self):
        with tempfile.TemporaryDirectory() as d:
            f = Fila(d + "/f.sqlite"); f.enfileirar(PEDIDO, "fake"); j = f.proximo()
            r = pipeline.produzir(j, {"fake": Fake()}, d + "/mp3", {"motores": []})
            self.assertEqual(r["estado"], "aguardando_motor"); self.assertFalse(os.path.exists(d + "/mp3"))

class Cat(unittest.TestCase):
    def test_reconciliacao_nao_perde_nem_duplica(self):
        cat = {"versao_contrato": "x", "arquivos": [{"drive_id": "a", "sha256": "1", "disciplina": "Direito Penal", "arquivo_original": "a.m4a", "duracao_s": 10, "estado_revisao": "p", "estado_direitos": "p"}]}
        novos = [{"drive_id": "a", "sha256": "1"}, {"drive_id": "b", "sha256": "2", "arquivo_original": "Nova_aula.m4a", "disciplina": "Ética", "caminho": "c", "bytes": 1, "duracao_s": 5, "codec": "aac", "formato_real": "m4a", "decodificacao_integral_ok": True},
                 {"drive_id": "c", "sha256": "2", "arquivo_original": "Copia.m4a", "disciplina": "Ética", "caminho": "c", "bytes": 1, "duracao_s": 5, "codec": "aac", "formato_real": "m4a", "decodificacao_integral_ok": True}]
        o = catalogo.reconciliar(cat, novos)
        self.assertEqual(o["resumo"]["episodios"], 2); self.assertEqual(o["resumo"]["duplicatas_ignoradas"], 2)
        self.assertEqual(o["arquivos"][0]["classe_qualidade"], "referencia_qualidade"); self.assertEqual(o["arquivos"][0]["estado_publicacao"], "nao_publicado")
        self.assertEqual(catalogo.episodio_id("b"), o["arquivos"][1]["episodio_id"])

if __name__ == "__main__":
    unittest.main()


class TestMultimotorEFonetica(unittest.TestCase):
    def test_marca_e_datas(self):
        from fabrica_audio import pron
        t = pron.preparar_fala("A PROBATUX informa: prova em 24/12/2026 às 14h30, R$ 1.234,56, art. 5º.")
        self.assertIn("Probátus", t)
        self.assertIn("vinte e quatro de dezembro", t)
        self.assertIn("artigo quinto", t)
        self.assertIn("mil duzentos e trinta e quatro reais e cinquenta e seis centavos", t)

    def test_candidata_pode_ser_excluida(self):
        from fabrica_audio import pron
        self.assertEqual(pron.preparar_fala("IBFC", usar_candidatas=False), "IBFC")
        self.assertEqual(pron.preparar_fala("Cebraspe", usar_candidatas=False), "Cebráspe")   # homologada vale sempre
        self.assertEqual(pron.preparar_fala("IBFC", variante={"IBFC": "ibê-éfe-cê"}), "ibê-éfe-cê")

    def test_selecao_exige_homologacao_e_franquia(self):
        import tempfile, os
        from fabrica_audio import multimotor as mm
        cfg = {"a": {"unidade": "caracteres", "franquia": 100, "margem": 0.5}, "b": {"unidade": "caracteres", "franquia": None}}
        perfis = {"radar": {"principal": "a", "secundario": "b"}}
        d = tempfile.mkdtemp(); f = mm.Franquias(os.path.join(d, "x.db"), cfg)
        self.assertIsNone(mm.escolher("radar", perfis, {}, f, "x" * 10))          # nada homologado => fila
        hom = {"a": {"radar": {"homologado": True}}, "b": {"radar": {"homologado": True}}}
        self.assertEqual(mm.escolher("radar", perfis, hom, f, "x" * 10)[0], "a")
        f.registrar("a", 45)
        self.assertEqual(mm.escolher("radar", perfis, hom, f, "x" * 10)[0], "b")  # 45+10 > 50 => cai para o secundário


class TestIntegPND(unittest.TestCase):
    def setUp(self):
        import tempfile, os
        from fabrica_audio import fila
        self.d = tempfile.mkdtemp(); self.f = fila.Fila(os.path.join(self.d, "f.db"))
        self.item = {"id": "n1", "titulo": "Lei X é sancionada", "texto": "Texto aprovado.", "publicavel": True,
                     "avisos_ao_leitor": ["Projeto de lei não é lei."], "categoria_portal": {"rotulo": "Justiça e legislação"}}

    def test_idempotencia_e_retificacao(self):
        from fabrica_audio import integ_pnd as p
        r1 = p.sincronizar({"itens": [self.item]}, self.f, "fake"); r2 = p.sincronizar({"itens": [self.item]}, self.f, "fake")
        self.assertEqual((r1["enfileirados"], r2["ja_existentes"]), (1, 1))
        ret = dict(self.item, atualizacao={"retificacoes": ["corrigido o artigo citado"]})
        self.assertEqual(p.sincronizar({"itens": [ret]}, self.f, "fake")["enfileirados"], 1)

    def test_nao_publicavel_so_em_previa_e_marcado(self):
        from fabrica_audio import integ_pnd as p
        it = dict(self.item, publicavel=False)
        self.assertEqual(len(p.sincronizar({"itens": [it]}, self.f, "fake")["recusados"]), 1)
        ped, _ = p.pedido_de_item(it, previa=True)
        self.assertEqual(ped["autorizacao"], "teste_interno_nao_publicar")
        self.assertIn("Aviso ao leitor", ped["roteiro"][0]["texto"])


class TestAzureEGuarda(unittest.TestCase):
    def test_ssml_voz_escapa_e_escolhe_voz(self):
        from fabrica_audio import pron
        x = pron.ssml_voz("A & B <c>", "pt-BR-FranciscaNeural")
        self.assertIn('<voice name="pt-BR-FranciscaNeural">', x); self.assertIn("A &amp; B &lt;c&gt;", x)
    def test_guarda_para_no_limite_interno(self):
        import tempfile, os
        from fabrica_audio import motores
        from fabrica_audio.multimotor import Franquias, Guardado, LimiteInterno
        cfg = {"x": {"unidade": "caracteres", "periodo": "mes", "franquia": 100, "margem": 0.8}}
        with tempfile.TemporaryDirectory() as d:
            fr = Franquias(os.path.join(d, "f.sqlite"), cfg)
            g = Guardado(motores.Fake(), fr, "x")
            g.sintetizar("a" * 50, "A", os.path.join(d, "1.wav"))
            with self.assertRaises(LimiteInterno):
                g.sintetizar("b" * 40, "A", os.path.join(d, "2.wav"))   # 50+40 > 80
            self.assertEqual(fr.usado("x"), 50)
