// Tải song song site/p lên R2 (bucket nhatnang-media), mỗi lần 8 tệp. Chỉ tải tệp mới hoặc đã đổi.
// Chạy qua tools/upload_media.ps1 (script đó lo cài wrangler và đăng nhập trước).
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync, existsSync, readdirSync, statSync } from 'node:fs';
import { join, relative, extname, dirname } from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const SRC = join(ROOT, 'site', 'p');
const MAN = join(ROOT, 'tmp', 'r2_manifest.json');
const WJS = process.env.WRANGLER_JS;
const BUCKET = 'nhatnang-media';
const JOBS = Number(process.env.R2_JOBS || 8);
const only = process.argv[2] || '';
const TYPES = { '.webp': 'image/webp', '.mp4': 'video/mp4', '.jpg': 'image/jpeg', '.png': 'image/png', '.pdf': 'application/pdf' };

let done = {};
if (existsSync(MAN)) { try { done = JSON.parse(readFileSync(MAN, 'utf8').replace(/^\uFEFF/, '')); } catch { done = {}; } }
const walk = d => readdirSync(d).flatMap(n => { const p = join(d, n); return statSync(p).isDirectory() ? walk(p) : [p]; });
const base = only ? join(SRC, only) : SRC;
const todo = [];
for (const f of walk(base)) {
  const key = 'p/' + relative(SRC, f).split('\\').join('/');
  const hash = createHash('sha256').update(readFileSync(f)).digest('hex').toUpperCase();
  if (String(done[key] || '').toUpperCase() !== hash) todo.push({ f, key, hash });
}
console.log(`Can tai ${todo.length} tep (bo qua ${walk(base).length - todo.length} tep khong doi), ${JOBS} tep cung luc.`);

const put = t => new Promise(res => {
  const args = [WJS, 'r2', 'object', 'put', `${BUCKET}/${t.key}`, '--file', t.f, '--content-type', TYPES[extname(t.f).toLowerCase()] || 'application/octet-stream', '--cache-control', 'public, max-age=86400', '--remote'];
  const p = spawn(process.execPath, args, { stdio: ['ignore', 'ignore', 'pipe'] });
  let err = ''; p.stderr.on('data', d => err += d);
  p.on('close', code => res({ ok: code === 0, err }));
});

let i = 0, ok = 0, fail = 0;
const save = () => writeFileSync(MAN, JSON.stringify(done, null, 1));
async function worker() {
  while (i < todo.length) {
    const t = todo[i++];
    let r = await put(t);
    if (!r.ok) r = await put(t);            // thử lại một lần
    if (r.ok) { done[t.key] = t.hash; ok++; save(); }
    else { fail++; console.log(`  LOI ${t.key}: ${r.err.trim().split('\n').pop()}`); }
    process.stdout.write(`\r  Da xong ${ok + fail}/${todo.length}   `);
  }
}
await Promise.all(Array.from({ length: Math.min(JOBS, todo.length) }, worker));
console.log(`\nXong: tai len ${ok} tep, loi ${fail} tep.`);
process.exit(fail ? 1 : 0);
