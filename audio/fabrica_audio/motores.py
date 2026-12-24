"""Motores de voz: interface única. Trocar de fornecedor = trocar a classe, o resto do pipeline não muda.
Nenhum motor é usado em produção sem constar em dados/homologacao.json (qualidade homologada)."""
import base64, json, os, wave, time, urllib.request, urllib.error
import numpy as np

SR_PADRAO = 24000

def _grava_wav(path, pcm16, sr):
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm16.tobytes())

class Motor:
    nome = "base"
    def sintetizar(self, texto, voz, saida_wav):  # -> dict(duracao_s, sr)
        raise NotImplementedError

class Fake(Motor):
    """Motor de teste: tom senoidal proporcional ao texto. Nunca homologável."""
    nome = "fake"
    def sintetizar(self, texto, voz, saida_wav):
        dur = max(0.5, len(texto) / 15.0)
        t = np.linspace(0, dur, int(SR_PADRAO * dur), endpoint=False)
        f = 180 if voz == "A" else 240
        x = (0.25 * np.sin(2 * np.pi * f * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 3 * t))).astype(np.float32)
        _grava_wav(saida_wav, (x * 32767).astype(np.int16), SR_PADRAO)
        return {"duracao_s": dur, "sr": SR_PADRAO}

class Piper(Motor):
    nome = "piper-faber"
    def __init__(self, modelo):
        from piper import PiperVoice
        self.v = PiperVoice.load(modelo)
    def sintetizar(self, texto, voz, saida_wav):
        with wave.open(saida_wav, "wb") as w:
            self.v.synthesize_wav(texto, w)
        with wave.open(saida_wav) as r:
            return {"duracao_s": r.getnframes() / r.getframerate(), "sr": r.getframerate()}

class Kokoro(Motor):
    nome = "kokoro-82m"
    VOZES = {"A": "pf_dora", "B": "pm_alex", "C": "pm_santa"}
    def __init__(self, modelo, vozes_npz):
        from kokoro_onnx import Kokoro as K
        self.k = K(modelo, vozes_npz)
    def sintetizar(self, texto, voz, saida_wav, velocidade=1.0):
        s, sr = self.k.create(texto, voice=self.VOZES.get(voz, voz), speed=velocidade, lang="pt-br")
        _grava_wav(saida_wav, (np.clip(s, -1, 1) * 32767).astype(np.int16), sr)
        return {"duracao_s": len(s) / sr, "sr": sr}

class Gemini(Motor):
    """Gemini API TTS por REST. Chave só por variável de ambiente GEMINI_API_KEY (nunca em código)."""
    def __init__(self, modelo="gemini-3.8-flash-tts", vozes=None, estilo=None):
        self.modelo = modelo
        self.nome = "gemini:" + modelo
        self.vozes = vozes or {"A": "Kore", "B": "Puck"}
        self.estilo = estilo
        self.chave = os.environ.get("GEMINI_API_KEY")
        if not self.chave:
            raise RuntimeError("GEMINI_API_KEY ausente")
    def _chama(self, corpo, tentativas=4):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.modelo}:generateContent"
        for i in range(tentativas):
            req = urllib.request.Request(url, json.dumps(corpo).encode(), {"Content-Type": "application/json", "x-goog-api-key": self.chave})
            try:
                with urllib.request.urlopen(req, timeout=180) as r:
                    return json.load(r)
            except urllib.error.HTTPError as e:
                if e.code in (429, 500, 503) and i < tentativas - 1:
                    time.sleep(8 * (i + 1)); continue
                raise RuntimeError(f"Gemini HTTP {e.code}: {e.read()[:300]!r}")
    def sintetizar(self, texto, voz, saida_wav):
        # O estilo vai em systemInstruction: no texto, o motor LÊ a instrução em voz alta (falha vista no benchmark de 24/12).
        corpo = {"contents": [{"parts": [{"text": texto}]}],
                 "generationConfig": {"responseModalities": ["AUDIO"],
                                      "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": self.vozes.get(voz, voz)}}}}}
        if self.estilo:
            corpo["systemInstruction"] = {"parts": [{"text": self.estilo}]}
        d = self._chama(corpo)
        pcm = base64.b64decode(d["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])
        a = np.frombuffer(pcm, dtype=np.int16)
        _grava_wav(saida_wav, a, SR_PADRAO)
        return {"duracao_s": len(a) / SR_PADRAO, "sr": SR_PADRAO, "tokens": d.get("usageMetadata", {})}


class Azure(Motor):
    """Azure Speech (REST). Chave e região SÓ por variáveis de ambiente (AZURE_SPEECH_KEY, AZURE_SPEECH_REGION).
    No plano F0 o Azure não cobra: ao esgotar a franquia devolve 429. Vozes neurais padrão (não usar vozes HD/Dragon sem decisão da DG)."""
    VOZES = {"A": "pt-BR-FranciscaNeural", "B": "pt-BR-AntonioNeural", "C": "pt-BR-ThalitaNeural"}
    def __init__(self, vozes=None, ritmo=None):
        self.chave = os.environ.get("AZURE_SPEECH_KEY"); self.regiao = os.environ.get("AZURE_SPEECH_REGION")
        if not self.chave or not self.regiao:
            raise RuntimeError("AZURE_SPEECH_KEY/AZURE_SPEECH_REGION ausentes")
        self.vozes = vozes or self.VOZES; self.ritmo = ritmo; self.nome = "azure-f0"
    def sintetizar(self, texto, voz, saida_wav):
        from . import pron
        corpo = pron.ssml_voz(texto, self.vozes.get(voz, voz), ritmo=self.ritmo).encode("utf-8")
        url = f"https://{self.regiao}.tts.speech.microsoft.com/cognitiveservices/v1"
        hdr = {"Ocp-Apim-Subscription-Key": self.chave, "Content-Type": "application/ssml+xml",
               "X-Microsoft-OutputFormat": "riff-24khz-16bit-mono-pcm", "User-Agent": "probatux-fabrica-audio"}
        for i in range(3):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, corpo, hdr), timeout=120) as r:
                    dados = r.read()
                break
            except urllib.error.HTTPError as e:
                if e.code == 429:
                    raise RuntimeError("Azure 429: franquia do plano F0 esgotada ou limite de taxa; parar (não migrar para pago)")
                if e.code in (500, 503) and i < 2:
                    time.sleep(5 * (i + 1)); continue
                raise RuntimeError(f"Azure HTTP {e.code}: {e.read()[:200]!r}")
        with open(saida_wav, "wb") as f:
            f.write(dados)
        with wave.open(saida_wav) as r:
            return {"duracao_s": r.getnframes() / r.getframerate(), "sr": r.getframerate()}
