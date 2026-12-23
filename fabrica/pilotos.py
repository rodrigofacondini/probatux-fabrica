import json, os, sys
from fabrica.motor import produzir, Fila
S=True
def R(id_,dep,tipo,fmt,dados,origem,sint,**kw):
    return dict(id=id_,departamento=dep,tipo=tipo,formato=fmt,dados=dados,origem_dados=origem,sintetico=sint,
                autorizacao="teste_interno_nao_publicar",**kw)
PM=("Kit PM-SP 2027 — dados do projeto (edital DP-4/321/26)",False)
pilotos=[]
# 5 concursos (reais do registro interno do Radar, datas marcadas "a confirmar" => tratados como teste)
conc=[("PM-SP — Soldado de 2ª Classe","Inscrições abertas",[("Banca","Vunesp"),("Edital","DP-4/321/26"),("Inscrições até","22/12/2026*"),("Prova","28/02/2027")],"Edital oficial PM-SP"),
 ("GCM São Roque","Inscrições abertas",[("Banca","ABCP"),("Edital","011/2026"),("Inscrições até","11/01/2027*"),("Prova","24/01/2027*")],"Radar Probatux (a confirmar)"),
 ("GCM Balneário Camboriú","Inscrições abertas",[("Banca","a confirmar"),("Inscrições","05/01 a 03/02/2027*"),("Prova","a confirmar")],"Radar Probatux (a confirmar)"),
 ("Polícia Penal PE","Encerra em breve",[("Cargo","Agente"),("Inscrições até","04/01/2027*"),("Banca","a confirmar")],"Radar Probatux (a confirmar)"),
 ("SEDUC-SP — Professor","Inscrições abertas",[("Área","Matemática"),("Inscrições até","15/02/2027*"),("Banca","a confirmar")],"Radar Probatux (a confirmar)")]
for i,(t,st,c,f) in enumerate(conc,1):
    pilotos.append(R(f"TESTE-concurso-{i:02d}","Radar","concurso",["feed","story","share"],dict(titulo=t,status=st,campos=c,fonte=f,conferido_em="23/12/2026 (*a confirmar)"),"Radar Probatux v1.3 (registro interno)",S,alt=f"Arte de concurso: {t}"))
# 5 notícias (SINTÉTICAS)
nots=[("Concursos de segurança pública concentram inscrições no início de janeiro","Concursos","Calendário mostra prazos de várias carreiras vencendo na primeira quinzena de janeiro."),
 ("Prazo de inscrição exige atenção ao boleto e à data de pagamento","Dica de edital","Candidatos perdem vaga por não pagar a taxa dentro do prazo do edital."),
 ("Entenda a diferença entre retificação e novo edital","Atualidades","Retificação altera pontos do edital vigente; novo edital reabre todo o processo."),
 ("Língua Portuguesa segue como matéria de maior peso nas provas de nível médio","Estudo","Análise de editais recentes mostra Português com o maior número de questões."),
 ("Como organizar a reta final de 60 dias antes da prova","Estudo","Plano simples: revisão semanal, simulados e correção ativa dos erros.")]
for i,(t,c,r) in enumerate(nots,1):
    pilotos.append(R(f"TESTE-noticia-{i:02d}","PND","noticia",["feed","share","story"],dict(titulo=t,categoria=c,resumo=r,fonte="EXEMPLO SINTÉTICO",data="23/12/2026"),"Dados sintéticos de teste",S))
# 5 questões (SINTÉTICAS, autorais)
qs=[("Língua Portuguesa","Concordância","Assinale a alternativa em que a concordância verbal está correta.",[("A","Fazem dois anos que ele partiu."),("B","Faz dois anos que ele partiu."),("C","Haviam muitos candidatos."),("D","Existe muitos erros no texto.")],"B","Com o verbo fazer indicando tempo decorrido, ele fica no singular."),
 ("Raciocínio Lógico","Proposições","A negação de “Todo aluno estuda” é:",[("A","Nenhum aluno estuda."),("B","Algum aluno não estuda."),("C","Todo aluno não estuda."),("D","Algum aluno estuda.")],"B","A negação de ‘todo’ é ‘algum … não’."),
 ("Direitos Humanos","Fundamentos","A dignidade da pessoa humana é, na CF/88:",[("A","Fundamento da República."),("B","Objetivo fundamental."),("C","Princípio das relações internacionais."),("D","Direito social.")],"A","Está no art. 1º, III (fundamento)."),
 ("Informática","Segurança","O principal objetivo de um backup é:",[("A","Acelerar a rede."),("B","Permitir recuperar dados."),("C","Limpar o disco."),("D","Bloquear vírus.")],"B","Backup é cópia para recuperação."),
 ("Matemática","Porcentagem","20% de 250 é:",[("A","40"),("B","45"),("C","50"),("D","55")],"C","0,2 × 250 = 50.")]
for i,(m,a,en,al,g,co) in enumerate(qs,1):
    pilotos.append(R(f"TESTE-questao-{i:02d}","Probatux Questões","questao",["feed","story"],dict(id_publico=f"Q-EX-{i:03d}",materia=m,assunto=a,enunciado=en,alternativas=al,gabarito=g,comentario=co),"Questão autoral sintética de teste",S,variantes=["padrao","gabarito"]))
# 5 bizus
bz=[("Português","Faz + tempo = singular","O verbo fazer indicando tempo decorrido é impessoal: ‘Faz cinco anos’."),("Português","Haver = existir","‘Havia muitos candidatos’: haver no sentido de existir não vai ao plural."),
 ("Raciocínio Lógico","Negação do ‘todo’","Negar ‘todo A é B’ é dizer ‘algum A não é B’."),("Informática","Backup","Regra 3-2-1: três cópias, duas mídias, uma fora do local."),("Direito Constitucional","Habeas corpus","Protege a liberdade de locomoção; é gratuito (art. 5º, LXXVII).")]
for i,(m,t,r) in enumerate(bz,1):
    pilotos.append(R(f"TESTE-bizu-{i:02d}","Biblioteca de Bizus","bizu",["feed","story"],dict(materia=m,titulo=t,regra=r),"Bizu sintético de teste",S))
# 3 capas de podcast
for i,t in enumerate(["Crase em 5 minutos","Concordância verbal em 5 minutos","Porcentagem em 5 minutos"],1):
    pilotos.append(R(f"TESTE-podcast-{i:02d}","Podcast","podcast",["capa_podcast","story","share"],dict(titulo=t,episodio=f"{i:02d}",duracao="5 min"),"Dados sintéticos de teste",S))
# 3 pacotes comerciais (Kit PM-SP real) + 3 banners
prod=dict(titulo="Kit PM-SP 2027 — Soldado",selo="Material preparatório",itens=["Teoria em PDF por matéria","Questões comentadas","3 simulados com gabarito","Planilha de estudos e flashcards"],preco="R$ 59,90",rodape="Edital DP-4/321/26 · prova em 28/02/2027")
pilotos.append(R("TESTE-produto-pmsp-01","Marketing","produto",["feed","story","quadrado","banner","banner_mobile","miniatura"],prod,"Decisões do projeto (preço planejado, ainda não publicado)",False))
pilotos.append(R("TESTE-produto-pmsp-02","Marketing","produto",["feed","story","miniatura"],prod,"idem",False,escuro=False))
pilotos.append(R("TESTE-produto-pmsp-03","Website","produto",["banner","banner_mobile","share"],{**prod,"selo":"Em breve"},"idem",False))
if __name__=="__main__":
    saida=sys.argv[1]; os.makedirs(saida,exist_ok=True); fila=Fila(os.path.join(saida,"fila.sqlite")); mans=[];bad=0
    for p in pilotos:
        m,st=produzir(p,saida,fila); mans.append(m)
        if st=="reprovado": bad+=1; print("REPROVADO",p["id"],[ (a["arquivo"],a["validacao"]["estouros"],a["validacao"]["textos_ausentes"]) for a in m["arquivos"] if not a["validacao"]["aprovado"]])
    json.dump(mans,open(os.path.join(saida,"manifestos.json"),"w"),ensure_ascii=False,indent=1)
    print(len(mans),"pedidos;",sum(len(m["arquivos"]) for m in mans),"arquivos;",bad,"reprovados")
