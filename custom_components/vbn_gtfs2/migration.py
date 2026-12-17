"""Transfer a completed GTFS2 timetable without replacing VBN data."""

from contextlib import closing
from pathlib import Path
import os
import shutil
import sqlite3
from tempfile import TemporaryDirectory
from time import monotonic


def _timetable_files(folder, name):
    return folder / f"{name}.zip", folder / f"{name}.sqlite"


def _import_running(folder, name):
    return any(
        (folder / f"{name}{suffix}").exists()
        for suffix in (".sqlite-journal", "_temp.zip", "_temp_out.zip")
    )


def unavailable_sources(legacy, destination, names):
    """Return timetable names that cannot safely be reused or copied."""
    unavailable = []
    for name in names:
        if "/" in name or "\\" in name:
            unavailable.append(name)
            continue
        existing = tuple(path.exists() for path in _timetable_files(destination, name))
        if _import_running(destination, name) or (
            any(existing) and not all(existing)
        ):
            unavailable.append(name)
        elif all(existing):
            if not all(path.is_file() for path in _timetable_files(destination, name)):
                unavailable.append(name)
        elif _import_running(legacy, name) or not all(
            path.is_file() for path in _timetable_files(legacy, name)
        ):
            unavailable.append(name)
    return unavailable


def _source_fingerprint(legacy, name):
    files = (*_timetable_files(legacy, name), legacy / f"{name}.sqlite-wal")
    result = []
    for path in files:
        try:
            stat = path.stat()
        except FileNotFoundError:
            result.append(None)
        else:
            result.append((stat.st_ino, stat.st_size, stat.st_mtime_ns))
    return result


def _copy_database(source, destination):
    deadline = monotonic() + 15

    def check_busy(status, _remaining, _total):
        if status in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED) and monotonic() > deadline:
            raise OSError("GTFS2 timetable database is busy")

    with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as original:
        with closing(sqlite3.connect(destination)) as copy:
            original.backup(copy, pages=8192, progress=check_busy)
            if copy.execute("SELECT 1 FROM _feed LIMIT 1").fetchone() is None:
                raise OSError("GTFS2 timetable database has not been imported")


def copy_timetable(legacy, destination, name):
    """Stage both files and expose them only once the copy is complete."""
    if unavailable_sources(legacy, destination, (name,)):
        raise OSError("GTFS2 timetable is missing, incomplete or in use")
    target_zip, target_db = _timetable_files(destination, name)
    if target_zip.exists() and target_db.exists():
        return

    source_zip, source_db = _timetable_files(legacy, name)
    destination.mkdir(parents=True, exist_ok=True)
    fingerprint = _source_fingerprint(legacy, name)
    with TemporaryDirectory(prefix=".gtfs2-import-", dir=destination) as folder:
        staged_zip, staged_db = _timetable_files(Path(folder), name)
        shutil.copyfile(source_zip, staged_zip)
        _copy_database(source_db, staged_db)
        if _import_running(legacy, name) or fingerprint != _source_fingerprint(legacy, name):
            raise OSError("GTFS2 timetable changed during the copy")
        if _import_running(destination, name):
            raise OSError("VBN timetable import is running")

        # Hard links publish complete files on the same filesystem and fail if
        # a file has appeared at the destination since the preflight.
        os.link(staged_zip, target_zip)
        try:
            os.link(staged_db, target_db)
        except OSError:
            if target_zip.exists() and target_zip.samefile(staged_zip):
                target_zip.unlink()
            raise
