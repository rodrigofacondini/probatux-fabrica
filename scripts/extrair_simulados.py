#!/usr/bin/env python3
"""Extrai simulados (caderno + gabarito comentado) dos PDFs dos ZIPs de kit, sem criar questões novas.
Ordem PA-DG-ENG-CATALOGO-015. O ZIP é lido no disco temporário do executor e descartado; nada é gravado no repositório.
Uso: GOOGLE_ACCESS_TOKEN=... python3 scripts/extrair_simulados.py "slug:fileId" saida.json
Repositório público: o log mostra só contagens; o conteúdo sai cifrado pelo workflow."""
import json, os, re, subprocess, sys, tempfile, unicodedata, zipfile, urllib.request, urllib.error

def pdf_texto(caminho):
    r = subprocess.run(['pdftotext', '-layout', caminho, '-'], capture_output=True, timeout=120)
    return r.stdout.decode('utf-8', 'replace')

RUIDO = re.compile(r'^\s*(PROBATUX ACADEMY\b.*|Material preparat[óo]rio independente.*|Os materiais da Probatux.*|aperfei[çc]oados\..*|equipe pelos canais.*|experi[êe]ncia de aprendizagem.*|\d{1,3}\s*)$')
def limpar_linhas(txt):
    out = []
    for l in txt.replace('\f', '\n').split('\n'):
        if RUIDO.match(l): continue
        out.append(l.rstrip())
    return out

ALT = re.compile(r'^\s*\(?([A-E])\)\s+(\S.*)$')
QCAB = re.compile(r'^\s*QUEST[ÃA]O\s+(\d{1,3})\s*$', re.I)
TB = re.compile(r'^\s*TEXTO[\s-]*BASE\b.*?(?:QUEST[ÕO]ES|QUEST[ÃA]O)\s+(\d+)\s*(?:A|a|–|-|AO?)\s*(\d+)', re.I)
FIM = re.compile(r'^\s*(Folha de respostas|FOLHA DE RESPOSTAS|GABARITO)\s*$')

def parse_caderno(txt):
    L = limpar_linhas(txt)
    itens, textos = [], []; tb = None; q = None; modo = None; ini = False
    def fechar():
        nonlocal q
        if q: itens.append(q); q = None
    for bruto in L:
        l = bruto.strip()
        if FIM.match(l) and (itens or q): break
        m = TB.match(l)
        if m:
            fechar(); tb = {'de': int(m.group(1)), 'ate': int(m.group(2)), 'linhas': []}; textos.append(tb); modo = 'tb'; ini = True; continue
        m = QCAB.match(l)
        if m:
            fechar(); q = {'n': int(m.group(1)), 'enun': [], 'alts': []}; modo = 'enun'; ini = True; continue
        if not ini: continue
        if modo == 'tb':
            if l: tb['linhas'].append(l)
            continue
        if not q: continue
        m = ALT.match(bruto)
        if m:
            q['alts'].append({'letra': m.group(1), 'texto': m.group(2).strip()}); modo = 'alt'; continue
        if not l: continue
        if modo == 'alt' and q['alts']: q['alts'][-1]['texto'] += ' ' + l
        else: q['enun'].append(l)
    fechar()
    for it in itens:
        it['tb'] = next((i for i, t in enumerate(textos) if t['de'] <= it['n'] <= t['ate']), None)
    return itens, textos

GAB_TAB = re.compile(r'Quest[ãa]o\s+(\d{1,3})\s+Gabarito:\s*(?:letra\s+)?([A-E]|Certo|Errado|C|E)\b', re.I)
COM = re.compile(r'^\s*QUEST[ÃA]O\s+(\d{1,3})\s*[—–-]\s*([A-E]|Certo|Errado|C|E)\s*$', re.I)
def parse_gabarito(txt):
    L = limpar_linhas(txt); tabela = {}; com = {}; resp = {}
    for l in L:
        for m in GAB_TAB.finditer(l): tabela[int(m.group(1))] = m.group(2).upper()[0]
    atual = None
    for l in L:
        m = COM.match(l)
        if m: atual = int(m.group(1)); resp[atual] = m.group(2).upper()[0]; com[atual] = []; continue
        if atual is not None and l.strip(): com[atual].append(l.strip())
    comentarios = {n: re.sub(r'\s+', ' ', ' '.join(v)).strip() for n, v in com.items()}
    return tabela, resp, comentarios

def chave_sim(nome):
    s = unicodedata.normalize('NFKD', nome).encode('ascii', 'ignore').decode().lower()
    m = re.search(r'simulado\s*0*(\d+)', s)
    if not m: return None
    tipo = 'g' if 'gabarito' in s else ('c' if ('caderno' in s or 'questoes' in s) else None)
    return (int(m.group(1)), tipo) if tipo else None

def extrair(slug, zip_path):
    z = zipfile.ZipFile(zip_path); pares = {}
    with tempfile.TemporaryDirectory() as d:
        for i in z.infolist():
            if i.is_dir() or not i.filename.lower().endswith('.pdf'): continue
            base = i.filename.split('/')[-1]
            if 'imulado' not in i.filename and 'IMULADO' not in i.filename: continue
            k = chave_sim(base)
            if not k: continue
            p = os.path.join(d, 'x.pdf'); open(p, 'wb').write(z.read(i))
            pares.setdefault(k[0], {})[k[1]] = pdf_texto(p)
    sims = []
    for n in sorted(pares):
        p = pares[n]; prob = []
        if 'c' not in p: prob.append('sem_caderno')
        if 'g' not in p: prob.append('sem_gabarito')
        itens, textos = parse_caderno(p['c']) if 'c' in p else ([], [])
        tabela, resp, coment = parse_gabarito(p['g']) if 'g' in p else ({}, {}, {})
        nums = [it['n'] for it in itens]
        if nums != list(range(1, len(nums) + 1)): prob.append('numeracao_irregular')
        ce = 0
        out = []
        for it in itens:
            g = tabela.get(it['n']) or resp.get(it['n'])
            if tabela.get(it['n']) and resp.get(it['n']) and tabela[it['n']] != resp[it['n']]: prob.append(f"gabarito_divergente_{it['n']}")
            if len(it['alts']) < 2: prob.append(f"sem_alternativas_{it['n']}")
            elif not g: prob.append(f"sem_gabarito_{it['n']}")
            elif g not in [a['letra'] for a in it['alts']]: prob.append(f"gabarito_fora_{it['n']}")
            out.append({'n': it['n'], 'enunciado': ' '.join(it['enun']), 'alternativas': it['alts'], 'gabarito': g,
                        'comentario': coment.get(it['n'], ''), 'texto_base': it['tb']})
        sims.append({'numero': n, 'itens': out, 'textos': [{'de': t['de'], 'ate': t['ate'], 'linhas': t['linhas']} for t in textos],
                     'problemas': sorted(set(prob))[:40], 'comentarios': len(coment)})
    return {'slug': slug, 'simulados': sims}

def baixar(file_id, destino, token):
    req = urllib.request.Request(f'https://www.googleapis.com/drive/v3/files/{file_id}?alt=media&supportsAllDrives=true', headers={'Authorization': 'Bearer ' + token})
    with urllib.request.urlopen(req, timeout=300) as r, open(destino, 'wb') as f:
        while True:
            b = r.read(1 << 20)
            if not b: break
            f.write(b)

def main():
    pares = [p.split(':', 1) for p in sys.argv[1].split(',') if ':' in p]
    token = os.environ['GOOGLE_ACCESS_TOKEN']; saida = {}
    for slug, fid in pares:
        with tempfile.TemporaryDirectory() as d:
            z = os.path.join(d, 'k.zip')
            try:
                baixar(fid, z, token); saida[slug] = extrair(slug, z)
            except urllib.error.HTTPError as e:
                saida[slug] = {'slug': slug, 'erro': f'http_{e.code}', 'simulados': []}
    json.dump(saida, open(sys.argv[2], 'w'), ensure_ascii=False)
    for s, v in saida.items():
        sims = v['simulados']; q = sum(len(x['itens']) for x in sims); com = sum(1 for x in sims if x['problemas'])
        print(f"::notice title=simulados::kit_lido={'erro' not in v} simulados={len(sims)} questoes={q} com_problema={com}")

if __name__ == '__main__':
    main()
