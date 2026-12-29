# Cranelift actor lifecycle frontend probe

Scope is parser diagnostics only. Source revision 4c8c739efb03e76d3cffbe6f4caf4e3e41305329 in atto-lang/atto-source.cranelift. Rust 1.101.0, edition 2024. The full build was killed while compiling cranelift-codegen. An isolated frontend probe removed only the scalar_library module declaration from a temporary copy of frontend.rs, leaving parse and parse_verified_strict_i64 unchanged. No compiler executable was qualified.

| Fixture | parse | parse_verified_strict_i64 | Guest |
| --- | --- | --- | --- |
| ordinary-lifecycle.atto | DECL_KIND_UNSUPPORTED, actor requires nominal/ownership lowering | unexpected token at byte 93 | NOT_EXECUTED |
| serial-lifecycle.atto | source actor hierarchy, traits and mailbox runtime unsupported | unexpected token at byte 94 | NOT_EXECUTED |
| Refined scalar control | accepted | accepted | NOT_EXECUTED |

Both input blobs matched the fixture manifest. Control source follows.

```atto
type Bounded = int where self >= 1 and self <= 42;
pub fnc main()->int {return 40+2;}
```

Reproduce from the pinned compiler root with the conformance checkout in CONF. The temporary tree retains the source and standard library layout. The probe prints observations without treating a diagnostic as a passing actor test.

```sh
set -eu
test "$(git rev-parse HEAD)" = 4c8c739efb03e76d3cffbe6f4caf4e3e41305329
test "$(git hash-object src/frontend.rs)" = e8eca125f6a39edcbe72efaf275117c07563ebb6
fixtures="$CONF/fixtures/actor-execution-durability/v1"
test "$(git hash-object "$fixtures/ordinary-lifecycle.atto")" = 397c490145fbfa93f5a63587ffcc22488d489c46
test "$(git hash-object "$fixtures/serial-lifecycle.atto")" = 639263486210e33c0e0fad529271a0579b1cba5c
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp -R src stdlib "$tmp/"
sed '7659,7660d' src/frontend.rs > "$tmp/src/parser.rs"
echo 'type Bounded = int where self >= 1 and self <= 42; pub fnc main()->int {return 40+2;}' > "$tmp/refined.atto"
cat > "$tmp/src/probe.rs" <<'RS'
#![allow(dead_code)]
#[path="parser.rs"] mod frontend;
fn main() {
    for p in std::env::args().skip(1) {
        let s = std::fs::read_to_string(&p).unwrap();
        println!("{p} regular {:?} strict {:?}", frontend::parse(&s).map(|_| ()),
                 frontend::parse_verified_strict_i64(&s).map(|_| ()));
    }
}
RS
rustc --edition 2024 "$tmp/src/probe.rs" -o "$tmp/probe"
"$tmp/probe" "$tmp/refined.atto" "$fixtures/ordinary-lifecycle.atto" "$fixtures/serial-lifecycle.atto"
```

Next run the unmodified compiler after actor lowering is implemented. Require actual AOT output, ready/send/output/done ordering, expected reply and exit code from the manifest. A single reply cannot demonstrate overlap or isolation.
