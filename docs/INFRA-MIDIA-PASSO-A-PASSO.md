# Infraestrutura permanente de mídia — passo a passo (VISUAL-004, fase 2)

Custo de tudo abaixo: R$ 0. Cada passo diz em qual conta fazer. Eu já deixei prontos o código e os workflows; faltam só estes cliques.

## 1. Drive → repositório (v2: reaproveita a conta de serviço do CMS, só leitura)
Reaproveita `probatux-cms@probatux-academy-cms` (projeto Google Cloud já existente). Não cria projeto, não cria chave, não pede permissão de edição.
1. Drive (conta rodrigofacondini@gmail.com, dona das pastas): compartilhe como **Leitor** com o e-mail da conta de serviço as duas pastas: [ENTRADA](https://drive.google.com/drive/folders/1lJemPlluR74nf5klHYH6v5ooHSm2rwCQ) e [APROVADAS](https://drive.google.com/drive/folders/1IjM0_G7YDpVfwpuYEPoEpv-yg8ZVgnRt) (Compartilhar → colar o e-mail → Leitor → desmarcar "notificar").
2. Google Cloud, projeto probatux-academy-cms (https://console.cloud.google.com/iam-admin/workload-identity-pools): no provedor GitHub existente, incluir o repositório `rodrigofacondini/probatux-fabrica` na condição de atributo (ou, se não houver provedor, a Engenharia informa como o CMS autentica; não crio outro).
3. GitHub https://github.com/rodrigofacondini/probatux-fabrica/settings/variables/actions: variáveis `GCP_WIF_PROVIDER`, `GCP_SERVICE_ACCOUNT`, `DRIVE_ENTRADA_ID` = 1lJemPlluR74nf5klHYH6v5ooHSm2rwCQ, `DRIVE_APROVADAS_ID` = 1IjM0_G7YDpVfwpuYEPoEpv-yg8ZVgnRt.
Uso: solto em ENTRADA = pendente; em APROVADAS = publica. Os arquivos ficam onde estão no Drive (nada é movido ou apagado); o repositório lembra o que já trouxe.

## 2. midia.probatux.academy por Worker (substitui o domínio direto no bucket)
Motivo: o bucket tem estoques, estados, benchmarks e testes de áudio. O Worker só entrega o que consta nos catálogos públicos de aprovação; todo o resto dá 404. Código: `worker/midia-worker.js` (testado). Sem token novo, sem custo (Workers grátis: 100 mil requisições/dia).
Conta: Cloudflare (probatux.academy@gmail.com).
1. https://dash.cloudflare.com → Workers & Pages → Create → **Create Worker** → nome `probatux-midia` → Deploy → **Edit code** → apague tudo, cole o conteúdo de `midia-worker.js` → Deploy.
2. Worker → Settings → Bindings → Add → **R2 bucket** → nome da variável `BUCKET` → bucket `probatux-fabrica` → Deploy.
3. Worker → Settings → Domains & Routes → Add → **Custom Domain** → `midia.probatux.academy`. (Não adicione o domínio em R2 → Custom Domains.)
4. Teste: `https://midia.probatux.academy/m/catalogo-publico.json` abre; `https://midia.probatux.academy/_teste/ping.txt` e `/audio/_estoque/` dão 404.
5. Depois do teste: R2 → bucket → Settings → desative "Public Development URL". No GitHub, troque o segredo `R2_PUBLIC_BASE_URL` por `https://midia.probatux.academy` (os índices passam a usar o domínio novo sozinhos).
Regras do Worker: imagens `m/portal/<tema>/IM-<hash>__<slot>.webp` só se listadas em `m/catalogo-publico.json`; podcasts `audio/podcasts/**` só se a chave estiver em `audio/catalogo-publico.json` (a Fábrica de Áudio mantém; sem ele, nenhum podcast sai). Suporta Range (áudio), CORS e cache (imagens 1 ano; catálogos 5 min).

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
