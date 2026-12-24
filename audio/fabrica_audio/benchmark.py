"""Benchmark às cegas: mesmos textos para todos os motores. Conteúdo de benchmark (artigo 5º da CF), autoral, NÃO publicar sem conferência jurídica humana."""
import json, os, random, tempfile
from . import audio, pron

CASOS = {
 "1-narracao-solo": [("A", "Artigo 5º da Constituição Federal. O caput afirma que todos são iguais perante a lei, sem distinção de qualquer natureza, e garante aos brasileiros e aos estrangeiros residentes no País a inviolabilidade do direito à vida, à liberdade, à igualdade, à segurança e à propriedade. Repare em uma palavra que cai muito em prova: residentes. A letra da lei fala em estrangeiros residentes no País, mas o Supremo Tribunal Federal entende que a proteção alcança também o estrangeiro em trânsito, porque os direitos fundamentais decorrem da dignidade da pessoa humana. Guarde assim: a letra diz residentes, e a interpretação do Supremo amplia.")],
 "2-conversa-dois-apresentadores": [
  ("A", "Hoje o assunto é presunção de inocência. O que diz a Constituição?"),
  ("B", "O artigo 5º, inciso LVII, diz que ninguém será considerado culpado até o trânsito em julgado de sentença penal condenatória."),
  ("A", "E o que significa trânsito em julgado?"),
  ("B", "É o momento em que não cabe mais recurso. Enquanto houver recurso possível, a pessoa não pode ser tratada como culpada."),
  ("A", "Então ninguém pode ser preso antes disso?"),
  ("B", "Pode, mas por outro motivo. A prisão cautelar, como a preventiva, exige fundamentação e requisitos próprios. Ela não é uma antecipação da pena."),
  ("A", "Resumindo para a prova?"),
  ("B", "A presunção de inocência não impede a prisão cautelar, mas impede tratar o réu como culpado antes do trânsito em julgado.")],
 "3-explicacao-juridica": [("A", "Inciso II do artigo 5º: ninguém será obrigado a fazer ou deixar de fazer alguma coisa senão em virtude de lei. Esse é o princípio da legalidade. Para o particular, vale a ideia de que ele pode fazer tudo o que a lei não proíbe. Para a administração pública, o raciocínio é outro: ela só pode agir quando a lei autoriza. Por isso, um decreto não cria obrigação nova para o cidadão. Ele apenas regulamenta o que a lei já previu.")],
 "4-revisao-rapida": [("A", "Revisão rápida do artigo 5º. Um: a casa é asilo inviolável do indivíduo, e só se entra sem consentimento do morador em caso de flagrante delito, desastre, ou para prestar socorro, ou, durante o dia, por determinação judicial. Dois: a interceptação telefônica depende de ordem judicial, para fins de investigação criminal ou instrução processual penal. Três: o preso tem o direito de permanecer calado. Quatro: ninguém será considerado culpado até o trânsito em julgado de sentença penal condenatória.")],
 "5-pegadinha-de-concurso": [("A", "Pegadinha de prova. A banca escreve: a autoridade administrativa pode autorizar a interceptação telefônica quando houver urgência. Está errado. A interceptação telefônica exige ordem judicial, mesmo em caso de urgência. Atenção a um detalhe: a Comissão Parlamentar de Inquérito pode quebrar sigilos de dados telefônicos, mas não pode determinar a interceptação, isto é, a escuta da conversa.")],
 "6-pronuncia-terminologia": [("A", "A PROBATUX Academy prepara você para a Vunesp, a FGV, o Cebraspe e a FCC. Questões sobre o artigo 5º, inciso LXIII, da CF, com decisões do STF e do STJ, e sobre a Lei 12.527/2011, a Lei de Acesso à Informação.")],
}

def gerar(motor, vozes, saida_dir, rotulo, semente=None):
    """vozes: {"A": voz, "B": voz}. Gera MP3 normalizado (-16 LUFS) por caso e devolve métricas."""
    os.makedirs(saida_dir, exist_ok=True)
    res = {}
    for caso, turnos in CASOS.items():
        with tempfile.TemporaryDirectory() as tmp:
            segs = []
            for i, (loc, txt) in enumerate(turnos):
                p = os.path.join(tmp, f"{i}.wav"); motor.sintetizar(pron.preparar_fala(txt), vozes.get(loc, loc), p); segs.append(p)
            bruto = os.path.join(tmp, "b.wav"); dur = audio.montar(segs, bruto)
            mp3 = os.path.join(saida_dir, f"{rotulo}__{caso}.mp3")
            audio.normalizar(bruto, mp3, {"album": "Benchmark Probatux", "comment": "Voz gerada por inteligência artificial"})
        r = audio.qc(mp3, None); res[caso] = {"arquivo": mp3, "duracao_s": round(r["metricas"].get("duracao_s", 0), 1), "ok": r["ok"], "falhas": r["falhas"], "lufs": r["metricas"].get("lufs")}
    return res
