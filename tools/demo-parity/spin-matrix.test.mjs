import {test} from 'node:test';
import assert from 'node:assert/strict';
import {receipts} from './spin-matrix.mjs';

// Reduced stdout from Spin 90991ff, Java guest job 162920116677.
const lines = [
  "BOUNDED_HTML_TEXT_GUEST_PASS",
  "HTML_TEXT_GUEST_PASS=42",
  "{\"checks\": 144, \"functional_checks\": 119, \"raw_wire_checks\": 25, \"result\": \"PASS\"}",
  "{\"fixture\": \"profiled-concurrent-server.atto\", \"shared\": 16, \"isolated\": 16, \"accepted\": 33, \"completed\": 33, \"active\": 0, \"peak_active\": 12, \"routing_samples\": 32, \"result\": \"PASS\"}",
  "SPIN_DUAL_RENDER_GUEST_PASS shared=16 isolated=16 exact_pages=32",
  "SPIN_MIXED_GUEST_PASS shared=8 isolated=8",
  "SPIN_LOCAL_CANDIDATE_TESTS_PASS programs=18 modules=6 linked_executed=4 linked_blocked_not_executed=0"
];
test('requires every independent receipt',()=>{
  assert.equal(receipts(lines.join('\n')),true);
  for (const i of lines.keys()) {
    assert.equal(receipts(lines.filter((_,j)=>i!==j).join('\n')),false);
  }
});
test('rejects partial work, missing overlap, leaks and skipped guests',()=>{
  for (const [from,to] of [['"checks": 144','"checks": 143'],['"active": 0','"active": 1'],
    ['"peak_active": 12','"peak_active": 1'],['exact_pages=32','exact_pages=31'],
    ['linked_blocked_not_executed=0','linked_blocked_not_executed=1']]) {
    assert.equal(receipts(lines.join('\n').replace(from,to)),false);
  }
});
