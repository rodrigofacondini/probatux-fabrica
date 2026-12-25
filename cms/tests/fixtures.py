import json, os, struct, zlib, math
def png(path, w=32, h=32, cor=(20,38,61)):
    raw = b''.join(b'\x00' + bytes(cor) * w for _ in range(h))
    def ch(t, d): c = struct.pack('>I', len(d)) + t + d; return c + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    open(path,'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw)) + ch(b'IEND', b''))
def wav(path, seg=1):
    n = 8000 * seg; b = b''.join(struct.pack('<h', int(8000 * math.sin(i / 8))) for i in range(n))
    open(path,'wb').write(b'RIFF' + struct.pack('<I', 36 + len(b)) + b'WAVEfmt ' + struct.pack('<IHHIIHH', 16, 1, 1, 8000, 16000, 2, 16) + b'data' + struct.pack('<I', len(b)) + b)
def pdf(path, txt='Amostra de teste'):
    open(path,'wb').write(('%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 200]>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF # ' + txt).encode())
def cms(entrada, cat, idc, nome=None, **kw):
    d = os.path.join(entrada, cat); os.makedirs(d, exist_ok=True)
    c = {'cms': '1.0', 'id': idc, 'categoria': cat, 'titulo': kw.pop('titulo', 'Título de ' + idc), 'descricao': kw.pop('descricao', 'Descrição de teste do conteúdo ' + idc),
         'estado': kw.pop('estado', 'aprovado'), 'autorizacao': kw.pop('autorizacao', {'publicavel': True, 'fluxo': 'manual-fundador', 'aprovado_por': 'fundador'}), 'midia': kw.pop('midia', {}), 'dados': kw.pop('dados', {})}
    c.update(kw); json.dump(c, open(os.path.join(d, (nome or idc) + '.cms.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1); return c
def piloto(entrada):
    png(os.path.join(entrada.rstrip('/') + '_tmp.png')) if False else None
    n = os.path.join(entrada, 'noticia'); p = os.path.join(entrada, 'podcast'); m = os.path.join(entrada, 'material_gratuito'); r = os.path.join(entrada, 'preparatorio')
    for d in (n, p, m, r): os.makedirs(d, exist_ok=True)
    png(os.path.join(n, 'capa-piloto.png')); png(os.path.join(p, 'capa-ep.png'), cor=(23,108,105)); wav(os.path.join(p, 'ep-piloto.wav')); pdf(os.path.join(m, 'resumo.pdf')); png(os.path.join(r, 'capa-prep.png'), cor=(210,180,120))
    cms(entrada, 'noticia', 'noticia-piloto-001', titulo='Notícia de teste do CMS (piloto)', descricao='Notícia de teste para provar o fluxo de publicação sem novo deploy.', midia={'capa': 'capa-piloto.png'}, dados={'categoria_noticia': 'concursos_publicos', 'disciplinas': ['Direito Constitucional'], 'fonte': {'nome': 'Fonte de teste', 'url': 'https://exemplo.invalid/f'}, 'data_fonte': '2026-12-25T09:00:00Z', 'resumo_markdown': 'Primeiro parágrafo do piloto.\n\nSegundo parágrafo do piloto.', 'imagem_alt': 'Capa de teste'})
    cms(entrada, 'podcast', 'podcast-piloto-001', titulo='Episódio piloto do CMS', descricao='Episódio de teste com capa e áudio sintético.', midia={'capa': 'capa-ep.png', 'audio': 'ep-piloto.wav'}, dados={'materia': 'Direito Constitucional', 'duracao_s': 1})
    cms(entrada, 'material_gratuito', 'material-piloto-001', titulo='Resumo gratuito de teste', descricao='Material gratuito de teste em PDF.', midia={'documento': 'resumo.pdf'}, dados={'disciplina': 'Direito Constitucional'})
    cms(entrada, 'preparatorio', 'preparatorio-teste-001', titulo='Preparatório de teste (sem cobrança)', descricao='Página comercial de teste montada automaticamente, sem cobrança real.', midia={'capa': 'capa-prep.png'}, autorizacao={'publicavel': True, 'fluxo': 'manual-fundador', 'aprovado_por': 'fundador'}, dados={'concurso': 'Concurso de teste', 'estado_disponibilidade': 'teste', 'preco_centavos': 4990, 'caracteristicas': ['Teoria em PDF', 'Questões comentadas', 'Simulados'], 'conteudo_programatico': ['Língua Portuguesa', 'Direito Constitucional'], 'amostra_gratuita_id': 'material-piloto-001', 'condicoes': 'Teste: nenhuma cobrança real.'})
