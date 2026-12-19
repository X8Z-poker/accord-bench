# 2-Host RAM-Capped MoE EP — Qwen3.8-Flash-Next 125B (`UD-IQ4_XS`)

Status: measured

## Metadata

| Field | Value |
| :--- | :--- |
| Date | 2026-12-18 (`2026-12-18T20:30:12Z`) |
| Author | @X8Z-poker |
| Topology | 1 Host + 1 EP Worker (2 nodes, RAM-capped MoE Expert Parallelism) |
| Link / Network | Wired 1GbE LAN (`1000 Mbps`, TCP, `92.0 MiB/s` initial expert transfer) |
| Host HW / OS / Engine | Core i5-14600K (`20T`) / RTX 4070 Ti SUPER 16 GiB (`sm_89`, `--vram-reserve 1728`) / 64 GiB DDR4 (`65,277 MiB`, `32,768 MB` pagefile) / Windows 11 / `accord-engine-strata` (`CUDA 0..48`, `30 GiB` host RAM cap, `DFlash2`, `ACRDEMA1` EMA profile, `STRATA_UNBUFFERED_LOAD=1`) |
| Workers HW / OS / Engine | Ryzen 7 5825U (`8T` CPU AVX2) / 32 GiB DDR4 (`30,973 MiB`) / Ubuntu 24.04 / `accord-engine-llamacpp` (`--accord-expert-worker --backend cpu --threads 8 --max-ram-gib 22`) |
| Model & Quant | `Qwen3.8-Flash-Next-UD-IQ4_XS` (`48` layers × `512` experts) + `DFlash2` (`Qwen3.8-Flash-Next-DFlash2-q4_0-selq4.gguf`) |
| Mode (PP / EP) | EP (`30 GiB` host RAM cap + `19.29 GiB` remote across `48` layers / `8,346` cold-tail experts, `0` uncovered, `remote_prefill = off`) |
| Common Settings | `ctx = 65536`, `kv = q8`, `wire_quant = q8_0`, `thinking = false`, `session_cache_ram = "0B"`, `max_chunk = 8192`, `--warmup 1 --repeats 3 --bust-cache` |

## Headline Results (`B1b`)

- **Status**: `complete` (`sanity`: `6/6` PASS, `garbled`: `0/0`)
- **Startup**: `273.74 s` (`19.29 GiB` transferred in `214.71 s` at `92.0 MiB/s`; `8,346 / 8,346` cold-tail experts covered, `0` uncovered)
- **PP (`pp512` / `pp2048` / `pp8192`)**:
  - `pp512` (`543` tok): `91.08 tok/s` (`90.45–103.07`, CV `7.5%`, TTFT `6.003 s`)
  - `pp2048` (`2052` tok): `264.35 tok/s` (`248.76–271.95`, CV `4.5%`, TTFT `7.762 s`)
  - `pp8192` (`8194` tok): `1,001.94 tok/s` (`723.43–1,033.57`, CV `18.6%`, TTFT `7.942 s`)
- **TG (`tg128`, `T=0`)**: `35.70 tok/s` (`34.57–37.04`, CV `3.5%`, TTFT `4.082 s`)
- **Real decode median (`max_tokens=600`, `n=12` per temp)**:
  - `T=0`: `43.73 tok/s` (`38.92–52.32`, CV `8.7%`, TTFT `3.828 s`; breakdown `code / en_tech / ja_design / ja_tech`: `44.41 / 46.88 / 41.04 / 49.15 tok/s`)
  - `T=0.7` (`top_p=0.9`): `41.73 tok/s` (`36.17–46.41`, CV `7.4%`, TTFT `3.808 s`)
- **Context depth ladder (`0 / 8k / 24k / 48k`, `T=0`, `max_tokens=256`, `n=1`)**:
  - Decode: `30.54 / 33.61 / 38.23 / 37.80 tok/s`
  - Prefill (`8k / 24k / 48k`): `1,037.44 / 966.46 / 1,111.04 tok/s` (TTFT `0.781 / 7.889 / 25.982 / 44.557 s`)
- **Uncached 4-turn `agent` suite (`session_cache_ram="0B"`, `T1 / T2 / T3 / T4`)**: `38.09 / 50.37 / 41.70 / 51.29 tok/s`
- **Host free RAM**: `17,889.97 MiB` start / `14,483.24 MiB` min (`14.14 GiB` host RAM headroom)
- **VRAM peak**: `14,331.0 MiB` (`3,031` cache slots, `6.95 GiB`; cumulative `vram_hit 56.7%`, `file_rd 100,450` blobs)
- **Mini-PC worker memory**: `RssAnon 19,807.4 MiB` / `RssFile 8.0 MiB` / `VmRSS 19,815.4 MiB` / `VmSwap 0.0 MiB` / `MemAvailable_min 5,471.9 MiB`

## Single-Host & Profile Baselines

All comparison arms ran on the identical hardware, model, context, and benchmark harness (`sanity 6/6`, `garbled 0/0`):

| Setup | Host `min OS_free` | `pp512` / `pp8192` (tok/s) | `tg128` (`CV%`) | `real T=0 / T=0.7` (tok/s) | `depth 0 / 48k` dec (tok/s, `n=1`) |
| :--- | ---: | ---: | ---: | ---: | :--- |
| Native `Strata 0.1.81` direct (`Unbounded`, defaults, `55.3 GiB` free, shipped `STRP`) | `0.33 GiB` (`341 MiB`) | **`232.19`** / `1,042.06` | **`41.80`** (`8.4%`) | `43.60 / 40.24` | `28.05 / 38.93` |
| `Accord` single-host `B0b_clean` (`Unbounded`, `57.0 GiB` free, `50.71 GiB` pinned, `profile=none`) | `1.98 GiB` (`2,025 MiB`) | `154.99` / **`1,334.33`** | `41.33` (`24.4%`) | **`51.08 / 48.51`** | `28.48` / **`50.10`** |
| `Accord` single-host `B0a` (`30 GiB` cap, `profile=none`) | `12.77 GiB` (`13,075 MiB`) | `87.92` / `1,048.67` | `27.09` (`53.0%`) | `41.48 / 41.06` | `17.10 / 41.77` |
| `Accord` 2-Host EP `B1a` (`30+22 GiB`, `profile=none`, `remote_prefill=off`) | `14.38 GiB` (`14,726 MiB`) | `88.02` / `1,053.99` | `29.61` (`6.1%`) | `31.09 / 29.60` | `26.12 / 24.73` |
| **`Accord` 2-Host EP `B1b` (`30+22 GiB`, `EMA`, `remote_prefill=off`)** | **`14.14 GiB` (`14,483 MiB`)** | `91.08` / `1,001.94` | `35.70` (**`3.5%`**) | `43.73 / 41.73` | **`30.54`** / `37.80` |
| `Accord` 2-Host EP `B1c` (`30+22 GiB`, `EMA`, `remote_prefill=on`) | `14.02 GiB` (`14,354 MiB`) | `125.37` / `158.12` | `35.66` (`8.4%`) | `45.19 / 43.60` | `30.13 / 41.43` |

- **Host RAM headroom at native speed**: `B1b` (`30+22 GiB` EP with EMA) matches bare-metal upstream `Strata` default throughput (`43.73` vs `43.60 tok/s` `real T=0`; `41.73` vs `40.24 tok/s` `T=0.7`) while keeping `14.14 GiB` (`14,483 MiB`) free on the host vs `0.33 GiB` (`341 MiB`) for native `Strata` direct, reaching `85.6%` of 100%-resident single-host `B0b_clean` (`51.08 tok/s`).
- **Peak single-host throughput**: When `57 GiB` of free RAM is available to pin `50.71 GiB` (`B0b_clean`), single-host unbounded execution wins peak `real` (`51.08 tok/s`), `pp8192` (`1,334.33 tok/s`), and `depth 48k` (`50.10 tok/s`), leaving `1.98 GiB` `min OS_free`.
- **Short/medium prompt TTFT**: Native `Strata` direct leads `pp512` (`232.19` vs `91.08 tok/s`) and `pp2048` (`527.57` vs `264.35 tok/s`) because native `Strata` scales prefill loans to prompt length (`STRATA_PREFILL_TAIL_LOAN`), whereas `accord-engine-strata` borrows full `8192`-aligned chunks once prompts reach `65+` tokens.
- **No-profile EP (`B1a`) vs EMA (`B1b`)**: Without an EMA profile, `B1a` hits `31.09 tok/s` `real T=0` (`tg128 29.61 tok/s`). Loading the `ACRDEMA1` profile cuts remote dispatches roughly in half (`330,989` to `164,241`) and reduces exposed remote wait by `66.9%`, raising `real T=0` to `43.73 tok/s` and tightening `tg128` CV to `3.5%`.
- **`remote_prefill=on` (`B1c`)**: Slightly improves `pp512` (`125.37` vs `91.08 tok/s`) and `real` (`45.19` vs `43.73 tok/s`), but bottlenecks long-context prefill over 1GbE (`pp8192` drops from `1,001.94` to `158.12 tok/s`). Keep `remote_prefill=off` when long prefill speed matters.

## Notes / Hardware Quirks

- **EMA profile provenance**: `B1b` loaded an MIT `ACRDEMA1` v1 profile (`sha256:1885aee2275208da815a3631fc81b7593e3916e8904eb23f8a73030ccf12f843`, `updates=10`, `nonzero=21569/24576`) generated on a separate 2026-12-11 Japanese corpus prior to `accord_bench.py`. Sudden domain or language shifts lose initial routing benefit until the online EMA adapts.
- **Host environment variables**: Export `STRATA_UNBUFFERED_LOAD=1` (prevents Windows mapped working set growth during the ~20 GiB remote expert transfer) and `STRATA_PROFILE_EMA_PATH=/path/to/profile.ema` on the host before starting `accord up`.
- **Windows pagefile for single-host unbounded comparison**: Reproducing `B0b_clean` on 64 GiB Windows 11 required `C:\pagefile.sys` initial size `32,768 MB` (`95.75 GiB` commit limit) so Windows commit limits do not clamp `VirtualLock` before `50.71 GiB` is pinned.
