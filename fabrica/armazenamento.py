"""Armazenamento de entrega. Backend local (padrão, sem custo) e Cloudflare R2 (API S3, SigV4 por stdlib) — R2 só liga com credenciais em variáveis de ambiente.
Chave estável: m/<id_material>/<arquivo>. URL pública = BASE_URL + chave (domínio personalizado do bucket, a criar pelo Rodrigo)."""
import os, hashlib, hmac, datetime, urllib.request, shutil, mimetypes
class Local:
    nome="local"
    def __init__(s,raiz,base_url="file://"): s.raiz=raiz; s.base=base_url
    def put(s,chave,caminho):
        d=os.path.join(s.raiz,chave); os.makedirs(os.path.dirname(d),exist_ok=True)
        if os.path.exists(d) and open(d,"rb").read()==open(caminho,"rb").read(): return s.url(chave),"ja_existia"
        shutil.copyfile(caminho,d); return s.url(chave),"gravado"
    def url(s,chave): return (s.base+os.path.abspath(os.path.join(s.raiz,chave))) if s.base=="file://" else s.base.rstrip("/")+"/"+chave
class R2:
    nome="r2"
    def __init__(s,conta,chave_id,segredo,bucket,base_url):
        s.host=f"{conta}.r2.cloudflarestorage.com"; s.k=chave_id; s.sk=segredo; s.b=bucket; s.base=base_url
    @classmethod
    def do_ambiente(cls):
        v=[os.environ.get(x) for x in("R2_ACCOUNT_ID","R2_ACCESS_KEY_ID","R2_SECRET_ACCESS_KEY","R2_BUCKET","R2_PUBLIC_BASE_URL")]
        return cls(*v) if all(v) else None
    def _assina(s,met,caminho,corpo_hash,ct):
        t=datetime.datetime.now(datetime.timezone.utc); amz=t.strftime("%Y%m%dT%H%M%SZ"); dia=t.strftime("%Y%m%d")
        h={"host":s.host,"x-amz-content-sha256":corpo_hash,"x-amz-date":amz,"content-type":ct}
        sh=";".join(sorted(h)); ch="".join(f"{k}:{h[k]}\n" for k in sorted(h))
        cr=f"{met}\n{caminho}\n\n{ch}\n{sh}\n{corpo_hash}"; esc=f"{dia}/auto/s3/aws4_request"
        sts=f"AWS4-HMAC-SHA256\n{amz}\n{esc}\n{hashlib.sha256(cr.encode()).hexdigest()}"
        def hm(k,m): return hmac.new(k,m.encode(),hashlib.sha256).digest()
        sig=hmac.new(hm(hm(hm(hm(("AWS4"+s.sk).encode(),dia),"auto"),"s3"),"aws4_request"),sts.encode(),hashlib.sha256).hexdigest()
        h["Authorization"]=f"AWS4-HMAC-SHA256 Credential={s.k}/{esc}, SignedHeaders={sh}, Signature={sig}"; return h
    def put(s,chave,caminho):
        corpo=open(caminho,"rb").read(); ct=mimetypes.guess_type(caminho)[0] or "application/octet-stream"
        cam=f"/{s.b}/{chave}"; h=s._assina("PUT",cam,hashlib.sha256(corpo).hexdigest(),ct)
        rq=urllib.request.Request(f"https://{s.host}{cam}",data=corpo,method="PUT",headers=h); urllib.request.urlopen(rq,timeout=60)
        return s.url(chave),"gravado"
    def url(s,chave): return s.base.rstrip("/")+"/"+chave
def escolher(raiz_local):
    return R2.do_ambiente() or Local(raiz_local)
