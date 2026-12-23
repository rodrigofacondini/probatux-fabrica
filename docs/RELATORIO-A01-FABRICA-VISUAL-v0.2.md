# Fábrica Visual e Automação Multimídia — v0.2.0 (ordem A01)
Data: 23/12/2026 · Base: v0.1.0 preservada (nenhum componente refeito do zero) · Custo adicional: R$ 0,00 · Nada publicado, nada contratado.

## 1. Estado (escala oficial)
| Componente | Estado |
|---|---|
| Motor de artes (11 famílias, 9 formatos) | Testado (não homologado esteticamente) |
| Logos oficiais SVG do Drive embutidos sem redesenho | Implementado / Testado |
| Fila persistente, idempotência, versões, recuperação | Testado (16 testes) |
| Motor de vídeo consolidado com o do Marketing orgânico | Testado (regressão em 3 grupos reais) |
| Biblioteca de mídia com licença, crédito, dedup | Implementado; busca ao vivo NÃO validada (bancos responderam 429) |
| Armazenamento Local | Operacional (local) |
| Armazenamento Cloudflare R2 | Preparado (SigV4 próprio; não testado em servidor; desligado sem credenciais) |
| Integração Radar (contrato + adaptador) | Preparado/Testado com 5 registros reais; Radar não alterado |
| Integração PND | Planejado (contrato abaixo) |
| Narração/transcrição/áudio | Preparado (entrada `audio` aceita; nenhum motor de voz construído, conforme ordem) |
| Adobe Pro / CapCut Pro / Firefly | Identificado — dependem do fundador (seção 8) |

## 2. Prova do critério de conclusão
Pedido real de outro departamento → peça → QC → armazenamento → disponibilização automática, sem intervenção: 22 solicitações em `saida/v02/entrada/` (5 com registros reais do Radar, ex.: SEAP-PE, 700 vagas, R$ 5.667,92) → `integracao.rodada()` → 22 entregues, 0 reprovadas → arquivos + manifesto em `trabalho/`, catálogo `catalogo.sqlite`, retorno `retorno/<id>.json` com URLs/identificadores. Limite honesto: executado localmente; não ligado ao Radar vivo, ao R2 nem ao PND (dependem de credencial/decisão). Peças reais saem como `publicavel=false`.

## 3. Famílias visuais (11) — ver página de homologação
Concursos iminentes (padrão e "impacto"), edital publicado, retificação, notícia (editorial e com foto licenciada), questão comentada (+gabarito), bizu, aula/carrossel, podcast (capa), comercial/preparatório/gratuito/banners, sazonal, institucional. Formatos: feed 1080×1350, story 1080×1920 (zona segura), quadrado, compartilhamento 1200×630, banner 1920×600, banner mobile 750×600, capa podcast 3000², miniatura 1280×720, horizontal 1920×1080.

## 4. Comparação Motor Orgânico × Fábrica (vídeo)
| Aspecto | Motor Orgânico `gerar_videos.py` | Fábrica `video.py` | Decisão |
|---|---|---|---|
| Agrupamento (carrossel 4 s/slide; pergunta 8 s + resposta 5 s; bizu 7 s) | Sim | Não tinha | **Preservado** em `de_cartoes()` com as mesmas regras |
| Cartão 1080×1350 sobre fundo marinho 1080×1920 | Sim | Cobre o quadro | **Modo `pad`** adicionado |
| Narração por pasta (`mp3/wav/m4a`) | Sim | Entrada de áudio | **Mesma convenção** (`audio_dir`) |
| Anti-duplicação por existência | Sim | Idempotência por hash | Ambos mantidos |
| Transições xfade, legendas SRT/VTT, audiograma | Não | Sim | **Fábrica** |
| Validação, manifesto, catálogo | Não | Sim | **Fábrica** |
| Fila de publicação (autorizado→enviando→publicado) | `fila.py` | — | **Fica com o Marketing** (não é renderizador) |
Regressão: `d1_bizu1`, `d1_bizu2`, `d1_carrossel` — mesma resolução 1080×1920, mesma duração (7,0 / 7,0 / 20,0 s; consolidado 0,5 s a mais antes do ajuste `-t`, corrigido), consumidores compatíveis. Redundâncias: motor de zoompan/concat (o do Marketing pode passar a chamar `fabrica.video.de_cartoes`; **não alterei o Motor Orgânico**). Plano de migração: Marketing troca a chamada quando quiser; ambos coexistem.

## 5. Bancos de mídia (licença, API, cota, direitos) — verificação honesta
| Banco | Licença | API/cota | Uso comercial | Estado |
|---|---|---|---|---|
| Wikimedia Commons | por arquivo (PD, CC0, CC BY, CC BY-SA…) | API aberta | só PD/CC0/CC BY com crédito | Implementado; ao vivo recebeu 429 (IP compartilhado) — NÃO validado |
| Openverse | agrega CC/PD | API aberta com limite | idem | Implementado; 429 — NÃO validado |
| Pexels / Pixabay / Unsplash | licença própria permissiva | exigem chave de API (gratuita) | permitido com restrições (sem revenda isolada) | Identificado; termos e cotas NÃO conferidos; precisam de chave do fundador |
| Fotos de órgãos públicos (Agência Brasil etc.) | **não presumir livre** | — | só com licença expressa lida | Regra: bloqueado até conferência humana |
Política automática: aprova só CC0/PD/CC BY (crédito impresso na peça); bloqueia CC BY-SA, ND, NC e "todos os direitos reservados"; registro de autoria; dedup por sha256. Testes cobrem aprovação e bloqueio com fixtures.

## 6. IA visual (sem dependência paga obrigatória)
| Opção | Situação | Observação |
|---|---|---|
| Gemini imagem (Nano Banana 2) | pago, sem camada gratuita para imagem; ~US$ 0,034 por imagem 1K, ~US$ 0,050 2K (docs oficiais 23/12/2026) | só proposta; não ativado |
| OpenAI imagem | modelos antigos desativados; atual cobra por token (US$ 8 in / 30 out por 1 M) | preço por imagem não extraído |
| Adobe Firefly / Express | planos/créditos NÃO verificados (adobe.com fora da rede liberada) | depende do fundador |
| Stable Diffusion / FLUX | código aberto; exige GPU/hospedagem; licenças variam | não avaliado em produção |
Recomendação: o padrão atual dispensa IA (tipografia, ilustração vetorial, fundos geométricos). IA só para ilustração ornamental, nunca imagem que pareça registro fotográfico real de notícia.

## 7. Custos (R$ 0 adicional; infraestrutura estimada; câmbio NÃO verificado — valores em US$ oficiais)
- Cloudflare R2: US$ 0,015/GB-mês (US$ 0,0185 após 15/03/2027); gratuito até 10 GB, 1 M Class A, 10 M Class B; saída de dados grátis.
- Workers: gratuito até 100 mil req/dia; pago US$ 5/mês.
- GitHub Actions: Free US$ 12/mês de computação; Linux 2 núcleos US$ 0,006/min; repositório público grátis.
**Cenários** (arte ≈ 0,15 MB webp/png; vídeo ≈ 1 MB; tempo de render medido: ~3 s/arte, ~7 s/vídeo curto em 4 núcleos):
| Volume/mês | Armazenamento | R2 | Actions (min Linux) | Total incremental |
|---|---|---|---|---|
| 100 artes | 0,015 GB | grátis | ~5 min | US$ 0 |
| 1.000 artes | 0,15 GB | grátis | ~50 min | US$ 0 |
| 10.000 artes | 1,5 GB | grátis (<10 GB) | ~500 min ≈ US$ 3 | dentro de US$ 12 |
| 30 vídeos | 0,03 GB | grátis | ~4 min | US$ 0 |
| 100 vídeos | 0,1 GB | grátis | ~12 min | US$ 0 |
| 1.000 vídeos | 1 GB | grátis | ~120 min ≈ US$ 0,7 | US$ 0 |
Acumulado em 12 meses do cenário mais pesado ainda cabe em 10 GB. Estimativas de tempo são extrapolação das medições locais, não de execução no Actions.

## 8. Adobe Pro, CapCut Pro, o que depende do fundador
Não consegui verificar planos, créditos nem direitos comerciais: não há acesso ao painel de conta. O fundador precisa informar: (1) plano Adobe ativo e se inclui Firefly/Express com direitos comerciais; (2) saldo de créditos generativos; (3) plano CapCut Pro e se permite uso comercial dos modelos/efeitos. CapCut está instalado no PC do fundador (pasta `CapCut`), mas não é automatizável em nuvem. Até lá, nenhum fluxo depende deles.

## 9. Cloudflare — permissões mínimas (orientação objetiva)
Criar token **restrito** (não a chave global) em Cloudflare → My Profile → API Tokens → Create Custom Token:
- Permissão: **Account → Workers R2 Storage → Edit**, escopo apenas à conta; para acesso S3 usar *R2 API Token* "Object Read & Write" limitado a **um bucket** (ex.: `probatux-fabrica`).
- Não incluir DNS, Zone, Workers Scripts, nem permissões de administrador.
- Guardar como **segredo do GitHub Actions** ou variável de ambiente: `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_BUCKET`, `R2_PUBLIC_BASE_URL`. Nunca em código, Markdown ou repositório público. Não enviar por chat.
- Antes de criar o bucket, conferir em Billing que está dentro do plano gratuito (R2 exige método de pagamento cadastrado; sem uso acima da cota o custo é zero). Não toquei no ambiente usado pelo portal e pelo Radar.

## 10. Contratos
**Pedido** (`contratos/solicitacao_v1.json`): id, departamento, tipo (família), formatos, dados, origem_dados, sintetico, autorizacao. **Retorno** (`retorno/<id>.json`): estado (entregue/reprovado/falha), id_material `FV-…`, arquivos (nome, hash, URL/caminho), estagio, `publicavel`, `fallback`, versão, custo 0.
Estágios: Teste · Produção · Em validação · Homologado · Disponível para integração · Publicável · Publicado · Substituído. Regras: sintético nunca vira produção pública; `publicavel` só se solicitado + autorizado + não sintético; datas, preços, vagas e remuneração nunca são inventados (só campos presentes). Radar: integração por contrato; o Radar segue responsável editorial; a Fábrica devolve identificadores/URLs; coletores, banco e rotas intocados. PND: preserva quarentena, classificação de risco e autorização editorial; sem imagem sintética que simule registro fotográfico; só foto com licença aprovada e crédito.

## 11. Recuperação e operação
- Reexecutar: `python3 -m fabrica.pilotos2 saida/v02` (ou `integracao.rodada(raiz)` sobre `entrada/`). Idempotente: pedido igual não gera de novo; trava velha (>600 s) é retomada; falha de render devolve `fallback` e pode ser reprocessada com `forcar`.
- Versão nova de um pedido mantém a anterior e a marca `substituido`.
- Perda do catálogo: reconstruível a partir dos manifestos em `trabalho/`.
- Pré-requisitos: Python 3, Node 22 + Playwright/Chromium, FFmpeg, fontes em `assets/fontes/`.

## 12. Testes (16 OK)
Concorrência (gera uma vez), versionamento, falha de render, armazenamento fora do ar, sintético nunca publicável, licenças e dedup, adaptador Radar sem invenção, R2 desligado sem credenciais e sem vazamento de segredo; mais validação por peça: dimensões, estouro de texto, texto = dados, fontes, contraste AA, ausência de "ACP-". Não testados: R2 real, Windows, busca ao vivo de bancos, carga contínua, integração com o portal.

## 13. Decisões que dependem do fundador
1. Homologar (ou ajustar) os padrões visuais na página. 2. Radar/PND lerem por Drive ou por URL (R2 exige o token restrito da seção 9). 3. Dados do painel Adobe/CapCut. 4. Chaves gratuitas de Pexels/Pixabay/Unsplash, se quiser esses bancos. 5. Qualquer opção paga (ex.: Gemini ~US$ 0,034/imagem) só se propuser e autorizar.
