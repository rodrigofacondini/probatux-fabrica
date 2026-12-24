"""Pipeline de um episódio: roteiro -> fala normalizada -> síntese -> montagem -> normalização -> QC -> catálogo."""
import json, os, tempfile, uuid
from . import audio, pron
from .catalogo import episodio_id

def carregar_homologacao(caminho):
    if not os.path.exists(caminho): return {"motores": []}
    return json.load(open(caminho))

def validar_roteiro(roteiro, vazio_ok=False):
    if not roteiro: raise ValueError("roteiro vazio")
    for t in roteiro:
        if not t.get("texto", "").strip(): raise ValueError("turno sem texto")
        if len(t["texto"]) > 4000: raise ValueError("turno longo demais")

def produzir(job, motores, saida_dir, homologacao, conhecidos_sha=(), permitir_nao_homologado=False):
    """Retorna dict com estado final e caminhos. Motor fora da homologação => 'aguardando_motor' (sem fallback automático)."""
    pedido = json.loads(job["pedido"])
    nome_motor = job["motor"]
    if nome_motor not in homologacao.get("motores", []) and not permitir_nao_homologado:
        return {"estado": "aguardando_motor", "motivo": f"motor {nome_motor} não homologado"}
    motor = motores[nome_motor]
    validar_roteiro(pedido["roteiro"])
    os.makedirs(saida_dir, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        segs = []
        for i, t in enumerate(pedido["roteiro"]):
            p = os.path.join(tmp, f"s{i:03d}.wav")
            motor.sintetizar(pron.preparar_fala(t["texto"]), t.get("locutor", "A"), p)
            segs.append(p)
        bruto = os.path.join(tmp, "bruto.wav")
        audio.montar(segs, bruto)
        eid = str(uuid.uuid5(__import__("fabrica_audio.catalogo", fromlist=["NS"]).NS, "probatux:job:" + job["chave"]))
        mp3 = os.path.join(saida_dir, f"{eid}.mp3")
        meta = {"title": pedido["assunto"], "artist": "Probatux Academy", "album": pedido["linha"], "comment": "Voz gerada por inteligência artificial"}
        audio.normalizar(bruto, mp3, meta)
    texto = " ".join(t["texto"] for t in pedido["roteiro"])
    r = audio.qc(mp3, pedido["linha"], texto, conhecidos_sha)
    estado = "aprovado" if r["ok"] else ("quarentena" if all("duplicado" not in f for f in r["falhas"]) else "reprovado")
    ep = {"episodio_id": eid, "titulo": pedido["assunto"], "linha": pedido["linha"], "disciplina": pedido["disciplina"], "assunto": pedido["assunto"],
          "duracao_s": r["metricas"].get("duracao_s"), "formato": "mp3", "arquivo": mp3, "origem": f"sintese:{nome_motor}",
          "sha256": r["metricas"].get("sha256"), "estado_editorial": estado, "estado_publicacao": "nao_publicado", "publicavel": False,
          "capa": None, "voz_ia": True, "fonte": pedido.get("fonte")}
    return {"estado": estado, "qc": r, "episodio": ep}
