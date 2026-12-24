"""Integração PND -> Fábrica de Áudio ("ouvir a notícia" / "ouvir o resumo").
O PND é dono do conteúdo editorial; aqui só se LÊ o noticias.json (contrato noticia-diaria 2.2.0) e se gera pedido de áudio.
Nunca se escreve segundo texto: a narração usa exatamente o texto aprovado. Respeita publicavel, quarentena e retificação.
ATENÇÃO: os nomes dos campos de texto não puderam ser conferidos com dados reais (o noticias.json de 24/12 estava vazio);
as chaves aceitas estão em CAMPOS_TEXTO e devem ser confirmadas com o PND."""
import hashlib, json

CAMPOS_TEXTO = ("texto", "corpo", "texto_completo", "conteudo")
CAMPOS_RESUMO = ("resumo", "lide", "subtitulo")

def _primeiro(item, chaves):
    for k in chaves:
        v = item.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip()
        if isinstance(v, list) and v and all(isinstance(p, str) for p in v):
            return "\n\n".join(v)
    return None

def hash_conteudo(item):
    base = {k: item.get(k) for k in ("id", "titulo", "subtitulo")}
    base["texto"] = _primeiro(item, CAMPOS_TEXTO)
    base["retif"] = [str(r) for r in (item.get("atualizacao", {}) or {}).get("retificacoes", []) or []]
    return hashlib.sha256(json.dumps(base, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]

def pedido_de_item(item, modo="ouvir_noticia", previa=False, versao_contrato="noticia-diaria 2.2.0"):
    """Retorna (pedido, motivo_recusa). modo: ouvir_noticia (texto integral) | ouvir_resumo.
    previa=True aceita item não publicável, mas o pedido sai marcado 'teste_interno_nao_publicar'."""
    if not item.get("publicavel") and not previa:
        return None, "item não publicável (aguarda autorização do PND)"
    campos = CAMPOS_TEXTO if modo == "ouvir_noticia" else CAMPOS_RESUMO + CAMPOS_TEXTO
    corpo = _primeiro(item, campos)
    if not corpo:
        return None, "sem texto aprovado nos campos conhecidos; confirmar nome do campo com o PND"
    titulo = item.get("titulo") or ""
    avisos = item.get("avisos_ao_leitor") or []
    partes = [titulo + "."] if titulo else []
    partes.append(corpo)
    if avisos:
        partes.append("Aviso ao leitor: " + " ".join(avisos if isinstance(avisos, list) else [str(avisos)]))
    cat = (item.get("categoria_portal") or {}).get("rotulo") or "Notícias"
    fontes = item.get("fontes") or []
    return ({
        "versao_contrato": "audio-pedido-1.0", "departamento": "PND", "modalidade": modo, "linha": "Probatux Notícias",
        "disciplina": cat, "assunto": titulo[:120] or str(item.get("id")),
        "origem_dados": f"{versao_contrato} #{item.get('id')} h={hash_conteudo(item)}",
        "autorizacao": "teste_interno_nao_publicar" if (previa or not item.get("publicavel")) else "aprovado_automatico",
        "roteiro": [{"locutor": "A", "texto": "\n\n".join(partes)}],
        "fonte": json.dumps({"fontes": fontes, "atualizado": item.get("atualizado") or item.get("data")}, ensure_ascii=False),
        "regras": {"nao_inventar_dados": True, "distinguir_confirmado_estimado_nao_divulgado": True, "respeitar_quarentena_e_retificacao": True},
    }, None)

def sincronizar(noticias_json, fila, motor, modo="ouvir_noticia", previa=False):
    """Enfileira um job por item. Idempotente: item inalterado não gera job novo; retificação muda o hash e gera nova versão.
    Itens em quarentena não aparecem em noticias.json do portal e, portanto, nunca chegam aqui."""
    itens = noticias_json.get("itens", noticias_json) if isinstance(noticias_json, dict) else noticias_json
    res = {"enfileirados": 0, "ja_existentes": 0, "recusados": []}
    for it in itens:
        ped, why = pedido_de_item(it, modo, previa)
        if not ped:
            res["recusados"].append({"id": it.get("id"), "motivo": why}); continue
        _, novo = fila.enfileirar(ped, motor)
        res["enfileirados" if novo else "ja_existentes"] += 1
    return res
