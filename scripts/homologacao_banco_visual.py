"""Demonstração de homologação do Banco Visual Permanente, ponta a ponta e LOCAL (nada vai ao R2 público; imagens são sintéticas de teste).
Uso: python3 scripts/homologacao_banco_visual.py <caminho do repositório probatux-pnd> <saida.json>"""
import os, sys, json, shutil, tempfile, random, csv, datetime
from PIL import Image, ImageDraw
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(AQUI, ".."))
from fabrica import banco_visual as bv, portal as fp, armazenamento

def arte(caminho, seed, w=1800, h=1000):
    r = random.Random(seed); im = Image.new("RGB", (w, h), (20, 50, 80)); d = ImageDraw.Draw(im)
    for _ in range(50):
        x, y = r.randrange(w), r.randrange(h); d.rectangle([x, y, x + r.randrange(60, 500), y + r.randrange(60, 400)], fill=tuple(r.randrange(256) for _ in range(3)))
    d.text((40, 40), "IMAGEM SINTÉTICA DE TESTE %d" % seed, fill="white"); im.save(caminho, "JPEG", quality=88)

def lote(pasta, nome, linhas, seed0):
    os.makedirs(pasta); cab = ["ID", "Arquivo", "Título", "Descrição", "Assuntos", "Entidades", "Tipo"]
    with open(os.path.join(pasta, "manifesto.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";"); w.writerow(cab)
        for k, (i, t, d, a, e) in enumerate(linhas):
            arte(os.path.join(pasta, i + ".jpg"), seed0 + k); w.writerow([i, i + ".jpg", t, d, a, e, "IA"])

def main(pnd, saida):
    sys.path.insert(0, pnd); from noticias_diarias import portal as P
    t = tempfile.mkdtemp(); ev = {"etapas": []}
    arm = armazenamento.Local(os.path.join(t, "r2-simulado"), "https://homologacao.local")
    kw = dict(saida=os.path.join(t, "saida"), estado_arq=os.path.join(t, "estado.json"), arq_catalogo=os.path.join(t, "catalogo.json"), relatorio_dir=os.path.join(t, "rel"))
    l1 = os.path.join(t, "Lote 01 — Economia, Finanças e Trabalho")
    lote(l1, "01", [("L01-001", "Taxa Selic e juros", "Gráfico abstrato de juros", "taxa Selic; juros; política monetária", "Banco Central; Copom"),
                    ("L01-002", "Desemprego", "Mercado de trabalho", "desemprego; emprego formal", "IBGE"),
                    ("L01-003", "Inflação", "Preços ao consumidor", "inflação; IPCA; preços", "IBGE"),
                    ("L01-004", "Imposto de renda", "Declaração", "imposto de renda; tributação", "Receita Federal"),
                    ("L01-005", "Reforma tributária", "Tributos sobre consumo", "reforma tributária; IBS; CBS", "")], 100)
    r = bv.processar_lote(l1, estado_padrao="pendente", r2=arm, **kw)
    ev["etapas"].append({"etapa": "Lote 01 importado como PENDENTE", "resumo": r["resumo"], "publicadas_no_r2": 0, "armazenamento": r["armazenamento"]})
    cat = json.load(open(kw["arq_catalogo"]))
    assert not any(v.get("publicada") for v in cat.values()), "pendente não pode publicar"
    r = bv.processar_lote(l1, estado_padrao="aprovada", r2=arm, **kw)
    ev["etapas"].append({"etapa": "Lote 01 promovido a APROVADO (publica variantes)", "resumo": r["resumo"], "armazenamento": r["armazenamento"]})
    r = bv.processar_lote(l1, estado_padrao="aprovada", r2=arm, **kw)
    ev["etapas"].append({"etapa": "Mesmo lote de novo (idempotência)", "resumo": r["resumo"]})
    pub = json.load(open(os.path.join(arm.raiz, "m", "catalogo-publico.json"))) if os.path.exists(os.path.join(arm.raiz, "m", "catalogo-publico.json")) else None
    ev["catalogo_publico_itens"] = len(pub["itens"]) if pub else None
    def noticia(i, titulo, desc="", kw_=(), corpo="", cat="economia"):
        return {"id": i, "titulo": titulo, "descricao": desc, "seo": {"palavras_chave": list(kw_)}, "resumo_markdown": corpo, "datas": {"gerado": "2027-01-01T%02d:00:00+00:00" % (8 + int(i[-2:]) % 12)},
                "categoria": cat, "disciplinas": [], "fontes": [], "fonte": {"nome": "Fonte de teste"}, "publicavel": True, "relevancia": {"nota": 50}, "probatux": {}, "revisao": {}}
    news = [noticia("ND-01", "Copom mantém a taxa Selic e sinaliza juros estáveis", "Banco Central divulga ata"), noticia("ND-02", "Desemprego cai e emprego formal avança", "IBGE divulga PNAD"),
            noticia("ND-03", "Inflação de dezembro fecha o ano em alta moderada", "IPCA e preços de alimentos"), noticia("ND-04", "Prefeitura anuncia concurso para guarda municipal", "Edital abre 200 vagas", cat="concursos_publicos"),
            noticia("ND-05", "Receita Federal abre consulta ao imposto de renda", "Tributação e declaração"), noticia("ND-06", "Senado debate reforma tributária", "IBS e CBS", cat="politica"),
            noticia("ND-07", "Chuvas atingem o litoral e Defesa Civil emite alerta", "Clima", cat="brasil"), noticia("ND-08", "Nova taxa Selic leva mercado a rever projeções de juros", "Copom e Banco Central")]
    pnd_out = os.path.join(t, "pnd"); os.environ["PND_IMAGENS_ATRIBUIDAS"] = os.path.join(t, "fixas.json")
    def rodar(rotulo, ns):
        cpub = os.path.join(t, "catalogo-imagens.json"); json.dump(fp.indice_publico(json.load(open(kw["arq_catalogo"])), arm.url), open(cpub, "w"))
        os.environ["PND_CATALOGO_IMAGENS"] = cpub; P.CATALOGO_IMAGENS.clear()
        P.gerar(ns, pnd_out, datetime.datetime(2027, 1, 1, 20, tzinfo=datetime.timezone.utc))
        nj = json.load(open(os.path.join(pnd_out, "portal", "noticias.json")))["itens"]; dj = json.load(open(os.path.join(pnd_out, "portal", "destaques.json")))["itens"]
        linhas = [{"id": n["id"], "titulo": n["titulo"], "imagem": n["imagem"]["midia_id"], "nivel": n["imagem"]["selecao"]["nivel"], "rotulo": n["imagem"]["rotulo"], "motivos": n["imagem"]["selecao"]["motivos"][:3]} for n in sorted(nj, key=lambda x: x["id"])]
        consistente = all(d["imagem"]["midia_id"] == next(n for n in nj if n["id"] == d["id"])["imagem"]["midia_id"] for d in dj)
        ev["etapas"].append({"etapa": rotulo, "selecao": linhas, "home_igual_ao_card": consistente, "usos": {m: sum(1 for l in linhas if l["imagem"] == m) for m in {l["imagem"] for l in linhas if l["imagem"]}}})
        return {l["id"]: l["imagem"] for l in linhas}
    a = rodar("PND com o Lote 01 publicado", news)
    l2 = os.path.join(t, "Lote 02 — Política, Administração Pública e Justiça")
    lote(l2, "02", [("L02-001", "Reforma tributária no Senado", "Plenário", "reforma tributária; Senado; votação", "Senado Federal"),
                    ("L02-002", "Concurso público", "Edital e inscrições", "concurso público; edital; guarda municipal", ""),
                    ("L02-003", "Defesa Civil", "Alerta de chuvas", "chuvas; alerta; enchentes", "Defesa Civil")], 500)
    shutil.copy(os.path.join(l1, "L01-001.jpg"), os.path.join(l2, "L02-004.jpg"))
    with open(os.path.join(l2, "manifesto.csv"), "a", newline="", encoding="utf-8-sig") as f: csv.writer(f, delimiter=";").writerow(["L02-004", "L02-004.jpg", "Cópia da Selic", "", "juros", "", "IA"])
    r = bv.processar_lote(l2, estado_padrao="aprovada", r2=arm, **kw)
    ev["etapas"].append({"etapa": "Lote 02 chega depois (sem mudar código); inclui 1 cópia proposital", "resumo": r["resumo"], "duplicadas": r["duplicadas"], "armazenamento": r["armazenamento"]})
    b = rodar("PND depois do Lote 02", news)
    ev["imagem_das_noticias_antigas_preservada"] = all(b[k] == v for k, v in a.items() if v)
    ev["noticias_que_ganharam_imagem_com_o_lote_02"] = sorted(k for k, v in b.items() if v and not a[k])
    ev["noticias_sem_imagem"] = sorted(k for k, v in b.items() if not v)
    json.dump(ev, open(saida, "w", encoding="utf-8"), ensure_ascii=False, indent=1); shutil.rmtree(t)
    print(json.dumps({k: v for k, v in ev.items() if k != "etapas"}, ensure_ascii=False, indent=1))

if __name__ == "__main__": main(sys.argv[1], sys.argv[2])
