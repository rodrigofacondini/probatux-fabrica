"""Semeia a biblioteca temática com FOTOS REAIS de bancos gratuitos (Openverse, Wikimedia Commons), 27/12, autorizado pelo fundador.
Entra como 'aprovada' só o que tem licença CC0/domínio público/CC BY (lida da API), crédito, link da fonte e link da licença, e NENHUM rosto detectado.
Dúvida (rosto detectado, ou falha na análise) => estado 'pendente' = quarentena (não publica). O portal.py valida de novo antes de publicar."""
import os, json, io
from fabrica import bancos
TEMAS = {
 "tribunais": ["Supremo Tribunal Federal Brasília", "fórum tribunal de justiça fachada Brasil"],
 "congresso-legislacao": ["Congresso Nacional Brasília", "Senado Federal plenário"],
 "policia-militar-civil": ["Polícia Militar viatura Brasil", "Polícia Civil Brasil"],
 "guarda-municipal": ["Guarda Civil Municipal Brasil"],
 "prefeituras": ["prefeitura municipal prédio Brasil", "câmara municipal prédio Brasil"],
 "saude": ["posto de saúde SUS Brasil", "hospital público Brasil"],
 "administracao-publica": ["Esplanada dos Ministérios Brasília", "Palácio do Planalto"],
 "economia-atualidades": ["Banco Central do Brasil sede", "Receita Federal Brasil"],
}
POR_TEMA = 3

def slots_por_largura(l):
    return ["noticia_destaque", "noticia_card", "noticia_og"] if (l or 0) >= 1600 else ["noticia_card", "noticia_og"] if (l or 0) >= 1200 else ["noticia_card"]

def tem_rosto(caminho):
    """True = rosto detectado; None = não foi possível analisar (tratar como dúvida)."""
    try:
        import cv2
        img = cv2.imread(caminho); g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY); g = cv2.equalizeHist(g)
        for nome in ("haarcascade_frontalface_default.xml", "haarcascade_frontalface_alt2.xml", "haarcascade_profileface.xml"):
            casc = cv2.CascadeClassifier(cv2.data.haarcascades + nome)
            if len(casc.detectMultiScale(g, scaleFactor=1.1, minNeighbors=4, minSize=(24, 24))): return True
        return False
    except Exception:
        return None

def rodada(destino="midia/entrada", relatorio="midia/candidatas/_semear.json"):
    rel = {}
    for tema, consultas in TEMAS.items():
        aceitas = []
        for q in consultas:
            ok, erros = bancos.buscar(tema, q, por_banco=10, bancos=["openverse", "wikimedia"])
            for c in ok:
                if c["licenca"] == "cc_by" and not c.get("credito"): continue
                if not c.get("pagina") or not c.get("licenca_url"): continue
                aceitas.append(c)
        aceitas.sort(key=lambda c: -(c.get("largura") or 0)); vistos, esc = set(), []
        for c in aceitas:
            k = (c["banco"], c["id"])
            if k not in vistos: vistos.add(k); esc.append(c)
        rel[tema] = []; entraram = 0
        for c in esc:
            if entraram >= POR_TEMA: break
            try:
                n = bancos.baixar(c, tema, destino, finalidade="biblioteca_tematica", estado="aprovada", slots=slots_por_largura(c.get("largura")))
                caminho = os.path.join(destino, n); rosto = tem_rosto(caminho)
                if rosto is not False:
                    m = json.load(open(caminho + ".json", encoding="utf-8")); m["estado"] = "pendente"
                    m["observacao"] = "QUARENTENA: " + ("rosto detectado" if rosto else "análise de rosto indisponível")
                    json.dump(m, open(caminho + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
                    rel[tema].append({"arquivo": n, "estado": "quarentena", "motivo": m["observacao"], "fonte": c.get("pagina")}); continue
                entraram += 1
                rel[tema].append({"arquivo": n, "estado": "aprovada", "licenca": c["licenca"], "credito": c.get("credito"), "fonte": c.get("pagina"), "licenca_url": c.get("licenca_url"), "largura": c.get("largura")})
            except Exception as e: rel[tema].append({"erro": str(e)[:100]})
    os.makedirs(os.path.dirname(relatorio), exist_ok=True); json.dump(rel, open(relatorio, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(rel, ensure_ascii=False, indent=1)); return rel
if __name__ == "__main__": rodada()
