# accord-bench

[English](README.md) · **日本語**

[Accord](https://github.com/X8Z-poker/Accord) 向けのコミュニティ実測ベンチマーク・ハードウェア動作確認レポート集です（`bench-of-us` を参考に構成しています）。

## 募集しているレポート

実測ベンチマークとハードウェア構成レポートのどちらも歓迎します。

- **ベンチマーク実測レポート**: `Accord/tools/accord_bench.py` の計測結果を含みます（`report.md`、`entry.json`、および任意でサニタイズ済み `cluster.toml`）。
- **動作確認・構成レポート**: 計測なしでも有用です（`report.md` に `Status: hardware-only` を記載）。特に開発者手元にない未計測環境の報告を歓迎します。
  - Mac Studio / Apple Silicon 大容量メモリ機
  - AMD Strix Halo / NVIDIA DGX Spark
  - NVIDIA（CUDA）+ AMD（Vulkan / ROCm）混在構成
  - マルチ GPU 構成や大容量 RAM の Xeon サーバー
  - Android / iPadOS / iOS モバイルワーカー構成

## 参加方法

### AI コーディングエージェントを使う場合

Claude Code、Codex、OpenCode、Antigravity などで使えます。

1. このリポジトリを Fork・Clone します。
2. エージェントへ `AGENTS.md` と `CLAUDE.md` に沿って作業するよう依頼します。
   > 「Run Accord benchmark and prepare a report PR」
3. 生成された `report/YYYY-MM-DD_<slug>/` と `README.md` の追記行を確認し、Pull Request を作成します。

### 手動で作成する場合

1. `report/YYYY-MM-DD_<slug>/` フォルダを作成します（英小文字・数字・`-`・`_` のみ）。
2. 起動中の Accord（`http://127.0.0.1:8080`）に対して `Accord/tools/accord_bench.py` を実行し、出力された `entry.json` をフォルダへコピーします。
3. `report.md`（および任意でサニタイズ済み `cluster.toml`）を作成します。
4. 下の「レポート一覧」の先頭へ 1 行追記します。
5. `python scripts/validate_report.py` を実行し、終了コード `0` を確認します。
6. Pull Request を作成します。

## レポート一覧

| Date | Setup / Topology | Model & Quant | Mode | Real Decode (tok/s) | Host Free RAM | Report | Author |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
<!-- Add new report rows right below this line (newest first). -->
| 2026-12-19 | Win11 RTX 4070 TiS + Mini-PC 5825U + iPad Air M3 + Android NP3 (4-OS) | Qwen3.8-Flash-Next 125B UD-IQ4_XS | EP (28G cap + 21.65G) | 30.42 (T=0) / 28.20 (T=0.7) | 19.5 GiB | [report](report/2026-12-19_4os-ep-qwen38-125b/report.md) | @X8Z-poker |
| 2026-12-18 | Win11 RTX 4070 TiS (Strata) + Ubuntu 5825U (llamacpp 8T) | Qwen3.8-Flash-Next 125B UD-IQ4_XS | EP (30G+22G, EMA) | 43.73 (T=0) / 41.73 (T=0.7) | 14.1 GiB | [report](report/2026-12-18_2host-ep-qwen38-125b-ram-capped/report.md) | @X8Z-poker |
| 2026-12-18 | Win11 RTX 4070 TiS (Strata) + Ubuntu 5825U (llamacpp 8T) | Qwen4-35B-A3B UD-Q4_K_XL | PP (32+8L, MTP) | 49.43 (T=0) | 28.5 GiB | [report](report/2026-12-18_2host-strata-llamacpp-pp-qwen4-35b/report.md) | @X8Z-poker |
| 2026-12-18 | Win11 RTX 4070 TiS + Ubuntu 5825U (llamacpp 8T) | Qwen3.6-35B-A3B Q4_K_M | PP (25+15L) | 22.95 (T=0) | 25.5 GiB | [report](report/2026-12-18_2host-llamacpp-pp-qwen36-35b/report.md) | @X8Z-poker |

## プライバシー・衛生ルール

提出物はすべて `python scripts/validate_report.py` を通過する必要があります。

- **プライベート IP・オーバーレイ IP 禁止**: RFC 1918（`10/8`、`172.16/12`、`192.168/16`）および CGNAT（`100.64/10`）は載せないでください。例示には `127.0.0.1` または RFC 5737 `TEST-NET`（`192.0.2.x`）を使います。
- **個人・端末識別情報の削除**: ホスト名、シリアル番号、MAC アドレス、API キー、ホームパス（`C:\Users\<user>`、`/home/<user>`、`/Users/<user>`）は削除します。
- **モデル重み・バイナリ・生ログ禁止**: `.gguf`、`.bin`、実行ファイル、アーカイブ、生サーバーログ、2 MiB 超のファイルはコミットしないでください。
- **計測値の手編集禁止**: `entry.json` は `accord_bench.py` の出力をそのままコピーします。

## 関連リポジトリ（MIT）

- [`X8Z-poker/Accord`](https://github.com/X8Z-poker/Accord) — コーディネータ、CLI、`ACRD` プロトコル、C-ABI v4、OpenAI 互換ゲートウェイ、Chat UI
- [`X8Z-poker/accord-engine-llamacpp`](https://github.com/X8Z-poker/accord-engine-llamacpp) — `llama.cpp` プラグイン（PP および `--accord-expert-worker` EP）
- [`X8Z-poker/accord-engine-strata`](https://github.com/X8Z-poker/accord-engine-strata) — `Strata` プラグイン（CUDA / HIP ホスト・ステージ）
- [`X8Z-poker/accord-engine-experimental-mobile`](https://github.com/X8Z-poker/accord-engine-experimental-mobile) — Hexagon DSP・UMA 調整入りモバイル向け `llama.cpp` プラグイン（best-effort）
