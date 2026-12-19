# 2-Host Cross-Engine MIT PP (`Strata` CUDA × `llamacpp` CPU) — Qwen4-35B-A3B (`UD-Q4_K_XL`)

Status: measured

## Metadata

| Field | Value |
| :--- | :--- |
| Date | 2026-12-18 (`2026-12-18T12:00:15Z`) |
| Author | @X8Z-poker |
| Topology | 1 Host + 1 Worker (2 nodes, cross-engine MIT PP) |
| Link / Network | Wired 1GbE LAN (`1000 Mbps`, TCP) |
| Host HW / OS / Engine | Core i5-14600K (`20T`) / RTX 4070 Ti SUPER 16 GiB (`sm_89`, `--vram-reserve-mib 1728`, `--ram-budget-bytes 12GiB`) / 64 GiB DDR4 (`65,277 MiB`) / Windows 11 / `accord-engine-strata` (`q4_lite` CUDA `0..32`, `HeadOutput`, `--drafter mtp --max-window 4 --mtp-max-t 4`) |
| Workers HW / OS / Engine | Ryzen 7 5825U (`8T` CPU AVX2) / 32 GiB DDR4 / Ubuntu 24.04 / `accord-engine-llamacpp` (`32..40` Stage, `4.76 GiB` standalone slice) |
| Model & Quant | `Qwen4-35B-A3B` (`UD-Q4_K_XL`, 40 layers, 256 experts) |
| Mode (PP / EP) | PP (`0..32` CUDA + `32..40` CPU `8T`, `HeadOutput`, `wire_quant = q8_0`, MTP `max_window=4`, `mtp_max_t=4`) |
| Common Settings | `ctx = 65536`, `kv = q8`, `thinking = false`, `session_cache_ram = "0B"`, `max_chunk = 1024`, `--suite default --warmup 1 --repeats 3 --bust-cache` |

## Headline Results

- **Status**: `complete` (`sanity`: `6/6` PASS; `garbled`: `tg 0/3`, `real 1/12` — see note below)
- **Startup / Warm restart**: `89.61 s` (slice transfer `68.31 s` + startup `21.30 s`) / `19.38 s`
- **PP (`pp512` / `pp2048` / `pp8192`)**:
  - `pp512` (`545` tok): `216.96 tok/s` (`205.01–218.42`, CV `3.4%`, TTFT `2.512 s`)
  - `pp2048` (`2052` tok): `226.54 tok/s` (`222.20–236.20`, CV `3.1%`, TTFT `8.688 s`)
  - `pp8192` (`8196` tok): `219.27 tok/s` (`218.02–219.80`, CV `0.4%`, TTFT `37.288 s`)
- **TG (`tg128`, `T=0`)**: `48.24 tok/s` (`39.59–50.02`, CV `12.1%`, TTFT `0.586 s`)
- **Real decode median (`T=0`, `max_tokens=300`, `n=12`)**: `49.43 tok/s` (`46.27–54.34`, CV `4.6%`, TTFT `0.615 s`)
  - Per-prompt (`code / en_tech / ja_design / ja_tech`): `52.38 / 49.34 / 49.74 / 49.10 tok/s`
- **Context depth ladder (`0 / 8k / 24k / 48k`, `T=0`, `max_tokens=256`, `n=1`)**:
  - Decode: `41.96 / 41.37 / 41.39 / 40.10 tok/s`
  - Prefill (`8k / 24k / 48k`): `218.55 / 211.78 / 205.20 tok/s` (TTFT `0.468 / 37.442 / 118.567 / 241.248 s`)
- **Host free RAM**: `29,341.59 MiB` start / `29,217.66 MiB` min (`28.5 GiB` min)
- **VRAM peak**: `14,326.0 MiB`
- **Mini-PC worker memory**: `RssAnon 572.68 MiB` / `RssFile 4,881.84 MiB` / `VmRSS 5,454.52 MiB` / `VmSwap 0.0 MiB` / `MemAvailable_min 24,351.75 MiB`

## Single-Machine Baseline Note

- Single-machine execution is faster when sufficient host RAM is available on one PC to hold the entire 35B model without splitting across 1GbE. This cross-engine PP setup leaves `28.5 GiB` (`29,218 MiB`) minimum free RAM on the host while offloading layers `32..40` to a Mini-PC CPU stage.

## Notes / Hardware Quirks

- **`T=0` greedy repetition loop (`1/12` in `real`)**: One trial (`real_ja_design_t0_r1`) triggered `repeated_substring_loop` under `T=0` greedy decoding, while repeats `r2` and `r3` finished cleanly (`tg128` had `0/3`).
- **MTP window tuning across heterogeneous stages**: In mixed `Strata` + `llamacpp` CPU PP, the default `w = 8` verification window doubles verification cost on the slower downstream CPU stage. Setting `max_window = 4` and `--mtp-max-t 4` keeps draft acceptance high while bounding downstream verification latency.
- **Cross-engine `HeadOutput` compatibility**: `accord-engine-strata` handles embeddings, output head, sampling, and MTP drafting on Stage 0 (`HeadOutput`), while `accord-engine-llamacpp` runs transformer layers `32..40` over `ACRD` `q8_0` activations.
