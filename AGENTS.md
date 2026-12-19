# AGENTS.md — accord-bench

Read and follow [CLAUDE.md](CLAUDE.md) for the full step-by-step workflow to gather hardware metadata, run `accord_bench.py`, format `report/YYYY-MM-DD_<slug>/`, update the report table, and validate before opening a PR.

## Five Non-Negotiable Rules

1. **Ask before acting**: Confirm the contributor's display name, consent to publish hardware specs, and command execution permission before running commands or modifying files.
2. **Never edit metrics by hand**: Copy `entry.json` verbatim from `accord_bench.py`. Do not alter benchmark numbers, counts, or status fields.
3. **Redact all private identifiers**: Never include RFC 1918 (`10/8`, `172.16/12`, `192.168/16`) or CGNAT (`100.64/10`) IPs, hostnames, MAC addresses, serial numbers, home paths (`C:\Users\<user>`, `/home/<user>`, `/Users/<user>`), or API/private keys. Use `127.0.0.1` or RFC 5737 `TEST-NET` (`192.0.2.x`) for examples and sanitized configs.
4. **Never commit weights, binaries, or raw logs**: Do not stage `.gguf`, `.bin`, executables, libraries, archives, raw server logs, or any file larger than 2 MiB.
5. **Validate before opening a PR**: Run `python scripts/validate_report.py` and confirm 0 errors before committing or creating a PR.
