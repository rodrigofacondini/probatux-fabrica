import sys, json
from fabrica import bancos
tema, consulta, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
ok, erros = bancos.buscar(tema, consulta)
os_ = sorted(ok, key=lambda c: -(c.get("largura") or 0))
print(json.dumps({"encontradas": len(os_), "erros": erros}, ensure_ascii=False))
for c in os_[:n]: print("baixada:", bancos.baixar(c, tema, fato_real=False), c["licenca"], c.get("pagina"))
import os; os.makedirs("midia/candidatas", exist_ok=True); json.dump(os_, open("midia/candidatas/_ultima_busca.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
