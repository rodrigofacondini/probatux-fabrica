#!/usr/bin/env python3
"""Inventário somente-leitura de um ZIP de kit (não extrai para o repositório, não altera o ZIP).
Uso: python3 -I scripts/inventariar-zip.py <slug> <arquivo.zip> [saida.json]
Saída: nomes, tamanhos, CRC e, para PDF, número de páginas e se abre. Nenhum conteúdo é gravado."""
import sys, json, zipfile, io
try:
    from pypdf import PdfReader
except Exception:
    PdfReader = None

def inventariar(slug, caminho):
    z = zipfile.ZipFile(caminho)
    ruim = z.testzip()  # CRC de todos os membros
    itens, pag_total, pdf_ruins = [], 0, 0
    for i in z.infolist():
        if i.is_dir():
            continue
        reg = {"caminho": i.filename, "bytes": i.file_size, "crc32": format(i.CRC, '08x')}
        if i.filename.lower().endswith('.pdf') and PdfReader:
            try:
                n = len(PdfReader(io.BytesIO(z.read(i))).pages)
                reg["paginas"] = n; pag_total += n
            except Exception:
                reg["pdf_ok"] = False; pdf_ruins += 1
        itens.append(reg)
    return {"slug": slug, "lido": True, "crc_ok": ruim is None, "arquivos": len(itens), "paginas_pdf": pag_total,
            "pdf_com_erro": pdf_ruins, "itens": itens}

if __name__ == '__main__':
    r = inventariar(sys.argv[1], sys.argv[2])
    out = sys.argv[3] if len(sys.argv) > 3 else None
    (open(out, 'w') if out else sys.stdout).write(json.dumps(r, ensure_ascii=False, indent=1))
