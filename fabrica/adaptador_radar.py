"""Converte registro do Radar (contrato concursos_v1_1) em solicitação da Fábrica. Só usa campo presente; ausente => 'a confirmar' ou omitido. Nunca inventa."""
import datetime
def _data(iso): 
    try: return datetime.date.fromisoformat(iso[:10]).strftime("%d/%m/%Y")
    except Exception: return None
def para_solicitacao(c, familia="tabela", formatos=("feed","story","share")):
    campos=[]
    b=c.get("banca"); b=(b.get("nome") if isinstance(b,dict) else b)
    if b: campos.append(("Banca",b))
    ed=c.get("edital") or {}
    if ed.get("numero"): campos.append(("Edital",f'{ed["numero"]}/{ed.get("ano")}' if ed.get("ano") else str(ed["numero"])))
    ins=c.get("inscricao") or {}
    if _data(ins.get("fim") or ""): campos.append(("Inscrições até",_data(ins["fim"])))
    if _data(c.get("data_prova") or ""): campos.append(("Prova",_data(c["data_prova"])))
    v=(c.get("vagas") or {}).get("total")
    if v: campos.append(("Vagas",f"{v:,}".replace(",",".")))
    if c.get("remuneracao_max"): campos.append(("Remuneração até",f'R$ {c["remuneracao_max"]:,.2f}'.replace(",","X").replace(".",",").replace("X",".")))
    if not campos: campos.append(("Situação",{"em_andamento":"Em andamento"}.get(c.get("situacao"),str(c.get("situacao") or "a confirmar"))))
    cargo=(c.get("cargos") or [{}])[0].get("cargo")
    titulo=(c["orgao"].split("(")[0].strip()+(f" — {cargo}" if cargo else ""))
    upd=(c.get("atualizado") or "")[:10]
    return {"id":"RADAR-"+c["id"],"departamento":"Radar","tipo":"concurso","familia":familia,"formato":list(formatos),
      "dados":{"titulo":titulo,"status":c.get("rotulo_publico_sugerido") or "Concurso","campos":campos,"fonte":(ed.get("url") or "fonte oficial registrada no Radar")[:90],"conferido_em":_data(upd) or "a confirmar"},
      "origem_dados":"Radar v1.2 integracao/concursos_v1_1.json#"+c["id"],"sintetico":False,
      "autorizacao":"aprovado_automatico" if c.get("publicavel") else "teste_interno_nao_publicar","publicavel":bool(c.get("publicavel")),
      "alt":f"Card do concurso {titulo}"}
