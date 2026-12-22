"""Offline cache tests without importing Home Assistant or using the VBN API."""

import importlib.util
import sys
import tempfile
import types
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1] / "custom_components" / "vbn_gtfs2"


class SharedCacheTest(unittest.TestCase):
    def test_parallel_expiry_failure_and_source_identity(self):
        fake_package = types.ModuleType("vbn_cache_test")
        fake_package.__path__ = [str(ROOT)]
        fake_helper = types.ModuleType("vbn_cache_test.gtfs_rt_helper")
        calls = {"download": 0, "decode": 0, "fail": False}

        def download(hass, path, data):
            calls["download"] += 1
            filename = Path(hass.config.path(path)) / (data["file"] + ".rt")
            filename.write_bytes(b"ERROR" if calls["fail"] else b"VALID FEED")
            return "error" if calls["fail"] else "ok"

        def decode(**kwargs):
            calls["decode"] += 1
            return [{"id": "test"}]

        fake_helper.get_gtfs_rt = download
        fake_helper.get_gtfs_feed_entities = decode
        with patch.dict(sys.modules, {fake_package.__name__: fake_package,
                                      fake_helper.__name__: fake_helper}):
            spec = importlib.util.spec_from_file_location(
                "vbn_cache_test.local_rt_cache", ROOT / "local_rt_cache.py"
            )
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            hass = types.SimpleNamespace(config=types.SimpleNamespace(
                path=lambda path: str(folder / path)))

            def request(name, url="https://example.invalid/one"):
                return module.get_cached_local_stop_feed(hass, "rt", {"file": name, "url": url})

            with ThreadPoolExecutor(max_workers=5) as executor:
                results = list(executor.map(request, ["A", "B", "C", "D", "E"]))
            self.assertTrue(all(result == [{"id": "test"}] for result in results))
            self.assertEqual((calls["download"], calls["decode"], module._HITS), (1, 1, 4))
            module._CACHE["time"] -= module.CACHE_TTL + 1
            self.assertIsNotNone(request("A"))
            self.assertEqual((calls["download"], calls["decode"]), (2, 2))
            original = (folder / "rt" / "A.rt").read_bytes()
            module._CACHE["time"] -= module.CACHE_TTL + 1
            calls["fail"] = True
            self.assertIsNone(request("A"))
            self.assertEqual((folder / "rt" / "A.rt").read_bytes(), original)
            calls["fail"] = False
            self.assertIsNotNone(request("B", "https://example.invalid/two"))
            self.assertEqual(calls["download"], 4)


if __name__ == "__main__":
    unittest.main()
