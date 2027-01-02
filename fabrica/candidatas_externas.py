"""Fotografias externas AUTORIZADAS pela Direção-Geral (ordem A06): candidatas de `midia/fontes-externas/*.json` com `autorizada_dg` preenchido.
Só entra candidata com autorização expressa registrada no próprio arquivo; as demais ficam como candidatas. O binário é baixado da fonte oficial,
passa pelo mesmo caminho do Banco Visual (validação, dedup sha256+dHash, variantes, R2 só se aprovada) e o crédito segue o formato Fotógrafo/Órgão."""
import os, re, sys, json, glob, tempfile, shutil, hashlib, urllib.request
from . import banco_visual as bv

LOTE, TEMA = "12", "fotografias-autoridades-instituicoes"


def credito_formatado(c):
    f = (c.get("fotografo_credito") or "").strip(); sigla = "STF" if "Supremo" in (c.get("orgao") or "") else (c.get("orgao") or "")
    if not f: return sigla or None
    return f if f.upper().endswith("/" + sigla.upper()) or "/" in f and f.upper().endswith(sigla.upper()) else f"{f}/{sigla}".rstrip("/")


def canonico(c, credito=None):
    """Candidata -> registro canônico do importador."""
    plen = "plen" in (c["titulo"] or "").lower()
    pessoas = [p.strip() for p in re.split(r"[;,]", c.get("pessoa_principal") or "") if p.strip()]
    data = c.get("data_do_evento") or ""
    arquivo = bool(re.fullmatch(r"\d{4}", data)) or (data[:4] and data[:4] < "2026")
    legenda = f"{c['titulo']}. Foto: {credito or credito_formatado(c)}." + (" Fotografia de arquivo: não é registro de outro acontecimento." if arquivo else "")
    return dict(id_original=c["id_candidata"], arquivo=None, lote=LOTE, tema=TEMA, titulo=c["titulo"], legenda=legenda,
                alt=f"{c['titulo']} — fotografia oficial do STF.", assuntos=(["plenário do STF", "sessão plenária"] if plen else ["cerimônia", "título de doutor honoris causa"] if "honoris" in c["titulo"].lower() else ["ministros do STF"]),
                entidades=["Supremo Tribunal Federal", "STF"] + pessoas + ([f"Ministro {p}" for p in pessoas]),
                palavras_chave=["ministro", "Supremo"] + pessoas, locais=["Brasília"] if plen else [], geografia={"municipio": "Brasília", "uf": "DF", "pais": "Brasil"} if plen else {},
                tipo_imagem="fotografia_documental", tipo_motivo="fotografia oficial com autoria, fonte e licença declaradas; autorização da Direção-Geral registrada",
                credito=credito or credito_formatado(c), autor=(c.get("fotografo_credito") or "").split("/")[0] or None, licenca="dominio_publico", licenca_url=c.get("licenca_url"),
                licenca_texto=(c.get("licenca_declarada_na_fonte") or "") + "; reprodução conforme a política do STF: " + (c.get("condicoes_institucionais_url") or ""),
                fonte=c.get("fonte"), fonte_url=c.get("fonte_url"), restricoes=("Fotografia de arquivo: usar como imagem da autoridade, nunca como registro de outro acontecimento. " if arquivo else "") +
                "Manter o crédito no formato Fotógrafo/STF. Não alterar o conteúdo da imagem.", estado="aprovada", drive_id=None, sha256=None, sha256_drive=None)


def baixar(url, destino, abrir=urllib.request.urlopen):
    req = urllib.request.Request(url, headers={"User-Agent": "ProbatuxFabrica/1.0 (fotografia oficial autorizada; contato probatux.academy@gmail.com)"})
    dados = abrir(req, timeout=60).read(); open(destino, "wb").write(dados); return hashlib.sha256(dados).hexdigest()


def importar(caminho_json, saida="midia/banco-visual/saida", r2=None, estado_arq="midia/banco-visual/estado.json", arq_catalogo="midia/catalogo.json",
             relatorio_dir="midia/banco-visual/relatorios", slots=bv.SLOTS_PADRAO, abrir=urllib.request.urlopen):
    doc = json.load(open(caminho_json, encoding="utf-8"))
    est = json.load(open(estado_arq, encoding="utf-8")) if os.path.exists(estado_arq) else {}
    cat = json.load(open(arq_catalogo, encoding="utf-8")) if os.path.exists(arq_catalogo) else {}
    rel = bv._novo_relatorio(LOTE, os.path.basename(caminho_json), len(doc["candidatas"])); rel["nao_autorizadas"] = []
    tmp = tempfile.mkdtemp(prefix="cand-")
    try:
        for c in doc["candidatas"]:
            aut = c.get("autorizada_dg")
            if not (aut and aut.get("ordem")):
                rel["nao_autorizadas"].append(c["id_candidata"]); continue
            m = canonico(c)
            try: arq = os.path.join(tmp, c["id_candidata"] + ".jpg"); sha = baixar(c["arquivo_url"], arq, abrir)
            except Exception as e: rel["invalidas"].append({"id": c["id_candidata"], "problemas": [f"download: {type(e).__name__}"]}); continue
            m["sha256"] = sha
            bv._importar(m, arq, est, cat, rel, saida, r2, slots)
    finally: shutil.rmtree(tmp, ignore_errors=True)
    bv._fechar(rel, est, cat, estado_arq, arq_catalogo, relatorio_dir, saida, r2, "candidatas-externas.json")
    return rel


if __name__ == "__main__":
    from .armazenamento import R2
    r2 = R2.do_ambiente() if os.environ.get("BV_MODO") == "producao" else None
    for f in sorted(glob.glob("midia/fontes-externas/candidatas-*.json")):
        r = importar(f, r2=r2); print(f, json.dumps(r["resumo"], ensure_ascii=False))
