"""Betaflight `diff all`, `dump`, and `status` parser."""

from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class SerialPortConfig:
    """Represents a Betaflight `serial` configuration line."""

    port_id: int
    function_mask: int
    msp_baud: int
    gps_baud: int
    telemetry_baud: int
    blackbox_baud: int

    @property
    def has_msp(self) -> bool:
        return bool(self.function_mask & 1)

    @property
    def has_gps(self) -> bool:
        return bool(self.function_mask & 2)

    @property
    def has_serial_rx(self) -> bool:
        return bool(self.function_mask & 64)

    @property
    def has_vtx_msp(self) -> bool:
        return bool(self.function_mask & 131072)

    @property
    def has_smartaudio(self) -> bool:
        return bool(self.function_mask & 1024)

    @property
    def has_tramp(self) -> bool:
        return bool(self.function_mask & 2048)


@dataclass
class ParsedDiff:
    """Structured representation of a Betaflight diff/dump/status text."""

    firmware_name: str = ""
    firmware_version: str = ""
    board_name: str = ""
    target_name: str = ""
    gyro_hardware: str = ""
    features_enabled: set[str] = field(default_factory=set)
    features_disabled: set[str] = field(default_factory=set)
    serial_ports: list[SerialPortConfig] = field(default_factory=list)
    master_settings: dict[str, str] = field(default_factory=dict)
    profile_settings: dict[int, dict[str, str]] = field(default_factory=dict)
    rateprofile_settings: dict[int, dict[str, str]] = field(default_factory=dict)
    aux_rules: list[str] = field(default_factory=list)
    vtxtable_lines: list[str] = field(default_factory=list)
    resources: dict[str, str] = field(default_factory=dict)
    channel_map: str = ""
    arming_disable_flags_raw: str = ""
    raw_lines: int = 0

    def get_setting(self, key: str, default: str | None = None) -> str | None:
        """Look up a `set` setting in master, then profile 0, then any profile."""
        if key in self.master_settings:
            return self.master_settings[key]
        if 0 in self.profile_settings and key in self.profile_settings[0]:
            return self.profile_settings[0][key]
        for prof in self.profile_settings.values():
            if key in prof:
                return prof[key]
        return default


_VERSION_RE = re.compile(
    r"^#\s*(Betaflight|INAV|EmuFlight)\s*/\s*([^\s]+)(?:\s*\([^\)]+\))?\s+([^\s]+)",
    re.IGNORECASE,
)
_VERSION_FALLBACK_RE = re.compile(
    r"^#\s*version\s*$|^(Betaflight)\s+([0-9]{1,4}\.[0-9]+\.[0-9]+[^\s]*)",
    re.IGNORECASE,
)
_BOARD_NAME_RE = re.compile(r"^board_name\s+(\S+)", re.IGNORECASE)
_SET_RE = re.compile(r"^set\s+([a-zA-Z0-9_]+)\s*=\s*(.+)$")
_SERIAL_RE = re.compile(
    r"^serial\s+(-?\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)"
)
_FEATURE_RE = re.compile(r"^feature\s+(-?)([A-Z0-9_]+)$", re.IGNORECASE)
_PROFILE_RE = re.compile(r"^profile\s+(\d+)$", re.IGNORECASE)
_RATEPROFILE_RE = re.compile(r"^rateprofile\s+(\d+)$", re.IGNORECASE)
_RESOURCE_RE = re.compile(r"^resource\s+([A-Z0-9_]+\s+\d+)\s+(\S+)", re.IGNORECASE)
_MAP_RE = re.compile(r"^map\s+([A-Z0-9]+)", re.IGNORECASE)
_ARMING_STATUS_RE = re.compile(
    r"arming\s+disable\s+flags\s*:\s*(.+)$", re.IGNORECASE
)
_GYRO_LINE_RE = re.compile(
    r"(MPU6500|MPU6000|ICM42688P|ICM-42688-P|BMI270|LSM6DSK320X)",
    re.IGNORECASE,
)


def parse_betaflight_diff(text: str) -> ParsedDiff:
    """Parse Betaflight CLI `diff all`, `dump`, or `status` output."""
    parsed = ParsedDiff()
    section = "master"
    current_profile = 0
    current_rateprofile = 0

    lines = text.splitlines()
    parsed.raw_lines = len(lines)

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue

        # Header metadata comments
        m_ver = _VERSION_RE.match(line)
        if m_ver:
            parsed.firmware_name = m_ver.group(1)
            parsed.target_name = m_ver.group(2)
            parsed.firmware_version = m_ver.group(3)
            continue

        m_fb = _VERSION_FALLBACK_RE.match(line)
        if m_fb and m_fb.group(1):
            parsed.firmware_name = m_fb.group(1)
            parsed.firmware_version = m_fb.group(2)

        m_gyro = _GYRO_LINE_RE.search(line)
        if m_gyro and not parsed.gyro_hardware:
            parsed.gyro_hardware = m_gyro.group(1).upper()

        m_arm = _ARMING_STATUS_RE.search(line)
        if m_arm:
            parsed.arming_disable_flags_raw = m_arm.group(1).strip()
            continue

        if line.startswith("#"):
            continue

        m_board = _BOARD_NAME_RE.match(line)
        if m_board:
            parsed.board_name = m_board.group(1)
            continue

        m_prof = _PROFILE_RE.match(line)
        if m_prof:
            section = "profile"
            current_profile = int(m_prof.group(1))
            parsed.profile_settings.setdefault(current_profile, {})
            continue

        m_rprof = _RATEPROFILE_RE.match(line)
        if m_rprof:
            section = "rateprofile"
            current_rateprofile = int(m_rprof.group(1))
            parsed.rateprofile_settings.setdefault(current_rateprofile, {})
            continue

        if line.lower() == "master":
            section = "master"
            continue

        m_feat = _FEATURE_RE.match(line)
        if m_feat:
            neg, feat = m_feat.group(1), m_feat.group(2).upper()
            if neg == "-":
                parsed.features_disabled.add(feat)
                parsed.features_enabled.discard(feat)
            else:
                parsed.features_enabled.add(feat)
                parsed.features_disabled.discard(feat)
            continue

        m_ser = _SERIAL_RE.match(line)
        if m_ser:
            parsed.serial_ports.append(
                SerialPortConfig(
                    port_id=int(m_ser.group(1)),
                    function_mask=int(m_ser.group(2)),
                    msp_baud=int(m_ser.group(3)),
                    gps_baud=int(m_ser.group(4)),
                    telemetry_baud=int(m_ser.group(5)),
                    blackbox_baud=int(m_ser.group(6)),
                )
            )
            continue

        m_set = _SET_RE.match(line)
        if m_set:
            key, val = m_set.group(1).strip(), m_set.group(2).strip()
            if section == "profile":
                parsed.profile_settings.setdefault(current_profile, {})[key] = val
            elif section == "rateprofile":
                parsed.rateprofile_settings.setdefault(current_rateprofile, {})[key] = val
            else:
                parsed.master_settings[key] = val
            continue

        if line.startswith("aux "):
            parsed.aux_rules.append(line)
            continue

        if line.startswith("vtxtable "):
            parsed.vtxtable_lines.append(line)
            continue

        m_res = _RESOURCE_RE.match(line)
        if m_res:
            parsed.resources[m_res.group(1).upper()] = m_res.group(2).upper()
            continue

        m_map = _MAP_RE.match(line)
        if m_map:
            parsed.channel_map = m_map.group(1).upper()
            continue

    return parsed
