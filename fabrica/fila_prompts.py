"""Gera a fila residual de prompts para o Gemini (fundador). Cada linha: conteúdo, prioridade, prompt completo, proporção, nome exato do arquivo, pasta de destino."""
import csv, json, sys
BASE = ("Fotografia editorial realista, iluminação natural profissional, composição limpa com espaço livre para texto, paleta sóbria "
        "(azul-marinho, verde-petróleo e toques dourados quando fizer sentido), sem texto, sem logotipos, sem marcas, sem rostos de pessoas reais identificáveis, "
        "sem bandeiras ou símbolos de partidos, qualidade de banco de imagens premium.")
TEMAS = [  # (código, pasta, descrição, variações de cena, proporção, prioridade)
 ("seguranca-publica", "01 Notícias e atualidades", "segurança pública no Brasil", ["viatura em rua urbana ao amanhecer, sem identificação legível", "equipe de agentes de costas diante de uma cidade ao entardecer", "sala de monitoramento com telas desfocadas"], "16:9", "P0"),
 ("policia-militar-civil", "01 Notícias e atualidades", "polícia militar e civil", ["silhueta de policiais em formatura, vista de costas, luz de fim de tarde", "mesa de investigação com documentos e lupa, luz lateral", "detalhe de farda e quepe sem insígnias legíveis sobre bancada"], "16:9", "P0"),
 ("guarda-municipal", "01 Notícias e atualidades", "guardas municipais", ["guarda de costas em praça de cidade média, luz suave", "viatura genérica diante de prefeitura estilizada", "guarda orientando travessia de pedestres, desfocado ao fundo"], "16:9", "P1"),
 ("prefeituras", "01 Notícias e atualidades", "prefeituras e administração municipal", ["fachada de prédio público municipal genérico em dia claro", "balcão de atendimento ao cidadão desfocado", "praça central de cidade do interior ao amanhecer"], "16:9", "P0"),
 ("tribunais", "01 Notícias e atualidades", "tribunais e Judiciário", ["colunas de edifício forense neoclássico em contra-plongée", "sala de audiência vazia, mesa e cadeiras, luz de janela", "balança da justiça em madeira sobre mesa, fundo desfocado"], "16:9", "P0"),
 ("congresso-legislacao", "01 Notícias e atualidades", "Congresso Nacional e legislação", ["arquitetura modernista de edifício legislativo ao entardecer", "livros de leis e caneta sobre mesa de madeira", "plenário vazio com poltronas em fileiras"], "16:9", "P0"),
 ("educacao", "01 Notícias e atualidades", "educação", ["sala de aula vazia com carteiras e luz da janela", "estudante adulto de costas estudando em biblioteca", "quadro-negro limpo com giz sobre a borda"], "16:9", "P1"),
 ("saude", "01 Notícias e atualidades", "saúde pública", ["corredor de unidade de saúde limpo e iluminado, sem pessoas identificáveis", "estetoscópio sobre mesa clara", "equipe de saúde de costas diante de uma janela"], "16:9", "P1"),
 ("administracao-publica", "01 Notícias e atualidades", "administração pública", ["escritório público com mesas organizadas e pastas", "mãos assinando documento oficial, sem texto legível", "fachada de prédio administrativo moderno"], "16:9", "P1"),
 ("concursos-provas", "02 Radar de concursos", "concursos e provas", ["sala de prova com carteiras alinhadas e cartões-resposta, luz clara", "candidato de costas segurando caneta diante do caderno de prova, texto ilegível", "relógio de parede e prancheta em sala de exame"], "16:9", "P0"),
 ("economia-atualidades", "01 Notícias e atualidades", "economia e atualidades", ["gráfico impresso com linhas sobre mesa, sem números legíveis", "skyline de metrópole brasileira ao entardecer, genérico", "calculadora e moedas sobre mesa de escritório"], "16:9", "P2"),
 ("podcast", "03 Podcasts", "podcasts de estudo", ["microfone de estúdio e fones sobre mesa escura com luz quente", "mesa de gravação com painel de áudio desfocado", "estudante de costas ouvindo com fones, luz de abajur"], "1:1", "P0"),
 ("aulas-bizus", "04 Aulas e Bizus", "aulas, bizus e revisão", ["mesa de estudos organizada com cadernos, post-its e caneta", "mão grifando livro com marca-texto, foco raso", "caderno de revisão e xícara de café à luz da manhã"], "16:9", "P0"),
 ("preparatorios", "05 Preparatórios e produtos", "preparatórios para concursos", ["pilha de apostilas e caderno sobre mesa clara", "estudante de costas diante de estante de livros", "tablet e caderno de questões em ambiente tranquilo"], "1:1", "P1"),
 ("area-do-aluno", "06 Banners e imagens institucionais", "área do aluno", ["ambiente de estudo acolhedor com notebook, luz natural, sem tela legível", "estudante sorrindo de costas na janela, luz dourada"], "16:9", "P2"),
 ("institucional", "06 Banners e imagens institucionais", "comunicação institucional Probatux", ["equipe de profissionais em reunião, de costas e desfocada, ambiente moderno", "mesa de trabalho editorial com livros e notebook"], "16:9", "P2"),
]
def gerar(saida="midia/fila/FILA-PROMPTS-GEMINI"):
    linhas = []
    for cod, pasta, desc, cenas, prop, pri in TEMAS:
        for i, c in enumerate(cenas, 1):
            nome = f"FV4_{cod}_{i:02d}.jpg"
            linhas.append(dict(prioridade=pri, tema=cod, conteudo=desc, proporcao=prop,
                dimensoes="2560x1440" if prop == "16:9" else "2048x2048", nome_arquivo=nome,
                pasta_destino=f"07 Biblioteca reutilizável / {cod}" , pasta_origem_tema=pasta,
                prompt=f"{BASE} Cena: {c}. Tema editorial: {desc}. Proporção {prop}.",
                orientacao="Realista, não artificial; nenhum texto na imagem; deixar ~35% do quadro livre para título; marcar como ILUSTRATIVA se não for do fato.",
                sidecar=json.dumps(dict(tema=cod, finalidade="biblioteca_tematica", origem="gemini_fundador", licenca="gerada_gratis", ilustrativa=True, estado="pendente", slots=["noticia_destaque","noticia_card","noticia_og"]), ensure_ascii=False)))
    ordem = {"P0": 0, "P1": 1, "P2": 2}; linhas.sort(key=lambda l: (ordem[l["prioridade"]], l["tema"]))
    with open(saida + ".csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0])); w.writeheader(); w.writerows(linhas)
    with open(saida + ".md", "w", encoding="utf-8") as f:
        f.write("# Fila de prompts para o Gemini — Fábrica Visual (VISUAL-004)\n\nGere cada imagem, salve com o **nome exato** na pasta indicada do Drive. A infraestrutura valida, otimiza e publica; nada de editar código.\nImagens entram como `pendente`: só vão ao portal depois de aprovadas.\n\n")
        for l in linhas:
            f.write(f"## {l['nome_arquivo']} ({l['prioridade']})\n- Pasta: {l['pasta_destino']}\n- Proporção/dimensão: {l['proporcao']} · {l['dimensoes']}\n- Prompt:\n\n```\n{l['prompt']}\n```\n\n")
    return len(linhas)
if __name__ == "__main__": print(gerar(), "prompts")
