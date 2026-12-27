# Actor execution and durability qualification targets

AI-assisted (OpenAI ChatGPT). All cases NOT_EXECUTED; this is a test plan, not executable evidence. Authority: https://github.com/atto-lang/atto-spec/blob/main/spec/22-concurrency-and-shared-ownership.md

| ID | Required observation |
|---|---|
| AED-01 | Ordinary actor admits two live DATA receives with independent frames; demonstrate physical overlap on a multithread profile. |
| AED-02 | Serial actor queues a second DATA receive while the first is suspended; wake resumes original invocation. |
| AED-03 | Independent receiver method may progress during serial receive suspension, subject to critical loan rules. |
| AED-04 | Conflicting state loans never overlap; illegal escaping loans rejected before emission. |
| AED-05 | Stale wake or cancellation cannot release a new generation permit; cleanup exactly once. |
| AED-06 | Checkpoint/recovery preserves execution mode and fences old activation; unsupported live continuation checkpoint fails explicitly. |
| AED-07 | Migration preserves mode and authority; fork creates independent identity and ownership. |
| AED-08 | Single-thread guest preserves logical admission semantics without claiming physical overlap. |
| AED-09 | Trusted shared, isolated and TenantVM profiles preserve mode independently of isolation. |

Execute identical positive/negative .atto fixtures on each Tier-1 backend with exact compiler/tree/fixture hashes, stepful CI, actual guest execution, and sealed AOT evidence. Host-only tests and zero-step jobs do not certify guest behavior. No interpreter fallback. Existing Java #497/#695/#1804, LLVM #544, .NET #146 and Rust #216 are overlap candidates, not certified implementations.
