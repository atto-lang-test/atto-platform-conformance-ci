#!/usr/bin/env node
// Run from a trusted Spin checkout with reviewed compiler launchers.
// node spin-matrix.mjs SPIN CONFIG.json > results.json
// Each backend needs {root, probe, adapter}. probe speaks the backend CLI,
// adapter implements Spin's server flags. Missing adapters never count as passes.
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {readFileSync, realpathSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';

const backends = {java:'java', llvm:'llvm-cpp', net:'net', cranelift:'cranelift'};
function run(cwd, cmd, args, env = {}) {
  const p = spawnSync(cmd, args, {cwd, encoding:'utf8', timeout:900000,
    maxBuffer:16*1024*1024, env:{...process.env,...env}});
  if (p.error) throw p.error;
  return {exit:p.status, stdout:p.stdout, stderr:p.stderr};
}
function git(root,...args) {
  const p = run(root,'git',args);
  if (p.exit !== 0) throw Error(p.stderr);
  return p.stdout.trim();
}
function revision(root) {
  if (git(root,'rev-parse','--show-toplevel') !== root ||
      git(root,'status','--porcelain','--untracked-files=all','--ignore-submodules=none'))
    throw Error('Expected clean checkout at '+root);
  return git(root,'rev-parse','HEAD');
}
function digest(path) {
  return createHash('sha256').update(readFileSync(path)).digest('hex');
}
export function receipts(log) {
  const lines = log.split(/\r?\n/);
  const records = lines.filter(l=>l.startsWith('{')).map(l=>JSON.parse(l));
  return records.some(r=>r.result==='PASS' && r.checks===144 &&
      r.functional_checks===119 && r.raw_wire_checks===25) &&
    records.some(r=>r.result==='PASS' && r.fixture==='profiled-concurrent-server.atto' &&
      r.shared===16 && r.isolated===16 && r.accepted===33 && r.completed===33 &&
      r.active===0 && Number.isInteger(r.peak_active) && r.peak_active>=2 &&
      r.peak_active<=33 && r.routing_samples===32) &&
    lines.includes('SPIN_DUAL_RENDER_GUEST_PASS shared=16 isolated=16 exact_pages=32') &&
    lines.includes('SPIN_MIXED_GUEST_PASS shared=8 isolated=8') &&
    lines.includes('serial responses=8 receive_peak=1') &&
    lines.some(l=>/^concurrent responses=8 receive_peak=[2-8]$/.test(l)) &&
    lines.includes('pooled workers=4 responses=16') &&
    lines.includes('SPIN_ACTOR_PROFILES_GUEST_PASS unary=8 serial=8 concurrent=8 pooled=16') &&
    lines.includes('BOUNDED_HTML_TEXT_GUEST_PASS') &&
    lines.includes('HTML_TEXT_GUEST_PASS=42') &&
    lines.some(l=>/^SPIN_LOCAL_CANDIDATE_TESTS_PASS programs=[1-9]\d* modules=[1-9]\d* linked_executed=4 linked_blocked_not_executed=0$/.test(l));
}
function check(spin, sha, name, cfg, row) {
  if (!cfg) return;
  const root = realpathSync(cfg.root), probe = realpathSync(cfg.probe);
  row.compiler = revision(root);
  row.compilerTree = git(root, 'rev-parse', 'HEAD^{tree}');
  row.probeHash = digest(probe);
  const env = name==='java' ? {SPIN_JAVA_CHECKOUT:root,SPIN_JAVA_SHA:row.compiler} : {};
  row.check = run(spin,'bash',['scripts/probe-compiler-entrypoints.sh',backends[name],probe],env);
  if (row.check.exit !== 0) { row.status='FAILED'; return; }
  const summary = row.check.stdout.trimEnd().split('\n').at(-1);
  const count = (row.check.stdout.match(/^PROBE /gm)||[]).length;
  const expectedCount = git(spin,'ls-files','--','examples/*.atto','tests/*.atto',
    'verification/html_text.atto','verification/http_text_actor.atto','verification/http_unary_actor.atto')
    .split('\n').filter(path=>path && path!=='examples/render_support/page.atto').length;
  if (count !== expectedCount || summary !== 'COMPILE_ONLY backend='+backends[name]+' passed='+count+' failed=0 guest_execution=NOT_EXECUTED')
    throw Error('Incomplete compiler probe inventory');
  if (!cfg.adapter) { row.status='PARTIAL'; return; }
  const adapter = realpathSync(cfg.adapter);
  row.adapterHash = digest(adapter);
  row.execution = run(spin,'bash',['scripts/check-portable-server.sh',name,sha,root,row.compiler,adapter],env);
  if (revision(spin)!==sha || revision(root)!==row.compiler ||
      digest(adapter)!==row.adapterHash || digest(probe)!==row.probeHash)
    throw Error('Source or launcher changed during execution');
  const identity = 'BACKEND='+name+'\nSPIN_HEAD='+sha+'\nCOMPILER_HEAD='+row.compiler+'\n';
  row.status = row.execution.exit===0 && row.execution.stdout.includes(identity) && receipts(row.execution.stdout) ? 'PASSED_SUITE' : 'FAILED';
}
if (process.argv[1] && import.meta.url===pathToFileURL(resolve(process.argv[1])).href) {
  const spin=realpathSync(process.argv[2]), config=JSON.parse(readFileSync(process.argv[3],'utf8'));
  const sha=revision(spin), rows={};
  for (const name of Object.keys(backends)) {
    const row=rows[name]={status:'NOT_EXECUTED'};
    try { check(spin,sha,name,config[name],row); }
    catch(e) { row.status='FAILED'; row.error=e.message; }
  }
  console.log(JSON.stringify({spin:sha,spinTree:git(spin,'rev-parse','HEAD^{tree}'),rows},null,2));
  if (Object.values(rows).some(r=>r.status!=='PASSED_SUITE')) process.exitCode=1;
}
