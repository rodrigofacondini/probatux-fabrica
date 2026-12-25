#!/usr/bin/env python3
"""CMS Probatux — motor de publicação (v0.1, homologação).
Entrada (espelho local das pastas do Drive):  entrada/<categoria>/<id>.cms.json  + mídias na mesma pasta.
Saída (o que o Pages/R2 serve, sem novo deploy):  publico/{catalogo,feed,data,m}/…   Privado/quarentena ficam FORA de publico/.
Idempotente: mesma entrada = mesmo resultado; versão nova do mesmo id substitui (sem duplicar); reverter(id) volta à versão anterior."""
import json, os, re, hashlib, shutil, datetime, sys, unicodedata
from urllib.parse import urlparse

AQUI = os.path.dirname(os.path.abspath(__file__))
def agora(): return datetime.datetime.now(datetime.timezone.utc)
def iso(d): return d.strftime('%Y-%m-%dT%H:%M:%SZ')
def sha(b): return hashlib.sha256(b).hexdigest()
def slug(t): return re.sub(r'[^a-z0-9]+','-',unicodedata.normalize('NFKD',t.lower()).encode('ascii','ignore').decode()).strip('-')
def jload(p, d=None):
    try: return json.load(open(p, encoding='utf-8'))
    except FileNotFoundError: return d
def jsave(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'; json.dump(o, open(tmp,'w',encoding='utf-8'), ensure_ascii=False, indent=1, sort_keys=True); os.replace(tmp, p)

ID_RX = re.compile(r'^[a-z0-9][a-z0-9-]{2,79}$')

class CMS:
    def __init__(self, entrada, saida, politica=None, agora_fn=agora, base_url=''):
        self.entrada, self.saida = entrada, saida; self.base_url = base_url.rstrip('/')
        self.pol = jload(politica or os.path.join(AQUI,'politica.json'))
        self.agora = agora_fn
        self.pub = os.path.join(saida,'publico'); self.priv = os.path.join(saida,'privado'); self.quar = os.path.join(saida,'quarentena'); self.est = os.path.join(saida,'estado')
        self.ledger = jload(os.path.join(self.est,'ledger.json'), {})
    # ---------- varredura
    def varrer(self):
        achados = []
        for cat in sorted(os.listdir(self.entrada)) if os.path.isdir(self.entrada) else []:
            d = os.path.join(self.entrada, cat)
            if not os.path.isdir(d): continue
            for f in sorted(os.listdir(d)):
                if f.endswith('.cms.json'): achados.append((cat, os.path.join(d,f)))
        return achados
    # ---------- validação
    def validar(self, cat_pasta, caminho):
        erros, avisos = [], []
        try: c = json.load(open(caminho, encoding='utf-8'))
        except Exception as e: return None, ['json inválido: %s' % e], []
        cat = c.get('categoria'); regra = self.pol['categorias'].get(cat)
        if cat != cat_pasta: erros.append('categoria "%s" não confere com a pasta "%s"' % (cat, cat_pasta))
        if not regra: erros.append('categoria desconhecida: %s' % cat); return c, erros, avisos
        if c.get('cms') != '1.0': erros.append('campo cms deve ser "1.0"')
        if not ID_RX.match(str(c.get('id',''))): erros.append('id inválido (a-z, 0-9, hífen; 3-80)')
        if not str(c.get('titulo','')).strip(): erros.append('titulo ausente')
        if len(str(c.get('descricao',''))) < 10: erros.append('descricao ausente ou curta')
        if c.get('estado') not in self.pol['estados']: erros.append('estado inválido: %s' % c.get('estado'))
        a = c.get('autorizacao') or {}
        if not isinstance(a.get('publicavel'), bool): erros.append('autorizacao.publicavel deve ser true/false')
        base = os.path.dirname(caminho)
        for tipo, nome in (c.get('midia') or {}).items():
            if tipo not in self.pol['midia']['tipos_permitidos']: erros.append('tipo de mídia desconhecido: %s' % tipo); continue
            if tipo not in regra.get('midia', []): erros.append('mídia "%s" não é aceita na categoria %s' % (tipo, cat)); continue
            p = os.path.join(base, nome)
            if os.path.basename(nome) != nome: erros.append('mídia deve estar na mesma pasta: %s' % nome); continue
            if not os.path.isfile(p): erros.append('arquivo de mídia ausente: %s' % nome); continue
            ext = nome.rsplit('.',1)[-1].lower()
            if ext not in self.pol['midia']['tipos_permitidos'][tipo]: erros.append('extensão .%s não permitida em %s' % (ext, tipo))
            if os.path.getsize(p) > self.pol['midia']['max_bytes'][tipo]: erros.append('arquivo grande demais: %s' % nome)
            if os.path.getsize(p) == 0: erros.append('arquivo vazio: %s' % nome)
        for req in regra.get('exige', []):
            if req not in (c.get('midia') or {}): erros.append('mídia obrigatória ausente: %s' % req)
        if cat == 'preparatorio': erros += self._valida_preparatorio(c)
        return c, erros, avisos
    def _valida_preparatorio(self, c):
        e = []; d = c.get('dados') or {}
        for k in ['concurso','preco_centavos','estado_disponibilidade']:
            if k not in d: e.append('preparatorio: dados.%s ausente' % k)
        if d.get('estado_disponibilidade') == 'a_venda':
            ck = d.get('checkout_url',''); h = urlparse(ck).hostname if ck else None
            if not ck or urlparse(ck).scheme != 'https' or h not in self.pol['comercial']['checkout_hosts_permitidos']: e.append('à venda exige checkout https em host permitido')
            ok = {p for v in self.pol['comercial']['precos_aprovados_centavos'].values() for p in v}
            if d.get('preco_centavos') not in ok: e.append('preço não consta entre os aprovados')
            if not d.get('condicoes'): e.append('à venda exige dados.condicoes')
            if not (c.get('autorizacao') or {}).get('aprovado_por'): e.append('à venda exige autorizacao.aprovado_por')
        elif d.get('estado_disponibilidade') in ('teste','em_breve'):
            if d.get('checkout_url'): e.append('em teste/em breve não pode ter checkout')
        else: e.append('estado_disponibilidade inválido')
        return e
    # ---------- decisão de publicação
    def decidir(self, c):
        a = c.get('autorizacao') or {}; regra = self.pol['categorias'][c['categoria']]; est = c['estado']
        if est in ('arquivado',): return 'arquivar', 'arquivado'
        if est == 'em_quarentena': return 'quarentena', 'marcado em quarentena'
        if est not in self.pol['estados_publicaveis']: return 'aguardar', 'estado %s não é publicável' % est
        if a.get('publicavel') is not True: return 'aguardar', 'autorizacao.publicavel não é true'
        if a.get('fluxo') not in regra['fluxos_autorizados']: return 'quarentena', 'fluxo "%s" não autorizado para %s' % (a.get('fluxo'), c['categoria'])
        if est == 'programado':
            q = a.get('programado_para')
            if not q or q > iso(self.agora()): return 'aguardar', 'programado para %s' % q
        if c['categoria'] == 'noticia' and (c.get('dados') or {}).get('pnd_etapa') == 'silenciosa': return 'quarentena', 'PND em etapa silenciosa'
        return 'publicar', 'ok'
    # ---------- processamento
    def _copia_midia(self, base, nome, privado):
        b = open(os.path.join(base, nome),'rb').read(); h = sha(b)[:12]
        rel = 'm/%s-%s' % (h, slug(nome.rsplit('.',1)[0]) + '.' + nome.rsplit('.',1)[-1].lower())
        dest = os.path.join(self.priv if privado else self.pub, rel)
        if not os.path.exists(dest): os.makedirs(os.path.dirname(dest), exist_ok=True); open(dest,'wb').write(b)
        return rel, sha(b), len(b)
    def processar(self):
        rel = {'publicado':[], 'inalterado':[], 'aguardando':[], 'quarentena':[], 'arquivado':[], 'erros':[]}
        vistos = {}; hist = []
        for cat, caminho in self.varrer():
            c, erros, _ = self.validar(cat, caminho)
            raw = open(caminho,'rb').read()
            if erros:
                rel['erros'].append({'arquivo': os.path.relpath(caminho, self.entrada), 'erros': erros}); self._quarentena(caminho, erros); continue
            idc = c['id']
            chave = (cat, idc)
            if chave in vistos: rel['erros'].append({'arquivo': os.path.relpath(caminho, self.entrada), 'erros': ['id duplicado na entrada']}); continue
            vistos[chave] = 1
            tslug = (cat, slug(c['titulo']))
            dup = [k for k, v in self.ledger.items() if v.get('titulo_slug') == tslug[1] and v['categoria'] == cat and k != '%s/%s' % chave]
            base = os.path.dirname(caminho)
            midias = {t: n for t, n in (c.get('midia') or {}).items()}
            hmid = {t: sha(open(os.path.join(base,n),'rb').read()) for t, n in midias.items()}
            h = sha(raw + json.dumps(hmid, sort_keys=True).encode() + self.base_url.encode())
            acao, motivo = self.decidir(c)
            if dup and acao == 'publicar': acao, motivo = 'quarentena', 'título duplicado de %s' % dup[0]
            k = '%s/%s' % chave; ant = self.ledger.get(k)
            if ant and ant['hash'] == h and ant['acao'] == acao:
                rel['inalterado'].append(k); continue
            versao = (ant['versao'] + 1) if ant else 1
            reg = {'categoria': cat, 'hash': h, 'acao': acao, 'motivo': motivo, 'versao': versao, 'titulo_slug': tslug[1], 'estado_origem': c['estado'], 'atualizado_em': iso(self.agora())}
            if acao == 'publicar':
                privado = self.pol['categorias'][cat].get('privado') or any((c.get('dados') or {}).get('acesso_' + t) == 'pago' for t in midias) or (c.get('dados') or {}).get('acesso') == 'pago'
                urls = {}
                for t, n in midias.items():
                    r, sh, tam = self._copia_midia(base, n, privado); urls[t] = {'url': (self.base_url + '/' + r) if not privado else None, 'privado': privado, 'sha256': sh, 'bytes': tam, 'rel': r}
                reg['item'] = self._item(c, urls, versao); reg['privado'] = bool(privado)
                if ant and ant.get('item'): self._salva_versao(k, ant)
                rel['publicado'].append(k)
            elif acao == 'quarentena': rel['quarentena'].append({'id': k, 'motivo': motivo}); self._quarentena(caminho, [motivo])
            elif acao == 'arquivar': rel['arquivado'].append(k)
            else: rel['aguardando'].append({'id': k, 'motivo': motivo})
            if acao != 'publicar' and ant and ant.get('item') and acao in ('arquivar','quarentena'):
                self._salva_versao(k, ant)  # retirada preserva histórico
            self.ledger[k] = reg
            hist.append({'quando': reg['atualizado_em'], 'id': k, 'acao': acao, 'versao': versao, 'motivo': motivo})
        self._gravar(); self._historico(hist)
        rel['gerado_em'] = iso(self.agora()); jsave(os.path.join(self.est,'ultimo-relatorio.json'), rel)
        return rel
    def _item(self, c, urls, versao):
        it = {'id': c['id'], 'categoria': c['categoria'], 'titulo': c['titulo'], 'descricao': c['descricao'], 'versao': versao, 'publicado_em': (c.get('autorizacao') or {}).get('publicado_em') or iso(self.agora()),
              'midia': {t: {k: v for k, v in m.items() if k != 'rel'} for t, m in urls.items()}, 'dados': c.get('dados') or {}}
        return it
    def _salva_versao(self, k, reg):
        p = os.path.join(self.est, 'versoes', k.replace('/','__'), '%04d.json' % reg['versao']); jsave(p, reg)
    def _quarentena(self, caminho, motivos):
        d = os.path.join(self.quar, os.path.basename(os.path.dirname(caminho))); os.makedirs(d, exist_ok=True)
        jsave(os.path.join(d, os.path.basename(caminho) + '.motivo.json'), {'arquivo': os.path.basename(caminho), 'motivos': motivos, 'quando': iso(self.agora())})
    def _historico(self, hist):
        if not hist: return
        os.makedirs(self.est, exist_ok=True)
        with open(os.path.join(self.est,'historico.jsonl'),'a',encoding='utf-8') as f:
            for h in hist: f.write(json.dumps(h, ensure_ascii=False) + '\n')
    # ---------- catálogos (reconstruídos do ledger: determinístico)
    def _gravar(self):
        por = {}
        for k, r in sorted(self.ledger.items()):
            if r['acao'] == 'publicar' and r.get('item') and not r.get('privado'): por.setdefault(r['categoria'], []).append(r['item'])
        priv = {}
        for k, r in sorted(self.ledger.items()):
            if r['acao'] == 'publicar' and r.get('item') and r.get('privado'): priv.setdefault(r['categoria'], []).append(r['item'])
        idx = {'versao_contrato': 'cms-indice 1.0', 'gerado_em': iso(self.agora()), 'categorias': {}}
        cats = set(self.pol['categorias']) 
        for cat in sorted(cats):
            regra = self.pol['categorias'][cat]; itens = por.get(cat, [])
            if regra.get('privado'): jsave(os.path.join(self.priv, regra['destino'].split('/',1)[1]), {'versao_contrato':'cms-catalogo 1.0','itens': priv.get(cat, []) + itens}); continue
            if not itens and cat not in ('podcast','noticia') and not any(r['categoria'] == cat for r in self.ledger.values()): continue   # categoria que já teve item grava catálogo vazio (retirada tem de apagar da vitrine)
            dest = os.path.join(self.pub, regra['destino'])
            ad = regra.get('adaptador')
            if ad == 'podcast': obj = {'versao': 'podcast 0.1', 'itens': [self._pod(i) for i in itens]}
            elif ad == 'noticia-diaria': obj = {'versao_contrato': 'noticia-diaria 2.1.0', 'itens': [self._noticia(i) for i in itens]}
            else: obj = {'versao_contrato': 'cms-catalogo 1.0', 'categoria': cat, 'itens': itens}
            jsave(dest, obj); idx['categorias'][cat] = {'arquivo': '/' + regra['destino'], 'total': len(itens)}
        idx['gerado_em'] = max([r['atualizado_em'] for r in self.ledger.values()] or [iso(self.agora())])   # determinístico: sem mudança, o arquivo não muda (poupa operações do R2)
        jsave(os.path.join(self.pub, 'catalogo', 'indice.json'), idx)
        jsave(os.path.join(self.est, 'ledger.json'), self.ledger)
    @staticmethod
    def _pod(i):
        d, m = i['dados'], i['midia']
        return {'id': i['id'], 'materia': d.get('materia'), 'titulo': i['titulo'], 'arquivo_audio_url': (m.get('audio') or {}).get('url'), 'duracao_s': d.get('duracao_s'), 'resumo': i['descricao'], 'transcricao_url': (m.get('transcricao') or {}).get('url'), 'capa_url': (m.get('capa') or {}).get('url'), 'acesso': d.get('acesso','livre'), 'publicado': True}
    @staticmethod
    def _noticia(i):
        d = i['dados']; f = d.get('fonte') or {}
        return {'versao_contrato': 'noticia-diaria 2.1.0', 'id': i['id'], 'titulo': i['titulo'], 'descricao': i['descricao'], 'resumo_markdown': d.get('resumo_markdown', i['descricao']), 'categoria': d.get('categoria_noticia','concursos_publicos'), 'disciplinas': d.get('disciplinas', []), 'nivel_confirmacao': d.get('nivel_confirmacao','confirmado'), 'fontes': [f] if f else [], 'fonte': f, 'datas': {'ultima_publicacao_fonte': d.get('data_fonte'), 'gerado': i['publicado_em']}, 'atualizacao': {'versao': i['versao'], 'historico': [], 'retificacoes': d.get('retificacoes', [])}, 'vinculos_educacionais': {'disciplinas': d.get('disciplinas', [])}, 'publicavel': True, 'imagem': ({'url': i['midia']['capa']['url'], 'alt': d.get('imagem_alt', i['titulo'])} if i['midia'].get('capa') else None)}
    # ---------- reversão
    def reverter(self, k):
        pasta = os.path.join(self.est, 'versoes', k.replace('/','__'))
        vs = sorted(os.listdir(pasta)) if os.path.isdir(pasta) else []
        if not vs: raise ValueError('sem versão anterior para %s' % k)
        ult = os.path.join(pasta, vs[-1]); reg = jload(ult); os.remove(ult)
        reg['acao'] = 'publicar'; reg['motivo'] = 'revertido'; reg['atualizado_em'] = iso(self.agora()); reg['hash'] = 'revertido:' + reg['hash']
        self.ledger[k] = reg; self._gravar(); self._historico([{'quando': reg['atualizado_em'], 'id': k, 'acao': 'reverter', 'versao': reg['versao'], 'motivo': 'reversão manual'}])
        return reg
    def monitorar(self):
        def tam(p):
            t = 0
            for r, _, fs in os.walk(p):
                for f in fs: t += os.path.getsize(os.path.join(r, f))
            return t
        gb = tam(self.pub) / 1e9; lim = self.pol['limites_gratuitos']
        return {'publico_bytes': tam(self.pub), 'alerta_armazenamento': gb > lim['r2_gb_armazenamento_alerta'], 'itens': len([1 for r in self.ledger.values() if r['acao']=='publicar']), 'quarentena': len([1 for r in self.ledger.values() if r['acao']=='quarentena'])}

if __name__ == '__main__':
    if len(sys.argv) < 3: print('uso: motor.py <entrada> <saida>'); sys.exit(2)
    r = CMS(sys.argv[1], sys.argv[2], base_url=(sys.argv[3] if len(sys.argv) > 3 else '')).processar(); print(json.dumps({k: (len(v) if isinstance(v, list) else v) for k, v in r.items()}, ensure_ascii=False))
