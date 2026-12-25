"""Montagem, normalização (-16 LUFS) e controle de qualidade automático."""
import json, re, subprocess, os, hashlib, wave
import numpy as np

LUFS_ALVO = -16.0
TP_ALVO = -1.5
LIMITES = {  # duração (s) por linha: (mínimo, máximo)
    "Probatux em 5 Minutos": (90, 480), "Probatux Aula": (240, 1200), "Probatux Bizu": (30, 210),
    "Probatux Notícias": (60, 540), "Probatux Radar": (30, 330), "Probatux Revisão": (60, 3600), "Probatux Questões": (60, 3600),
}

def _run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r

def montar(segmentos, saida_wav, pausa_s=0.28, sr=None):
    """segmentos: lista de WAV mono 16 bit. Concatena com pausa curta (silêncio) entre eles."""
    if sr is None:
        with wave.open(segmentos[0]) as w0:
            sr = w0.getframerate()
    partes = []
    sil = np.zeros(int(sr * pausa_s), dtype=np.int16)
    for p in segmentos:
        with wave.open(p) as w:
            if w.getframerate() != sr:
                raise ValueError(f"taxa {w.getframerate()} != {sr}; reamostre antes")
            partes.append(np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)); partes.append(sil)
    a = np.concatenate(partes[:-1]) if partes else np.zeros(0, np.int16)
    with wave.open(saida_wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(a.tobytes())
    return len(a) / sr

def medir(path):
    """Loudness integrado e pico verdadeiro via ebur128."""
    r = _run(["ffmpeg", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"])
    t = r.stderr
    i = re.findall(r"I:\s+(-?\d+\.\d+) LUFS", t); p = re.findall(r"Peak:\s+(-?\d+\.\d+) dBFS", t)
    return {"lufs": float(i[-1]) if i else None, "pico_dbtp": float(p[-1]) if p else None}

def normalizar(entrada, saida_mp3, metadados=None, alvo=LUFS_ALVO):
    """Duas passagens loudnorm; saída MP3 estéreo 44,1 kHz 128 kb/s."""
    r = _run(["ffmpeg", "-nostats", "-i", entrada, "-af", f"loudnorm=I={alvo}:TP={TP_ALVO}:LRA=11:print_format=json", "-f", "null", "-"])
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    if not m:
        raise RuntimeError("loudnorm sem medição: " + r.stderr[-300:])
    d = json.loads(m.group(0))
    f = (f"loudnorm=I={alvo}:TP={TP_ALVO}:LRA=11:measured_I={d['input_i']}:measured_TP={d['input_tp']}:"
         f"measured_LRA={d['input_lra']}:measured_thresh={d['input_thresh']}:offset={d['target_offset']}:linear=true")
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", entrada, "-af", f, "-ar", "44100", "-ac", "2", "-b:a", "128k"]
    for k, v in (metadados or {}).items():
        cmd += ["-metadata", f"{k}={v}"]
    r = _run(cmd + [saida_mp3])
    if r.returncode:
        raise RuntimeError("normalização falhou: " + r.stderr[-300:])
    return medir(saida_mp3)

def qc(path, linha=None, roteiro_texto=None, conhecidos_sha=()):
    """Retorna {'ok': bool, 'falhas': [...], 'avisos': [...], métricas}. Falha = não publicar."""
    falhas, avisos, m = [], [], {}
    if not os.path.exists(path) or os.path.getsize(path) < 2000:
        return {"ok": False, "falhas": ["arquivo ausente ou vazio"], "avisos": [], "metricas": {}}
    p = _run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", path])
    if p.returncode:
        return {"ok": False, "falhas": ["arquivo corrompido (ffprobe)"], "avisos": [], "metricas": {}}
    dur = float(json.loads(p.stdout)["format"]["duration"]); m["duracao_s"] = dur
    dec = _run(["ffmpeg", "-v", "error", "-i", path, "-f", "null", "-"])
    if dec.returncode or dec.stderr.strip():
        falhas.append("decodificação com erros")
    lo, hi = LIMITES.get(linha, (20, 7200))
    # Ordem DG 24/12: duração mínima não é motivo exclusivo de rejeição; vira aviso (a razão duração/roteiro abaixo continua barrando cortes).
    if dur < lo: avisos.append(f"duração {dur:.0f}s abaixo do esperado {lo}s")
    if dur > hi: avisos.append(f"duração {dur:.0f}s acima do esperado {hi}s")
    vd = _run(["ffmpeg", "-nostats", "-i", path, "-af", "volumedetect", "-f", "null", "-"]).stderr
    mean = re.findall(r"mean_volume:\s+(-?\d+\.?\d*) dB", vd); mx = re.findall(r"max_volume:\s+(-?\d+\.?\d*) dB", vd)
    m["mean_db"] = float(mean[-1]) if mean else None; m["max_db"] = float(mx[-1]) if mx else None
    if m["mean_db"] is None or m["mean_db"] < -50: falhas.append("áudio vazio ou quase mudo")
    if m["max_db"] is not None and m["max_db"] >= -0.1: falhas.append("clipping (pico em 0 dB)")
    ml = medir(path); m.update(ml)
    if ml["lufs"] is not None and abs(ml["lufs"] - LUFS_ALVO) > 1.5: falhas.append(f"volume fora do alvo ({ml['lufs']} LUFS)")
    sd = _run(["ffmpeg", "-nostats", "-i", path, "-af", "silencedetect=noise=-45dB:d=2.5", "-f", "null", "-"]).stderr
    sil = [float(x) for x in re.findall(r"silence_duration:\s+(\d+\.?\d*)", sd)]
    m["silencio_total_s"] = round(sum(sil), 1); m["maior_silencio_s"] = max(sil) if sil else 0
    if sil and sum(sil) / dur > 0.15: falhas.append("silêncio excessivo")
    elif sil and max(sil) > 6: avisos.append("pausa longa detectada")
    if roteiro_texto is not None:
        pal = len(re.findall(r"\w+", roteiro_texto)); esp = pal / 2.5  # ~150 pal/min
        m["razao_duracao_roteiro"] = round(dur / max(esp, 1), 2)
        if not 0.55 <= m["razao_duracao_roteiro"] <= 1.8: falhas.append("duração incompatível com o roteiro (corte ou repetição)")
    with open(path, "rb") as fh:
        h = hashlib.sha256(fh.read()).hexdigest()
    m["sha256"] = h
    if h in conhecidos_sha: falhas.append("episódio duplicado")
    return {"ok": not falhas, "falhas": falhas, "avisos": avisos, "metricas": m}
