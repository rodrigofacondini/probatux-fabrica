"""Fila persistente (SQLite) com idempotência, retentativas, recuperação de travados e interruptor geral."""
import sqlite3, json, hashlib, os, time, datetime

ESTADOS = ("pendente", "em_processamento", "aprovado", "quarentena", "reprovado", "publicado", "substituido", "aguardando_motor")
INTERRUPTOR = "PARAR_AUDIO"

def agora():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")

class Fila:
    def __init__(self, db, pasta_controle=None):
        self.db = sqlite3.connect(db)
        self.db.row_factory = sqlite3.Row
        self.pasta = pasta_controle or os.path.dirname(os.path.abspath(db))
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS jobs(id INTEGER PRIMARY KEY, chave TEXT UNIQUE, linha TEXT, disciplina TEXT, assunto TEXT,
          pedido TEXT, motor TEXT, estado TEXT, tentativas INTEGER DEFAULT 0, erro TEXT, saida TEXT, criado TEXT, atualizado TEXT);
        CREATE TABLE IF NOT EXISTS eventos(id INTEGER PRIMARY KEY, job INTEGER, quando TEXT, evento TEXT, detalhe TEXT);
        """)
    def parado(self):
        return os.path.exists(os.path.join(self.pasta, INTERRUPTOR))
    def _ev(self, job, ev, det=""):
        self.db.execute("INSERT INTO eventos(job,quando,evento,detalhe) VALUES(?,?,?,?)", (job, agora(), ev, det)); self.db.commit()
    def enfileirar(self, pedido, motor):
        """pedido: dict com linha, disciplina, assunto, roteiro (lista de {locutor,texto}) e fonte. Mesmo pedido = mesmo job."""
        chave = hashlib.sha256(json.dumps([pedido, motor], sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        r = self.db.execute("SELECT id FROM jobs WHERE chave=?", (chave,)).fetchone()
        if r: return r["id"], False
        c = self.db.execute("INSERT INTO jobs(chave,linha,disciplina,assunto,pedido,motor,estado,criado,atualizado) VALUES(?,?,?,?,?,?,?,?,?)",
                            (chave, pedido["linha"], pedido["disciplina"], pedido["assunto"], json.dumps(pedido, ensure_ascii=False), motor, "pendente", agora(), agora()))
        self.db.commit(); self._ev(c.lastrowid, "enfileirado"); return c.lastrowid, True
    def proximo(self):
        if self.parado(): return None
        r = self.db.execute("SELECT * FROM jobs WHERE estado='pendente' ORDER BY id LIMIT 1").fetchone()
        if not r: return None
        self.db.execute("UPDATE jobs SET estado='em_processamento', tentativas=tentativas+1, atualizado=? WHERE id=?", (agora(), r["id"])); self.db.commit()
        self._ev(r["id"], "iniciado"); return dict(r)
    def marcar(self, id, estado, erro=None, saida=None):
        assert estado in ESTADOS
        self.db.execute("UPDATE jobs SET estado=?, erro=?, saida=COALESCE(?,saida), atualizado=? WHERE id=?",
                        (estado, erro, json.dumps(saida, ensure_ascii=False) if saida else None, agora(), id)); self.db.commit()
        self._ev(id, estado, erro or "")
    def falhou(self, id, erro, max_tentativas=3):
        t = self.db.execute("SELECT tentativas FROM jobs WHERE id=?", (id,)).fetchone()["tentativas"]
        self.marcar(id, "pendente" if t < max_tentativas else "reprovado", erro=erro)
    def recuperar_travados(self, minutos=30):
        lim = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=minutos)).isoformat(timespec="seconds")
        n = self.db.execute("UPDATE jobs SET estado='pendente', erro='recuperado após travamento' WHERE estado='em_processamento' AND atualizado<?", (lim,)).rowcount
        self.db.commit(); return n
    def contagem(self):
        return {r["estado"]: r["n"] for r in self.db.execute("SELECT estado, COUNT(*) n FROM jobs GROUP BY estado")}
    def reativar_aguardando(self, homologados):
        """Jobs que esperavam motor voltam à fila quando o motor passa a constar como homologado."""
        n = 0
        for r in self.db.execute("SELECT id, motor FROM jobs WHERE estado='aguardando_motor'").fetchall():
            if r["motor"] in homologados:
                self.marcar(r["id"], "pendente"); n += 1
        return n
