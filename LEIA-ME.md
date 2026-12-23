# Fábrica Visual Probatux — v0.1.0 (Onda 01–03, início)

Motor próprio de artes e vídeos, 100% por código, custo incremental R$ 0. Reaproveita o padrão visual homologado (Manual de identidade visual de 02/12/2026: Archivo + Inter, paleta Marinho/Petróleo/Dourado/Marfim/Grafite, símbolo X+check) e a mesma técnica já usada nos 13 posts aprovados (Python gera HTML, Chromium/Playwright renderiza PNG).

## Rodar
```
cd fabrica-visual
export NODE_PATH=$(npm root -g)          # Node + playwright instalados
python3 -m fabrica.pilotos saida/pilotos # 26 pedidos, 81 artes, valida e grava manifestos
python3 -m fabrica.pilotos_video         # 9 vídeos MP4 (FFmpeg) + SRT/VTT
python3 -m unittest discover -s tests    # 8 testes
```
Windows: precisa de Python 3, Node, Playwright (`npx playwright install chromium`) e FFmpeg no PATH. **Não ensaiado no Windows.**

## Estrutura
- `fabrica/tokens.py` cores, símbolo e logo (geometria do manual), cálculo de contraste.
- `fabrica/templates.py` 6 templates (concurso, notícia, questão/gabarito, bizu, podcast, produto) e 8 formatos (feed 1080×1350, story 1080×1920 com zona segura, quadrado, share 1200×630, banner 1920×600, banner mobile, capa de podcast 3000², miniatura 1280×720).
- `fabrica/motor.py` contrato, fila SQLite com idempotência (mesma solicitação = mesmo resultado, sem regerar), render, validação, manifesto, retentativa.
- `fabrica/video.py` cenas PNG → MP4 (zoom lento, fusão, SRT/VTT); audiograma com ondas.
- `contratos/` solicitação e entrega v1. `assets/fontes/` fontes OFL (Archivo, Inter).

## Validação automática (cada arte)
dimensões exatas; texto cortado/estourado (medido no DOM); todo texto e número da solicitação presente na arte (comparação com os dados originais); fontes institucionais carregadas; contraste WCAG AA da paleta; ausência de código interno "ACP-". Reprovada = não entra no manifesto como aprovada.

## Regras embutidas
A Fábrica nunca publica (`estado_publicacao: nao_publicado`). Radar e PND só leem a saída; se a Fábrica falhar, usam a própria arte institucional (função `fallback`). Notícias levam a legenda "Ilustração institucional — não é registro fotográfico". Aviso de independência nos materiais de concurso e produto. Nenhum brasão/logo de órgão ou banca.
