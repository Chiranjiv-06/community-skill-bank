import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const frontendDir = path.resolve(__dirname, '..', '..');

const testFiles = fs
  .readdirSync(__dirname)
  .filter((f) => f.endsWith('.test.js'))
  .sort();

let passed = 0;
let failed = 0;

for (const file of testFiles) {
  const relPath = `./src/tests/${file}`;
  const runnerCode = `
const origAssert = console.assert;
let failures = 0;
console.assert = (cond, ...msg) => {
  if (!cond) {
    failures++;
    origAssert.call(console, cond, ...msg);
    throw new Error('Assertion failed: ' + msg.join(' '));
  }
};
await import(${JSON.stringify(relPath)});
if (failures > 0) process.exit(1);
`;
  const res = spawnSync(process.execPath, ['--input-type=module', '-e', runnerCode], {
    cwd: frontendDir,
    env: { ...process.env, NODE_ENV: 'test', VITE_API_BASE_URL: 'http://localhost:59999' },
    encoding: 'utf8',
  });

  if (res.status === 0) {
    passed++;
    console.log(`[PASS] ${file}`);
  } else {
    failed++;
    console.error(`[FAIL] ${file} (exit=${res.status})`);
    if (res.stdout) console.error(res.stdout.slice(-600));
    if (res.stderr) console.error(res.stderr.slice(-600));
  }
}

console.log(`\nFrontend suite summary: ${passed}/${testFiles.length} passed, ${failed} failed.`);
if (failed > 0) {
  process.exit(1);
}
