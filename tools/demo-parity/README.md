# Spin server matrix

Run on a POSIX host with Git, Node 22+, Python 3, Bash, GNU timeout and curl and loopback networking with port 8080 free. Use a clean Spin checkout at 682c0acbe522e91afaa8dac9e33dde188dbd86d4 with pinned submodules initialized. Run only trusted, reviewed launchers. Keep config and output outside all checkouts.

```sh
node --test tools/demo-parity/spin-matrix.test.mjs
node tools/demo-parity/spin-matrix.mjs /absolute/atto-spin /absolute/config.json > /tmp/spin-results.json
```

Example partial config for a Java checkout built at the commit in JAVA_SPEC_TIP_REF with Maven classes and target/classpath.txt, and a diagnostic LLVM C++ build.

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
