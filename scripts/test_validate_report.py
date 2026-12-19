#!/usr/bin/env python3
"""Unit tests for scripts/validate_report.py."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import validate_report  # noqa: E402


def _make_valid_entry() -> dict:
    return {
        "schema_version": "1.0.0",
        "timestamp_utc": "2026-12-20T00:00:00Z",
        "status": "complete",
        "label": "seed-run",
        "track": "custom",
        "mode": "dedicated",
        "model": "Qwen3.6-35B-A3B-Q4_K_M",
        "model_sha256": None,
        "thinking": False,
        "hardware": {"os": "Windows 11"},
        "software": {"accord": "0.6.0"},
        "metrics": {
            "pp_prompt_tps_median": {"pp512": 210.5},
            "tg_decode_tps_median": 24.8,
            "real_decode_tps_median": {"t0": 23.1},
        },
        "sanity_passed": 5,
        "sanity_total": 5,
        "telemetry": {
            "os_free_start_mib": 32000.0,
            "os_free_min_mib": 14100.0,
            "vram_peak_mib": 14200.0,
        },
        "missing_count": 0,
    }


class ValidateReportTests(unittest.TestCase):
    def _create_base_repo(self, tmp: Path, readme_links: list[str] | None = None) -> None:
        (tmp / "report").mkdir(parents=True, exist_ok=True)
        (tmp / "report" / ".gitkeep").write_text("", encoding="utf-8")
        lines = [
            "# accord-bench",
            "",
            "| Date | Setup | Report |",
            "| :--- | :--- | :--- |",
        ]
        for link in readme_links or []:
            lines.append(f"| 2026-12-20 | Test | [report]({link}) |")
        (tmp / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    def _add_report(
        self,
        tmp: Path,
        folder: str,
        report_md: str = "# Test Report\n\nStatus: measured\n",
        entry: dict | str | None = None,
    ) -> Path:
        rdir = tmp / "report" / folder
        rdir.mkdir(parents=True, exist_ok=True)
        if report_md is not None:
            (rdir / "report.md").write_text(report_md, encoding="utf-8")
        if entry is not None:
            content = entry if isinstance(entry, str) else json.dumps(entry, indent=2) + "\n"
            (rdir / "entry.json").write_text(content, encoding="utf-8")
        return rdir

    def test_valid_report_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            slug = "2026-12-20_win11-4070tis-ubuntu-5825u"
            self._create_base_repo(root, [f"report/{slug}/report.md"])
            rdir = self._add_report(root, slug, entry=_make_valid_entry())
            (rdir / "cluster.toml").write_text(
                'host = "127.0.0.1"\nworker = "192.0.2.20"\nmodel = "/home/<user>/model.gguf"\n',
                encoding="utf-8",
            )
            self.assertEqual(validate_report.validate_repo(root), [])

    def test_hardware_only_without_entry_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            slug = "2026-12-20_mac-studio-m2-ultra"
            self._create_base_repo(root, [f"report/{slug}/report.md"])
            self._add_report(root, slug, report_md="# Mac Studio\n\nStatus: hardware-only\n")
            self.assertEqual(validate_report.validate_repo(root), [])
            errs = validate_report.validate_repo(root, require_entry=True)
            self.assertTrue(any("missing entry.json" in e for e in errs))

    def test_missing_report_md_fails(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            slug = "2026-12-20_missing-md"
            self._create_base_repo(root, [f"report/{slug}/report.md"])
            rdir = root / "report" / slug
            rdir.mkdir(parents=True)
            (rdir / "entry.json").write_text(json.dumps(_make_valid_entry()), encoding="utf-8")
            errs = validate_report.validate_repo(root)
            self.assertTrue(any("missing required report.md" in e for e in errs))

    def test_invalid_entry_json_fails(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            slug = "2026-12-20_bad-entry"
            self._create_base_repo(root, [f"report/{slug}/report.md"])
            bad = _make_valid_entry()
            bad["status"] = "unknown"
            del bad["metrics"]
            self._add_report(root, slug, entry=bad)
            errs = validate_report.validate_repo(root)
            self.assertTrue(any("missing required key 'metrics'" in e for e in errs))
            self.assertTrue(any("status must be one of" in e for e in errs))

    def test_private_ip_leaks_fail(self) -> None:
        for ip in ("192.168.1.10", "10.0.0.4", "172.16.5.2", "100.64.0.9"):
            with self.subTest(ip=ip), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                slug = "2026-12-20_ip-leak"
                self._create_base_repo(root, [f"report/{slug}/report.md"])
                self._add_report(
                    root,
                    slug,
                    report_md=f"# Leak\n\nEndpoint: http://{ip}:8080\n",
                    entry=_make_valid_entry(),
                )
                errs = validate_report.validate_repo(root)
                self.assertTrue(any(ip in e for e in errs))

    def test_home_path_leaks_fail(self) -> None:
        for path in (r"C:\Users\alice\models", "/home/alice/models", "/Users/bob/Desktop"):
            with self.subTest(path=path), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                slug = "2026-12-20_path-leak"
                self._create_base_repo(root, [f"report/{slug}/report.md"])
                self._add_report(
                    root,
                    slug,
                    report_md=f"# Path Leak\n\nModel: {path}\n",
                    entry=_make_valid_entry(),
                )
                errs = validate_report.validate_repo(root)
                self.assertTrue(any("home path" in e for e in errs))

    def test_forbidden_gguf_file_fails(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            slug = "2026-12-20_gguf-leak"
            self._create_base_repo(root, [f"report/{slug}/report.md"])
            rdir = self._add_report(root, slug, entry=_make_valid_entry())
            (rdir / "weights.gguf").write_bytes(b"GGUF")
            errs = validate_report.validate_repo(root)
            self.assertTrue(any("forbidden file extension '.gguf'" in e for e in errs))

    def test_bad_folder_name_fails(self) -> None:
        for bad_name in ("2026-12-20_BadUpperCase", "not-a-date_slug", "2026-02-30_invalid-date"):
            with self.subTest(bad_name=bad_name), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                self._create_base_repo(root, [f"report/{bad_name}/report.md"])
                self._add_report(root, bad_name, entry=_make_valid_entry())
                errs = validate_report.validate_repo(root)
                self.assertTrue(len(errs) > 0)

    def test_unlinked_report_in_readme_fails(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            slug = "2026-12-20_unlinked"
            self._create_base_repo(root, [])
            self._add_report(root, slug, entry=_make_valid_entry())
            errs = validate_report.validate_repo(root)
            self.assertTrue(any("missing link to 'report/2026-12-20_unlinked/report.md'" in e for e in errs))

    def test_api_key_leak_fails(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            slug = "2026-12-20_key-leak"
            self._create_base_repo(root, [f"report/{slug}/report.md"])
            self._add_report(
                root,
                slug,
                report_md="# Key\n\ntoken = ghp_1234567890abcdefghij123456\n",
                entry=_make_valid_entry(),
            )
            errs = validate_report.validate_repo(root)
            self.assertTrue(any("GitHub PAT" in e for e in errs))


if __name__ == "__main__":
    unittest.main()
