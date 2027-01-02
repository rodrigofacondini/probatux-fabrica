import os, sys, json, shutil, tempfile, unittest, csv
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from PIL import Image, ImageDraw
from fabrica import banco_visual as bv, portal

def img(caminho, seed=0, w=1800, h=1000, padrao="a"):
    import random
    rnd = random.Random(seed * 7 + (1 if padrao == "a" else 2)); im = Image.new("RGB", (w, h), (30, 60, 90)); d = ImageDraw.Draw(im)
    for _ in range(60):
        x, y = rnd.randrange(w), rnd.randrange(h); d.rectangle([x, y, x + rnd.randrange(50, 500), y + rnd.randrange(50, 400)], fill=tuple(rnd.randrange(256) for _ in range(3)))
    im.save(caminho, "JPEG", quality=92)

class TestBancoVisual(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp(); self.lote = os.path.join(self.t, "Lote 01 — Economia, Finanças e Trabalho"); os.makedirs(self.lote)
        img(os.path.join(self.lote, "L01-001.jpg"), 1, padrao="a"); img(os.path.join(self.lote, "L01-002.jpg"), 40, padrao="b")
        shutil.copy(os.path.join(self.lote, "L01-001.jpg"), os.path.join(self.lote, "L01-003-copia.jpg"))
        with open(os.path.join(self.lote, "manifesto.csv"), "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f, delimiter=";"); w.writerow(["ID", "Arquivo", "Título", "Descrição", "Assuntos", "Entidades", "Tipo", "Estado"])
            w.writerow(["L01-001", "L01-001.jpg", "Balança comercial", "Gráfico abstrato de exportações", "balança comercial; exportações; PIB", "IBGE; Banco Central", "IA", ""])
            w.writerow(["L01-002", "L01-002.jpg", "Mercado de trabalho", "Vagas e desemprego", "desemprego; emprego formal", "", "", ""])
            w.writerow(["L01-003", "L01-003-copia.jpg", "Cópia", "", "teste", "", "", ""])
            w.writerow(["L01-004", "nao-existe.jpg", "Sem arquivo", "", "x", "", "", ""])
        self.kw = dict(saida=os.path.join(self.t, "s"), estado_arq=os.path.join(self.t, "e.json"), arq_catalogo=os.path.join(self.t, "c.json"), relatorio_dir=os.path.join(self.t, "r"))
    def tearDown(self): shutil.rmtree(self.t)

    def test_importa_preserva_id_e_detecta_duplicidade(self):
        r = bv.processar_lote(self.lote, **self.kw)
        self.assertEqual(sorted(r["importadas"]), ["L01-001", "L01-002"])
        self.assertEqual(r["duplicadas"][0]["igual_a"], "L01-001")
        self.assertEqual(r["invalidas"][0]["id"], "L01-004")
        cat = json.load(open(self.kw["arq_catalogo"]))
        i = cat["BV-L01-001"]
        self.assertEqual(i["id_original"], "L01-001"); self.assertEqual(i["lote"], "01"); self.assertEqual(i["tipo_imagem"], "ilustracao_ia")
        self.assertEqual(i["assuntos"], ["balança comercial", "exportações", "PIB"]); self.assertEqual(i["entidades"], ["IBGE", "Banco Central"])
        self.assertEqual(i["estado"], "pendente"); self.assertFalse(i["publicada"])
        self.assertIn("noticia_card", i["variantes"])

    def test_incremental_sem_reimportar_e_promocao(self):
        bv.processar_lote(self.lote, **self.kw)
        r2 = bv.processar_lote(self.lote, **self.kw)
        self.assertEqual(r2["importadas"], []); self.assertEqual(sorted(r2["ja_importadas"]), ["L01-001", "L01-002"])
        r3 = bv.processar_lote(self.lote, estado_padrao="aprovada", **self.kw)
        self.assertEqual(sorted(r3["promovidas"]), ["L01-001", "L01-002"])
        self.assertEqual(json.load(open(self.kw["arq_catalogo"]))["BV-L01-001"]["estado"], "aprovada")

    def test_conflito_de_id(self):
        bv.processar_lote(self.lote, **self.kw)
        img(os.path.join(self.lote, "L01-002.jpg"), 77, padrao="a")
        r = bv.processar_lote(self.lote, **self.kw)
        self.assertEqual(r["conflitos"][0]["id"], "L01-002")

    def test_lote_novo_sem_codigo_extra_e_quase_duplicada(self):
        bv.processar_lote(self.lote, **self.kw)
        l2 = os.path.join(self.t, "lote-02"); os.makedirs(l2)
        im = Image.open(os.path.join(self.lote, "L01-002.jpg")).resize((1700, 944)); im.save(os.path.join(l2, "L02-001.jpg"), quality=70)
        img(os.path.join(l2, "L02-002.jpg"), 13, padrao="b", w=1900, h=1100)
        json.dump({"itens": [{"id": "L02-001", "arquivo": "L02-001.jpg", "titulo": "Quase igual", "assuntos": ["x"]},
                             {"id": "L02-002", "arquivo": "L02-002.jpg", "titulo": "Eleições", "assuntos": "eleições, voto", "entidades": "TSE", "tipo": "fotografia"}]}, open(os.path.join(l2, "manifest.json"), "w"))
        r = bv.processar_lote(l2, **self.kw)
        self.assertEqual(r["lote"], "02")
        self.assertEqual(r["duplicadas"][0]["tipo"], "quase_identica")
        cat = json.load(open(self.kw["arq_catalogo"]))
        self.assertEqual(cat["BV-L02-002"]["tipo_imagem"], "fotografia_ilustrativa"); self.assertEqual(cat["BV-L02-002"]["tema"], "politica-administracao-justica")
        self.assertIn("armazenamento", r); self.assertGreater(r["armazenamento"]["bytes_variantes"], 0)

    def test_ia_nao_pode_ser_fato_real_e_documental_exige_credito(self):
        p = portal.validar(os.path.join(self.lote, "L01-001.jpg"), dict(tema="t", finalidade="f", origem="o", licenca="propria", estado="aprovada", tipo_imagem="ilustracao_ia", fato_real=True))
        self.assertTrue(any("IA" in x for x in p))
        p = portal.validar(os.path.join(self.lote, "L01-001.jpg"), dict(tema="t", finalidade="f", origem="o", licenca="cc0", estado="aprovada", tipo_imagem="fotografia_documental"))
        self.assertTrue(any("documental" in x for x in p))

    def test_indice_publico_traz_transparencia_e_so_aprovadas(self):
        class R:  # armazenamento falso
            def put(s, c, f): pass
            def url(s, c): return "https://x/" + c
        bv.processar_lote(self.lote, estado_padrao="aprovada", r2=R(), **self.kw)
        cat = json.load(open(self.kw["arq_catalogo"]))
        pub = portal.indice_publico(cat)
        # L01-002 não declara tipo: NÃO vira IA nem foto; fica 'origem_indeterminada', pendente, fora do índice público (A05-R1)
        self.assertEqual([x["id_original"] for x in pub["itens"]], ["L01-001"])
        self.assertEqual(cat["BV-L01-002"]["tipo_imagem"], "origem_indeterminada"); self.assertEqual(cat["BV-L01-002"]["estado"], "pendente")
        it = [x for x in pub["itens"] if x["id_original"] == "L01-001"][0]
        self.assertEqual(it["rotulo_tipo"], "Imagem ilustrativa gerada por inteligência artificial"); self.assertIn("assuntos", it)

if __name__ == "__main__": unittest.main()
