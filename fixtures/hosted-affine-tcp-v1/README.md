# Hosted affine TCP and immutable Bytes

Compile the actual source guest (chapter 26), then invoke replay.py with
its native launcher and the requested carrier count. The peer receives a
binary greeting before it sends anything, fragments seven bytes containing
NUL, CRLF, 0x80 and 0xff, half-closes its input and verifies an exact echo
followed by EOF. The listener is independently closed after accept. The
separate absent-grant invocation must fail.

The four negative sources each require a compile-time ownership denial
and no published artifact: moved Bytes reuse, closed Bytes reuse, reuse
of a consumed split connection, and duplicate affine task capture.
Runtime provider tests must independently verify physical socket and
channel retirement, error/cancellation races and bounded scheduling.
