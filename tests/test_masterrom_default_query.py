#!/usr/bin/env python3
"""WO90048 default-path / gzip MasterROM application-context tests."""

from __future__ import annotations

import contextlib
import gzip
import hashlib
import io
import json
import pathlib
import sys
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from lib.romtool.application_context import (  # noqa: E402
    DEFAULT_CONTEXT_NAME,
    DEFAULT_CONTEXT_PATH,
    LEGACY_CONTEXT_NAME,
    load_context,
    main,
    write_context,
)

SYNTHETIC_CONTEXT = {
    "schema": "nissan-masterrom-application-context-v1",
    "context_sha256": "a" * 64,
    "summary": {"applications": 1, "images": 1, "part_numbers": 1},
    "applications": [
        {
            "application_id": "masterrom:TEST1",
            "master_rom_id": "TEST1",
        }
    ],
    "part_numbers": [
        {
            "part_number": "23710TEST1",
            "match_disposition": "EXACT_MASTER_ROM_CODE_MATCH",
        }
    ],
    "images": [
        {
            "image_id": "ROMIMG:test",
            "decoded_rom_sha256": "b" * 64,
            "application_id": "masterrom:TEST1",
        }
    ],
    "identifier_application_links": [
        {
            "rom_code": "TEST1",
            "application_id": "masterrom:TEST1",
            "image_id": "ROMIMG:test",
        }
    ],
    "input_sources": {},
}


class MasterRomDefaultQueryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="wo90048-test-"))

    def tearDown(self):
        import shutil

        shutil.rmtree(self.tmp, ignore_errors=True)

    def _write_gz(self, name: str, context: dict) -> pathlib.Path:
        payload = (json.dumps(context, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
        target = self.tmp / name
        target.write_bytes(gzip.compress(payload, compresslevel=9, mtime=0))
        return target

    def test_load_context_reads_gzip_and_plain_json(self):
        gz = self._write_gz("ctx.json.gz", SYNTHETIC_CONTEXT)
        self.assertEqual(load_context(gz)["context_sha256"], "a" * 64)
        plain = self.tmp / "ctx.json"
        plain.write_text(json.dumps(SYNTHETIC_CONTEXT), encoding="utf-8")
        self.assertEqual(load_context(plain)["context_sha256"], "a" * 64)

    def test_load_context_falls_back_to_sibling_storage(self):
        self._write_gz("ctx.json.gz", SYNTHETIC_CONTEXT)
        # Asking for the legacy plain name resolves the published gzip sibling.
        self.assertEqual(load_context(self.tmp / "ctx.json")["context_sha256"], "a" * 64)
        self._write_gz("other.json.gz", SYNTHETIC_CONTEXT)
        # Asking for the compressed name resolves a plain sibling.
        (self.tmp / "other.json").write_text(json.dumps(SYNTHETIC_CONTEXT), encoding="utf-8")
        self.assertEqual(load_context(self.tmp / "other.json.gz")["context_sha256"], "a" * 64)

    def test_write_context_is_deterministic_gzip_and_hashes_both_forms(self):
        first = write_context(SYNTHETIC_CONTEXT, self.tmp, include_graph=False)
        gz = self.tmp / DEFAULT_CONTEXT_NAME
        first_bytes = gz.read_bytes()
        first_manifest = (self.tmp / "nissan_masterrom_application_context_manifest.json").read_bytes()

        second = write_context(SYNTHETIC_CONTEXT, self.tmp, include_graph=False)
        self.assertEqual(gz.read_bytes(), first_bytes)
        self.assertEqual(
            (self.tmp / "nissan_masterrom_application_context_manifest.json").read_bytes(),
            first_manifest,
        )
        entry = first["outputs"][DEFAULT_CONTEXT_NAME]
        self.assertEqual(entry["bytes"], len(first_bytes))
        payload = gzip.decompress(first_bytes)
        self.assertEqual(entry["uncompressed_bytes"], len(payload))
        self.assertEqual(entry["uncompressed_sha256"], hashlib.sha256(payload).hexdigest())
        self.assertEqual(entry["sha256"], hashlib.sha256(first_bytes).hexdigest())
        self.assertEqual(second["outputs"], first["outputs"])
        self.assertEqual(first["application_graph"]["status"], "not_published")
        self.assertEqual(first["storage"]["gzip_mtime"], 0)
        self.assertEqual(gzip.decompress(first_bytes)[:1], b"{")

    def test_query_accepts_gzip_context_without_custom_loader(self):
        gz = self._write_gz("ctx.json.gz", SYNTHETIC_CONTEXT)
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = main(["query", "--context-json", str(gz), "--image-id", "ROMIMG:test"])
        self.assertEqual(code, 0)
        result = json.loads(buffer.getvalue())
        self.assertEqual(result["images"][0]["image_id"], "ROMIMG:test")

    def test_query_accepts_legacy_plain_context(self):
        plain = self.tmp / "ctx.json"
        plain.write_text(json.dumps(SYNTHETIC_CONTEXT), encoding="utf-8")
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = main(["query", "--context-json", str(plain), "--rom-code", "TEST1"])
        self.assertEqual(code, 0)
        result = json.loads(buffer.getvalue())
        self.assertEqual(result["applications"][0]["application_id"], "masterrom:TEST1")

    def test_default_path_query_works_from_normal_checkout(self):
        if not pathlib.Path(DEFAULT_CONTEXT_PATH).is_file():
            self.skipTest("published default snapshot is not present yet")
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = main(["query", "--image-id", "ROMIMG:__wo90048_missing__"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(buffer.getvalue()), {"images": []})

    def test_published_manifest_matches_published_snapshot(self):
        context_path = pathlib.Path(DEFAULT_CONTEXT_PATH)
        manifest_path = pathlib.Path(DEFAULT_CONTEXT_PATH).with_name(
            "nissan_masterrom_application_context_manifest.json"
        )
        if not context_path.is_file() or not manifest_path.is_file():
            self.skipTest("published default snapshot is not present yet")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        raw = context_path.read_bytes()
        entry = manifest["outputs"][DEFAULT_CONTEXT_NAME]
        self.assertEqual(entry["bytes"], len(raw))
        self.assertEqual(entry["sha256"], hashlib.sha256(raw).hexdigest())
        payload = gzip.decompress(raw)
        self.assertEqual(entry["uncompressed_bytes"], len(payload))
        self.assertEqual(entry["uncompressed_sha256"], hashlib.sha256(payload).hexdigest())
        self.assertEqual(manifest["context_sha256"], load_context(context_path)["context_sha256"])
        self.assertEqual(manifest["schema"], "nissan-masterrom-application-context-v1-manifest")


if __name__ == "__main__":
    unittest.main(verbosity=2)
