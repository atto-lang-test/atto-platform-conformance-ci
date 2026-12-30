# Hosted optional byte ownership across channel turns

Compile main.atto as a standalone native guest. Execute at both one and four
root scheduler carriers. Require exit zero. Each iteration transfers two
independently owned 4096-byte payloads through a bounded channel, replaces an
occupied optional slot, moves the resulting option, reinitializes its old
slot, checks both boundary bytes, and closes the moved owner. Five thousand
iterations exercise more than 39 MiB of cumulative payloads and repeated
suspension boundaries. Exactly-once cleanup and live-byte bounds should also
be checked by the runtime's own allocator and provider regressions.
