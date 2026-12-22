"""Share the VBN realtime download and decoded feed between local stops."""

import hashlib
import json
import logging
import os
import tempfile
import threading
import time
from pathlib import Path

from .gtfs_rt_helper import get_gtfs_rt, get_gtfs_feed_entities

_LOGGER = logging.getLogger(__name__)
CACHE_TTL = 120
_LOCK = threading.Lock()
_CACHE = None
_HITS = 0
_DOWNLOADS = 0


def _write_atomic(target, payload):
    fd, filename = tempfile.mkstemp(prefix=".gtfs2-write-", dir=target.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
        os.replace(filename, target)
    finally:
        Path(filename).unlink(missing_ok=True)


def get_cached_local_stop_feed(hass, path, data):
    """Return a shared decoded feed and preserve each stop's realtime file."""
    global _CACHE, _HITS, _DOWNLOADS

    directory = Path(hass.config.path(path))
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / (data["file"] + ".rt")
    config = {key: value for key, value in data.items() if key != "file"}
    cache_key = hashlib.sha256(json.dumps(
        config, sort_keys=True, default=str
    ).encode()).hexdigest()

    with _LOCK:
        try:
            if (_CACHE is not None and _CACHE["key"] == cache_key
                    and time.monotonic() - _CACHE["time"] < CACHE_TTL):
                payload = _CACHE["payload"]
                entities = _CACHE["entities"]
                _HITS += 1
            else:
                _DOWNLOADS += 1
                fd, filename = tempfile.mkstemp(
                    prefix=".gtfs2-fetch-", suffix=".rt", dir=directory
                )
                os.close(fd)
                temporary = Path(filename)
                try:
                    download_data = dict(data, file=temporary.stem, debug_output=False)
                    if get_gtfs_rt(hass, path, download_data) != "ok":
                        return None
                    payload = temporary.read_bytes()
                    if not payload:
                        return None
                    # The existing decoder reads the HTTP response, or this local
                    # file through its file adapter. Decode once per download.
                    entities = get_gtfs_feed_entities(
                        url="file://" + str(temporary), headers={}, label="trip_data"
                    )
                    if not isinstance(entities, list):
                        return None
                    _CACHE = {"key": cache_key, "time": time.monotonic(),
                              "payload": payload, "entities": entities}
                finally:
                    temporary.unlink(missing_ok=True)
            _write_atomic(target, payload)
            if (_HITS + _DOWNLOADS) % 25 == 0:
                _LOGGER.info("VBN Cache: Downloads=%s Hits=%s", _DOWNLOADS, _HITS)
            return entities
        except Exception:
            _LOGGER.exception("VBN shared realtime cache failed")
            return None
