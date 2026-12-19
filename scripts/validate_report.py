#!/usr/bin/env python3
"""Validate accord-bench report folders, entry.json schemas, README links, and OPSEC hygiene."""

from __future__ import annotations

import argparse
import datetime as dt
import ipaddress
import json
import re
import sys
from pathlib import Path

EXPECTED_SCHEMA_VERSION = "1.0.0"
ALLOWED_ENTRY_STATUS = frozenset({"complete", "partial", "nonconforming"})
MAX_FILE_BYTES = 2 * 1024 * 1024
FORBIDDEN_EXTENSIONS = frozenset(
    {".gguf", ".bin", ".exe", ".dll", ".so", ".dylib", ".apk", ".ipa", ".zip"}
)

DIR_NAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_([a-z0-9][a-z0-9_-]*)$")
HARDWARE_ONLY_RE = re.compile(
    r"(?im)^\s*(?:[-*]\s*)?(?:\*\*)?Status(?:\*\*)?\s*:\s*hardware-only\b"
    r"|\|\s*Status\s*\|\s*hardware-only\s*\|"
)

IPV4_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
FORBIDDEN_IPV4_NETS = (
    ipaddress.IPv4Network("10.0.0.0/8"),
    ipaddress.IPv4Network("172.16.0.0/12"),
    ipaddress.IPv4Network("192.168.0.0/16"),
    ipaddress.IPv4Network("100.64.0.0/10"),
)

WIN_USER_PATH_RE = re.compile(r"[A-Za-z]:(?:\\|/)Users(?:\\|/)([^\\/\s\"'`(),、）]+)")
UNIX_USER_PATH_RE = re.compile(r"(?<![A-Za-z0-9_.-])/(?:home|Users)/([^/\s\"'`(),、）]+)")
ALLOWED_PLACEHOLDER_USERS = frozenset({"<user>", "user", "your-user", "username", "accord"})

API_KEY_PATTERNS = (
    ("OpenAI/provider API key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("GitHub PAT", re.compile(r"\bghp_[A-Za-z0-9]{20,}\b")),
    ("GitHub fine-grained PAT", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    (
        "PEM private key",
        re.compile(r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----"),
    ),
)


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _rel(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def scan_text_for_leaks(path: Path, root: Path, text: str) -> list[str]:
    """Scan lines of text for private IPs, home paths, and secret tokens."""
    errors: list[str] = []
    rel = _rel(path, root)
    for lineno, line in enumerate(text.splitlines(), start=1):
        for match in IPV4_RE.finditer(line):
            raw_ip = match.group(0)
            try:
                addr = ipaddress.IPv4Address(raw_ip)
            except ipaddress.AddressValueError:
                continue
            if any(addr in net for net in FORBIDDEN_IPV4_NETS):
                errors.append(
                    f"{rel}:{lineno}: private or CGNAT IPv4 address '{raw_ip}' is not allowed "
                    "(use 127.0.0.1 or 192.0.2.x)"
                )

        for match in WIN_USER_PATH_RE.finditer(line):
            username = match.group(1)
            if username.lower() not in ALLOWED_PLACEHOLDER_USERS:
                errors.append(
                    f"{rel}:{lineno}: Windows user home path '{match.group(0)}' is not allowed"
                )

        for match in UNIX_USER_PATH_RE.finditer(line):
            username = match.group(1)
            if username.lower() not in ALLOWED_PLACEHOLDER_USERS:
                errors.append(
                    f"{rel}:{lineno}: Unix home path '{match.group(0)}' is not allowed"
                )

        for label, pattern in API_KEY_PATTERNS:
            if pattern.search(line):
                errors.append(f"{rel}:{lineno}: potential {label} detected")

    return errors


def validate_entry_json(entry_path: Path, root: Path) -> list[str]:
    """Validate entry.json against Accord/tools/accord_bench.py schema."""
    errors: list[str] = []
    rel = _rel(entry_path, root)

    try:
        raw = entry_path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        return [f"{rel}:1: invalid UTF-8 ({exc})"]

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        return [f"{rel}:{exc.lineno}: invalid JSON ({exc.msg})"]

    if not isinstance(data, dict):
        return [f"{rel}:1: entry.json root must be a JSON object"]

    required_keys = (
        "schema_version",
        "timestamp_utc",
        "status",
        "model",
        "metrics",
        "telemetry",
        "missing_count",
    )
    for key in required_keys:
        if key not in data:
            errors.append(f"{rel}:1: missing required key '{key}'")

    if "schema_version" in data:
        sv = data["schema_version"]
        if not isinstance(sv, str) or sv != EXPECTED_SCHEMA_VERSION:
            errors.append(
                f"{rel}:1: schema_version must be '{EXPECTED_SCHEMA_VERSION}', got {sv!r}"
            )

    if "timestamp_utc" in data:
        ts = data["timestamp_utc"]
        if not isinstance(ts, str) or not ts.strip():
            errors.append(f"{rel}:1: timestamp_utc must be a non-empty string")

    if "status" in data:
        status = data["status"]
        if not isinstance(status, str) or status not in ALLOWED_ENTRY_STATUS:
            errors.append(
                f"{rel}:1: status must be one of {sorted(ALLOWED_ENTRY_STATUS)}, got {status!r}"
            )

    if "model" in data:
        model = data["model"]
        if model is not None and (not isinstance(model, str) or not model.strip()):
            errors.append(f"{rel}:1: model must be a non-empty string or null")

    if "metrics" in data:
        metrics = data["metrics"]
        if not isinstance(metrics, dict):
            errors.append(f"{rel}:1: metrics must be a JSON object")
        else:
            if "pp_prompt_tps_median" in metrics and not isinstance(
                metrics["pp_prompt_tps_median"], dict
            ):
                errors.append(f"{rel}:1: metrics.pp_prompt_tps_median must be an object")
            if "real_decode_tps_median" in metrics and not isinstance(
                metrics["real_decode_tps_median"], dict
            ):
                errors.append(f"{rel}:1: metrics.real_decode_tps_median must be an object")
            if "tg_decode_tps_median" in metrics:
                tg = metrics["tg_decode_tps_median"]
                if tg is not None and not _is_number(tg):
                    errors.append(f"{rel}:1: metrics.tg_decode_tps_median must be a number or null")

    if "telemetry" in data and not isinstance(data["telemetry"], dict):
        errors.append(f"{rel}:1: telemetry must be a JSON object")

    if "missing_count" in data:
        mc = data["missing_count"]
        if not _is_int(mc) or mc < 0:
            errors.append(f"{rel}:1: missing_count must be a non-negative integer")

    for dict_key in ("hardware", "software"):
        if dict_key in data and not isinstance(data[dict_key], dict):
            errors.append(f"{rel}:1: {dict_key} must be a JSON object")

    return errors


def validate_repo(root: Path, require_entry: bool = False) -> list[str]:
    """Validate all reports and top-level README hygiene under root."""
    errors: list[str] = []

    readme_path = root / "README.md"
    readme_text = ""
    if not readme_path.is_file():
        errors.append("README.md:1: missing required README.md")
    else:
        try:
            readme_text = readme_path.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            errors.append(f"README.md:1: invalid UTF-8 ({exc})")
        else:
            errors.extend(scan_text_for_leaks(readme_path, root, readme_text))

    readme_ja_path = root / "README.ja.md"
    if readme_ja_path.is_file():
        try:
            readme_ja_text = readme_ja_path.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            errors.append(f"README.ja.md:1: invalid UTF-8 ({exc})")
        else:
            errors.extend(scan_text_for_leaks(readme_ja_path, root, readme_ja_text))

    report_dir = root / "report"
    if not report_dir.is_dir():
        errors.append("report:1: missing report/ directory")
        return errors

    for item in sorted(report_dir.iterdir(), key=lambda p: p.name):
        if item.name == ".gitkeep" or item.name.startswith("."):
            continue

        rel_item = _rel(item, root)
        if not item.is_dir():
            errors.append(f"{rel_item}:1: unexpected file directly under report/ (must be a folder)")
            continue

        match = DIR_NAME_RE.fullmatch(item.name)
        if not match:
            errors.append(
                f"{rel_item}:1: folder name must match YYYY-MM-DD_<slug> "
                "(lowercase ASCII, digits, '-', '_')"
            )
        else:
            try:
                dt.date.fromisoformat(match.group(1))
            except ValueError:
                errors.append(f"{rel_item}:1: invalid calendar date '{match.group(1)}' in folder name")

        # Check all files inside report folder for forbidden types/sizes and OPSEC leaks
        for subfile in sorted(item.rglob("*"), key=lambda p: p.as_posix()):
            if not subfile.is_file():
                continue
            rel_sub = _rel(subfile, root)
            suffix = subfile.suffix.lower()
            if suffix in FORBIDDEN_EXTENSIONS:
                errors.append(f"{rel_sub}:1: forbidden file extension '{suffix}'")
                continue
            size = subfile.stat().st_size
            if size > MAX_FILE_BYTES:
                errors.append(
                    f"{rel_sub}:1: file size {size} bytes exceeds {MAX_FILE_BYTES} bytes limit"
                )
                continue
            try:
                content = subfile.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                errors.append(f"{rel_sub}:1: binary or non-UTF-8 file is not allowed in report/")
                continue
            errors.extend(scan_text_for_leaks(subfile, root, content))

        report_md = item / "report.md"
        hardware_only = False
        if not report_md.is_file():
            errors.append(f"{rel_item}/report.md:1: missing required report.md")
        else:
            try:
                report_text = report_md.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                report_text = ""
            if not report_text.strip():
                errors.append(f"{rel_item}/report.md:1: report.md must not be empty")
            hardware_only = bool(HARDWARE_ONLY_RE.search(report_text))

        expected_link = f"report/{item.name}/report.md"
        if readme_text and expected_link not in readme_text:
            errors.append(
                f"README.md:1: missing link to '{expected_link}' in Report Table"
            )

        entry_json = item / "entry.json"
        if entry_json.is_file():
            errors.extend(validate_entry_json(entry_json, root))
        elif require_entry or not hardware_only:
            errors.append(
                f"{rel_item}/entry.json:1: missing entry.json "
                "(required unless report.md specifies 'Status: hardware-only')"
            )

    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate accord-bench reports and hygiene.")
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Repository root directory (defaults to parent of scripts/).",
    )
    parser.add_argument(
        "--require-entry",
        action="store_true",
        help="Require entry.json even if report.md declares Status: hardware-only.",
    )
    args = parser.parse_args(argv)

    errors = validate_repo(args.root.resolve(), require_entry=args.require_entry)
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        print(f"Validation failed with {len(errors)} error(s).", file=sys.stderr)
        return 1

    print("OK: all accord-bench reports and hygiene checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
