"""Substituições do Banco Visual (ordem A06, item 6): imagens que faltavam (lote 06, SOC, POL-037, TUR pequenas), entregues pela Fábrica Visual
em `midia/banco-visual/substituicoes/` (manifesto.json + imagens/). Entram como `pendente` por padrão; `estado: aprovada` no manifesto (autorização da Direção-Geral) os libera. Só o modo producao sobe ao R2, e só o aprovado."""
import os, re, json
from . import banco_visual as bv, portal

PASTA = "midia/banco-visual/substituicoes"


def _titulo(i):
    return re.sub(r"\s+", " ", (i.get("descricao") or i["id"]).split(" (")[0]).strip()


def canonico(i, estado):
    sigla = i["id"].split("-")[1]
    ia = i["status"] == "substituta_gerada"
    brasao = "bras" in (i.get("origem") or "").lower()
    tit = _titulo(i)
    orgao = tit.split(":")[0].strip() if ":" in tit else tit
    tipo = "ilustracao_ia" if ia else ("emblema_institucional" if brasao else "fotografia_documental")
    autor = i.get("autor")
    credito = "Probatux Academy / Imagem ilustrativa gerada por IA" if ia else ", ".join(x for x in (autor, i.get("licenca")) if x)
    return dict(id_original=i["id"], arquivo=i["arquivo"], lote={"INS": "06", "SOC": "03", "POL": "02", "TUR": "08"}.get(sigla), tema="banco-visual-substituicoes", titulo=tit, legenda=tit,
                alt=tit, assuntos=[tit] + (["brasão institucional"] if brasao else []), entidades=[orgao] if sigla == "INS" else [], palavras_chave=[],
                locais=[tit] if sigla == "TUR" else [], tipo_imagem=tipo,
                tipo_motivo=("emblema institucional: símbolo oficial do órgão, não é fotografia nem imagem de IA (classe definida pela Direção-Geral, A06)" if brasao else "manifesto da Fábrica Visual"),
                credito=credito, autor=autor, licenca="propria" if ia else bv_licenca(i.get("licenca")), licenca_url=i.get("licenca_url"), licenca_texto=i.get("licenca"),
                fonte=None if ia else "Wikimedia Commons / fonte indicada", fonte_url=i.get("fonte_url"), restricoes=i.get("restricoes"),
                estado=estado, drive_id=None, sha256=None, sha256_drive=None)


def bv_licenca(t):
    t = (t or "").lower().replace(" ", "")
    return "cc0" if "cc0" in t else "cc_by" if "ccby" in t else "desconhecida"


def importar(pasta=PASTA, saida="midia/banco-visual/saida", estado_arq="midia/banco-visual/estado.json", arq_catalogo="midia/catalogo.json",
             relatorio_dir="midia/banco-visual/relatorios", slots=bv.SLOTS_PADRAO, r2=None):
    doc = json.load(open(os.path.join(pasta, "manifesto.json"), encoding="utf-8"))
    est = json.load(open(estado_arq, encoding="utf-8")) if os.path.exists(estado_arq) else {}
    cat = json.load(open(arq_catalogo, encoding="utf-8")) if os.path.exists(arq_catalogo) else {}
    rel = bv._novo_relatorio("S", "substituicoes", len(doc["itens"])); rel["sem_substituta"] = []
    for i in doc["itens"]:
        if i["status"] == "sem_substituta_livre": rel["sem_substituta"].append(i["id"]); continue
        m = canonico(i, i.get("estado") or "pendente")
        m["sha256"] = i["sha256"]
        reg = cat.get(bv.id_midia_de(i["id"]))
        if reg and reg.get("tipo_imagem") != m["tipo_imagem"]:      # reclassificação decidida pela Direção-Geral (ex.: emblema): atualiza sem reprocessar a imagem
            reg["tipo_imagem"] = m["tipo_imagem"]; reg["rotulo_tipo"] = portal.ROTULOS_TIPO.get(m["tipo_imagem"]); rel.setdefault("reclassificadas", []).append(i["id"])
        bv._importar(m, os.path.join(pasta, "imagens", i["arquivo"]), est, cat, rel, saida, r2, slots)
    bv._fechar(rel, est, cat, estado_arq, arq_catalogo, relatorio_dir, saida, r2, "substituicoes.json")
    return rel


if __name__ == "__main__":
    from .armazenamento import R2
    r2 = R2.do_ambiente() if os.environ.get("BV_MODO") == "producao" else None       # produção: só o que o manifesto marca como "aprovada" sobe ao R2
    print(json.dumps(importar(r2=r2)["resumo"], ensure_ascii=False))
