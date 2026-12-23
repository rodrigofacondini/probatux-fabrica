"""Teste mínimo de conexão com o R2: envia um texto inofensivo em _teste/ e lê de volta pela URL pública.
Credenciais só por variáveis de ambiente (segredos do GitHub). Não imprime segredos."""
import os, sys, tempfile, urllib.request, datetime
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fabrica.armazenamento import R2
r2 = R2.do_ambiente()
txt = "probatux-fabrica teste de conexao R2 " + datetime.datetime.utcnow().isoformat() + "Z\n"
p = os.path.join(tempfile.mkdtemp(), "ping.txt"); open(p, "w").write(txt)
chave = "_teste/ping.txt"
r2.put(chave, p)
url = r2.url(chave); print("enviado:", url)
got = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "fabrica-teste"}), timeout=30).read().decode()
assert got == txt, "conteudo lido difere do enviado"
print("OK: escrita e leitura pública funcionam")
