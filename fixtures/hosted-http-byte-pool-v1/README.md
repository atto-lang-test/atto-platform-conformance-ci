# Hosted HTTP byte and pool conformance fixture

Proposed contract: atto-spec `language/hosted-http-byte-pool-v1.md`.

Compile the actual `actor-client.atto` via the backend under test, then run
`python3 -B replay.py <compiled guest or source adapter command>
--allow-net-listen=127.0.0.1:0 --allow-net-connect=127.0.0.1:18083`
with explicit one and four carrier configurations.

This independent origin sends chunked binary data and repeated headers.
The source checks ordered values, a rejected second body extraction,
repeat-safe close, maximum-size pulls, one physical pooled connection with
a waiting actor, idle expiry, and no outbound connection without authority.
The fixture is a target until actual compiled native execution is recorded.
