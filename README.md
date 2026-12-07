# FitLedger
**Don't buy an inference server based on a model-loading demo.**

An offline procurement acceptance checker for local AI deployments. Define one workload and compare vendor offers against the same capacity and performance requirements. No API keys, GPU, or dependencies needed.

## Quick start
Python 3.10+.
```sh
python fitledger.py workload.json offers.json
python -m unittest -v
```
The sample is entirely synthetic, not a hardware benchmark. Example A passes the supplied conditions; B and D need evidence (D uses different concurrency), and C lacks estimated memory. See sample_report.json.

## Inputs
Copy workload.json for your workload. Specify immutable model artifact ID (ideally a digest), exact runtime/version/configuration identifier, maximum cached context including generated tokens, number of simultaneous sequences, generated tokens and bytes per KV element. Provide measured or conservatively estimated resident model GiB, on-disk GiB, full-attention layer count, KV head count and head dimension. Reserve memory for other runtime allocations. Set per-user throughput, p95 time-to-first-token, and minimum sample count targets.

For each offer specify a **single usable memory pool after OS reservation**, free storage, price in the same currency, and optional benchmark evidence. Benchmark workload fields must match exactly; identify the source of measured peak pool usage, per-user throughput, p95 first-token latency and run count. Use actual concurrent sessions and consistent sampling procedure across vendors. Never treat aggregate memory across nodes as a single pool.

## How decisions work
KV estimate = 2 × layers × KV heads × head dimension × bytes per element × context tokens × concurrent sequences.
Total estimated requirement = resident model + KV + runtime reserve. Storage is checked separately.
- reject: estimated fit or supplied performance fails.
- needs_evidence: no comparable benchmark or insufficient evidence.
- passes_supplied_evidence: passes checks using the supplied numbers; **not independent verification**.
Offers sorted by evidence status, then price. No purchase decision is made automatically.

## Limits
Full-context standard attention only; no sliding window, MLA, cache reuse, variable-length batches, heterogeneous pools, tensor parallelism, or transient allocation prediction. Runtime reserve is an input, not calibrated. The tool does not launch models or authenticate measurements, independently prove capacity, recommend purchases, or assess throughput from parameter count. Record identical sampling settings, hardware/software configuration and provenance outside the tool. Use a real load test before purchase.

See PRODUCT.md for market rationale. MIT license.
