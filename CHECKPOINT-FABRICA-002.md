# CHECKPOINT-FABRICA-002 — 23/12/2026
Versão: 0.2.0 (baseline 0.1.0 preservado). Local: /mnt/project-files/fabrica-visual/. Drive: pasta 13 (id 1vHvL2zOh131e8oBDhrGZKITj6R-nEN9t).
Estado: ver tabela em docs/RELATORIO-A01-FABRICA-VISUAL-v0.2.md (escala Identificado→Publicado). Nada Homologado, nada Publicado.
Feito: logos oficiais; 11 famílias; mídia com licença; R2 preparado; adaptador Radar; consolidação de vídeo com Motor Orgânico; 22 solicitações entregues; 16 testes OK; página de homologação.
Falta: homologação estética (Rodrigo); busca de mídia ao vivo; R2 real (token restrito); integração PND; Windows; narração (outra frente).
Retomar: ler o relatório A01, rodar `python3 -W ignore -m unittest discover -s tests`, `NODE_PATH=$(npm root -g) python3 -m fabrica.pilotos2 saida/v02`.

## Atualização 24/12/2026 (COI-002)
- Repositório privado rodrigofacondini/probatux-fabrica (main) com o código v0.2.0; segredos R2_* (ACCOUNT_ID, ACCESS_KEY_ID, SECRET_ACCESS_KEY, BUCKET, PUBLIC_BASE_URL) configurados pelo fundador.
- R2: bucket `probatux-fabrica` (ENAM, Standard), URL pública de desenvolvimento ativa, CORS definido. Teste manual de escrita+leitura aprovado (run 51452743196). Nenhuma peça enviada; só `_teste/ping.txt`.
- Pendentes: rodada visual com imagens de contexto (pedido do fundador 23/12), workflow de envio de peças homologadas, domínio próprio, leitura pelo Radar/PND, consulta ao plano Adobe via conector.
