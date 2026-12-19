# 2-Host Same-Engine `accord-engine-llamacpp` PP — Qwen3.6-35B-A3B (`Q4_K_M`)

Status: measured

## Metadata

| Field | Value |
| :--- | :--- |
| Date | 2026-12-18 (`2026-12-18T11:08:55Z`) |
| Author | @X8Z-poker |
| Topology | 1 Host + 1 Worker (2 nodes, same-engine PP) |
| Link / Network | Wired 1GbE LAN (`1000 Mbps`, TCP) |
| Host HW / OS / Engine | Core i5-14600K (`20T`) / RTX 4070 Ti SUPER 16 GiB (`sm_89`, `--vram-reserve-mib 1728`) / 64 GiB DDR4 (`65,277 MiB`) / Windows 11 / `accord-engine-llamacpp` (`llama.cpp` `5dbb1917`, `ggml/` zero-diff) |
| Workers HW / OS / Engine | Ryzen 7 5825U (`8T` CPU AVX2) / 32 GiB DDR4 / Ubuntu 24.04 / `accord-engine-llamacpp` (`llama.cpp` `5dbb1917`) |
| Model & Quant | `Qwen3.6-35B-A3B` (`Q4_K_M`, `19.02 GiB`, 40 layers, 256 experts, 8 active/tok) |
| Mode (PP / EP) | PP (`25 + 15` layers, `HeadOutput`, `wire_quant = q8_0`, `mmap`, `--drafter none`) |
| Common Settings | `ctx = 16384`, `kv = q8`, `thinking = false`, `session_cache_ram = "0B"`, `0` Host PC CPU RAM layers, `--suite quick --warmup 1 --repeats 3 --bust-cache` |

## Headline Results

- **Status**: `complete` (`sanity`: `6/6` PASS, `garbled`: `0/0`)
- **Startup / Warm restart**: `78.19 s` (slice transfer `69.87 s`) / `8.32 s`
- **PP (`pp512` / `pp2048`)**: `170.03` (`162.49–176.66`, CV `4.2%`, TTFT `3.354 s`, `545` tok) / `162.33 tok/s` (`160.49–163.72`, CV `1.0%`, TTFT `12.786 s`, `2052` tok)
- **TG (`tg128`, `T=0`)**: `24.10 tok/s` (`23.44–28.18`, CV `10.2%`, TTFT `0.628 s`)
- **Real decode median (`T=0`, `max_tokens=300`, `n=12`)**: `22.95 tok/s` (`22.34–23.19`, CV `1.1%`, TTFT `0.706 s`)
  - Per-prompt (`code / en_tech / ja_design / ja_tech`): `23.05 / 22.77 / 23.07 / 22.89 tok/s`
- **Host free RAM**: `26,558.62 MiB` start / `26,145.66 MiB` min (`25.5 GiB` min)
- **VRAM peak**: `14,060.0 MiB`
- **Mini-PC worker memory**: `RssAnon 6,699 MiB` / `RssFile 7,055 MiB` / `VmRSS 13,754 MiB` / `VmSwap 0 MiB` / `MemAvailable_min 18,110 MiB`

## Single-Machine & Cross-Mode Baseline Comparison (`llama.cpp` `5dbb1917`)

All comparison arms below use identical upstream `ggml-org/llama.cpp` commit `5dbb1917` kernels under the same benchmark suite (`sanity 6/6`, `garbled 0/0`):

| Setup | Cold / Warm Load | `pp2048` (tok/s) | `tg128` (tok/s) | `real T=0` (tok/s) | PC VRAM / Mini-PC `MemAvail_min` (MiB) |
| :--- | ---: | ---: | ---: | ---: | :--- |
| Single-PC baseline (`25L` GPU + `15L` CPU RAM, `18T`) | `8.47 s` / `—` | `718.94` | `59.62` | `61.15` | `14,835` / `—` (single host, Host `min OS_free 15,124`) |
| Upstream `ggml-rpc` (`25+15L`, plaintext TCP, `8T`) | `79.95 s` (no `-c`) / `39.04 s` (`-c`) | `147.62` | `14.83` | `14.90` | `13,733` / `17,122` |
| **`Accord` PP (`--drafter none`, `25+15L`, `mmap`)** | `78.19 s` / `8.32 s` | `162.33` | `24.10` | `22.95` | `14,060` / `18,110` |
| `Accord` PP (`--drafter none`, `25+15L`, `--no-mmap`) | `—` / `8.99 s` | `153.48` | `22.34` | `21.73` | `14,057` / `17,650` |
| `Accord` PP + `Q4_0` MTP (`25+15L`, `mmap`, Accord-only) | `—` / `10.18 s` | `154.51` | **`31.88`** | **`33.70`** | `14,210` / `18,214` |
| `Accord` EP (`--drafter none`, `40%` remote = `4,080` exp) | `96.63 s` / `—` | **`204.13`** | `26.22` | `27.00` | `12,858` / `18,015` |

- **Versus single-PC baseline**: When host RAM has `15 GiB` available for 15 CPU-offloaded MoE layers, single-machine execution (`61.15 tok/s`) is much faster. Distributed PP/EP is for preserving host RAM headroom or running models that exceed single-host memory.
- **Versus upstream `ggml-rpc`**: On identical `5dbb1917` kernels with `--drafter none`, `Accord` PP (`22.95 tok/s`) is `1.54×` faster and `Accord` EP (`27.00 tok/s`) is `1.81×` faster than `ggml-rpc` (`14.90 tok/s`) over authenticated `HMAC-SHA256` TCP, with warm restarts in `8.32 s` vs `79.95 s` (`39.04 s` with `rpc-server -c`). Adding Accord-only `Q4_0` MTP drafting reaches `33.70 tok/s` `real`.

## Notes / Hardware Quirks

- **Windows `ggml-rpc` stack overflow**: On Windows MSVC (1 MiB default stack), upstream `llama-server --rpc` hit `STATUS_STACK_OVERFLOW` (`0xC00000FD`) during recursive graph serialization on 40-layer `qwen35moe`. The upstream baseline binary required `editbin /STACK:16777216` with no source edits.
- **Linux `mmap` vs `--no-mmap` memory accounting**: In default `mmap` mode (`VmRSS 13,754 MiB`), Linux splits RSS into `RssAnon 6,699 MiB` and reclaimable `RssFile 7,055 MiB`, leaving `988 MiB` more `MemAvailable` than `ggml-rpc` (`18,110` vs `17,122 MiB`). Passing `--no-mmap` drops `VmRSS` to `7,274 MiB` (`RssAnon 7,265` / `RssFile 9 MiB`, `MemAvailable_min 17,650 MiB`) at `21.73 tok/s`.
- **Host `OS_free` note**: In the 7-arm run, `a0_rpc` and `a1_pp_mmap` started from different pre-launch desktop free RAM (`19,698` vs `26,559 MiB`); both kept `0` host CPU MoE layers.
