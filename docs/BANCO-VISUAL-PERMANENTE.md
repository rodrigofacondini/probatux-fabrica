# Banco Visual Permanente — integração (ordem A04, 01/01/2027)

Custo adicional: **R$ 0**. Reaproveita a Fábrica Visual, o R2 e o catálogo público que já existem (nada paralelo).

## Como entra um lote novo (sem mexer em código)
1. Na pasta do Drive **Central de Artes Comerciais › Banco Visual Permanente**, uma subpasta por lote (`Lote 01 — ...` a `Lote 05 — ...`) com as imagens + o manifesto (CSV, JSON ou Planilha Google).
2. Actions › **banco-visual** › Run workflow. `estado=pendente` só cataloga e confere (nada vai ao R2); `estado=aprovada` publica as variantes. Roda sozinho a cada 6 h e só traz o que é novo.
3. O relatório do lote fica em `midia/banco-visual/relatorios/lote-NN.json` (importadas, duplicadas, conflitos, inválidas, arquivos sem manifesto, espaço usado).
Localmente: `python3 -m fabrica.banco_visual <pasta-do-lote> [--estado aprovada] [--r2]`.

## Manifesto (colunas aceitas, sem acento e sem diferença de caixa)
`id` · `arquivo` · `titulo` · `descricao` (ou legenda) · `alt` · `assuntos` · `entidades` · `tipo_imagem` · `categoria` · `credito` · `estado` · `lote`. Listas separadas por `;`.
Só `id`, `arquivo`, `titulo` e (`assuntos` ou `entidades`) são obrigatórios. **O formato real dos manifestos da Direção-Geral ainda não foi visto**: se usar outros nomes de coluna, basta acrescentar o apelido em `ALIAS` (`fabrica/banco_visual.py`).

## Regras embutidas
- **ID original preservado**: `id_original` = o do manifesto; `id_midia` = `BV-<id>`; URLs imutáveis. Mesmo id com arquivo diferente = **conflito** (não sobrescreve; usar id novo).
- **Duplicidade**: sha256 (idêntica) e impressão perceptual de 128 bits (quase idêntica, ex.: reexportada) — não importa, vai ao relatório.
- **Transparência**: `tipo_imagem` = `fotografia_documental` | `fotografia_ilustrativa` | `ilustracao_ia`. Manifesto sem tipo = `ilustracao_ia` (rótulo mais prudente). IA não pode ter `fato_real`; documental exige crédito e link da fonte.
- **Lote novo entra pendente**; só `aprovada` chega ao R2 e ao catálogo público (`m/catalogo-publico.json`, que o PND já lê, com assuntos, entidades, alt, legenda, rótulo).
- **Armazenamento**: originais ficam no Drive, não vão ao Git. Só variantes webp (2 a 3 por imagem) vão ao R2; o relatório mede os bytes. Estimativa para 250 imagens: ~50 MB (0,5% dos 10 GB grátis).

## Fontes fotográficas externas (`fabrica/fontes_externas.py`)
Wikimedia Commons e Openverse (sem chave), Pixabay, Pexels e Unsplash (chave gratuita em variável de ambiente; sem chave a fonte é pulada) e acervos institucionais.
- Só CC0, domínio público e CC BY (+ licenças próprias de Pixabay/Pexels/Unsplash). SA, ND, NC e "direitos reservados" são recusados.
- Candidata só existe se tiver **pertinência** com entidades/assuntos da matéria (consulta feita só com termos da matéria; nada de "palavra de editoria").
- Tudo baixa como **pendente** para aprovação humana; fotografia jornalística não é presumida livre.
- Acervos institucionais: `midia/fontes_institucionais.json` começa **vazio**. Só entra com `verificada: true` + URL da evidência; e a licença ainda é lida na página de cada foto (link Creative Commons). Agência Brasil, Senado e Câmara estão em `a_conferir`.
- Recuo automático em 429/503 (respeita Retry-After); limites: Unsplash Demo 50 req/h, Pexels 200 req/h.

## Seleção semântica no PND (`noticias_diarias/selecao_imagem.py`)
Níveis: 1 foto documental do próprio fato → 2 foto autorizada de entidade citada → 3 Banco Visual → 4 banco externo → 5 sem imagem.
Pontos por termo da imagem (entidade > assunto > palavra-chave) encontrado na matéria (título > subtítulo/palavras-chave > corpo); mínimo 3 pontos e pelo menos um acerto fora do corpo. **Categoria/editoria não escolhe imagem** (o antigo fallback por editoria foi removido). Mesma imagem no máximo 2 vezes no conjunto; a escolha fica gravada por notícia (`estado/imagens-atribuidas.json`), então home, cards e página leem a mesma imagem e ela não muda entre execuções. `destaques.json` agora traz `imagem`.

## Evidências (local; imagens sintéticas de teste, nada foi ao R2 público)
`docs/evidencias-a04-homologacao-local.json`, gerado por `python3 scripts/homologacao_banco_visual.py <pnd> <saida>`: lote 01 pendente → aprovado → reexecução idempotente; PND seleciona por pertinência (2 de 8 matérias ficam sem foto por falta de imagem pertinente); lote 02 chega depois sem mudar código, cópia proposital detectada, imagens antigas preservadas, 2 matérias ganham imagem; home = card em todos os casos. Testes: Fábrica 41 OK, PND 194 OK.

## Falta para homologar de verdade (depende do Rodrigo / Direção-Geral)
1. A subpasta **Banco Visual Permanente** ainda não existe na Central de Artes Comerciais (procurei no Drive); compartilhar a pasta com a conta de serviço do workflow e cadastrar `DRIVE_BANCO_VISUAL_ID` nas variáveis do Actions.
2. Conferir o manifesto real do primeiro lote contra os apelidos de coluna.
3. Rodar o workflow com `pendente`, olhar o relatório, depois com `aprovada` no R2 de homologação; o PND já lê o catálogo no próximo ciclo.
4. Chaves gratuitas Pixabay/Pexels/Unsplash (opcional) e conferência dos acervos institucionais.

## A05-R1 — integração do acervo real (535 imagens, 11 lotes)
- **Rodar (homologação, sem R2, sem custo):** Actions → `banco-visual` → modo `homologacao`. Requer a variável `DRIVE_BANCO_VISUAL_ID=16kNvbIsTFYA_l3k5nta76iYT7lDeBFK9` e a conta de serviço já com leitura na pasta (nenhuma pasta nova, nenhum compartilhamento público). Produção (`modo=producao`, envia ao R2 de produção) só com autorização do fundador e da Direção-Geral.
- O importador lê os manifestos reais (`fabrica/manifestos_bv.py`), reconhece versões/checkpoints, subpastas, nomes genéricos (por sha256), versões alternativas IA (`-IA`, `versao_alternativa_de`) e registra ausências (ex.: BV-POL-037).
- Classes: fotografia_documental (autor + fonte + licença reconhecida + link do original), fotografia_ilustrativa, ilustracao_ia, origem_indeterminada. **Campo `tipo` ausente nunca vira IA.** GFDL e licença não confirmada ficam pendentes (exceção).
- Arquivos sem manifesto (lote 03, "Imagem ChatGPT …"): a rodada gera folhas de contato (artefato `banco-visual-folhas`); a identificação vai em `midia/banco-visual/complementos/lote-03-*.json` (mesmo formato dos manifestos, chave `sha256`) e a importação seguinte incorpora sem mexer no código.
- Relatórios: `midia/banco-visual/relatorios/consolidado.json` (total encontrado, importadas, duplicadas, exceções, ausentes, bytes).
