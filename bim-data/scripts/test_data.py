"""Fokuserade regressioner: ofullständiga filer, checksumma, version och CSV-ID."""
import hashlib
import csv
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import download_data as download
import validate_data as validate
import compare_ab


class Response(io.BytesIO):
    def __init__(self, content, length=None):
        super().__init__(content)
        self.headers = {"Content-Length": str(len(content) if length is None else length)}


class DataTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.patches = [patch.object(download, "ROOT", self.root), patch.object(download, "log")]
        for item in self.patches:
            item.start()

    def tearDown(self):
        for item in reversed(self.patches):
            item.stop()
        self.temp.cleanup()

    def test_reject_html_and_lfs_as_ifc(self):
        target = self.root / "model.ifc"
        for content in (b"<!doctype html>Access denied", b"version https://git-lfs.github.com/spec/v1"):
            target.write_bytes(content)
            with self.assertRaises(ValueError):
                download.check_type(target, "ifc")

    def test_partial_response_never_becomes_original(self):
        target = self.root / "source.pdf"
        with patch.object(download, "urlopen", side_effect=lambda *a, **kw: Response(b"%PDF-truncated", 1000)) as request, patch.object(download.time, "sleep"):
            with self.assertRaises(ValueError):
                download.fetch("https://example.org/source.pdf", target, "pdf")
            self.assertEqual(request.call_count, 2)
        self.assertFalse(target.exists())
        self.assertFalse(target.with_suffix(".pdf.part").exists())

    def test_bad_checksum_keeps_previous_original(self):
        target = self.root / "model.ifc"
        target.write_bytes(b"previous original")
        with patch.object(download, "urlopen", side_effect=lambda *a, **kw: Response(b"ISO-10303-21;\nEND-ISO-10303-21;")), patch.object(download.time, "sleep"):
            with self.assertRaises(ValueError):
                download.fetch("https://example.org/model.ifc", target, "ifc", checksum="md5:" + "0" * 32)
        self.assertEqual(target.read_bytes(), b"previous original")

    def test_matching_external_checksum_and_atomic_completion(self):
        content = b"ISO-10303-21;\nEND-ISO-10303-21;"
        target = self.root / "model.ifc"
        with patch.object(download, "urlopen", return_value=Response(content)):
            download.fetch("https://example.org/model.ifc", target, "ifc", len(content), "md5:" + hashlib.md5(content).hexdigest())
        self.assertEqual(target.read_bytes(), content)
        self.assertFalse(target.with_suffix(".ifc.part").exists())

    def test_saved_revision_and_offline_manifest_preserved(self):
        lock = {"ifc_bench_revision": "a" * 40, "planned_files": []}
        (self.root / "sources.json").write_text(json.dumps(lock))
        with patch.object(download, "urlopen", side_effect=AssertionError("network")):
            self.assertEqual(download.prepare(), lock)
        path = self.root / "raw/arc.ifc"
        path.parent.mkdir()
        path.write_bytes(b"ISO-10303-21;\nEND-ISO-10303-21;")
        item = download.make_item("digital_hub", "digital_hub", "a" * 40, "raw/arc.ifc", "https://example.org/arc.ifc")
        row = {key: item.get(key, "") for key in download.FIELDS}
        row.update(size_bytes=path.stat().st_size, sha256=download.digest(path), downloaded_at="2026-10-22T00:00:00Z",
            download_status="complete", validation_status="parsed_inventory_sample_geometry", rights_status="MIT", discipline="Architecture",
            notes="Endast lokal SHA-256; ingen publicerad checksumma")
        manifest = self.root / "manifest.csv"
        with manifest.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=download.FIELDS)
            writer.writeheader()
            writer.writerow(row)
        before = manifest.read_bytes()
        lock.update(planned_files=[item], sources=[])
        (self.root / "sources.json").write_text(json.dumps(lock))
        with patch.object(download, "urlopen", side_effect=AssertionError("network")), patch("sys.argv", ["download_data.py", "--offline"]):
            download.main()
        self.assertEqual(manifest.read_bytes(), before)

    def test_csv_stable_ids_and_multiline_reference_preserved(self):
        path = self.root / "questions.csv"
        path.write_text('id,question,ground_truth\n22,Q,"line one\nline ""two"""\n100,Q2,A2\n')
        rows = validate.read_csv(path)
        self.assertEqual([r["id"] for r in rows], ["22", "100"])
        self.assertEqual(rows[0]["ground_truth"], 'line one\nline "two"')

    def test_ab_rejects_different_case_sets(self):
        with self.assertRaises(ValueError):
            compare_ab.compare({"one": {}}, {"two": {}}, {}, {})

    def test_ab_excludes_unreviewed_reference_from_accuracy(self):
        cases = {id: {"project": "test", "category": "2"} for id in ("checked", "unchecked")}
        rubric = {id: {"eligible_correctness": id == "checked", "eligible_abstention": False} for id in cases}
        a = {id: {"correct": id != "checked", "citation_correct": False, "latency_ms": 10} for id in cases}
        b = {id: {"correct": id == "checked", "citation_correct": True, "latency_ms": 20} for id in cases}
        result = compare_ab.compare(a, b, cases, rubric)["all"]
        self.assertEqual(result["correct"], {"paired_n": 1, "A": 0, "B": 1, "delta_B_minus_A": 1})


if __name__ == "__main__":
    unittest.main()
