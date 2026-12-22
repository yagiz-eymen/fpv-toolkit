"""ELRS 4 & EdgeTX Safe Migration Assistant."""

from .checks import MigrationIssue, MigrationReport, audit_edgetx_sd
from .compatibility import ELRS4_HARDWARE_DB, HardwareCompatibility, check_hardware_compatibility
from .edgetx import EdgeTXModel, EdgeTXScanResult, backup_edgetx_sd, parse_edgetx_yaml, scan_edgetx_sd
from .lua import LuaInspectionResult, inspect_elrs_lua, sync_elrs_lua

__all__ = [
    "ELRS4_HARDWARE_DB",
    "EdgeTXModel",
    "EdgeTXScanResult",
    "HardwareCompatibility",
    "LuaInspectionResult",
    "MigrationIssue",
    "MigrationReport",
    "audit_edgetx_sd",
    "backup_edgetx_sd",
    "check_hardware_compatibility",
    "inspect_elrs_lua",
    "parse_edgetx_yaml",
    "scan_edgetx_sd",
    "sync_elrs_lua",
]
