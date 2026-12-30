# Explicit mutable receiver checks

A fresh Counter starts at 35. Two writes must produce 42, and a third must produce 51. An immutable binding, inaccessible writer or wrong argument count must prevent execution. The compiler must report the corresponding diagnostic.

This subset uses explicit `mut self` with a single integer field. Java runs hosted, LLVM runs native at O0 and O2, Forge links x86-64 assembly and .NET executes generated CIL. Rust-to-Wasm and JavaScript remain outside this subset. An omitted receiver annotation is intentionally separate because Java infers writes from the body while LLVM treats the receiver as shared.
