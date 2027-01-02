"""Comentários em áudio das notícias (contrato audio.comentario do Radar/PND).
Abertura obrigatória (fundador, 02/01/2027): "Comentário da notícia por Probatux Academy." falada com a pronúncia institucional "Probátus Academy".
Vozes aprovadas: Achernar (feminina) e Charon (masculina), alternadas entre notícias. Voz sintética, sempre identificada como IA.
Duração = número de amostras do PCM sintetizado (exata, sem depender do cabeçalho do MP3); ffprobe e a decodificação completa servem de conferência.
Nada é publicado aqui: gera arquivos em pasta privada e um audio.json com o estado 'nao_publicado'."""
import hashlib, json, os, subprocess, tempfile, wave
from . import audio, pron

ABERTURA = "Comentário da notícia por Probatux Academy."
VOZES = {"F": "Achernar", "M": "Charon"}
ROTULO_IA = "Voz gerada por inteligência artificial"

def texto_falado(comentario):
    """Abertura obrigatória + comentário, com a pronúncia da marca aplicada só na camada de fala."""
    return pron.preparar_fala(ABERTURA + " " + comentario.strip())

def voz_da_vez(indice):
    return "F" if indice % 2 == 0 else "M"

def duracao_decodificada(mp3):
    """Tempo total realmente decodificado (ffmpeg), independente do cabeçalho."""
    r = subprocess.run(["ffmpeg", "-nostats", "-i", mp3, "-f", "null", "-"], capture_output=True, text=True)
    t = [x for x in r.stderr.replace("\r", "\n").split("\n") if "time=" in x]
    if not t: return None
    h, m, s = t[-1].split("time=")[1].split()[0].split(":")
    return round(int(h) * 3600 + int(m) * 60 + float(s), 2)

def gerar(noticia_id, comentario, indice, motor, saida_dir):
    os.makedirs(saida_dir, exist_ok=True)
    voz = voz_da_vez(indice)
    fala = texto_falado(comentario)
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, "s.wav")
        r = motor.sintetizar(fala, voz, wav)
        mp3 = os.path.join(saida_dir, f"{noticia_id}-comentario.mp3")
        audio.normalizar(wav, mp3, {"title": f"Comentário da notícia {noticia_id}", "artist": "Probatux Academy", "album": "Probatux Notícias", "comment": ROTULO_IA})
    qc = audio.qc(mp3, None, fala)
    dur_pcm = round(r["duracao_s"], 2)
    dur_dec = duracao_decodificada(mp3)
    dur_cab = round(qc["metricas"].get("duracao_s", 0), 2)
    return {
        "noticia_id": noticia_id, "arquivo": os.path.basename(mp3), "formato": "audio/mpeg",
        "voz": VOZES[voz], "genero_voz": "feminina" if voz == "F" else "masculina", "voz_sintetica": True, "rotulo": ROTULO_IA,
        "abertura": ABERTURA, "duracao_s": dur_dec if dur_dec is not None else dur_pcm,
        "conferencia_duracao": {"pcm_s": dur_pcm, "decodificado_s": dur_dec, "cabecalho_s": dur_cab},
        "bytes": os.path.getsize(mp3), "sha256": qc["metricas"].get("sha256"), "lufs": qc["metricas"].get("lufs"),
        "qc_ok": qc["ok"], "qc_falhas": qc["falhas"], "qc_avisos": qc["avisos"],
        "texto_sha256": hashlib.sha256(comentario.strip().encode()).hexdigest()[:16],
        "estado_publicacao": "nao_publicado", "publicavel": False,
    }
