# Proof receipt executable controls v0
AI-assisted OpenAI ChatGPT. Companion to #2422 and atto-formal-verification #160. Host controls are not guest conformance.
| Control | Expected | Host test |
|---|---|---|
| Valid RUP contradiction | UNSAT of supplied CNF | valid |
| Satisfiable replacement CNF | reject | unrelated_satisfiable_cnf |
| Artifact context mismatch | reject | wrong_artifact |
| Truncated proof | reject | truncated |
| Trailing proof bytes | reject | trailing |
| Excessive clause count | reject | excessive |
| Each of eight context fields altered | reject | every_context_field_bound |

Require exact-head stepful CI and record compiler, source, MIR, obligation, encoding, assumptions, target, artifact and checker digests. Host test evidence cannot promote an AOT guest row. All guest rows NOT_EXECUTED. Next executable guest slice must derive the obligation from actual compiler output and independently reconstruct it; prove the encoding, hash actual inputs, reject unrelated UNSAT CNF and artifact substitution, and replay without the compiler or solver. No new normative syntax.
