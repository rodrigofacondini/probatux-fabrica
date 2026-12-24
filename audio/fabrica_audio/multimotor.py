"""Arquitetura multimotor: perfis por linha de produção, homologação por finalidade e controle de franquia.
Regra central: só roda motor HOMOLOGADO para a linha; sem motor disponível, o job fica em fila (nunca publica qualidade inferior).
Franquia: o consumo é gravado ANTES de chamar o motor e o motor é pulado quando o limite interno (margem sobre a franquia oficial) seria ultrapassado."""
import json, os, sqlite3, time

LINHAS = ["em5min", "aulas", "bizu", "noticias", "radar", "marketing", "leitura"]
CRITERIO = {"em5min": "naturalidade e diálogo", "aulas": "didática e conforto auditivo", "bizu": "dinamismo e objetividade",
            "noticias": "credibilidade jornalística", "radar": "precisão e clareza informacional",
            "marketing": "expressividade", "leitura": "escala e inteligibilidade"}

class Franquias:
    """Ledger SQLite de consumo por motor e período. limite_interno = franquia_oficial * margem (padrão 80%)."""
    def __init__(self, caminho, config):
        self.cfg = config
        self.db = sqlite3.connect(caminho)
        self.db.execute("create table if not exists uso(motor text, periodo text, unidade text, qtd real, primary key(motor, periodo, unidade))")
    @staticmethod
    def periodo(escala="mes"):
        return time.strftime("%Y-%m") if escala == "mes" else time.strftime("%Y-%m-%d")
    def usado(self, motor):
        c = self.cfg[motor]
        r = self.db.execute("select qtd from uso where motor=? and periodo=? and unidade=?", (motor, self.periodo(c.get("periodo", "mes")), c["unidade"])).fetchone()
        return r[0] if r else 0.0
    def limite(self, motor):
        c = self.cfg[motor]
        return c["franquia"] * c.get("margem", 0.8) if c.get("franquia") is not None else float("inf")
    def cabe(self, motor, qtd):
        return self.usado(motor) + qtd <= self.limite(motor)
    def registrar(self, motor, qtd):
        c = self.cfg[motor]
        per = self.periodo(c.get("periodo", "mes"))
        self.db.execute("insert into uso values(?,?,?,?) on conflict(motor,periodo,unidade) do update set qtd=qtd+excluded.qtd", (motor, per, c["unidade"], qtd))
        self.db.commit()
    def estado(self):
        return {m: {"usado": self.usado(m), "limite_interno": self.limite(m), "unidade": c["unidade"]} for m, c in self.cfg.items()}

def custo_unidades(motor_cfg, texto, duracao_est_s=None):
    if motor_cfg["unidade"] == "caracteres":
        return len(texto)
    if motor_cfg["unidade"] == "segundos":
        return duracao_est_s or len(texto) / 15.0   # ~15 caracteres/s de fala
    return 1.0   # 'chamadas'

def escolher(linha, perfis, homologacao, franquias, texto, disponiveis=None):
    """Retorna (motor, voz_cfg) ou None. Ordem: principal, secundário, contingência; todos precisam estar HOMOLOGADOS para a linha."""
    for papel in ("principal", "secundario", "contingencia"):
        m = perfis.get(linha, {}).get(papel)
        if not m:
            continue
        if not homologacao.get(m, {}).get(linha, {}).get("homologado"):
            continue
        if disponiveis is not None and m not in disponiveis:
            continue
        if not franquias.cabe(m, custo_unidades(franquias.cfg[m], texto)):
            continue
        return m, papel
    return None


class Guardado:
    """Envolve um motor com o controle de franquia: registra o consumo ANTES da chamada e recusa quando o limite interno seria ultrapassado."""
    def __init__(self, motor, franquias, chave_cfg):
        self.m, self.f, self.k = motor, franquias, chave_cfg
        self.nome = getattr(motor, "nome", chave_cfg)
    def sintetizar(self, texto, voz, saida_wav):
        q = custo_unidades(self.f.cfg[self.k], texto)
        if not self.f.cabe(self.k, q):
            raise LimiteInterno(f"{self.k}: usado {self.f.usado(self.k):.0f} + {q:.0f} passaria do limite interno {self.f.limite(self.k):.0f}")
        self.f.registrar(self.k, q)
        return self.m.sintetizar(texto, voz, saida_wav)

class LimiteInterno(RuntimeError):
    pass
