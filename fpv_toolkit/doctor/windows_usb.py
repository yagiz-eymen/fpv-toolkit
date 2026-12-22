"""Read-only Windows Zero-Zadig STM32 / VCP / DFU / EdgeTX USB driver diagnostic."""

from __future__ import annotations

import json
import platform
import subprocess
from dataclasses import dataclass

KNOWN_FPV_USB_IDS: dict[tuple[str, str], dict[str, str]] = {
    ("0483", "DF11"): {
        "label": "STM32 Bootloader (DFU Mode)",
        "expected_driver": "WinUSB",
        "role": "Betaflight DFU firmware flashing",
    },
    ("0483", "5740"): {
        "label": "STM32 Virtual COM Port (VCP / EdgeTX)",
        "expected_driver": "usbser",
        "role": "Betaflight CLI/MSP or EdgeTX Serial",
    },
    ("10C4", "EA60"): {
        "label": "Silicon Labs CP210x UART Bridge",
        "expected_driver": "silabser",
        "role": "FC / ExpressLRS UART USB bridge",
    },
    ("1A86", "7523"): {
        "label": "WCH CH340 USB-Serial",
        "expected_driver": "CH341SER",
        "role": "Budget FC / ELRS UART USB bridge",
    },
    ("0403", "6001"): {
        "label": "FTDI FT232R USB UART",
        "expected_driver": "FTDIBUS",
        "role": "Serial UART adapter",
    },
}


@dataclass
class UsbDeviceFinding:
    """Single USB/Serial/DFU device diagnostic finding."""

    vid: str
    pid: str
    friendly_name: str
    status: str
    service: str
    instance_id: str
    diagnosis_tr: str
    diagnosis_en: str
    action_tr: str
    action_en: str
    healthy: bool


def evaluate_pnp_records(records: list[dict[str, str]]) -> list[UsbDeviceFinding]:
    """Classify PnP device records (works cross-platform for unit testing too)."""
    findings: list[UsbDeviceFinding] = []
    for rec in records:
        instance = str(rec.get("InstanceId", ""))
        upper_inst = instance.upper()
        matched_key = None
        for vid, pid in KNOWN_FPV_USB_IDS:
            if f"VID_{vid}" in upper_inst and f"PID_{pid}" in upper_inst:
                matched_key = (vid, pid)
                break
        if matched_key is None:
            continue

        vid, pid = matched_key
        meta = KNOWN_FPV_USB_IDS[matched_key]
        status = str(rec.get("Status", "Unknown"))
        service = str(rec.get("Service", "") or rec.get("DriverProviderName", ""))
        name = str(rec.get("FriendlyName") or meta["label"])

        healthy = status.upper() == "OK"
        if matched_key == ("0483", "DF11"):
            if "WINUSB" in service.upper():
                diag_tr = "DFU cihazı doğru WinUSB sürücüsüyle çalışıyor."
                diag_en = "DFU device is using the correct WinUSB driver."
                act_tr = "Doğrudan Betaflight WebSerial / Configurator üzerinden flash yapabilirsiniz."
                act_en = "Ready for DFU flashing via Betaflight Configurator / WebUSB."
            else:
                healthy = False
                diag_tr = f"DFU sürücü çakışması: WinUSB yerine `{service or 'bilinmeyen'}` yüklü (STTub30 olabilir)."
                diag_en = f"DFU driver conflict: `{service or 'unknown'}` loaded instead of WinUSB."
                act_tr = "Read-only öneri: ImpulseRC Driver Fixer veya resmi STM32 DFU WinUSB eşlemesi kullanın; başka USB aygıtlarına Zadig basmayın."
                act_en = "Safe fix: Run ImpulseRC Driver Fixer or bind WinUSB ONLY to `STM32 BOOTLOADER` (VID_0483&PID_DF11)."
        elif not healthy:
            diag_tr = f"Cihaz hata durumunda (`{status}`). Sürücü eksik veya kablo sadece şarj kablosu olabilir."
            diag_en = f"Device status `{status}`. Missing driver or faulty USB data cable."
            act_tr = f"Beklenen sürücü: {meta['expected_driver']}. Veri aktarımlı USB-C kablo ve anakart arka USB portunu deneyin."
            act_en = f"Expected driver: {meta['expected_driver']}. Try a verified data USB-C cable and motherboard rear port."
        else:
            diag_tr = f"Sağlıklı ({meta['role']})."
            diag_en = f"Healthy ({meta['role']})."
            act_tr = "İşlem gerekmiyor."
            act_en = "No action needed."

        findings.append(
            UsbDeviceFinding(
                vid=vid,
                pid=pid,
                friendly_name=name,
                status=status,
                service=service or "unknown",
                instance_id=instance,
                diagnosis_tr=diag_tr,
                diagnosis_en=diag_en,
                action_tr=act_tr,
                action_en=act_en,
                healthy=healthy,
            )
        )
    return findings


def scan_windows_usb_drivers() -> dict[str, object]:
    """Perform a read-only PowerShell PnP scan on Windows for FPV USB/DFU/VCP devices."""
    if platform.system().lower() != "windows":
        return {
            "platform": platform.system(),
            "supported": False,
            "message_tr": "Windows Zero-Zadig taraması yalnızca Windows üzerinde çalışır.",
            "message_en": "Windows Zero-Zadig scan only runs on Windows.",
            "findings": [],
        }

    ps_script = (
        "Get-PnpDevice -PresentOnly | "
        "Where-Object { $_.InstanceId -match 'VID_(0483|10C4|1A86|0403)' } | "
        "Select-Object FriendlyName, Status, InstanceId, Service | "
        "ConvertTo-Json -Compress"
    )
    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_script],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        raw = proc.stdout.strip()
        if not raw:
            records: list[dict[str, str]] = []
        else:
            data = json.loads(raw)
            records = data if isinstance(data, list) else [data]
        findings = evaluate_pnp_records(records)
        return {
            "platform": "Windows",
            "supported": True,
            "raw_count": len(records),
            "findings": [f.__dict__ for f in findings],
            "checklist_tr": [
                "FC/Kumanda görünmüyorsa önce veri hatlı (data) USB-C kablosu deneyin.",
                "EdgeTX kumandada (örn. Jumper T15 / Pocket) USB takınca ekrandan 'USB Serial (VCP)' veya 'USB Joystick' seçin.",
                "DFU modunda yalnızca VID_0483&PID_DF11 cihazı WinUSB olmalıdır.",
            ],
        }
    except Exception as exc:  # pragma: no cover - defensive host guard
        return {
            "platform": "Windows",
            "supported": True,
            "error": str(exc),
            "findings": [],
        }
