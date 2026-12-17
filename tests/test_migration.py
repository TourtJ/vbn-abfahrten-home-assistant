from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from custom_components.vbn_gtfs2.migration import copy_timetable, unavailable_sources


class TimetableMigrationTest(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.legacy = Path(work.name) / "gtfs2"
        self.legacy.mkdir()
        self.vbn = Path(work.name) / "vbn_gtfs2"
        (self.legacy / "sample.zip").write_bytes(b"sample archive")
        db = sqlite3.connect(self.legacy / "sample.sqlite")
        with db:
            db.execute("CREATE TABLE _feed (feed_id INTEGER)")
            db.execute("INSERT INTO _feed VALUES (1)")
        db.close()

    def test_copy_and_reuse(self):
        copy_timetable(self.legacy, self.vbn, "sample")
        self.assertEqual((self.vbn / "sample.zip").read_bytes(), b"sample archive")
        db = sqlite3.connect(self.vbn / "sample.sqlite")
        self.assertEqual(db.execute("SELECT feed_id FROM _feed").fetchone(), (1,))
        db.close()
        (self.legacy / "sample.zip").write_bytes(b"updated legacy archive")
        copy_timetable(self.legacy, self.vbn, "sample")
        self.assertEqual((self.vbn / "sample.zip").read_bytes(), b"sample archive")

    def test_refuses_partial_destination_and_active_legacy_import(self):
        self.vbn.mkdir()
        existing_zip = self.vbn / "sample.zip"
        existing_zip.write_bytes(b"unrelated archive")
        self.assertEqual(unavailable_sources(self.legacy, self.vbn, ["sample"]), ["sample"])
        self.assertEqual(existing_zip.read_bytes(), b"unrelated archive")
        existing_zip.unlink()
        (self.legacy / "sample_temp.zip").touch()
        self.assertEqual(unavailable_sources(self.legacy, self.vbn, ["sample"]), ["sample"])
        self.assertFalse((self.vbn / "sample.sqlite").exists())
