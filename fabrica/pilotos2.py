"""Pilotos v0.2: dados REAIS do Radar (não publicáveis) + peças sintéticas identificadas. Saída: saida/v02/"""
import json, os, sys, random
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fabrica import integracao, midia, adaptador_radar
RAIZ=sys.argv[1] if len(sys.argv)>1 else "saida/v02"; os.makedirs(RAIZ+"/entrada",exist_ok=True)
RADAR="/mnt/project-files/radar/Probatux-Radar-v1.2/integracao/concursos_v1_1.json"
reais={c["id"]:c for c in json.load(open(RADAR))["concursos"]}
def emit(req): json.dump(req,open(f'{RAIZ}/entrada/{req["id"]}.json',"w"),ensure_ascii=False,indent=1)
# 1) REAIS do Radar, duas famílias
for i,(cid,fam) in enumerate([("40fca28ccf0958f9","tabela"),("59f0bb152ae988e9","tabela"),("f95ac046fbeb0d8a","tabela"),("cb97c08a8696f0f5","tabela"),("f7594d09bd1b3588","tabela")]):
    r=adaptador_radar.para_solicitacao(reais[cid],fam); r["id"]="V2-"+r["id"]; emit(r)
c=reais["40fca28ccf0958f9"]; r=adaptador_radar.para_solicitacao(c,"impacto"); r["id"]="V2-RADAR-impacto-"+c["id"]
r["dados"]["destaque"]="700"; r["dados"]["destaque_rotulo"]="vagas previstas (fonte: registro do Radar)"; r["dados"]["campos"]=[k for k in r["dados"]["campos"] if k[0]!="Vagas"] or [("Situação","Em andamento")]; emit(r)
# 2) SINTÉTICOS identificados (todos TESTE)
S=dict(sintetico=True,autorizacao="teste_interno_nao_publicar",origem_dados="Dados sintéticos de teste")
emit(dict(id="V2-TESTE-edital-01",departamento="Radar",tipo="edital",formato=["feed","story","share"],dados=dict(titulo="Órgão Exemplo — Soldado (EXEMPLO)",campos=[("Edital","000/2026 (fictício)"),("Banca","a confirmar"),("Inscrições","datas fictícias de teste")],fonte="EXEMPLO SINTÉTICO",conferido_em="23/12/2026"),**S))
emit(dict(id="V2-TESTE-retificacao-01",departamento="Radar",tipo="retificacao",formato=["feed","story"],dados=dict(titulo="Órgão Exemplo — retificação de edital (EXEMPLO)",data="23/12/2026",mudanca="Texto fictício de teste: prazo e requisito alterados no item 4.2.",fonte="EXEMPLO SINTÉTICO",conferido_em="23/12/2026"),**S))
# imagem de teste (fixture) + licença: aprovada e bloqueada
bib=midia.Biblioteca(RAIZ+"/midia"); random.seed(7)
im=Image.new("RGB",(1600,1600),(40,70,100)); d=ImageDraw.Draw(im)
for k in range(14): x=60+k*105; h=random.randint(300,900); d.rectangle([x,1600-h,x+80,1600],fill=(30+k*3,60+k*4,90+k*5))
im=im.filter(ImageFilter.GaussianBlur(2)); import io; buf=io.BytesIO(); im.save(buf,"JPEG"); fx=buf.getvalue()
mid,est=bib.registrar(dict(fonte="Fixture de teste",url_origem="fixture://skyline",autor="Probatux (imagem gerada para teste)",titulo="Skyline abstrato",licenca="CC0",tags=["cidade","teste"]),fx)
buf2=io.BytesIO(); im.rotate(180).save(buf2,"JPEG"); mid2,est2=bib.registrar(dict(fonte="Fixture de teste",autor="x",titulo="bloqueada",licenca="CC BY-SA 4.0"),buf2.getvalue())
print("midia aprovada:",mid,est,"| bloqueada:",mid2,est2)
emit(dict(id="V2-TESTE-noticia-foto-01",departamento="PND",tipo="noticia",familia="foto",formato=["feed","story","share","horizontal"],
  dados=dict(titulo="Calendário de concursos de segurança concentra prazos em janeiro (EXEMPLO)",categoria="Concursos",resumo="Texto sintético de teste para validar a família visual com fotografia licenciada.",fonte="EXEMPLO SINTÉTICO",data="23/12/2026",
   legenda_midia="Imagem ilustrativa de teste (gerada), não é registro de acontecimento.",imagem_arquivo=bib.caminho(mid),imagem_credito=bib.credito(mid)),**S))
emit(dict(id="V2-TESTE-noticia-editorial-01",departamento="PND",tipo="noticia",formato=["feed","share"],fundo="papel",dados=dict(titulo="Entenda a diferença entre retificação e novo edital (EXEMPLO)",categoria="Atualidades",resumo="Retificação altera pontos do edital vigente; novo edital reabre todo o processo.",fonte="EXEMPLO SINTÉTICO",data="23/12/2026"),**S))
emit(dict(id="V2-TESTE-aula-01",departamento="Produção Editorial",tipo="aula",formato=["feed","story","miniatura"],dados=dict(numero="01",materia="Língua Portuguesa",titulo="Concordância verbal: o essencial",pontos=["Verbo concorda com o sujeito","Fazer indicando tempo fica no singular","Haver no sentido de existir não vai ao plural"]),**S))
emit(dict(id="V2-TESTE-sazonal-01",departamento="Marketing",tipo="sazonal",formato=["feed","story","quadrado"],dados=dict(selo="Fim de ano",titulo="Seu plano de estudos para 2027 começa agora",texto="Texto sintético de campanha sazonal para teste visual.",),**S))
emit(dict(id="V2-TESTE-institucional-01",departamento="Direção-Geral",tipo="institucional",formato=["feed","share"],dados=dict(titulo="Conferir cada informação antes de publicar.",texto="Probatux Academy — material preparatório com erratas públicas e correção em até 48 horas."),**S))
emit(dict(id="V2-TESTE-questao-01",departamento="Probatux Questões",tipo="questao",formato=["feed","story"],variantes=["padrao","gabarito"],fundo="grade",dados=dict(id_publico="Q-EX-001",materia="Língua Portuguesa",assunto="Concordância",enunciado="Assinale a alternativa em que a concordância verbal está correta.",alternativas=[("A","Fazem dois anos que ele partiu."),("B","Faz dois anos que ele partiu."),("C","Haviam muitos candidatos."),("D","Existe muitos erros no texto.")],gabarito="B",comentario="Com o verbo fazer indicando tempo decorrido, ele fica no singular."),**S))
emit(dict(id="V2-TESTE-bizu-01",departamento="Biblioteca de Bizus",tipo="bizu",formato=["feed","story","quadrado"],dados=dict(materia="Língua Portuguesa",titulo="Faz + tempo = singular",regra="O verbo fazer indicando tempo decorrido é impessoal: ‘Faz cinco anos’."),**S))
emit(dict(id="V2-TESTE-podcast-01",departamento="Podcast",tipo="podcast",formato=["capa_podcast","story","share"],dados=dict(titulo="Crase em 5 minutos",episodio="01",duracao="5 min"),**S))
prod=dict(titulo="Kit PM-SP 2027 — Soldado",selo="Material preparatório",itens=["Teoria em PDF por matéria","Questões comentadas","3 simulados com gabarito","Planilha de estudos e flashcards"],preco="R$ 59,90",rodape="Edital DP-4/321/26 · prova em 28/02/2027")
emit(dict(id="V2-TESTE-produto-pmsp-01",departamento="Marketing",tipo="produto",formato=["feed","story","banner","banner_mobile","miniatura","horizontal"],dados=prod,origem_dados="Decisões do projeto (preço planejado, ainda não publicado)",sintetico=False,autorizacao="teste_interno_nao_publicar"))
emit(dict(id="V2-TESTE-produto-pmsp-02",departamento="Marketing",tipo="produto",formato=["feed","story"],escuro=False,fundo="papel",dados=prod,origem_dados="idem",sintetico=False,autorizacao="teste_interno_nao_publicar"))
for i in (1,2,3):
    emit(dict(id=f"V2-TESTE-carrossel-0{i}",departamento="Marketing",tipo="aula",formato=["feed"],escuro=(i%2==1),fundo=("grade" if i%2 else "papel"),dados=dict(contador=f"0{i} / 03",materia="Carrossel de teste",
      titulo=["3 erros de concordância que mais reprovam","Erro 1: ‘Fazem dois anos’","Salve este carrossel e revise amanhã"][i-1],pontos=[["Haviam candidatos","Fazem anos que","Existe muitos erros"],["Fazer indicando tempo é singular","Correto: Faz dois anos","Pratique 5 questões hoje"],["Revise em 24 horas","Revise em 7 dias","Revise em 30 dias"]][i-1]),**S))
emit(dict(id="V2-TESTE-gratuito-pmsp-01",departamento="Marketing",tipo="produto",formato=["feed","story","quadrado"],fundo="aneis",dados=dict(titulo="Amostra grátis — Kit PM-SP 2027",selo="Material gratuito",itens=["60 páginas de amostra do Kit","Teoria e questão comentada","Sem cadastro de cartão"],preco="Grátis",rodape="Edital DP-4/321/26 · material preparatório independente"),origem_dados="Marketing orgânico v1.1 (amostra de 60 pp registrada); texto 'sem cadastro de cartão' é TESTE a confirmar",sintetico=True,autorizacao="teste_interno_nao_publicar"))
r=integracao.rodada(RAIZ)
ok=sum(1 for x in r if x["estado"]=="entregue"); print(len(r),"solicitações;",ok,"entregues;",[x["id_solicitacao"] for x in r if x["estado"]!="entregue"])
for x in r:
    if x["estado"]!="entregue": print(x.get("erro"))
