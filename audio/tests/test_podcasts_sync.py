import hashlib, json, os, shutil, subprocess, tempfile, unittest
from unittest import mock
from fabrica_audio import podcasts_sync as P

CFG = json.load(open(os.path.join(os.path.dirname(__file__), "..", "dados", "podcasts_pastas.json")))
PASTA = P.PASTA_MIME

def arq(i, nome, md5="m", t="1", size="100"):
    return {"id": i, "name": nome, "mimeType": "audio/mpeg", "md5Checksum": md5, "size": size, "createdTime": t}

def pasta(i, nome):
    return {"id": i, "name": nome, "mimeType": PASTA}

class Puros(unittest.TestCase):
    def test_titulo(self):
        self.assertEqual(P.titulo_de("A_vítima_pode_desistir_da_ação_penal_.m4a"), "A vítima pode desistir da ação penal?")
        self.assertEqual(P.titulo_de("Pontuação,_suspensão_e_cassação_da_CNH.m4a"), "Pontuação, suspensão e cassação da CNH")
    def test_proximo_id(self):
        self.assertEqual(P.proximo_id("con", ["con-01", "con-12", "adm-10"]), "con-13")
        self.assertEqual(P.proximo_id("ctb", ["con-01"]), "ctb-01")
    def test_categoria_nova_sem_cadastro(self):
        d = P.categoria_config(CFG, "Direito Ambiental & Clima")
        self.assertEqual(d["disciplina"], "Direito Ambiental & Clima"); self.assertEqual(d["prefixo"], "direito-ambiental-clima")
    def test_ignorar_com_texto(self):
        for n in ("COM TEXTO", "Direito Penal (com texto)", "ARQUIVO DE TEXTO"): self.assertTrue(P.pasta_ignorada(n, CFG), n)
        self.assertFalse(P.pasta_ignorada("Direito Penal", CFG))
    def test_planejar_ids_sequenciais_e_duplicados(self):
        cat = {"itens": [{"id": "ctb-01", "origem_drive_id": "velho"}]}
        ach = [(arq("velho", "A.m4a", "a"), "CTB"), (arq("n2", "B_.m4a", "b", "3"), "CTB"), (arq("n1", "C.m4a", "c", "2"), "CTB"), (arq("n3", "C_copia.m4a", "c", "4"), "CTB")]
        novos, av = P.planejar(ach, cat, CFG, {"vistos": {}})
        self.assertEqual([(n["id"], n["titulo"]) for n in novos], [("ctb-02", "C"), ("ctb-03", "B?")]); self.assertTrue(any("repetido" in a for a in av))
    def test_renomeado_ou_movido_nao_republica(self):
        i = CFG["ja_publicados_drive_ids"][0]
        novos, _ = P.planejar([(arq(i, "Nome novo.m4a"), "Outra Pasta")], {"itens": []}, CFG, {"vistos": {}})
        self.assertEqual(novos, [])
        novos, _ = P.planejar([(arq("x1", "a.m4a", "m1"), "Pasta Nova")], {"itens": []}, CFG, {"vistos": {"x1": {"md5": "m1"}}})
        self.assertEqual(novos, [])

class FakeDrive(unittest.TestCase):
    """Drive simulado: pasta nova nunca cadastrada, vídeo, PDF, COM TEXTO, contêiner."""
    def setUp(self):
        self.arvore = {
            CFG["pasta_raiz_id"]: [pasta("p1", "Direito Ambiental"), pasta("p2", "COM TEXTO"), pasta("p3", "Outras matérias"), pasta("p4", "Direito Penal"), arq("solto", "solto.m4a")],
            "p1": [arq("a1", "Princípio_da_precaução.m4a", "m-a1"), arq("v1", "aula.mp4", "m-v"), arq("d1", "roteiro.pdf", "m-d"), pasta("p1s", "Subtema")],
            "p1s": [arq("a2", "Licenciamento_ambiental_.mp3", "m-a2")],
            "p2": [arq("t1", "transcricao.m4a", "m-t")],
            "p3": [pasta("p3a", "Filosofia")],
            "p3a": [arq("f1", "Ética_e_moral.m4a", "m-f1")],
            "p4": [arq(CFG["ja_publicados_drive_ids"][0], "ja.m4a", "m-ja")],
        }
    def test_varredura(self):
        rel = {"ignorados": []}
        with mock.patch.object(P, "listar", lambda pid, tok: self.arvore.get(pid, [])):
            ach = P.varrer(CFG, "t", rel)
        ids = sorted((f["id"], c) for f, c in ach)
        self.assertEqual(ids, sorted([("a1", "Direito Ambiental"), ("a2", "Direito Ambiental"), ("f1", "Filosofia"), (CFG["ja_publicados_drive_ids"][0], "Direito Penal")]))
        motivos = {i["nome"]: i["motivo"] for i in rel["ignorados"]}
        self.assertIn("vídeo", motivos["aula.mp4"]); self.assertIn("documento", motivos["roteiro.pdf"])
        self.assertTrue(any(i["nome"] == "COM TEXTO" for i in rel["ignorados"])); self.assertNotIn("transcricao.m4a", motivos)
        self.assertIn("solto.m4a", motivos)

    def test_ponta_a_ponta(self):
        tmp = tempfile.mkdtemp(); r2 = os.path.join(tmp, "r2"); os.makedirs(r2 + "/audio/_estado"); os.makedirs(r2 + "/audio/podcasts/aprovados")
        json.dump({"versao": 1, "itens": []}, open(r2 + "/audio/catalogo-publico.json", "w"))
        wav = os.path.join(tmp, "x.m4a"); subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=d=2", "-c:a", "aac", wav, "-y"], check=True)
        conteudo = open(wav, "rb").read()
        for a in ("a1", "a2", "f1"): pass
        md5 = hashlib.md5(conteudo).hexdigest()
        for lista in self.arvore.values():
            for f in lista:
                if f["id"] in ("a1", "f1"): f["md5Checksum"] = md5 if f["id"] == "a1" else hashlib.md5(conteudo + b"x").hexdigest()
                if f["id"] == "a2": f["md5Checksum"] = hashlib.md5(conteudo + b"y").hexdigest()
        corpos = {"a1": conteudo, "f1": conteudo + b"x", "a2": conteudo + b"y"}
        def fake_get(url, tok):
            for i, c in corpos.items():
                if "/files/%s?" % i in url: return c
            raise AssertionError(url)
        def fake_s3_get(b, ep, chave, dst):
            src = os.path.join(r2, chave)
            if os.path.exists(src): shutil.copy(src, dst); return True, ""
            return False, "nao existe"
        def fake_s3_put(b, ep, origem, chave, ctype, cache=None):
            os.makedirs(os.path.dirname(os.path.join(r2, chave)), exist_ok=True); shutil.copy(origem, os.path.join(r2, chave)); self.tipos[chave] = ctype
        self.tipos = {}
        env = {"GOOGLE_ACCESS_TOKEN": "t", "BUCKET": "b", "ENDPOINT": "e"}
        with mock.patch.dict(os.environ, env), mock.patch.object(P, "listar", lambda pid, tok: self.arvore.get(pid, [])), mock.patch.object(P, "get", fake_get), \
             mock.patch.object(P, "s3_get", fake_s3_get), mock.patch.object(P, "s3_put", fake_s3_put):
            rc = P.main(["--dados", os.path.join(os.path.dirname(__file__), "..", "dados"), "--saida", os.path.join(tmp, "out")])
            self.assertEqual(rc, 0)
            cat = json.load(open(r2 + "/audio/catalogo-publico.json"))["itens"]
            self.assertEqual(sorted(i["id"] for i in cat), ["direito-ambiental-01", "direito-ambiental-02", "filosofia-01"])
            self.assertEqual({i["disciplina"] for i in cat}, {"Direito Ambiental", "Filosofia"})
            self.assertEqual(self.tipos["audio/podcasts/aprovados/direito-ambiental-01.mp3"], "audio/mpeg")
            self.assertEqual(self.tipos["audio/podcasts/aprovados/direito-ambiental-02.m4a"], "audio/mp4")
            self.assertEqual(sorted(i["titulo"] for i in cat), ["Licenciamento ambiental?", "Princípio da precaução", "Ética e moral"])
            log = json.load(open(r2 + "/audio/_estado/podcasts-sync-log.json"))[-1]
            self.assertTrue(log["ignorados"]); self.assertEqual(len(log["publicados"]), 3)
            # 2ª rodada: nada novo, mesmo após renomear um arquivo no Drive
            self.arvore["p1"][0]["name"] = "Renomeado.m4a"
            rc = P.main(["--dados", os.path.join(os.path.dirname(__file__), "..", "dados"), "--saida", os.path.join(tmp, "out2")])
            self.assertEqual(rc, 0); self.assertEqual(len(json.load(open(r2 + "/audio/catalogo-publico.json"))["itens"]), 3)
            # falha transitória: download falha, nada entra no catálogo e a rodada seguinte recupera
            self.arvore["p1"].append(arq("a3", "Novo.m4a", hashlib.md5(conteudo + b"z").hexdigest())); corpos["a3"] = conteudo + b"z"
            falhas = {"n": 0}
            def get_instavel(url, tok):
                if "/files/a3?" in url and falhas["n"] == 0: falhas["n"] += 1; raise OSError("queda de rede")
                return fake_get(url, tok)
            with mock.patch.object(P, "get", get_instavel):
                rc = P.main(["--dados", os.path.join(os.path.dirname(__file__), "..", "dados"), "--saida", os.path.join(tmp, "out3")])
            self.assertEqual(rc, 1); self.assertEqual(len(json.load(open(r2 + "/audio/catalogo-publico.json"))["itens"]), 3)
            rc = P.main(["--dados", os.path.join(os.path.dirname(__file__), "..", "dados"), "--saida", os.path.join(tmp, "out4")])
            self.assertEqual(rc, 0); self.assertEqual(len(json.load(open(r2 + "/audio/catalogo-publico.json"))["itens"]), 4)
        shutil.rmtree(tmp)
