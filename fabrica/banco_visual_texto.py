"""Funções de texto compartilhadas pelo Banco Visual (sem acento, chaves, slugs, listas)."""
import re, unicodedata


def sem_acento(t):
    return "".join(c for c in unicodedata.normalize("NFD", str(t or "")) if unicodedata.category(c) != "Mn")


def chave(t):
    return re.sub(r"[^a-z0-9_]+", "_", sem_acento(t).lower()).strip("_")


def slug(t):
    return re.sub(r"[^a-z0-9]+", "-", sem_acento(t).lower()).strip("-")


def lista(v):
    if isinstance(v, (list, tuple)): itens = v
    else: itens = re.split(r"[;|,\n]", str(v or ""))
    vistos, out = set(), []
    for i in itens:
        i = re.sub(r"\s+", " ", str(i if i is not None else "")).strip()
        if i and i.lower() != "none" and slug(i) not in vistos: vistos.add(slug(i)); out.append(i)
    return out
