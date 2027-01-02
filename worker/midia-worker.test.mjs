import assert from "node:assert/strict"; import w, { tratar, _limpar } from "./midia-worker.js";
const B = "https://midia.probatux.academy/";
const dados = {
 "m/catalogo-publico.json": JSON.stringify({ itens: [{ variantes: { noticia_card: B + "m/portal/tribunais/IM-aaaaaaaaaaaa__noticia_card.webp" } }, { variantes: { noticia_card: B + "m/portal/tribunais/BV-INS-001__noticia_card.webp" } }] }),
 "audio/catalogo-publico.json": JSON.stringify({ itens: [{ chave: "audio/podcasts/aprovados/con-01.m4a" }] }),
 "m/portal/tribunais/IM-aaaaaaaaaaaa__noticia_card.webp": "IMG",
 "m/portal/tribunais/IM-bbbbbbbbbbbb__noticia_card.webp": "PENDENTE-NAO-CATALOGADA",
 "m/portal/tribunais/BV-INS-001__noticia_card.webp": "IMG",
 "m/portal/tribunais/BV-DEF-006__noticia_card.webp": "PENDENTE-NAO-CATALOGADA",
 "audio/podcasts/aprovados/con-01.m4a": "0123456789", "audio/podcasts/aprovados/con-02.m4a": "NAO-AUTORIZADO",
 "audio/_estoque/x.mp3": "SEGREDO", "audio/_estado/e.json": "{}", "audio/_benchmark/b.mp3": "b", "_teste/ping.txt": "p", "m/indice/tribunais.json": "{}" };
const bucket = { async get(k, op = {}) { if (!(k in dados)) return null; const t = dados[k]; let off = 0, len = t.length, range;
  const r = op.range?.get?.("Range"); if (r) { const m = /bytes=(\d+)-(\d*)/.exec(r); off = +m[1]; len = (m[2] ? +m[2] : t.length - 1) - off + 1; range = { offset: off, length: len }; }
  return { size: t.length, httpEtag: '"e"', range, writeHttpMetadata(h) { h.set("Content-Type", "application/octet-stream"); }, body: t.slice(off, off + len), json: async () => JSON.parse(t) }; } };
const env = { BUCKET: bucket }; const get = (p, h = {}, m = "GET") => tratar(new Request(B + p, { method: m, headers: h }), env);
const ok = ["m/portal/tribunais/IM-aaaaaaaaaaaa__noticia_card.webp", "m/portal/tribunais/BV-INS-001__noticia_card.webp", "audio/podcasts/aprovados/con-01.m4a", "m/catalogo-publico.json", "audio/catalogo-publico.json", "m/indice/tribunais.json"];
const nao = ["m/portal/tribunais/IM-bbbbbbbbbbbb__noticia_card.webp", "m/portal/tribunais/BV-DEF-006__noticia_card.webp", "audio/podcasts/aprovados/con-02.m4a", "audio/_estoque/x.mp3", "audio/_estado/e.json", "audio/_benchmark/b.mp3", "_teste/ping.txt", "", "m/portal/../audio/_estoque/x.mp3", "m%2Fportal%2F..%2Faudio%2F_estoque%2Fx.mp3", "audio/podcasts/../_estoque/x.mp3", "m//portal/x"];
for (const p of ok) assert.equal((await get(p)).status, 200, p);
for (const p of nao) assert.equal((await get(p)).status, 404, "deve negar: " + p);
let r = await get("audio/podcasts/aprovados/con-01.m4a", { Range: "bytes=2-5" }); assert.equal(r.status, 206); assert.equal(r.headers.get("Content-Range"), "bytes 2-5/10"); assert.equal(await r.text(), "2345"); assert.equal(r.headers.get("Accept-Ranges"), "bytes");
r = await get("m/portal/tribunais/IM-aaaaaaaaaaaa__noticia_card.webp"); assert.match(r.headers.get("Cache-Control"), /immutable/); assert.equal(r.headers.get("Access-Control-Allow-Origin"), "*");
assert.equal((await get("m/catalogo-publico.json", {}, "OPTIONS")).status, 204); assert.equal((await tratar(new Request(B + "x", { method: "PUT" }), env)).status, 405);
assert.equal((await get("m/catalogo-publico.json", {}, "HEAD")).status, 200);
// catálogo de áudio ausente => nenhum podcast liberado
delete dados["audio/catalogo-publico.json"]; _limpar(); assert.equal((await get("audio/podcasts/aprovados/con-01.m4a")).status, 404);
console.log("worker: todos os testes passaram");
