"""Unified CLI for FPV Toolkit (fpv-doctor, blackbox-tuner, elrs-edgetx-migrator)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .blackbox import (
    analyze_blackbox_log,
    build_tuning_report,
    generate_synthetic_blackbox_csv,
    parse_blackbox_file,
    parse_blackbox_text,
)
from .cloud_scout import run_daily_scout
from .doctor import FLIP_OVER_CHECKLIST, analyze_diff, decode_arming_flags, scan_windows_usb_drivers
from .migrator import (
    audit_edgetx_sd,
    backup_edgetx_sd,
    check_hardware_compatibility,
    inspect_elrs_lua,
    sync_elrs_lua,
)


def _configure_stdio() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def _cmd_doctor(args: argparse.Namespace) -> int:
    if args.windows_usb:
        res = scan_windows_usb_drivers()
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0

    if args.arming_flags:
        decoded = decode_arming_flags(args.arming_flags)
        if args.json:
            print(json.dumps([d.__dict__ for d in decoded], indent=2, ensure_ascii=False))
        else:
            for item in decoded:
                print(f"[{item.severity}] {item.code} — {item.title_tr}: {item.fix_tr}")
        return 0

    if args.flip_checklist:
        if args.json:
            print(json.dumps(FLIP_OVER_CHECKLIST, indent=2, ensure_ascii=False))
        else:
            print("=== 60 sn Kalkışta Takla Önleme Kontrol Listesi ===")
            for step in FLIP_OVER_CHECKLIST:
                print(f"{step['step']}. {step['title_tr']}\n   -> {step['detail_tr']}")
        return 0

    if not args.diff_file:
        print("Hata: `--diff-file`, `--arming-flags`, `--flip-checklist` veya `--windows-usb` belirtin.", file=sys.stderr)
        return 2

    diff_text = Path(args.diff_file).read_text(encoding="utf-8", errors="replace")
    report = analyze_diff(
        diff_text,
        avatar_firmware=args.avatar_fw,
        is_2s_build=args.is_2s,
        symptom_no_osd=args.no_osd,
        symptom_48v_bug=args.volt_48v,
        symptom_vtx_range_or_heat=args.vtx_check,
    )
    if args.json:
        payload = {
            "summary_tr": report.summary_tr,
            "summary_en": report.summary_en,
            "firmware": f"{report.parsed.firmware_name} {report.parsed.firmware_version}".strip(),
            "issues": [i.__dict__ for i in report.issues],
            "arming_flags": [f.__dict__ for f in report.arming_flags],
            "safe_cli_patch": report.safe_cli_patch,
        }
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    print(report.summary_tr)
    for issue in report.issues:
        print(f"\n[{issue.severity}] {issue.id} — {issue.title_tr}")
        print(f"  {issue.explanation_tr}")
    print("\n" + report.safe_cli_patch)
    return 0


def _cmd_blackbox(args: argparse.Namespace) -> int:
    if args.synthetic:
        csv_text = generate_synthetic_blackbox_csv(profile=args.synthetic)
        log = parse_blackbox_text(csv_text)
    elif args.log_file:
        log = parse_blackbox_file(args.log_file)
    else:
        print("Hata: `--log-file` veya `--synthetic <o4_jello|propwash|dterm_hot|bounceback|clean>` belirtin.", file=sys.stderr)
        return 2

    analysis = analyze_blackbox_log(log)
    report = build_tuning_report(analysis)

    if args.json:
        payload = {
            "analysis": {
                k: v
                for k, v in analysis.__dict__.items()
                if not k.startswith("spectrum_")
            },
            "findings_tr": report.findings_tr,
            "findings_en": report.findings_en,
            "hardware_tips_tr": report.hardware_tips_tr,
            "cli_params": report.cli_params,
            "safe_cli_diff": report.safe_cli_diff,
        }
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    print("=== Explainable Blackbox & O4 Lite Jello Raporu ===")
    for line in report.findings_tr:
        print(f" - {line}")
    if report.hardware_tips_tr:
        print("\nDonanım İpuçları:")
        for tip in report.hardware_tips_tr:
            print(f" * {tip}")
    print("\n" + report.safe_cli_diff)
    return 0


def _cmd_migrator(args: argparse.Namespace) -> int:
    if args.check_hw is not None:
        matches = check_hardware_compatibility(args.check_hw)
        if args.json:
            print(json.dumps([m.__dict__ for m in matches], indent=2, ensure_ascii=False))
        else:
            for item in matches:
                print(f"[{item.elrs4_status}] {item.name} ({item.mcu_or_link})\n  Lua: {item.recommended_lua}\n  {item.notes_tr}")
        return 0

    if not args.sd_root:
        print("Hata: `--sd-root <edgetx_sd_yolu>` veya `--check-hw <cihaz>` belirtin.", file=sys.stderr)
        return 2

    backup_path = None
    if args.backup:
        backup_path = backup_edgetx_sd(args.sd_root, args.backup_out)

    audit = audit_edgetx_sd(args.sd_root)
    lua_res = inspect_elrs_lua(args.sd_root, target_elrs_version=args.target_elrs)
    lua_sync_res = None
    if args.sync_lua:
        lua_sync_res = sync_elrs_lua(
            args.sd_root,
            target_elrs_version=args.target_elrs,
            download_online=args.download_lua,
            source_lua_path=args.lua_file,
        )

    if args.json:
        payload = {
            "backup_zip": str(backup_path) if backup_path else None,
            "safe_to_migrate": audit.safe_to_migrate,
            "models_count": len(audit.scan.models),
            "model_id_map": audit.model_id_map,
            "issues": [i.__dict__ for i in audit.issues],
            "lua_inspection": lua_res.__dict__,
            "lua_sync": lua_sync_res,
        }
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    if backup_path:
        print(f"Tam SD Kart Yedeği Alındı: {backup_path}")
    print(f"Taranan EdgeTX Model Sayısı: {len(audit.scan.models)} | Güvenli Geçiş: {audit.safe_to_migrate}")
    for issue in audit.issues:
        print(f"[{issue.severity}] {issue.model_name}: {issue.title_tr}\n  {issue.detail_tr}")
    print(f"\nELRS Lua Denetimi ({args.target_elrs}): [{lua_res.status}] {lua_res.message_tr}")
    return 0


def _cmd_scout(args: argparse.Namespace) -> int:
    report = run_daily_scout(
        out_dir=args.out_dir,
        max_items=args.max_items,
        offline_sample=args.offline_sample,
        use_gemini=args.use_gemini,
    )
    if args.json:
        payload = {
            "generated_utc": report.generated_utc,
            "total_fetched": report.total_fetched,
            "sources_ok": report.sources_ok,
            "skipped_sources": report.skipped_sources,
            "solved_count": len(report.solved_cases),
            "solved_cases": [c.__dict__ for c in report.solved_cases],
        }
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    print(
        f"Gunluk FPV Scout tamamlandi: {report.total_fetched} oge tarandi, "
        f"{len(report.solved_cases)} vaka eslesti -> {Path(args.out_dir) / 'latest.md'}"
    )
    for idx, case in enumerate(report.solved_cases, start=1):
        print(f"  {idx}. [{case.rule_id} / {case.tool_name}] {case.title} ({case.url})")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fpv-toolkit",
        description="FPV Toolkit — FPV Doctor, Explainable Blackbox/O4 Tuner & ELRS 4/EdgeTX Migrator",
    )
    parser.add_argument("--version", action="version", version=f"fpv-toolkit {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    # Doctor
    p_doc = sub.add_parser("doctor", help="Betaflight diff all teşhis, arming flag & Windows USB tarama")
    p_doc.add_argument("--diff-file", help="Betaflight diff all / dump metin dosyası")
    p_doc.add_argument("--avatar-fw", default="", help="Walksnail/Avatar HD sürümü (örn. 39.44.18)")
    p_doc.add_argument("--is-2s", action="store_true", help="2S sistem voltaj kontrolünü zorla")
    p_doc.add_argument("--no-osd", action="store_true", help="Eksik OSD semptomunu işaretle")
    p_doc.add_argument("--volt-48v", action="store_true", help="2S ~4.8V sabit voltaj semptomunu işaretle")
    p_doc.add_argument("--vtx-check", action="store_true", help="VTX PitMode / termal denetimini zorla")
    p_doc.add_argument("--arming-flags", default="", help="arming_disable_flags çözümle")
    p_doc.add_argument("--flip-checklist", action="store_true", help="60 sn kalkışta takla önleme kontrol listesi")
    p_doc.add_argument("--windows-usb", action="store_true", help="Read-only Windows Zero-Zadig STM32/DFU/VCP taraması")
    p_doc.add_argument("--json", action="store_true", help="JSON çıktı üret")
    p_doc.set_defaults(func=_cmd_doctor)

    # Blackbox
    p_bb = sub.add_parser("blackbox", help="Blackbox (.csv/.bbl/.bfl) & O4 Lite jello analizi")
    p_bb.add_argument("--log-file", help="Blackbox .csv / .bbl / .bfl dosyası")
    p_bb.add_argument(
        "--synthetic",
        choices=["o4_jello", "propwash", "dterm_hot", "bounceback", "clean"],
        help="Test ve demo için sentetik Blackbox logu üret ve analiz et",
    )
    p_bb.add_argument("--json", action="store_true", help="JSON çıktı üret")
    p_bb.set_defaults(func=_cmd_blackbox)

    # Migrator
    p_mig = sub.add_parser("migrator", help="ELRS 4 & EdgeTX SD kart yedek, model_id ve Lua denetimi")
    p_mig.add_argument("--sd-root", help="EdgeTX SD kart kök dizini")
    p_mig.add_argument("--backup", action="store_true", help="İşlem öncesi zaman damgalı .zip tam yedek al")
    p_mig.add_argument("--backup-out", help="Yedek .zip çıktı yolu")
    p_mig.add_argument("--target-elrs", default="4.2.0", help="Hedef ExpressLRS sürümü (örn. 4.2.0)")
    p_mig.add_argument("--check-hw", nargs="?", const="", help="ELRS 4 donanım uyumluluk DB sorgusu")
    p_mig.add_argument("--sync-lua", action="store_true", help="Uyumlu ELRS Lua script'ini SCRIPTS/TOOLS'a kur")
    p_mig.add_argument("--download-lua", action="store_true", help="Resmi ExpressLRS GitHub'dan indir")
    p_mig.add_argument("--lua-file", help="Yerel .lua dosyasından kur")
    p_mig.add_argument("--json", action="store_true", help="JSON çıktı üret")
    p_mig.set_defaults(func=_cmd_migrator)

    # Cloud Scout
    p_scout = sub.add_parser("scout", help="Düşük kotalı günlük FPV sorun & çözüm bulucu")
    p_scout.add_argument("--out-dir", default="reports", help="Çıktı klasörü (varsayılan: reports)")
    p_scout.add_argument("--max-items", type=int, default=5, help="Günlük en fazla çözümlenecek vaka sayısı")
    p_scout.add_argument("--offline-sample", action="store_true", help="Test için çevrimdışı örnek akış kullan")
    p_scout.add_argument("--use-gemini", action="store_true", help="GEMINI_API_KEY varsa opsiyonel kısa AI notu ekle")
    p_scout.add_argument("--json", action="store_true", help="JSON çıktı üret")
    p_scout.set_defaults(func=_cmd_scout)

    return parser


def main(argv: list[str] | None = None) -> int:
    _configure_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


def doctor_main() -> int:
    return main(["doctor", *sys.argv[1:]])


def blackbox_main() -> int:
    return main(["blackbox", *sys.argv[1:]])


def migrator_main() -> int:
    return main(["migrator", *sys.argv[1:]])


if __name__ == "__main__":
    raise SystemExit(main())
