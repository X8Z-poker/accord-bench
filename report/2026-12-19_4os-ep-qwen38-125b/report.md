# 4-OS × 4-Accelerator MoE EP — Qwen3.8-Flash-Next 125B (`UD-IQ4_XS`)

Status: measured

## Metadata

| Field | Value |
| :--- | :--- |
| Date | 2026-12-19 (`2026-12-19T00:07:12Z`) |
| Author | @X8Z-poker |
| Topology | 1 Host + 3 EP Workers (4 OSes × 4 accelerators, `K=0`, EMA, `remote_prefill = off`) |
| Link / Network | Mixed wired: 1GbE LAN (Mini-PC, `91.5 MiB/s`), USB 3.2 CDC-NCM (iPad, `164.4 MiB/s`), USB 2.0 AOA via `accord-usb-bridge` (Android, `19.3 MiB/s`) |
| Host HW / OS / Engine | Core i5-14600K (`20T`) / RTX 4070 Ti SUPER 16 GiB (`sm_89`, `--vram-reserve 1728`) / 64 GiB DDR4 / Windows 11 / `accord-engine-strata` (`CUDA 0..48`, `28 GiB` host RAM cap, `DFlash2`, `ACRDEMA1` EMA profile, `STRATA_UNBUFFERED_LOAD=1`) |
| Workers HW / OS / Engine | (1) Ubuntu 24.04 Mini-PC: Ryzen 7 5825U (`8T` CPU AVX2, 32 GiB DDR4, `accord-engine-llamacpp`, `14 GiB` cap, `42L` / `6,219` exp)<br>(2) iPadOS: iPad Air M3 (8 GiB UMA, Metal GPU, `accord-engine-llamacpp` in-process, `4.71 GiB` cap, `5L` / `1,961` exp)<br>(3) Android: Nothing Phone (3) (`SM8735`, Hexagon HTP v73 2-session `HTP0:0,HTP0:1`, `threads=6`, 16 GiB RAM, `accord-engine-experimental-mobile`, `hexagon_transcode=off`, native `IQ4_XS`, `2.94 GiB` assigned / `5.45 GiB` cap, `3L` / `1,102` exp) |
| Model & Quant | `Qwen3.8-Flash-Next-UD-IQ4_XS` (`48` layers × `512` experts) + `DFlash2` (`Qwen3.8-Flash-Next-DFlash2-q4_0-selq4.gguf`) |
| Mode (PP / EP) | EP (`28 GiB` host cap + `21.65 GiB` / `9,282` remote experts across 3 workers, `0` uncovered, `K=0` tier-first packing) |
| Common Settings | `ctx = 65536`, `kv = q8`, `wire_quant = q8_0`, `thinking = false`, `session_cache_ram = "0B"`, `max_chunk = 8192`, `--warmup 1 --repeats 3 --bust-cache` |

## Headline Results (`Arm 2`: `4-OS EP K=0 EMA`)

- **Status**: `complete` (`sanity`: `6/6` PASS, `garbled`: `0/0`)
- **Startup**: `214.03 s` (iPad `29.34 s`, Android `156.20 s`, Mini-PC `156.57 s`; `9,282` remote experts / `21.65 GiB`, `0` uncovered)
- **PP (`pp512` / `pp2048` / `pp8192`)**:
  - `pp512` (`542` tok): `78.42 tok/s` (`78.05–88.54`, CV `7.3%`, TTFT `6.944 s`)
  - `pp2048` (`2052` tok): `228.73 tok/s` (`212.23–234.56`, CV `5.1%`, TTFT `8.971 s`)
  - `pp8192` (`8194` tok): `925.30 tok/s` (`655.37–957.15`, CV `19.6%`, TTFT `8.583 s`)
- **TG (`tg128`, `T=0`)**: `23.22 tok/s` (`21.53–23.76`, CV `5.1%`, TTFT `4.618 s`)
- **Real decode median (`max_tokens=600`, `n=12` per temp)**:
  - `T=0`: `30.42 tok/s` (`25.10–32.30`, CV `8.2%`, TTFT `4.345 s`; breakdown `code / en_tech / ja_design / ja_tech`: `31.74 / 29.56 / 26.22 / 31.67 tok/s`)
  - `T=0.7` (`top_p=0.9`): `28.20 tok/s` (`22.21–31.37`, CV `11.3%`, TTFT `4.320 s`; breakdown: `30.43 / 27.20 / 23.33 / 30.36 tok/s`)
- **Context depth ladder (`0 / 8k / 24k / 48k`, `T=0`, `max_tokens=256`, `n=1`)**:
  - Decode: `19.40 / 20.41 / 18.26 / 25.00 tok/s`
  - Prefill (`8k / 24k / 48k`): `949.00 / 890.12 / 1,010.27 tok/s` (TTFT `1.305 / 8.486 / 28.029 / 49.003 s`)
- **Host free RAM**: `22,618.18 MiB` start / `19,941.31 MiB` min (`19.5 GiB` / `19,941 MiB`)
- **VRAM peak**: `14,243.0 MiB` (`2,874` cache slots, `6.59 GiB`; cumulative `vram_hit 52.5%`, `file_rd 90,376`)
- **Worker telemetry**:
  - Mini-PC: `RssAnon 14,387.1 / RssFile 8.0 / VmRSS 14,395.1 / VmSwap 0.0 MiB`, `MemAvailable_post 10,901 MiB` (`10.65 GiB`)
  - iPad Air M3: `thermal nominal`, `battery 90%` (charging), `worker_rss 118.4 MiB`, `metal_ws 5.33 GiB`
  - Nothing Phone (3): `temp 29.0 °C`, `battery 100%`, `MemAvailable_post 6.10 GiB`, `app_RSS 224.0 MiB`

## Cross-Topology Comparison (`4-OS EP` vs `4-OS PP` vs `2-Host EP`)

All arms ran on the identical `Qwen3.8-Flash-Next-UD-IQ4_XS` (`ctx=65536`, `kv=q8`, `wire_quant=q8_0`) under `accord_bench.py` (`sanity 6/6`, `garbled 0/0`):

| Setup | Host `min OS_free` | `pp8192` (tok/s) | `tg128` (`CV%`) | `real T=0 / T=0.7` (tok/s) | `depth 48k` dec / pp (tok/s) |
| :--- | ---: | ---: | ---: | ---: | :--- |
| **`4-OS EP K=0` (this report, `28G` host + 3 workers, `EMA`)** | **`19,941 MiB`** | `925.30` | `23.22` (`5.1%`) | **`30.42 / 28.20`** | **`25.00` / `1,010.27`** |
| `4-OS EP K=7` (`28G` host + `13.38G` Mini-PC + `2.82G` iPad + `5.45G` NP3, `EMA`) | `19,186 MiB` | `946.13` | `23.24` (`4.2%`) | `29.44 / 28.01` | `20.15 / 977.53` |
| `4-OS PP (HeadOutput, DFlash2, n_rs_seq=7)` (`0..32` CUDA + `32..34` POCO F7 Hex + `34..47` CPU `8T` + `47..48` Metal) | `14,598 MiB` | `65.44` | `15.26` (`5.1%`) | `14.68 / 14.38` | `12.04 / 72.00` |
| `4-OS PP (drafter=none)` (`0..32` CUDA + `32..34` NP3 Hex + `34..47` CPU `8T` + `47..48` Metal) | `15,722 MiB` | `67.89` | `11.26` (`3.8%`) | `10.49 / 10.52` | `10.40 / 74.42` |
| `2-Host EP B1b` (`30G` host + `22G` Mini-PC, `EMA`) | `14,483 MiB` | `1,001.94` | `35.70` (`3.5%`) | `43.73 / 41.73` | `37.80 / 1,111.04` |

- **4-OS EP (`K=0`, `DFlash2`) vs same-drafter 4-OS PP (`DFlash2`, `n_rs_seq=7`)**:
  - **Decode**: `30.42` vs `14.68 tok/s` (`real T=0`, **`2.07×`** faster) and `28.20` vs `14.38 tok/s` (`T=0.7`, **`1.96×`** faster), while leaving **`+5.2 GiB`** more host RAM free (`19,941` vs `14,598 MiB`).
  - **Prefill**: `pp8192 925.30` vs `65.44 tok/s` (**`14.1×`** faster) and `depth 48k pp 1,010.27` vs `72.00 tok/s` (**`14.0×`** faster, `49.0 s` vs `687.6 s` TTFT) because `remote_prefill=off` keeps full 48-layer prompt processing on host CUDA rather than passing every token serially through USB 2.0 AOA and CPU stages.
  - **PP speculative rollback (`n_rs_seq=7`)**: Before `n_rs_seq=7`, `DFlash2` in 4-OS PP hit `llama_memory_seq_rm rollback failed` on hybrid DeltaNet layers (`34..47`), so the earlier PP baseline ran with `--drafter none` (`10.49 / 10.52 tok/s`). With `n_rs_seq=7` enabled in v0.6.0, `4-OS PP (DFlash2)` completed all `6,452` windows (`2,463` rollback tokens across `1,366` windows, `0` errors), boosting `real T=0 / T=0.7` by `+39.9% / +36.7%` over `drafter=none`.
- **Why `K=0` beat `K=7`**: `K=7` forced 7 shared layers (`5.45 GiB`) onto the slower USB 2.0 AOA Android link, whereas `K=0` packs high-bandwidth Mini-PC (`14.00 GiB`) and iPad (`4.71 GiB`) first and places only the coldest `2.94 GiB (3L)` on Android. That cut Android dispatches by `42.4%`, iPad dispatches by `29.2%`, total exposed remote wait by `11.7%`, and startup time by `34.8%` (`214.03 s` vs `328.14 s`).
- **Vs 2-Host EP `B1b`**: When a single 1GbE worker has `22 GiB` available, `B1b` is faster (`43.73` vs `30.42 tok/s`). Spreading across 3 heterogeneous workers leaves `5.46 GiB` more host free RAM (`19,941` vs `14,483 MiB`) and `5.43 GiB` more Mini-PC free RAM (`10,901` vs `5,472 MiB`) while sustaining `30.42 tok/s` with `0` garbled output.

## Notes / Hardware Quirks

- **Thermal and power stability**: Across the full benchmark run, the iPad Air M3 remained in `thermal = nominal` (`battery 90%`, charging) and Nothing Phone (3) stayed at `29.0 °C` (`battery 100%`).
- **Hexagon 3D slab headroom (`--max-ram-gib`)**: On `SM8735` Hexagon HTP, 3D tensor slab allocation expands by ~`1.059×` over raw `q8_0` expert bytes. When capping Android at `5.45 GiB` on the host, the Android worker must allow `--max-ram-gib 5.8` (matching `K=7` observation) or `on_assign` returns `kAcrdErrOom (-2)`.
- **USB loopback port matching**: `accord-usb-bridge serve --auto-switch` (Android USB 2.0 AOA) and `usbmuxd` / `iproxy` (when forwarding iOS over loopback) require matching host-forwarded and device-side fixed ports (`30550` / `30551` / `30552`, or shifted e.g. `30560` / `30561` / `30562` if both devices share loopback). Here, iPad used USB 3.2 CDC-NCM directly while Android used USB 2.0 AOA loopback (`127.0.0.1:30550`).
- **EMA profile provenance**: Loaded the same `ACRDEMA1` v1 profile (`sha256:1885aee2275208da815a3631fc81b7593e3916e8904eb23f8a73030ccf12f843`) via `STRATA_PROFILE_EMA_PATH`, paired with `STRATA_UNBUFFERED_LOAD=1`.
