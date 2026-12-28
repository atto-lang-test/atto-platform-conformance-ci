# Virtual construction v1

Each row in `manifest.tsv` gives an independent UTF-8 Atto source and either the exact signed integer result of main or `reject`. A rejection requires a language diagnostic before code generation. A crash, timeout, missing compiler, partial output or runtime trap fails the case. Six programs must return 42 and fourteen must reject.

The prefix controls differ from their qualified counterparts by a single construction expression. Compare checked lowering or executable output and execute both. The independent-value case constructs a second value before reading the first. The incomplete case removes a required initializer from the zero-argument constructor.

From this directory run `rustc --edition 2021 --test corpus.rs -o /tmp/virtual-tests && /tmp/virtual-tests` to check corpus integrity. Compiler execution is a separate gate. The common subset covers fieldless classes and scalar attached structs. It does not certify allocator selection, actor startup, native class ABI or failure cleanup.

See atto-lang/atto-spec#948.

## Positional struct construction

Run [the six additional cases](positional/manifest.tsv) relative to their own directory. The original 20-case manifest and its Rust integrity test remain scoped to the top level. Apply the same diagnostic and execution criteria to both suites.

| Expression | Expected behavior |
| --- | --- |
| `Abcd::make(42, false)` | The constructor adds one. Main returns 43. |
| `Abcd::make{42, false}` | Direct initialization in field declaration order. Main returns 42. |

The positive sources differ only in delimiters. Reject missing, extra and mistyped fields. The missing-field case has a matching one-argument constructor. The invalid parenthesized call matches the fields but has no matching constructor. Neither may fall back to the other operation.

This suite uses grouped `with` declarations. A future declaration-equivalence check should compare an `as … end` struct followed by `constructor (Abcd)(int x): self { ... }` with its attached equivalent. The first group names the owner and the compiler supplies `self`. These six cases do not establish support for that declaration form.
