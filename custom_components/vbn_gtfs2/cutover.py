"""Disable the previous GTFS2 entries after the VBN entries are ready."""

import asyncio
from datetime import timedelta
import logging

from homeassistant.components import persistent_notification
from homeassistant.config_entries import ConfigEntryDisabler, ConfigEntryState
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.helpers.translation import async_get_translations
from homeassistant.util import dt as dt_util

from .const import CONF_DEVICE_TRACKER_ID, CONF_FILE, DOMAIN

_LOGGER = logging.getLogger(__name__)


def cutover_manager(hass):
    """Return the one cutover manager for this Home Assistant instance."""
    key = (DOMAIN, "cutover")
    if key not in hass.data:
        hass.data[key] = CutoverManager(hass)
    return hass.data[key]


def matches_legacy_entry(legacy, replacement):
    """Match the migration identity as well as the current zone and source."""
    return (
        legacy.domain == "gtfs2"
        and replacement.domain == DOMAIN
        and replacement.unique_id == f"gtfs2:{legacy.entry_id}"
        and all(
            legacy.data.get(key) == replacement.data.get(key)
            for key in (CONF_DEVICE_TRACKER_ID, CONF_FILE)
        )
    )


def _has_upcoming_departure(departures, now):
    if not isinstance(departures, list):
        return False
    for departure in departures:
        if not isinstance(departure, dict):
            continue
        for key in ("departure_realtime_datetime", "departure_datetime"):
            timestamp = departure.get(key)
            if isinstance(timestamp, str):
                try:
                    timestamp = dt_util.parse_datetime(timestamp)
                except ValueError:
                    continue
            if timestamp is not None and getattr(timestamp, "tzinfo", None):
                if timestamp >= now:
                    return True
                # When a real-time prediction exists, it supersedes the plan.
                break
    return False


class CutoverManager:
    """Keep waiting across Home Assistant restarts until the entire batch is ready."""

    def __init__(self, hass):
        self._hass = hass
        self._store = Store(hass, 1, f"{DOMAIN}.cutover")
        self._lock = asyncio.Lock()
        self._pending = None
        self._unsubscribe = None

    async def async_restore(self):
        async with self._lock:
            await self._async_load()
            self._update_timer()

    async def async_schedule(self, pairs):
        async with self._lock:
            await self._async_load()
            pending = {**self._pending, **pairs}
            await self._store.async_save(pending)
            self._pending = pending
            self._update_timer()

    async def async_cancel(self):
        async with self._lock:
            await self._async_load()
            if self._pending:
                await self._store.async_save({})
                self._pending = {}
                self._update_timer()

    async def _async_load(self):
        if self._pending is None:
            self._pending = await self._store.async_load() or {}

    def _update_timer(self):
        if self._pending and self._unsubscribe is None:
            self._unsubscribe = async_track_time_interval(
                self._hass, self.async_check, timedelta(seconds=15)
            )
        elif not self._pending and self._unsubscribe is not None:
            self._unsubscribe()
            self._unsubscribe = None

    def _replacement_ready(self, entry, now):
        if entry.state is not ConfigEntryState.LOADED or entry.disabled_by is not None:
            return False
        registry = er.async_get(self._hass)
        for sensor in er.async_entries_for_config_entry(registry, entry.entry_id):
            state = self._hass.states.get(sensor.entity_id)
            if (
                state is not None
                and state.state not in ("unknown", "unavailable")
                and state.attributes.get(DOMAIN) is True
                and _has_upcoming_departure(state.attributes.get("next_departures_lines"), now)
            ):
                return True
        return False

    async def _async_complete_if_disabled(self):
        config = self._hass.config_entries
        legacy_entries = [config.async_get_entry(old_id) for old_id in self._pending]
        if any(
            entry is not None
            and (entry.disabled_by is None or entry.state is not ConfigEntryState.NOT_LOADED)
            for entry in legacy_entries
        ):
            return

        # A removed entry is different from a successfully disabled entry.
        if all(entry is not None for entry in legacy_entries):
            translations = await async_get_translations(
                self._hass, self._hass.config.language, "common", integrations=(DOMAIN,)
            )
            prefix = f"component.{DOMAIN}.common.cutover_notification"
            title = translations.get(f"{prefix}.title", "VBN departures: switch complete")
            message = translations.get(
                f"{prefix}.message",
                "All {count} previous GTFS2 stop entries have been disabled.",
            ).format(count=len(legacy_entries))
            persistent_notification.async_create(
                self._hass, message, title=title, notification_id=f"{DOMAIN}_cutover_complete"
            )

        await self._store.async_save({})
        self._pending = {}
        self._update_timer()

    async def async_check(self, _now=None):
        """Check all replacements together before disabling any old entry."""
        async with self._lock:
            if not self._pending:
                return
            config = self._hass.config_entries
            active = []
            now = dt_util.utcnow()
            for old_id, new_id in self._pending.items():
                legacy = config.async_get_entry(old_id)
                if legacy is None:
                    continue
                replacement = config.async_get_entry(new_id)
                if (
                    replacement is None
                    or not matches_legacy_entry(legacy, replacement)
                    or not self._replacement_ready(replacement, now)
                ):
                    return
                if legacy.disabled_by is None:
                    active.append(old_id)

            for old_id in active:
                # An entry can be removed or disabled by the user during an unload.
                legacy = config.async_get_entry(old_id)
                if legacy is None or legacy.disabled_by is not None:
                    continue
                if not await config.async_set_disabled_by(old_id, ConfigEntryDisabler.USER):
                    _LOGGER.warning("Home Assistant could not unload a previous GTFS2 entry")

            await self._async_complete_if_disabled()
