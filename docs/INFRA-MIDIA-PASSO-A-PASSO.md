# Infraestrutura permanente de mídia — passo a passo (VISUAL-004, fase 2)

Custo de tudo abaixo: R$ 0. Cada passo diz em qual conta fazer. Eu já deixei prontos o código e os workflows; faltam só estes cliques.

## 1. Drive → repositório (v2: reaproveita a conta de serviço do CMS, só leitura)
Reaproveita `probatux-cms@probatux-academy-cms` (projeto Google Cloud já existente). Não cria projeto, não cria chave, não pede permissão de edição.
1. Drive (conta rodrigofacondini@gmail.com, dona das pastas): compartilhe como **Leitor** com o e-mail da conta de serviço as duas pastas: [ENTRADA](https://drive.google.com/drive/folders/1lJemPlluR74nf5klHYH6v5ooHSm2rwCQ) e [APROVADAS](https://drive.google.com/drive/folders/1IjM0_G7YDpVfwpuYEPoEpv-yg8ZVgnRt) (Compartilhar → colar o e-mail → Leitor → desmarcar "notificar").
2. Google Cloud, projeto probatux-academy-cms (https://console.cloud.google.com/iam-admin/workload-identity-pools): no provedor GitHub existente, incluir o repositório `rodrigofacondini/probatux-fabrica` na condição de atributo (ou, se não houver provedor, a Engenharia informa como o CMS autentica; não crio outro).
3. GitHub https://github.com/rodrigofacondini/probatux-fabrica/settings/variables/actions: variáveis `GCP_WIF_PROVIDER`, `GCP_SERVICE_ACCOUNT`, `DRIVE_ENTRADA_ID` = 1lJemPlluR74nf5klHYH6v5ooHSm2rwCQ, `DRIVE_APROVADAS_ID` = 1IjM0_G7YDpVfwpuYEPoEpv-yg8ZVgnRt.
Uso: solto em ENTRADA = pendente; em APROVADAS = publica. Os arquivos ficam onde estão no Drive (nada é movido ou apagado); o repositório lembra o que já trouxe.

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
