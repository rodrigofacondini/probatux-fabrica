"""Importação do acervo com manifestos no formato REAL dos 11 lotes (A05-R1): esquemas diferentes, versões, subpastas, nomes genéricos por hash."""
import os, sys, json, shutil, tempfile, unittest, hashlib
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from PIL import Image, ImageDraw
from fabrica import banco_visual as bv, manifestos_bv as mb, portal


def img(caminho, seed, w=1800, h=1000, fmt="JPEG"):
    import random
    rnd = random.Random(seed * 13 + 5); im = Image.new("RGB", (w, h), (20 + seed % 200, 60, 90)); d = ImageDraw.Draw(im)
    for _ in range(70):
        x, y = rnd.randrange(w), rnd.randrange(h); d.rectangle([x, y, x + rnd.randrange(50, 500), y + rnd.randrange(50, 400)], fill=tuple(rnd.randrange(256) for _ in range(3)))
    os.makedirs(os.path.dirname(caminho), exist_ok=True); im.save(caminho, fmt)
    return hashlib.sha256(open(caminho, "rb").read()).hexdigest()


def gravar(caminho, obj):
    os.makedirs(os.path.dirname(caminho), exist_ok=True); json.dump(obj, open(caminho, "w", encoding="utf-8"), ensure_ascii=False)


class TestAcervoReal(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp(); self.raiz = os.path.join(self.t, "Banco Visual Permanente")
        self.kw = dict(saida=os.path.join(self.t, "s"), estado_arq=os.path.join(self.t, "e.json"), arq_catalogo=os.path.join(self.t, "c.json"), relatorio_dir=os.path.join(self.t, "r"), complementos_dir=os.path.join(self.t, "compl"))
        # Lote 02 (esquema 'imagens' + matriz_pendente): 1 IA depositada + BV-POL-037 bloqueada
        l2 = os.path.join(self.raiz, "02 — Política, Administração Pública e Justiça")
        h = img(os.path.join(l2, "BV-POL-001-democracia.png"), 1, fmt="PNG")
        base = {"ordem": "PA-DG-BANCO-VISUAL-002", "lote": "02 — Política", "imagens": [
            {"identificador": "BV-POL-001", "arquivo": "BV-POL-001-democracia.png", "assunto_principal": "Democracia representativa", "categoria": "Política", "palavras_chave": ["legislativo", "cidadania"],
             "instituicoes_localidades": "Brasil; instituição legislativa fictícia.", "legenda": "Plenário genérico.", "texto_alternativo": "Plenário.", "origem": "Imagem ilustrativa gerada por IA", "sha256": h,
             "drive_id": "abc", "status": "GERADA_DEPOSITADA_VERIFICADA"},
            {"identificador": "BV-POL-002", "arquivo": "BV-POL-002-eleicoes.png", "assunto_principal": "Eleições", "categoria": "Política", "palavras_chave": ["voto"], "origem": "Imagem ilustrativa gerada por IA",
             "status": "GERADA_DEPOSITADA_VERIFICADA", "drive_id": "def"}]}
        gravar(os.path.join(l2, "BV-POL-L02-Manifesto-CP03.json"), {**base, "imagens": base["imagens"][:1]})
        gravar(os.path.join(l2, "BV-POL-L02-Manifesto-CP05-Parcial.json"), {**base, "matriz_pendente": [{"identificador": "BV-POL-037", "assunto_principal": "Justiça Eleitoral", "status": "BLOQUEADA — geração rejeitada", "impedimento": "moderation_blocked"}]})
        # Lote 03: arquivo de nome genérico reconhecido pelo sha256; um 'pendente: quota' com arquivo presente; um realmente pendente
        l3 = os.path.join(self.raiz, "03 — Segurança, Sociedade e Educação")
        h3 = img(os.path.join(l3, "Imagem ChatGPT 1_01_2027, 21_44_44.png"), 3, fmt="PNG")
        gravar(os.path.join(l3, "BV-SOC-03-Manifesto-Parcial.json"), {"ordem": "PA-DG-BANCO-VISUAL-003", "itens": [
            {"identificador": "BV-SOC-002", "arquivo": "BV-SOC-002-investigacao.png", "assunto_principal": "Investigação policial", "categoria": "Segurança pública", "palavras_chave": ["polícia judiciária"],
             "instituicoes_localidades": "Polícia investigativa genérica; Brasil", "legenda": "Investigadores.", "texto_alternativo": "Dois investigadores.", "origem": "Imagem ilustrativa gerada por IA", "sha256": h3,
             "status_drive": "pendente: quota de armazenamento excedida"},
            {"identificador": "BV-SOC-020", "assunto_principal": "Atendimento a emergências", "categoria": "Segurança pública", "status_drive": "pendente", "origem": None}]})
        # Lote 06: foto real (CC0, Wikimedia) + subpasta com a versão editorial IA do mesmo ativo
        l6 = os.path.join(self.raiz, "06 — Instituições e Prédios Públicos")
        h6 = img(os.path.join(l6, "BV-INS-001-stf.jpg"), 6)
        gravar(os.path.join(l6, "BV-INS-Manifesto.json"), {"schema": "probatux-banco-visual-documental/1", "ordem": "PA-DG-BANCO-VISUAL-006", "pendentes": ["BV-INS-016"], "itens": [
            {"identificador": "BV-INS-001", "instituicao": "Supremo Tribunal Federal — STF", "categoria": "Instituições federais", "status": "concluido", "arquivo": "BV-INS-001-stf.jpg", "orgao": "Sede do Supremo Tribunal Federal",
             "localizacao": "Brasília, DF", "palavras_chave": ["fachada"], "legenda": "Sede do STF.", "texto_alternativo": "Edifício do STF.", "autor": "Daderot", "fonte_original": "Wikimedia Commons",
             "url_fonte_original": "https://commons.wikimedia.org/wiki/File:STF.JPG", "titulo_original": "STF.JPG", "licenca": "CC0", "url_licenca": "http://creativecommons.org/publicdomain/zero/1.0/",
             "origem": "documental — fotografia real", "credito_publicacao": "Daderot — CC0 — https://commons.wikimedia.org/wiki/File:STF.JPG", "sha256": h6, "drive": {"id": "x1", "url": "https://drive.google.com/file/d/x1/view"}},
            {"identificador": "BV-INS-016", "instituicao": "Ministério da Fazenda", "categoria": "Instituições federais", "status": "pendente"}]})
        sub = os.path.join(l6, "Versão editorial — imagens ilustrativas IA")
        hia = img(os.path.join(sub, "BV-INS-001-supremo-tribunal-federal-ia.png"), 61, fmt="PNG"); hia16 = img(os.path.join(sub, "BV-INS-016-ministerio-da-fazenda-ia.png"), 62, fmt="PNG")
        open(os.path.join(sub, "BV-INS-SHA256-IA-R01.txt"), "w").write(f"{hia} BV-INS-001-supremo-tribunal-federal-ia.png\n{hia16} BV-INS-016-ministerio-da-fazenda-ia.png\n")
        # Lote 08: sem campo 'origem' (foto real pela autoria+fonte+licença+arquivo original); Lote 10: NASA (licença a confirmar) e IA retida
        l8 = os.path.join(self.raiz, "08 — Turismo e Patrimônio Brasileiro")
        h8 = img(os.path.join(l8, "BV-TUR-001-cristo.jpg"), 8)
        gravar(os.path.join(l8, "BV-TUR-008-Manifesto.json"), {"ordem": "PA-DG-BANCO-VISUAL-008", "total": 1, "fotografias": [
            {"id": "BV-TUR-001", "arquivo": "BV-TUR-001-cristo.jpg", "destino": "Cristo Redentor", "municipio_referencia": "Rio de Janeiro", "estado": "RJ", "regiao": "Sudeste", "palavras_chave": ["Cristo Redentor"],
             "legenda": "Cristo Redentor.", "alt": "Cristo.", "autor": "Donatas", "fonte": "Wikimedia Commons", "pagina": "https://commons.wikimedia.org/wiki/File:Cristo.jpg",
             "original": "https://upload.wikimedia.org/x.jpg", "licenca": "CC BY-SA 4.0", "url_licenca": "https://creativecommons.org/licenses/by-sa/4.0", "credito": "Cristo.jpg — Donatas, Wikimedia Commons, CC BY-SA 4.0",
             "sha256": h8, "drive": "https://drive.google.com/file/d/zzzzzzzzzzzzzzzzzzzz/view"}]})
        l10 = os.path.join(self.raiz, "10 — Turismo e Patrimônio Mundial")
        h10 = img(os.path.join(l10, "BV-TMW-048-recife.jpg"), 10); h10r = img(os.path.join(l10, "BV-TMW-039-burj-ia.png"), 101, fmt="PNG")
        gravar(os.path.join(l10, "BV-TMW-L10-Manifesto-CP06-Hibrido.json"), {"ordem": "PA-DG-BANCO-VISUAL-010", "checkpoint": "CP06", "registros": [
            {"identificador": "BV-TMW-048", "arquivo": "BV-TMW-048-recife.jpg", "patrimonio": "Grande Barreira de Corais", "pais": "Austrália", "continente": "Oceania", "assuntos_palavras_chave": ["recife"],
             "legenda": "Barreira de corais.", "texto_alternativo": "Corais.", "autor": "NASA/JSC", "fonte": "NASA Earth Observatory", "url_fonte_original": "https://science.nasa.gov/x",
             "origem_documental": "Fotografia real de astronauta, versão publicada pela NASA.", "licenca_fotografia": "Uso educacional conforme NASA Images and Media Usage Guidelines", "sha256": h10, "drive_id": "n1", "status": "DEPOSITADO_INTEGRIDADE_VERIFICADA"},
            {"identificador": "BV-TMW-039", "arquivo": "BV-TMW-039-burj-ia.png", "patrimonio": "Burj Khalifa", "pais": "Emirados Árabes", "assuntos_palavras_chave": ["arranha-céu"], "legenda": "Recriação IA.", "texto_alternativo": "Torre.",
             "origem_documental": "NÃO DOCUMENTAL — recriação ilustrativa gerada por IA.", "sha256": h10r, "drive_id": "n2", "status": "ILUSTRACAO_IA_RETIDA_DEPOSITADA_VERIFICADA"}]})

    def tearDown(self): shutil.rmtree(self.t)

    def rodar(self, **k): return {r["lote"]: r for r in bv.processar_acervo(self.raiz, **self.kw, **k)}

    def test_lotes_reconhecidos_por_numero_inicial_e_schemas_diferentes(self):
        r = self.rodar()
        self.assertEqual(sorted(r), ["02", "03", "06", "08", "10"])
        self.assertEqual(r["02"]["importadas"], ["BV-POL-001"])

    def test_bv_pol_037_registrada_como_ausente(self):
        r = self.rodar()["02"]
        self.assertEqual([a["id"] for a in r["ausentes"]], ["BV-POL-037"])
        self.assertIn("moderation_blocked", r["ausentes"][0]["motivo"])

    def test_arquivo_generico_e_reconhecido_pelo_hash(self):
        r = self.rodar()["03"]
        self.assertEqual(r["importadas"], ["BV-SOC-002"]); self.assertEqual(r["reconciliadas_por_hash"][0]["arquivo"], "Imagem ChatGPT 1_01_2027, 21_44_44.png")
        self.assertEqual(r["nao_depositadas"][0]["id"], "BV-SOC-020")

    def test_foto_real_cc0_e_versao_ia_na_subpasta_sem_perder_ids(self):
        r = self.rodar()["06"]
        self.assertEqual(sorted(r["importadas"]), ["BV-INS-001", "BV-INS-001-IA", "BV-INS-016"])
        cat = json.load(open(self.kw["arq_catalogo"]))
        self.assertEqual(cat["BV-INS-001"]["tipo_imagem"], "fotografia_documental"); self.assertEqual(cat["BV-INS-001"]["licenca"], "cc0")
        self.assertIn("Supremo Tribunal Federal", cat["BV-INS-001"]["entidades"]); self.assertIn("STF", cat["BV-INS-001"]["entidades"]); self.assertEqual(cat["BV-INS-001"]["geografia"]["uf"], "DF")
        self.assertEqual(cat["BV-INS-001-IA"]["tipo_imagem"], "ilustracao_ia"); self.assertEqual(cat["BV-INS-001-IA"]["versao_alternativa_de"], "BV-INS-001")
        self.assertEqual(cat["BV-INS-016"]["tipo_imagem"], "ilustracao_ia")                        # a foto não existia: a IA ocupa o id original
        self.assertEqual(r["ausentes"], [])                                                        # 016 foi entregue como ilustração IA

    def test_sem_campo_origem_nao_vira_ia_e_foto_real_e_inferida_por_credito(self):
        r = self.rodar(estado_padrao="aprovada")["08"]
        cat = json.load(open(self.kw["arq_catalogo"]))
        i = cat["BV-TUR-001"]; self.assertEqual(i["tipo_imagem"], "fotografia_documental"); self.assertEqual(i["licenca"], "cc_by_sa"); self.assertEqual(i["geografia"]["uf"], "RJ")
        self.assertIn("inferida", i["classificacao_motivo"])

    def test_excecoes_de_licenca_ficam_pendentes_e_retidos_nao_entram(self):
        r = self.rodar(estado_padrao="aprovada")["10"]
        self.assertEqual(r["importadas"], ["BV-TMW-048"]); self.assertEqual([x["id"] for x in r["nao_depositadas"]], ["BV-TMW-039"])
        cat = json.load(open(self.kw["arq_catalogo"]))
        self.assertEqual(cat["BV-TMW-048"]["estado"], "pendente"); self.assertEqual(cat["BV-TMW-048"]["tipo_imagem"], "origem_indeterminada")
        self.assertEqual(r["excecoes"][0]["id"], "BV-TMW-048")

    def test_sha256_divergente_barra_o_ativo_sem_parar_o_lote(self):
        l2 = os.path.join(self.raiz, "02 — Política, Administração Pública e Justiça")
        img(os.path.join(l2, "BV-POL-001-democracia.png"), 999, fmt="PNG")     # conteúdo trocado, manifesto tem o hash antigo
        r = self.rodar()["02"]
        self.assertEqual(r["importadas"], []); self.assertEqual(r["integridade"][0]["id"], "BV-POL-001")

    def test_incremental_segunda_rodada_nao_repete(self):
        self.rodar(); r = self.rodar()
        self.assertTrue(all(not x["importadas"] for x in r.values())); self.assertIn("BV-POL-001", r["02"]["ja_importadas"])

    def test_producao_publica_no_r2_o_que_foi_aprovado_em_homologacao_e_so_isso(self):
        class R:
            def __init__(s): s.puts = []
            def put(s, k, p): s.puts.append(k)
            def url(s, k): return "https://x/" + k
        self.rodar(estado_padrao="aprovada")                    # homologação: aprovada, sem R2
        cat = json.load(open(self.kw["arq_catalogo"])); self.assertFalse(any(v.get("publicada") for v in cat.values()))
        r2 = R(); rels = bv.processar_acervo(self.raiz, estado_padrao="pendente", r2=r2, **self.kw)      # produção: estado padrão pendente NÃO rebaixa o aprovado
        cat = json.load(open(self.kw["arq_catalogo"])); pub = {k for k, v in cat.items() if v.get("publicada")}
        self.assertIn("BV-POL-001", pub); self.assertTrue(r2.puts)
        self.assertTrue(all(cat[k]["estado"] == "aprovada" for k in pub))
        self.assertFalse(any(v.get("publicada") for v in cat.values() if v["estado"] != "aprovada"))      # exceções (licença/indeterminada) seguem fora
        var = lambda: [k for k in r2.puts if '__noticia_' in k]; n = len(var()); outra = bv.processar_acervo(self.raiz, estado_padrao="pendente", r2=r2, **self.kw)
        self.assertEqual(len(var()), n); self.assertFalse(any(x.get("publicadas_no_r2") for x in outra))      # repetir é inofensivo

    def test_classificacao_nunca_assume_ia_por_falta_de_campo(self):
        self.assertEqual(mb.classificar("", "CC0", "x", "http://f")[0], "origem_indeterminada")
        self.assertEqual(mb.classificar("Imagem ilustrativa gerada por IA", None, None, None)[0], "ilustracao_ia")
        self.assertEqual(mb.classificar("NÃO DOCUMENTAL — recriação ilustrativa gerada por IA.", "Não aplicável", None, None)[0], "ilustracao_ia")
        self.assertEqual(mb.classificar("Fotografia documental externa", "CC BY 2.0", "autor", "http://f")[0], "fotografia_documental")
        self.assertEqual(mb.classificar("Fotografia documental externa", "CC BY 2.0", "", "")[0], "origem_indeterminada")


if __name__ == "__main__": unittest.main()
