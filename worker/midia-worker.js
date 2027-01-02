// Worker midia.probatux.academy — distribui SOMENTE mídia aprovada do bucket R2 (binding BUCKET).
// Regra: negar por padrão. Só é servido o que (a) tem caminho de formato permitido E (b) consta num catálogo público de aprovação:
//   m/catalogo-publico.json  (Fábrica Visual: imagens aprovadas)    -> chaves derivadas das URLs das variantes
//   audio/catalogo-publico.json (Fábrica de Áudio: podcasts autorizados) -> campo "chave" de cada item
// Os próprios catálogos e m/indice/** são públicos. Tudo o mais (estoque, estado, benchmark, teste) responde 404.
const CAT_M = "m/catalogo-publico.json", CAT_A = "audio/catalogo-publico.json";
const FORMATO = [/^m\/portal\/[a-z0-9-]+\/(?:IM-[0-9a-f]{12}|BV-[A-Z0-9]+(?:-[A-Z0-9]+)*)__[a-z_]+\.webp$/, /^audio\/podcasts\/[A-Za-z0-9._\/-]+\.(m4a|mp3|mp4)$/];
const FIXOS = [/^m\/catalogo-publico\.json$/, /^audio\/catalogo-publico\.json$/, /^m\/indice\/(orgao\/)?[a-z0-9-]+\.json$/];
const TTL_MEM = 60_000;
let memo = { t: 0, set: null };

async function permitidas(env) {
  if (memo.set && Date.now() - memo.t < TTL_MEM) return memo.set;
  const set = new Set();
  for (const [cat, extrai] of [[CAT_M, (i) => Object.values(i.variantes || {}).map((u) => { try { return new URL(u).pathname.slice(1); } catch { return null; } })],
                               [CAT_A, (i) => [i.chave]]]) {
    const o = await env.BUCKET.get(cat);
    if (!o) continue;
    try { for (const i of (await o.json()).itens || []) for (const k of extrai(i)) if (k) set.add(k); } catch { /* catálogo inválido => nada liberado dele */ }
  }
  memo = { t: Date.now(), set };
  return set;
}

function cors(h = new Headers()) {
  h.set("Access-Control-Allow-Origin", "*"); h.set("Access-Control-Allow-Methods", "GET, HEAD, OPTIONS");
  h.set("Access-Control-Allow-Headers", "Range, If-None-Match"); h.set("Access-Control-Expose-Headers", "Content-Length, Content-Range, Accept-Ranges, ETag");
  h.set("X-Content-Type-Options", "nosniff"); return h;
}
const negar = () => new Response("Not found", { status: 404, headers: cors() });

export async function tratar(request, env) {
  if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: cors() });
  if (request.method !== "GET" && request.method !== "HEAD") return new Response("Method not allowed", { status: 405, headers: cors() });
  let chave;
  try { chave = decodeURIComponent(new URL(request.url).pathname.slice(1)); } catch { return negar(); }
  if (!chave || chave.includes("..") || chave.includes("//") || chave.includes("\\") || chave.includes("\0")) return negar();
  const fixo = FIXOS.some((r) => r.test(chave));
  if (!fixo) {
    if (!FORMATO.some((r) => r.test(chave))) return negar();
    if (!(await permitidas(env)).has(chave)) return negar();
  }
  const o = await env.BUCKET.get(chave, { range: request.headers, onlyIf: request.headers });
  if (!o) return negar();
  const h = cors(); o.writeHttpMetadata(h); h.set("ETag", o.httpEtag); h.set("Accept-Ranges", "bytes");
  const imutavel = chave.startsWith("m/portal/");
  h.set("Cache-Control", imutavel ? "public, max-age=31536000, immutable" : fixo ? "public, max-age=300" : "public, max-age=86400");
  if (!("body" in o)) return new Response(null, { status: 304, headers: h });          // If-None-Match casou
  let status = 200;
  if (o.range && request.headers.get("Range")) {
    status = 206; const { offset = 0, length = o.size - offset } = o.range; h.set("Content-Range", `bytes ${offset}-${offset + length - 1}/${o.size}`); h.set("Content-Length", String(length));
  } else h.set("Content-Length", String(o.size));
  return new Response(request.method === "HEAD" ? null : o.body, { status, headers: h });
}
export function _limpar() { memo = { t: 0, set: null }; }
export default { fetch: tratar };
