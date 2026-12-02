# Batch 53 — Developer-host timing record excerpt

These are byte-identical, path-free records selected from the separately measured
Linux archive at clean source revision
`ce78176b236a6cb68d2fa2992b4da86d7ada3dc6`. See the
[methodology and limitations](../../batch53-benchmarking.md).

- `protocol.json`: fixed declaration written before execution.
- `context-start.json`: observed source/host context; original end context was
  identical. No hostname, private absolute paths or complete environment.
- `measurements.jsonl`: original ordered command/round timing trace.
- `result.json`: original raw round observations and derived summary.
- `SHA256SUMS`: SHA-256 values for those four unchanged files.

From this directory, verify the excerpt's file identities with:

```sh
sha256sum --check SHA256SUMS
```

The repository regression tests additionally check the fixed plan, exact trace
agreement, context schema and summary arithmetic. Those are record-consistency
checks, not firmware execution, execution attestation or vendor authentication.

This is **not the complete sealed benchmark archive**. It intentionally omits
per-round ELF/source copies, ledgers, raw tool output, waveforms, reports and
administrative absolute paths. `firmavex-benchmark verify` requires the complete
archive and must reject this excerpt. Complete developer-host evidence is retained
outside Git, with its transfer ZIP identity in the guide. A future CI archive is a
separate sample, not a reconstruction of this one. Do not infer Windows runtime
qualification, physical hardware validation or hostile-input isolation.
