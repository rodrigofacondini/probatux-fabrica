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

GAB_TAB = re.compile(r'Quest[ãa]o\s+(\d{1,3})\s*(?:[—–-]\s*)?Gabarito:\s*(?:letra\s+)?([A-E]|Certo|Errado|C|E)\b', re.I)
COM = re.compile(r'^\s*QUEST[ÃA]O\s+(\d{1,3})\s*[—–-]\s*([A-E]|Certo|Errado|C|E)\s*$', re.I)
RESP = re.compile(r'^\s*Resposta\s+[àa]\s+quest[ãa]o\s+(\d{1,3})\s*$', re.I)
GLIN = re.compile(r'^\s*Gabarito:\s*(?:letra\s+)?([A-E]|Certo|Errado)\b\.?\s*$', re.I)
def parse_gabarito(txt):
    L = limpar_linhas(txt); tabela = {}; com = {}; resp = {}
    for l in L:
        for m in GAB_TAB.finditer(l): tabela[int(m.group(1))] = m.group(2).upper()[0]
    atual = None
    for l in L:
        m = COM.match(l)
        if m: atual = int(m.group(1)); resp[atual] = m.group(2).upper()[0]; com[atual] = []; continue
        m = RESP.match(l)
        if m: atual = int(m.group(1)); com[atual] = []; continue
        m = GLIN.match(l)
        if m and atual is not None and atual not in resp: resp[atual] = m.group(1).upper()[0]; continue
        if atual is not None and l.strip(): com[atual].append(l.strip())
    comentarios = {n: re.sub(r'\s+', ' ', ' '.join(v)).strip() for n, v in com.items()}
    return tabela, resp, comentarios

def chave_sim(caminho):
    s = unicodedata.normalize('NFKD', caminho).encode('ascii', 'ignore').decode().lower()
    if any(x in s for x in ('discursiva', 'redacao', 'folha', 'revisao')): return None
    ms = list(re.finditer(r'simulado[\s_-]*(?:geral[\s_-]*)?(?:n[o.]?[\s_-]*)?0*(\d+)', s))
    if not ms: return None
    n = int(ms[-1].group(1)); base = s.split('/')[-1]
    if 'gabarito' in base and 'simples' in base: tipo = 's'
    elif 'gabarito' in base: tipo = 'g'
    elif 'caderno' in base or 'questoes' in base: tipo = 'c'
    else: tipo = 'u'
    return (n, tipo)

def extrair(slug, zip_path, faixa=None):
    z = zipfile.ZipFile(zip_path); pares = {}
    with tempfile.TemporaryDirectory() as d:
        for i in z.infolist():
            if i.is_dir() or not i.filename.lower().endswith('.pdf'): continue
            k = chave_sim(i.filename)
            if not k: continue
            p = os.path.join(d, 'x.pdf'); open(p, 'wb').write(z.read(i))
            pares.setdefault(k[0], {})[k[1]] = pdf_texto(p)
    sims = []
    for n in sorted(pares):
        if faixa and not (faixa[0] <= n <= faixa[1]): continue
        p = pares[n]; prob = []
        if 'u' in p: p.setdefault('c', p['u']); p.setdefault('g', p['u'])
        if 'g' not in p and 's' in p: p['g'] = p['s']
        if 'c' not in p: prob.append('sem_caderno')
        if 'g' not in p: prob.append('sem_gabarito')
        itens, textos = parse_caderno(p['c']) if 'c' in p else ([], [])
        tabela, resp, coment = parse_gabarito(p['g']) if 'g' in p else ({}, {}, {})
        if 's' in p:
            for k, v in parse_gabarito(p['s'])[0].items(): tabela.setdefault(k, v)
        nums = [it['n'] for it in itens]
        if nums != list(range(1, len(nums) + 1)): prob.append('numeracao_irregular')
        ce = 0
        out = []
        for it in itens:
            g = tabela.get(it['n']) or resp.get(it['n'])
            if len(it['alts']) == 0 and g in ('C', 'E'): it['alts'] = [{'letra': 'C', 'texto': 'Certo'}, {'letra': 'E', 'texto': 'Errado'}]
            if tabela.get(it['n']) and resp.get(it['n']) and tabela[it['n']] != resp[it['n']]: prob.append(f"gabarito_divergente_{it['n']}")
            if len(it['alts']) < 2: prob.append(f"sem_alternativas_{it['n']}")
            elif not g: prob.append(f"sem_gabarito_{it['n']}")
            elif g not in [a['letra'] for a in it['alts']]: prob.append(f"gabarito_fora_{it['n']}")
            out.append({'n': it['n'], 'enunciado': ' '.join(it['enun']), 'alternativas': it['alts'], 'gabarito': g,
                        'comentario': coment.get(it['n'], ''), 'texto_base': it['tb']})
        sims.append({'numero': n, 'itens': out, 'textos': [{'de': t['de'], 'ate': t['ate'], 'linhas': t['linhas']} for t in textos],
                     'problemas': sorted(set(prob))[:40], 'comentarios': len(coment)})
    return {'slug': slug, 'simulados': sims}

def diagnostico(slug, zip_path):
    """Amostra do texto dos PDFs candidatos (para ajustar o extrator); sai cifrada, nunca em log."""
    z = zipfile.ZipFile(zip_path); out = []
    with tempfile.TemporaryDirectory() as d:
        for i in z.infolist():
            if i.is_dir() or not i.filename.lower().endswith('.pdf'): continue
            if not re.search(r'prova|simul|gabar|chave|coment|resol', i.filename, re.I): continue
            p = os.path.join(d, 'x.pdf'); open(p, 'wb').write(z.read(i)); t = pdf_texto(p)
            m = re.search(r'gabarito', t, re.I)
            out.append({'caminho': i.filename, 'chars': len(t), 'inicio': t[:1800], 'meio': t[len(t)//2:len(t)//2+1200], 'gabarito': t[m.start():m.start()+1200] if m else ''})
    return {'slug': slug, 'arquivos': out}

def baixar(file_id, destino, token):
    req = urllib.request.Request(f'https://www.googleapis.com/drive/v3/files/{file_id}?alt=media&supportsAllDrives=true', headers={'Authorization': 'Bearer ' + token})
    with urllib.request.urlopen(req, timeout=300) as r, open(destino, 'wb') as f:
        while True:
            b = r.read(1 << 20)
            if not b: break
            f.write(b)

DIAG = len(sys.argv) > 3 and sys.argv[3] == 'diag'

def main():
    pares = [p.split(':') for p in sys.argv[1].split(',') if ':' in p]
    token = os.environ['GOOGLE_ACCESS_TOKEN']; saida = {}
    for slug, fid, *fx in pares:
        faixa = tuple(int(x) for x in fx[0].split('-')) if fx else None
        with tempfile.TemporaryDirectory() as d:
            z = os.path.join(d, 'k.zip')
            try:
                baixar(fid, z, token); saida[slug] = (diagnostico(slug, z) if DIAG else extrair(slug, z, faixa))
            except urllib.error.HTTPError as e:
                saida[slug] = {'slug': slug, 'erro': f'http_{e.code}', 'simulados': []}
    json.dump(saida, open(sys.argv[2], 'w'), ensure_ascii=False)
    if DIAG: return
    lin = []
    for s, v in saida.items():
        sims = v['simulados']; q = sum(len(x['itens']) for x in sims); com = sum(1 for x in sims if x['problemas'])
        lin.append(f"{s}={'ok' if 'erro' not in v else v['erro']}/s{len(sims)}/q{q}/p{com}")
    print('::notice title=simulados::' + ' '.join(lin))

if __name__ == '__main__':
    main()
