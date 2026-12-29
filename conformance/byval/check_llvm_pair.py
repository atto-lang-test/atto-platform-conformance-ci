"""Run the ordinary LLVM Pair subset. No formatter or ownership certification."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def run(compiler, source, flags, rejection, swapped):
    result = subprocess.run([compiler, *flags, str(source)], capture_output=True,
                            text=True, timeout=15)
    if rejection:
        valid = (result.returncode == 1 and not result.stdout and
                 rejection in result.stderr)
    elif flags == ["--check"]:
        valid = result.returncode == 0 and not result.stdout
    else:
        body = result.stdout.partition("define i64 @atto_pair_probe(")[2]
        first = "i64 %ux, i64 %uy, i64 %x, i64 %y" if swapped else "i64 %x, i64 %y"
        valid = (result.returncode == 0 and body.startswith(first) and
                 "ret i64 %x\n" in body.split("}", 1)[0])
    if not valid:
        raise SystemExit(f"{source.name} {flags} exit={result.returncode} "
                         f"stderr={result.stderr[:500]} stdout={result.stdout[:500]}")


def main(compiler):
    registry = Path(__file__).resolve().parents[1] / "byval-direct-v1.json"
    data = json.loads(registry.read_text(encoding="utf-8"))
    cases = {row["id"]: row for row in data["cases"]}
    if data["profile"] != "byval-direct-v1" or len(cases) != len(data["cases"]):
        raise SystemExit("wrong profile or duplicate case")
    # A valid anchor keeps even malformed declarations on the direct path.
    prefix = ("define struct Point as u64 x; u64 y; end\n"
              "fnc anchor(byval Point a): u64 { return a.x; }\n")
    selected = [*range(1, 11), 21, 22, 23, 31, 32, 33, 41, 42, 43]
    with tempfile.TemporaryDirectory() as folder:
        for number in selected:
            row = cases[f"BV-{number:03}"]
            formal = row["input"]["formal"]
            root = formal.split()[-1]
            rejection = None
            statement = ""
            if number <= 10:
                if row["group"] != "formal" or row["input"]["kind"] != "function":
                    raise SystemExit("unexpected formal case")
                if row["expect"] == "reject":
                    rejection = "E_BYVAL_MODE"
                elif row["expect"] != "accept_roundtrip":
                    raise SystemExit("unknown formal expectation")
            else:
                if row["group"] != "access" or row["expect"] not in ("allow", "reject"):
                    raise SystemExit("unexpected access case")
                op = row["input"]["op"]
                formal += ", byval Point next"
                statement = {"read": "", "replace": "set p <- next; ",
                             "write_field": "set p.x = 5; "}[op]
                if row["expect"] == "reject":
                    rejection = {"replace": "E_BYVAL_FIXED",
                                 "write_field": "E_BYVAL_ACCESS"}[op]
            source = Path(folder) / (row["id"] + ".atto")
            source.write_text(prefix + f"fnc probe({formal}): u64 {{ "
                              f"{statement}return {root}.x; }}\n", encoding="utf-8")
            for flags in (["--check"], ["--target=x86_64-unknown-linux-gnu"]):
                run(compiler, source, flags, rejection, statement == "set p <- next; ")
            print(row["id"], "PASS", "check+IR only")
    print("19 LLVM Pair checks. Formatter round trips and other rows remain unverified.")


if __name__ == "__main__":
    main(sys.argv[1])
