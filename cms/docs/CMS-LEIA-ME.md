# CMS Probatux v0.1 (homologação) — PA-DG-CMS-001

**O que é:** um motor que lê as pastas de ENTRADA (espelho do Drive), valida, deduplica, autoriza, associa mídias e escreve catálogos JSON + mídias em `publico/`. O site (Pages) só lê esses catálogos; **publicar não exige novo deploy**.
**Estado:** testado em homologação (10 testes do motor + 7 do piloto no navegador + 63 de regressão do site). **Nada ativo em produção, nada contratado, R$ 0.**

## Arquitetura (reuso, sem fundir sistemas)
| Camada | Papel | Já existe |
|---|---|---|
| Drive | entrada e patrimônio | pastas por frente (Áudio 14, Visual 13, Site 03, Probatux em 5 Minutos/00 ENTRADA, Central de Publicações do Marketing) |
| GitHub + Actions | código, testes, rotina a cada 15 min | repos probatux-pnd, probatux-fabrica; workflow exemplo inativo em `workflows/` |
| Workers + D1 | APIs/estado | `probatux-radar-api` (Radar, KV); D1 `probatux-questoes-homologacao` (Questões) — **ficam como estão** |
| R2 | mídia e catálogos públicos | bucket de áudio da Fábrica (prefixo `audio/`); CMS usaria prefixo `cms/` |
| Pages | apresentação | v0.4.3 + `js/cms.js` |

Radar e Notícias seguem nas suas automações; o CMS só consome o resultado (Radar: `/api/radar`; PND: arquivo `noticia-diaria` com `publicavel`).

## Convenção de entrada
`entrada/<categoria>/<id>.cms.json` + as mídias **na mesma pasta**. Categorias: noticia, podcast, material_gratuito, preparatorio, radar, aula, bizu, questao_lote, flashcard, imagem, institucional, area_aluno. **Categoria nova = uma linha em `politica.json`**, sem código.
Campos: `cms:"1.0"`, `id` (a-z, 0-9, hífen; estável para sempre), `categoria`, `titulo`, `descricao`, `estado`, `autorizacao{publicavel, fluxo, aprovado_por, programado_para}`, `midia{capa,audio,documento,…}`, `dados{…da categoria}`. Alterar o arquivo com o mesmo `id` = nova versão (nunca duplica).
Estados: em_producao · pendente_validacao · aprovado · programado · publicado · em_quarentena · arquivado.

## Regras que o motor impõe
- Só publica se estado ∈ {aprovado, programado (data chegou), publicado} **e** `publicavel=true` **e** `fluxo` autorizado para a categoria (ver `politica.json`).
- **PND:** notícia só com fluxo `pnd-publicacao-liberada`; item da etapa silenciosa ou `publicavel=false` não entra.
- **Preparatório à venda:** exige checkout https em `pay.hotmart.com`, preço entre os aprovados (R$ 59,90 / 49,90 / 19,90 / 178,80), condições e aprovador. Estado `teste` nunca mostra compra e fica fora das listas.
- **Pago/privado nunca vai para `publico/`** (vai para `privado/`); quarentena fica fora do publico; mídia validada por tipo, extensão e tamanho; título duplicado → quarentena.
- Idempotente (reprocessar não muda nada), histórico em `estado/historico.jsonl`, versões em `estado/versoes/`, `reverter(id)` volta à anterior.
- Alerta de consumo das franquias gratuitas (`monitorar()`); sem recurso pago.

## Como o site consome
`js/config-portal.js` → `cms_base:''` (desligado). Ao preencher (ex.: `https://cms.probatux.academy`), podcast e notícias passam a ler `…/data/podcast.json` e `…/feed/noticias.json` (contratos que o portal já entende) e as páginas novas leem `…/catalogo/*.json`: `/preparatorios/p/?id=…` (página comercial montada), biblioteca em `/materiais/`, lista no hub. Se o CMS cair, o portal usa o último dado/estático e continua de pé.

## Ativação (ações do fundador, nenhuma gasta dinheiro)
1. Aprovar o piloto e a v0.5.0-cms (upload do zip no Pages, como nas versões anteriores).
2. Autorizar um host público para `publico/` — recomendado: bucket R2 existente com prefixo `cms/` + domínio próprio (gratuito dentro da franquia) **ou** servir pelo próprio Pages numa rodada diária.
3. Credenciais mínimas (GitHub Secrets, nunca no código): conta de serviço do Google com **leitura** nas pastas de entrada; token R2 restrito ao prefixo `cms/`.
4. Ativar o workflow exemplo (a cada 15 min). `sync_drive.py` e `r2_estado.py` ainda precisam ser escritos (dependem de 3).
Até lá, o motor roda manualmente: `python3 cms/motor.py entrada saida <base_url>`.

## Pendências por frente
Podcasts: Fábrica de Áudio precisa exportar `.cms.json` junto do MP3 aprovado (hoje 7 MP3 aguardam escuta). Notícias: PND em etapa silenciosa até ≥30/12. Visual: contrato de mídia `midia{capa}` já compatível; falta o manifesto aprovado. Questões/Área do Aluno: lote registrado (`questao_lote`), consumo real segue pelo D1/Worker da Engenharia. Pagamentos: preços/condições entram em `dados` do preparatório; sem cobrança real.
