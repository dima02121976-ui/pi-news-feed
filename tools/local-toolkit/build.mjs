import {readFile,mkdir,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {resolve,join} from 'node:path';
const expected={
  "core.mjs": "929ddbec4ec9e32071ac0c59694a7ad2f49aa3b0594e2161b023304b2091791c",
  "app.mjs": "261450435e60b30f88359a3162cadd8f776ad2d22af8d9cf915e468ffdc0c425",
  "index.html": "625a169264c38d9d33668e68627ae638a81e068df6440febc9795a24c62ac7f3",
  "tests.mjs": "62740a82edf2c74cc80324f2c8387123d8af5c919bf36dabc3083212c4890875"
};
const root=fileURLToPath(new URL('.',import.meta.url));
const arg=process.argv.slice(2);if(!(arg.length===0||arg.length===2&&arg[0]==='--out'))throw Error('Usage: node build.mjs [--out NEW_DIRECTORY]');
const digest=b=>createHash('sha256').update(b).digest('hex');
const files=new Map();for(const [name,sha] of Object.entries(expected)){const b=await readFile(join(root,name));if(digest(b)!==sha)throw Error('Source hash mismatch: '+name);files.set(name,b);console.log(sha+'  '+name)}
for(const name of ['core.mjs','app.mjs','tests.mjs']){const p=spawnSync(process.execPath,['--check',join(root,name)],{stdio:'inherit'});if(p.status!==0)throw Error('Syntax check failed: '+name)}
const p=spawnSync(process.execPath,['--test',join(root,'tests.mjs')],{stdio:'inherit'});if(p.status!==0)throw Error('Tests failed');
if(arg.length){const out=resolve(arg[1]);await mkdir(out);for(const n of ['index.html','app.mjs','core.mjs']){const f=join(out,n);await writeFile(f,files.get(n),{flag:'wx'});if(digest(await readFile(f))!==expected[n])throw Error('Output hash mismatch: '+n)}console.log('Verified static assets copied into '+out);}else console.log('Verified source assets and tests; no files written.');
console.log('Node '+process.version);
