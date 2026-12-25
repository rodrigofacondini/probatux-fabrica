# CMS Probatux — procedimento de ativação (P0) · 25/12/2026 · R$ 0,00

## 1. Pastas que recebem leitura (conta `probatux-cms@probatux-academy-cms.iam.gserviceaccount.com`, papel Leitor)
Compartilhar **pelo Drive** (Compartilhar → e-mail da conta → Leitor, sem notificar). Nunca a raiz, nunca o Drive pessoal.
| Prioridade | Pasta | Id | Categoria |
|---|---|---|---|
| Nova estrutura | **13 CMS e Publicação** (uma única concessão herda as 8 subpastas 01–08) | `11rcdtq8VIxasKRI8hHHSRfZPPTloyaJ1` | por subpasta |
| Existente | Probatux em 5 Minutos / 00 ENTRADA | `1iRwk_Qho__VhfjiGdmbT2qYHyLI9Kp1n` | podcast |
| Existente | 14 — Áudio e Podcasts (Fábrica de Áudio) | `1Qqw1d7m1rdxKFE_w4HfIhJ7lqC8CiBZx` | podcast |
Fora por ora: Central de Publicações do Marketing (posts de redes, não conteúdo do portal), Visual 13 antigo e Site 03 (a Visual entrega pela subpasta 07). Radar e PND não passam pelo CMS.
O sincronizador só baixa `*.cms.json` e as mídias que eles citam; áudios crus (.m4a) e rascunhos nas pastas existentes são ignorados.

## 2. Autenticação sem chave permanente (Workload Identity Federation): compatível
Sim: GitHub Actions emite OIDC; o Google troca por token curto da conta de serviço; a conta de serviço só precisa estar **compartilhada nas pastas** (não exige papel no projeto). Escopo `drive.readonly`. Custo zero (STS/IAM Credentials/Drive API gratuitos). Comandos (Cloud Shell, conta do fundador no projeto `probatux-academy-cms`; `REPO` = repositório escolhido):
```
P=probatux-academy-cms; N=$(gcloud projects describe $P --format='value(projectNumber)'); REPO=rodrigofacondini/probatux-fabrica
gcloud services enable iamcredentials.googleapis.com sts.googleapis.com --project $P
gcloud iam workload-identity-pools create github --project=$P --location=global --display-name="GitHub Actions"
gcloud iam workload-identity-pools providers create-oidc github-oidc --project=$P --location=global --workload-identity-pool=github \
  --issuer-uri="https://token.actions.githubusercontent.com" \
  --attribute-mapping="google.subject=assertion.sub,attribute.repository=assertion.repository,attribute.ref=assertion.ref" \
  --attribute-condition="assertion.repository=='$REPO' && assertion.ref=='refs/heads/main'"
gcloud iam service-accounts add-iam-policy-binding probatux-cms@$P.iam.gserviceaccount.com --project=$P \
  --role=roles/iam.workloadIdentityUser --member="principalSet://iam.googleapis.com/projects/$N/locations/global/workloadIdentityPools/github/attribute.repository/$REPO"
echo projects/$N/locations/global/workloadIdentityPools/github/providers/github-oidc
```
A última linha vira a variável de repositório `CMS_WIF_PROVIDER` (não é segredo). **Não criar chave JSON da conta de serviço.** Se a política da organização bloquear algum passo, o fundador me manda a mensagem de erro.
Limite honesto: o **Cloudflare R2 não aceita OIDC**; ele exige chave de acesso S3 (token de API), guardada em GitHub Secrets, restrita a dois buckets.

## 3. Cloudflare R2 e host público (gratuito dentro da franquia: 10 GB, 1 M gravações e 10 M leituras/mês)
1. Dois buckets: `probatux-cms-publico` (catálogos e mídia) e `probatux-cms-estado` (**privado**: ledger, versões, histórico).
2. Token de API R2 (Object Read & Write) limitado a esses dois buckets (R2 restringe por bucket, não por prefixo; por isso buckets próprios). Secrets: `CMS_R2_ACCOUNT_ID`, `CMS_R2_ACCESS_KEY_ID`, `CMS_R2_SECRET_ACCESS_KEY`.
3. Host público do bucket público: homologação = URL pública de desenvolvimento do R2 (`r2.dev`, com limite, só para teste); produção = domínio próprio `cms.probatux.academy` (grátis, mas **cria registro DNS** — depende da sua autorização expressa, pela restrição de DNS vigente).
4. CORS do bucket público: GET/HEAD para `https://probatux.academy` e a URL de homologação do Pages.
5. Bucket de estado nunca recebe domínio nem acesso público.

## 4. Código (feito nesta rodada, testado com Drive e R2 simulados)
`sync_drive.py` (somente leitura, incremental por md5, ignora o que não é `.cms.json`+mídia citada, nunca apaga), `r2_estado.py` (SigV4 próprio; sobe só `publico/` e `estado/`; **nunca** `privado/` nem `quarentena/`; nunca apaga), `pastas-drive.json`, workflow exemplo com WIF (inativo), categorias novas `simulado` e `video`. 16 testes passam (motor 10, sync 3, R2 2, assinatura 1). **Não validado contra o Drive e o R2 reais** (sem credenciais): a primeira execução manual (`workflow_dispatch`) é o teste de verdade.
Remover do Drive não despublica; despublicar = `estado: arquivado`.

## 5. Sequência de homologação
| # | Quem | Ação | Resultado esperado |
|---|---|---|---|
| 1 | Fundador | Compartilhar as 3 pastas (seção 1) como Leitor | conta enxerga as pastas |
| 2 | Fundador | Rodar os comandos da seção 2 e me mandar a última linha (id do provedor) | WIF pronto, sem chave |
| 3 | Fundador | Criar 2 buckets + token R2 + 3 secrets (seção 3); escolher o repositório (recomendo `probatux-fabrica`: já tem Actions e R2) | R2 pronto |
| 4 | Eu | Copiar `cms/` e o workflow para o repositório (PR), rodar manualmente com um `.cms.json` de teste na pasta 05 | arquivo sai do Drive e aparece no R2 |
| 5 | Eu | Apontar um deploy de **homologação** do Pages (preview) com `cms_base` = URL r2.dev; repetir o piloto com Drive real | notícia/podcast/material/preparatório de teste no preview |
| 6 | Fundador | Aprovar e autorizar: v0.4.3 → v0.5.0-cms no Pages; domínio `cms.` (DNS); ligar o cron de 15 min | operação permanente |
Monitoramento: o motor já alerta consumo de armazenamento; o workflow falha em voz alta (e-mail do GitHub) se Drive/R2 recusarem.
