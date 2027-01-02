#!/usr/bin/env python3
"""Inventário somente-leitura de um ZIP de kit (não extrai para o repositório, não altera o ZIP).
Uso: python3 -I scripts/inventariar-zip.py <slug> <arquivo.zip> [saida.json]
Saída: nomes, tamanhos, CRC e, para PDF, número de páginas e se abre. Nenhum conteúdo é gravado."""
import sys, json, zipfile, io, re
try:
    from pypdf import PdfReader
except Exception:
    PdfReader = None

MARCA = re.compile(r'PREPARAT[ÓO]RIO EM PRODU[ÇC][ÃA]O|PLACEHOLDER|LOREM IPSUM|\[PENDENTE', re.I)

def inventariar(slug, caminho):
    z = zipfile.ZipFile(caminho)
    ruim = z.testzip()  # CRC de todos os membros
    itens, pag_total, pdf_ruins, sem_texto, suspeitos = [], 0, 0, 0, []
    for i in z.infolist():
        if i.is_dir():
            continue
        reg = {"caminho": i.filename, "bytes": i.file_size, "crc32": format(i.CRC, '08x')}
        if i.filename.lower().endswith('.pdf') and PdfReader:
            try:
                leitor = PdfReader(io.BytesIO(z.read(i)))
                n = len(leitor.pages)
                reg["paginas"] = n; pag_total += n
                texto = ''.join((pg.extract_text() or '') for pg in leitor.pages)
                if len(texto.strip()) < 200:
                    sem_texto += 1; reg["sem_texto"] = True; reg["caracteres"] = len(texto.strip())
                m = MARCA.search(texto)
                if m:
                    suspeitos.append([i.filename, m.group(0)])
            except Exception:
                reg["pdf_ok"] = False; pdf_ruins += 1
        itens.append(reg)
    return {"slug": slug, "lido": True, "crc_ok": ruim is None, "arquivos": len(itens), "paginas_pdf": pag_total,
            "pdf_com_erro": pdf_ruins, "pdf_sem_texto": sem_texto, "marcadores_suspeitos": suspeitos[:5], "itens": itens}

if __name__ == '__main__':
    r = inventariar(sys.argv[1], sys.argv[2])
    out = sys.argv[3] if len(sys.argv) > 3 else None
    (open(out, 'w') if out else sys.stdout).write(json.dumps(r, ensure_ascii=False, indent=1))
