# Infraestrutura permanente de mídia — passo a passo (VISUAL-004, fase 2)

Custo de tudo abaixo: R$ 0. Cada passo diz em qual conta fazer. Eu já deixei prontos o código e os workflows; faltam só estes cliques.

## 1. Drive → repositório, sem senha nem chave guardada
Como funciona: o GitHub Actions pede ao Google um token que dura ~1 hora, provando que é o repositório `probatux-fabrica` (Workload Identity Federation). Não existe arquivo de chave para vazar.
Conta: a que é **dona da pasta de entrada no Drive** (trabalho, contato@probatux.academy, se a pasta estiver lá).
1. https://console.cloud.google.com/projectcreate → nome `probatux-midia` → Criar. (Não pede cartão; não ative faturamento.)
2. Ative as APIs: https://console.cloud.google.com/apis/library/drive.googleapis.com e https://console.cloud.google.com/apis/library/iamcredentials.googleapis.com → Ativar.
3. https://console.cloud.google.com/iam-admin/serviceaccounts → Criar conta de serviço `midia-leitor`. **Não crie chave.** Anote o e-mail dela (`midia-leitor@probatux-midia.iam.gserviceaccount.com`).
4. https://console.cloud.google.com/iam-admin/workload-identity-pools → Criar pool `github` → provedor OpenID Connect, nome `github`, emissor `https://token.actions.githubusercontent.com`, público padrão. Mapeamento: `google.subject = assertion.sub` e `attribute.repository = assertion.repository`. Condição: `assertion.repository == "rodrigofacondini/probatux-fabrica"`.
5. No pool, "Conceder acesso" à conta `midia-leitor` com o filtro `attribute.repository/rodrigofacondini/probatux-fabrica`.
6. No Drive, dentro da pasta Biblioteca Visual > 00, crie 3 subpastas: **Entrada (pendentes)**, **Aprovadas**, **Processadas**. Compartilhe as 3 com o e-mail da conta de serviço como Editor.
7. No GitHub, https://github.com/rodrigofacondini/probatux-fabrica/settings/variables/actions → New repository variable (são variáveis, não segredos): `GCP_WIF_PROVIDER` (copie o nome completo do provedor, `projects/…/providers/github`), `GCP_SERVICE_ACCOUNT` (e-mail do passo 3), `DRIVE_ENTRADA_ID`, `DRIVE_APROVADAS_ID`, `DRIVE_PROCESSADAS_ID` (o trecho final da URL de cada pasta).
Uso depois disso: você solta `FV4_tribunais_01.jpg` em **Entrada** (vira "pendente") ou em **Aprovadas** (vira "aprovada" e já publica). A cada 3 h o arquivo é trazido, tratado em 15 formatos, publicado se aprovado e movido para Processadas. Nada é apagado.
Alternativa mais curta, sem Google Cloud: eu copio do Drive a cada sessão (manual do meu lado, não é permanente).

## 2. midia.probatux.academy
Conta: Cloudflare (probatux.academy@gmail.com), mesma do R2.
1. https://dash.cloudflare.com → R2 → bucket `probatux-fabrica` → Settings → Custom Domains → Add → `midia.probatux.academy` → Continue → Connect. (Como o domínio já está na Cloudflare, ela cria o DNS sozinha.)
2. Espere o status "Active". Teste abrindo `https://midia.probatux.academy/_teste/ping.txt`.
3. Rules → Cache Rules: (a) caminho começa com `/m/portal/` → Edge TTL 1 ano (arquivos são imutáveis, o nome tem hash); (b) caminho começa com `/m/catalogo-publico.json` ou `/m/indice/` → Edge TTL 5 minutos.
4. Quando o passo 2 funcionar: em Settings do bucket, **desative** "Public Development URL" (r2.dev). Depois, no GitHub, troque o segredo `R2_PUBLIC_BASE_URL` por `https://midia.probatux.academy`.
Segurança: só sobe ao bucket o que está `aprovada` (testado). Pendentes ficam só no repositório privado. O áudio usa outro bucket privado (`R2_AUDIO_*`); não misturar.

## 3. Bancos gratuitos de imagem
Sem chave: Wikimedia Commons. Com chave grátis (guardar só como segredo do GitHub, nunca em arquivo):
- Pixabay: https://pixabay.com/api/docs/ (conta grátis; a chave aparece na página) → segredo `PIXABAY_KEY`.
- Pexels: https://www.pexels.com/api/ → segredo `PEXELS_KEY`.
- Openverse: https://api.openverse.org/v1/#tag/auth (registrar aplicativo grátis; aumenta o limite) → segredo `OPENVERSE_TOKEN`.
Segredos em https://github.com/rodrigofacondini/probatux-fabrica/settings/secrets/actions. Você não precisa colar nenhuma chave aqui.
Uso: Actions → "buscar-bancos" → Run workflow com tema e busca. Ele baixa até N candidatas **como pendentes** com crédito e link de origem. Só aceita CC0, domínio público e CC BY (exige crédito); recusa NC, ND e SA.
Fonte oficial brasileira (Agência Brasil, Agência Senado/Câmara, Flickr de tribunais): a licença varia por foto; ficam como busca manual mínima até eu confirmar os termos de cada uma.

## 4. Consumo automático pelas outras frentes (leitura, sem alterar nada nelas)
- `GET https://midia.probatux.academy/m/catalogo-publico.json` (tudo aprovado) e `/m/indice/<tema>.json`.
- Cada item: `id_midia`, `tema`, `ilustrativa`, `credito`, `id_conteudo`, `variantes` (slot → URL imutável).
- Regra de uso: buscar por `id_conteudo`; se não houver, usar o tema (imagem ilustrativa, com selo). Quando entrar foto específica, o catálogo passa a trazê-la e a consulta troca sozinha. Fato real nunca usa imagem gerada.
- Engenharia (site), Radar de Notícias/PND, Radar de Concursos e Fábrica de Áudio só precisam ler esse JSON; contrato em `contratos/midia_conteudo_v1.json`.
