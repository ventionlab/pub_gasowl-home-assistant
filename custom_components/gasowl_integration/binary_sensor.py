"""GasOwl binary sensors: "not reporting" for each scale.

A scale is not reporting once it has had no reading for 24 hours, and the clock does not run
until the installation is associated with an account. The GasOwl app shows the same warning by
the same rule. The rule is api.scale_silence; this file only shows it.
"""

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.util import dt as dt_util

from .api import SILENT_AFTER, scale_silence
from .sensor import ScaleEntity


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    known = set()

    def add_new_scales():
        new = []
        for installation_id, installation in (coordinator.data or {}).items():
            for scale_index in installation["scales"]:
                if (installation_id, scale_index) in known:
                    continue
                known.add((installation_id, scale_index))
                new.append(NotReportingSensor(coordinator, installation_id, scale_index))
        if new:
            async_add_entities(new)

    add_new_scales()
    entry.async_on_unload(coordinator.async_add_listener(add_new_scales))


class NotReportingSensor(ScaleEntity, BinarySensorEntity):
    """On when the scale has sent nothing for 24 hours.

    Worked out again at every poll (every 5 minutes), so it turns on without a new reading.
    """

    key = "not_reporting"
    label = "not reporting"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def _silence(self):
        installation, scale = self._installation, self._scale or {}
        return scale_silence(
            scale.get("time"),
            installation.get("claimed_time"),
            installation.get("claimed_time_known", False),
            dt_util.utcnow(),
        )

    @property
    def is_on(self):
        return self._silence()[0] if self._scale else None

    @property
    def extra_state_attributes(self):
        scale = self._scale or {}
        silent, since = self._silence() if self._scale else (None, None)
        return {
            "side": scale.get("side"),
            "scale_index": self._scale_index,
            "scale_serial_number": scale.get("serial_number"),
            "counting_from": since.isoformat() if since else None,
            "silent_after_hours": int(SILENT_AFTER.total_seconds() // 3600),
        }
