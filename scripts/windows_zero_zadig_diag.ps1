<#
.SYNOPSIS
    FPV Toolkit - Read-Only Windows Zero-Zadig STM32 / VCP / DFU USB Diagnostic
.DESCRIPTION
    Safely inspects connected USB / Serial / DFU devices without modifying drivers or registry.
#>

$ErrorActionPreference = 'SilentlyContinue'

Write-Host "=== FPV Doctor: Windows Zero-Zadig USB / DFU / VCP Teshis (Read-Only) ===" -ForegroundColor Cyan

$devices = Get-PnpDevice -PresentOnly | Where-Object {
    $_.InstanceId -match 'VID_(0483|10C4|1A86|0403|1209)'
}

if (-not $devices) {
    Write-Host "[UYARI] Bagli STM32 / CP210x / CH340 / FTDI / EdgeTX USB aygiti bulunamadi." -ForegroundColor Yellow
    Write-Host "  1. Veri aktarimli (data) USB-C kablosu kullandiginizdan emin olun."
    Write-Host "  2. EdgeTX kumandada USB takinca 'USB Serial (VCP)' secenegini secin."
    Write-Host "  3. DFU icin BOOT butonuna basili tutarak USB'yi takin."
    exit 0
}

foreach ($dev in $devices) {
    $inst = $dev.InstanceId.ToUpper()
    $svc = if ($dev.Service) { $dev.Service } else { "bilinmiyor" }
    Write-Host ""
    Write-Host "Aygit : $($dev.FriendlyName)" -ForegroundColor White
    Write-Host "Durum : $($dev.Status) | Surucu(Service): $svc"
    Write-Host "ID    : $($dev.InstanceId)"

    if ($inst -match 'VID_0483' -and $inst -match 'PID_DF11') {
        if ($svc -match 'WinUSB') {
            Write-Host "  [OK] STM32 DFU dogru WinUSB surucusuyle hazir." -ForegroundColor Green
        } else {
            Write-Host "  [HATA] DFU modunda WinUSB yerine '$svc' yuklu!" -ForegroundColor Red
            Write-Host "  Oneri: ImpulseRC Driver Fixer calistirin veya Zadig'de YALNIZCA 'STM32 BOOTLOADER' (0483:DF11) icin WinUSB secin."
        }
    } elseif ($inst -match 'VID_0483' -and $inst -match 'PID_5740') {
        if ($dev.Status -eq 'OK') {
            Write-Host "  [OK] STM32 VCP / EdgeTX seri baglantisi saglikli." -ForegroundColor Green
        } else {
            Write-Host "  [UYARI] STM32 VCP hatali durumda ($($dev.Status)). Kablo/port degistirin." -ForegroundColor Yellow
        }
    }
}

Write-Host ""
Write-Host "Not: Bu betik salt-okunurdur (read-only); sisteminizde hicbir surucuyu degistirmez." -ForegroundColor DarkGray
