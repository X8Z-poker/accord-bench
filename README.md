# accord-bench

**English** · [日本語](README.ja.md)

Community hardware compatibility and benchmark reports for [Accord](https://github.com/X8Z-poker/Accord), inspired by `bench-of-us`.

## What to Submit

We welcome both measured benchmark runs and hardware-compatibility / topology reports:

- **Full benchmark reports**: measured with `Accord/tools/accord_bench.py`, containing `report.md`, `entry.json`, and optionally a sanitized `cluster.toml`.
- **Hardware-compatibility / bring-up reports**: useful even without full benchmark runs (mark `Status: hardware-only` in `report.md`). Unmeasured targets are especially helpful:
  - Mac Studio / Apple Silicon high-memory systems
  - AMD Strix Halo / NVIDIA DGX Spark systems
  - Mixed NVIDIA (CUDA) + AMD (Vulkan / ROCm) clusters
  - Multi-GPU rigs and high-RAM Xeon servers
  - Android / iPadOS / iOS mobile workers

## How to Participate

### With an AI Coding Agent

Works with Claude Code, Codex, OpenCode, Antigravity, and similar agents:

1. Fork and clone this repository alongside your working `Accord` cluster.
2. Ask your agent to follow `AGENTS.md` and `CLAUDE.md`:
   > "Run Accord benchmark and prepare a report PR."
3. Review the generated `report/YYYY-MM-DD_<slug>/` files and `README.md` row, then open a Pull Request.

### Manually

1. Create a folder `report/YYYY-MM-DD_<slug>/` (lowercase ASCII, digits, `-`, `_`).
2. Run `Accord/tools/accord_bench.py` against your running Accord gateway (`http://127.0.0.1:8080`) and copy `entry.json` into the folder.
3. Add `report.md` (and optionally a sanitized `cluster.toml`).
4. Add 1 row at the top of the Report Table below.
5. Run `python scripts/validate_report.py` and confirm it exits with `0`.
6. Open a Pull Request.

## Report Table

<!-- Add new report rows at the top of the table below (newest first). -->

| Date | Setup / Topology | Model & Quant | Mode | Real Decode (tok/s) | Host Free RAM | Report | Author |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 2026-12-19 | Win11 RTX 4070 TiS + Mini-PC 5825U + iPad Air M3 + Android NP3 (4-OS) | Qwen3.8-Flash-Next 125B UD-IQ4_XS | EP (28G cap + 21.65G) | 30.42 (T=0) / 28.20 (T=0.7) | 19.5 GiB | [report](report/2026-12-19_4os-ep-qwen38-125b/report.md) | @X8Z-poker |
| 2026-12-18 | Win11 RTX 4070 TiS (Strata) + Ubuntu 5825U (llamacpp 8T) | Qwen3.8-Flash-Next 125B UD-IQ4_XS | EP (30G+22G, EMA) | 43.73 (T=0) / 41.73 (T=0.7) | 14.1 GiB | [report](report/2026-12-18_2host-ep-qwen38-125b-ram-capped/report.md) | @X8Z-poker |
| 2026-12-18 | Win11 RTX 4070 TiS (Strata) + Ubuntu 5825U (llamacpp 8T) | Qwen4-35B-A3B UD-Q4_K_XL | PP (32+8L, MTP) | 49.43 (T=0) | 28.5 GiB | [report](report/2026-12-18_2host-strata-llamacpp-pp-qwen4-35b/report.md) | @X8Z-poker |
| 2026-12-18 | Win11 RTX 4070 TiS + Ubuntu 5825U (llamacpp 8T) | Qwen3.6-35B-A3B Q4_K_M | PP (25+15L) | 22.95 (T=0) | 25.5 GiB | [report](report/2026-12-18_2host-llamacpp-pp-qwen36-35b/report.md) | @X8Z-poker |

## Privacy & Hygiene Rules

All submitted files must pass `python scripts/validate_report.py`:

- **No private or overlay IPs**: redact RFC 1918 (`10/8`, `172.16/12`, `192.168/16`) and CGNAT (`100.64/10`) addresses. Use `127.0.0.1` or RFC 5737 `TEST-NET` (`192.0.2.x`).
- **No personal or machine identifiers**: redact hostnames, serial numbers, MAC addresses, API keys, and home paths (`C:\Users\<user>`, `/home/<user>`, `/Users/<user>`).
- **No weights, binaries, or raw logs**: never commit `.gguf`, `.bin`, executables, archives, raw server logs, or files larger than 2 MiB.
- **No hand-edited metrics**: copy `entry.json` directly from `accord_bench.py` output.

## Related Repositories (MIT)

- [`X8Z-poker/Accord`](https://github.com/X8Z-poker/Accord) — Coordinator, CLI, `ACRD` protocol, C-ABI v4, OpenAI-compatible gateway, Chat UI
- [`X8Z-poker/accord-engine-llamacpp`](https://github.com/X8Z-poker/accord-engine-llamacpp) — `llama.cpp` plugin (PP & `--accord-expert-worker` EP)
- [`X8Z-poker/accord-engine-strata`](https://github.com/X8Z-poker/accord-engine-strata) — `Strata` plugin (CUDA / HIP host & stage)
- [`X8Z-poker/accord-engine-experimental-mobile`](https://github.com/X8Z-poker/accord-engine-experimental-mobile) — Mobile `llama.cpp` plugin with Hexagon DSP & UMA tuning (best-effort)
