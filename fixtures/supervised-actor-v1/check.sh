#!/bin/sh
# Pass a trusted adapter executable accepting one absolute .atto source path.
set -eu
test "$#" -eq 1
root=$(CDPATH='' cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
positive() {
    timeout 90 "$1" "$2" > "$tmp/out" 2> "$tmp/events" || { cat "$tmp/events" >&2; exit 1; }
    printf '%s' "$3" | cmp - "$tmp/out"
    printf 'ready %s\nsent\noutput\ndone\n' "$4" | cmp - "$tmp/events"
}
negative() {
    rc=0
    timeout 90 "$1" "$2" > "$tmp/out" 2> "$tmp/error" || rc=$?
    test "$rc" -eq 1
    test ! -s "$tmp/out"
    grep -F "$3" "$tmp/error" >/dev/null
    if grep -Eq '^(ready |sent$|output$|done$)' "$tmp/error"; then exit 1; fi
}
positive "$1" "$root/ordinary.atto" 42 Concurrent
positive "$1" "$root/serial.atto" 42 Serial
sed 's/41/70/;s/+ 1/+ 13/' "$root/ordinary.atto" > "$tmp/changed.atto"
positive "$1" "$tmp/changed.atto" 83 Concurrent
sed 's/ under workers//' "$root/ordinary.atto" > "$tmp/orphan.atto"
negative "$1" "$tmp/orphan.atto" E_SUPERVISOR_REQUIRED
sed 's/41/9223372036854775807/' "$root/serial.atto" > "$tmp/overflow.atto"
negative "$1" "$tmp/overflow.atto" E_OVERFLOW
echo 'Supervised lifecycle profile passed (3 execution cases and 2 expected rejections)'
