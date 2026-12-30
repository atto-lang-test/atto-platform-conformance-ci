# Spin server matrix

Run on a POSIX host with Git, Node 22+, Python 3, Bash, GNU timeout and curl and loopback networking with port 8080 free. Use a clean Spin checkout with its committed router and telemetry submodules initialized. The runner records the actual checkout revision. Current Spin candidate is `9f8fd28fa5a41b7832d6c8a6b2f5689aef628b8e`. Run only trusted, reviewed launchers. Keep config and output outside all checkouts.

```sh
node --test tools/demo-parity/spin-matrix.test.mjs
node tools/demo-parity/spin-matrix.mjs /absolute/atto-spin /absolute/config.json > /tmp/spin-results.json
```

Example partial config for a Java checkout built at the checkout commit with Maven classes and target/classpath.txt, and Oracle GraalVM matching the pinned Truffle version (set `SPIN_JAVA_BIN` to that Java executable), and a diagnostic LLVM C++ build.

```json
{
  "java": {
    "root": "/absolute/atto-source.java",
    "probe": "/absolute/atto-spin/scripts/adapters/java-candidate.sh",
    "adapter": "/absolute/atto-spin/scripts/adapters/java-candidate.sh"
  },
  "llvm": {
    "root": "/absolute/atto-source.llvm",
    "probe": "/absolute/atto-source.llvm/build/oreslang-llvmc"
  }
}
```

Use net and cranelift for the other keys. Their probes must accept check-modules and check respectively. An execution adapter must accept the server CLI used by Spin scripts/check-portable-server.sh. Never substitute another backend. A missing backend is NOT_EXECUTED. Compiler success alone is PARTIAL. Failures retain stdout and stderr, so review reports for private paths before sharing.

Exit zero requires all four PASSED_SUITE outcomes. Each requires a successful full inventory and real server suite, including concurrent traffic, drain, bounded rendering and exact escaped pages. The runner records checkout revisions and launcher digests. Review build provenance separately, especially for wrapper scripts. The runner cannot attest AOT code generation, certify an arbitrary launcher, or qualify other applications.

## LLVM HTTP text actor slice

The integrated LLVM candidate `0c32151d6b02348285f5fe5476faf3350babadb4` executes the actual Spin `verification/http_text_actor.atto` using the native HTTP transport on the scheduler's existing carriers. Spin `521de8e0330362d67f305d75124eaa5c46fa49be` executed 200 exact responses at each of one and four carriers, with 200 successful response awaits, 400 guest turns, zero transport errors and no pending I/O watches at shutdown. This is a separate partial result. The full matrix still requires the complete Spin application plus all server tests.

```sh
python3 -B tools/demo-parity/llvm-http-text-slice.py \
  --spin /absolute/atto-spin \
  --llvm /absolute/atto-source.llvm \
  --compiler /absolute/atto-source.llvm/build/oreslang-llvmc \
  --carriers 1 \
  --output /tmp/spin-llvm-http-text-receipt
```

The runner uses clean source checkouts, the supplied compiler binary and the LLVM fixture transport. It compiles the original Spin actor, links its native object and tests 200 actual HTTP requests with 50 concurrent clients. Empty, Unicode/NUL and 8 KiB payloads must echo byte for byte, all response continuations must complete, the requested carrier count and the guest/transport turn accounting must agree, and shutdown must report zero transport errors and no pending socket watches. The receipt captures both source trees and the compiler, guest, imported module, IR, object and executable digests. Use a fresh output directory. A successful receipt records `PARTIAL` and does not satisfy a full Spin matrix cell. Verify compiler build provenance independently.
