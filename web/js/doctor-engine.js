/**
 * Browser & Node ES Module for FPV Doctor & Auto-Fixer.
 */

export const ARMING_FLAG_DB = {
  NOGYRO: {
    code: "NOGYRO",
    bit: 0,
    severity: "CRITICAL",
    titleTr: "Gyro Algılanmadı",
    titleEn: "No Gyro Detected",
    fixTr: "FC gyro donanımı yanıt vermiyor. `gyro_to_use` ayarını ve hedef (target) firmware'i kontrol edin.",
    fixEn: "FC gyro did not respond. Verify `gyro_to_use` and target firmware.",
  },
  FAILSAFE: {
    code: "FAILSAFE",
    bit: 1,
    severity: "CRITICAL",
    titleTr: "Failsafe Aktif",
    titleEn: "Failsafe Active",
    fixTr: "Alıcı sinyal almıyor; kumandayı açıp bind durumunu doğrulayın.",
    fixEn: "Receiver in failsafe; power radio and check bind status.",
  },
  RXLOSS: {
    code: "RXLOSS",
    bit: 2,
    severity: "CRITICAL",
    titleTr: "Alıcı Sinyali Yok (RXLOSS)",
    titleEn: "No Valid Receiver Signal",
    fixTr: "Kumandayı açın, ELRS binding phrase ve `serialrx_provider` / UART RX bağlantısını kontrol edin.",
    fixEn: "Verify radio power, ELRS binding phrase, UART RX pad, and `serialrx_provider`.",
  },
  BADRX: {
    code: "BADRX",
    bit: 3,
    severity: "WARNING",
    titleTr: "Bozuk Alıcı Kurtarma",
    titleEn: "Bad RX Recovery",
    fixTr: "Throttle'ı sıfıra indirip arm switch'i kapatıp yeniden açın.",
    fixEn: "Lower throttle to zero and cycle the arm switch.",
  },
  BOXFAILSAFE: {
    code: "BOXFAILSAFE",
    bit: 4,
    severity: "CRITICAL",
    titleTr: "Failsafe Switch Aktif",
    titleEn: "Failsafe Switch Engaged",
    fixTr: "Modes sekmesindeki Failsafe anahtarını kapatın.",
    fixEn: "Turn off the Failsafe switch configured in Modes tab.",
  },
  RUNAWAY: {
    code: "RUNAWAY",
    bit: 5,
    severity: "CRITICAL",
    titleTr: "Runaway Takeoff Koruması",
    titleEn: "Runaway Takeoff Prevention",
    fixTr: "Ters pervane, ters motor yönü veya yanlış FC kart yönü! Aşağıdaki 60 sn takla kontrol listesini uygulayın.",
    fixEn: "Wrong prop/motor direction or board alignment! Complete the 60s flip checklist below.",
  },
  CRASH: {
    code: "CRASH",
    bit: 6,
    severity: "WARNING",
    titleTr: "Çarpma Algılandı",
    titleEn: "Crash Detected",
    fixTr: "Disarm edip pervane/frame kontrolü sonrası pili yeniden takın.",
    fixEn: "Disarm, inspect props/frame, and power-cycle.",
  },
  THROTTLE: {
    code: "THROTTLE",
    bit: 7,
    severity: "CRITICAL",
    titleTr: "Gaz (Throttle) Sıfırda Değil",
    titleEn: "Throttle Not Low",
    fixTr: "Gaz çubuğunu en alta indirin; hala sürüyorsa `min_check` (1050) ve endpoint kalibrasyonunu kontrol edin.",
    fixEn: "Lower throttle stick below `min_check` (1050) or calibrate radio endpoints.",
  },
  ANGLE: {
    code: "ANGLE",
    bit: 8,
    severity: "WARNING",
    titleTr: "Drone Eğimli (Açı Limiti)",
    titleEn: "Craft Not Level",
    fixTr: "Drone'u düz zemine koyun (`small_angle`) ve Setup sekmesinde ACC kalibre edin.",
    fixEn: "Place craft on level ground (`small_angle`) and calibrate accelerometer.",
  },
  BOOTGRACE: {
    code: "BOOTGRACE",
    bit: 9,
    severity: "INFO",
    titleTr: "Açılış Bekleme Süresi",
    titleEn: "Boot Grace Period",
    fixTr: "FC açıldıktan sonra 2–3 saniye bekleyin.",
    fixEn: "Wait 2-3 seconds after boot.",
  },
  NOPREARM: {
    code: "NOPREARM",
    bit: 10,
    severity: "WARNING",
    titleTr: "Prearm Anahtarı Basılı Değil",
    titleEn: "Prearm Switch Not Active",
    fixTr: "Arm etmeden önce Prearm switch'ini basılı/aktif tutun.",
    fixEn: "Engage your Prearm switch before arming.",
  },
  LOAD: {
    code: "LOAD",
    bit: 11,
    severity: "CRITICAL",
    titleTr: "Yüksek CPU Yükü",
    titleEn: "System CPU Load Too High",
    fixTr: "PID loop frekansını düşürün (8kHz → 4kHz) veya gereksiz özellikleri kapatın.",
    fixEn: "Lower PID loop frequency (8kHz -> 4kHz) or disable unused features.",
  },
  CALIB: {
    code: "CALIB",
    bit: 12,
    severity: "INFO",
    titleTr: "Gyro Kalibrasyonu Sürüyor",
    titleEn: "Gyro Calibrating",
    fixTr: "Kalibrasyon bitene kadar drone'u hareket ettirmeyin.",
    fixEn: "Keep aircraft still until calibration completes.",
  },
  CLI: {
    code: "CLI",
    bit: 13,
    severity: "INFO",
    titleTr: "CLI Sekmesi Açık",
    titleEn: "CLI Active",
    fixTr: "`exit` yazın veya USB bağlantısını kesin.",
    fixEn: "Type `exit` or unplug USB.",
  },
  CMS: {
    code: "CMS",
    bit: 14,
    severity: "INFO",
    titleTr: "OSD Menüsü (CMS) Açık",
    titleEn: "OSD Menu Active",
    fixTr: "Gözlük OSD menüsünden Save & Exit yapın.",
    fixEn: "Save and exit OSD CMS menu.",
  },
  MSP: {
    code: "MSP",
    bit: 16,
    severity: "INFO",
    titleTr: "USB / Configurator Bağlı (MSP)",
    titleEn: "MSP Connection Active",
    fixTr: "Bilgisayar USB kablosu bağlıyken motorlar güvenlik için dönmez; USB'yi çıkarın.",
    fixEn: "Motor arming is blocked while Configurator/USB MSP is active.",
  },
  GPS: {
    code: "GPS",
    bit: 18,
    severity: "WARNING",
    titleTr: "GPS Uydu Kilidi Bekleniyor",
    titleEn: "Waiting for GPS Fix",
    fixTr: "Açık alanda uydu kilidi bekleyin (`gps_rescue_min_sats`).",
    fixEn: "Wait outdoors for GPS satellite fix (`gps_rescue_min_sats`).",
  },
  RESC: {
    code: "RESC",
    bit: 19,
    severity: "WARNING",
    titleTr: "GPS Rescue Switch Açık",
    titleEn: "GPS Rescue Switch Active",
    fixTr: "Kumandada GPS Rescue switch'ini kapatın.",
    fixEn: "Disable GPS Rescue switch before arming.",
  },
  RPMFILTER: {
    code: "RPMFILTER",
    bit: 20,
    severity: "CRITICAL",
    titleTr: "Bidirectional DShot / RPM Filtre Hatası",
    titleEn: "RPM Filter Error",
    fixTr: "LiPo takılıyken de görünüyorsa ESC Bluejay/BLHeli32 değil veya `dshot_bidir` kapalı olmalıdır.",
    fixEn: "If present with LiPo connected, verify Bidirectional DShot ESC support or disable `dshot_bidir`.",
  },
  REBOOT_REQ: {
    code: "REBOOT_REQ",
    bit: 21,
    severity: "WARNING",
    titleTr: "Yeniden Başlatma Gerekli",
    titleEn: "Reboot Required",
    fixTr: "CLI'da `save` yazın veya pili çıkarıp takın.",
    fixEn: "Run `save` in CLI or power-cycle the FC.",
  },
  ARM_SWITCH: {
    code: "ARM_SWITCH",
    bit: 25,
    severity: "WARNING",
    titleTr: "Arm Switch Açık Bırakılmış",
    titleEn: "Arm Switch Engaged",
    fixTr: "Arm switch'ini kapalı konuma getirip tekrar açın.",
    fixEn: "Reset Arm switch to DISARMED, then arm again.",
  },
};

const FLAG_ALIASES = {
  NO_GYRO: "NOGYRO",
  BAD_RX_RECOVERY: "BADRX",
  RUNAWAY_TAKEOFF: "RUNAWAY",
  CRASH_DETECTED: "CRASH",
  REBOOT_REQUIRED: "REBOOT_REQ",
  DSHOT_BITBANG: "DSHOT_BBANG",
  ACC_CALIBRATION: "ACC_CAL",
  MOTOR_PROTOCOL: "MOTOR_PROTO",
};

export const FLIP_OVER_CHECKLIST = [
  {
    step: "1",
    titleTr: "FC Kart Yönü (Setup 3D Modeli)",
    titleEn: "FC Board Alignment (Setup 3D Preview)",
    detailTr: "Drone'u öne/sağa yatırın; 3D model aynı yöne dönmüyorsa `board_align_yaw` ayarlayın.",
    detailEn: "Tilt the quad forward/right; verify 3D preview matches or adjust `board_align_yaw`.",
  },
  {
    step: "2",
    titleTr: "Motor Sıralaması (Pervaneler SÖKÜLÜ!)",
    titleEn: "Motor Order (PROPS OFF!)",
    detailTr: "Motors sekmesinde 1=Sağ Arka, 2=Sağ Ön, 3=Sol Arka, 4=Sol Ön doğrulayın.",
    detailEn: "In Motors tab (props off): 1=Rear-Right, 2=Front-Right, 3=Rear-Left, 4=Front-Left.",
  },
  {
    step: "3",
    titleTr: "Motor Dönüş Yönü (`yaw_motors_reversed`)",
    titleEn: "Motor Spin Direction (`yaw_motors_reversed`)",
    detailTr: "Props In (`OFF`) veya Props Out (`ON`) ayarıyla fiziksel dönüş yönünü eşleştirin.",
    detailEn: "Match physical motor spin direction with `yaw_motors_reversed` (`OFF`=Props In, `ON`=Props Out).",
  },
  {
    step: "4",
    titleTr: "Pervane Hücum Kenarı",
    titleEn: "Propeller Leading Edge",
    detailTr: "Her pervanenin yüksek kenarı kendi motor dönüş yönüne bakmalıdır.",
    detailEn: "Ensure the raised leading edge of each blade faces its motor rotation direction.",
  },
];

export function decodeArmingFlags(rawText) {
  const text = (rawText || "").trim();
  if (!text) return [];
  const results = [];
  const seen = new Set();

  if (/^0x[0-9a-f]+$/i.test(text) || /^\d+$/.test(text)) {
    const mask = text.toLowerCase().startsWith("0x") ? parseInt(text, 16) : parseInt(text, 10);
    for (const info of Object.values(ARMING_FLAG_DB)) {
      if ((mask & (1 << info.bit)) !== 0) {
        results.push(info);
        seen.add(info.code);
      }
    }
    return results;
  }

  for (const rawTok of text.replace(/,/g, " ").split(/\s+/)) {
    const tok = rawTok.trim().toUpperCase();
    if (!tok) continue;
    const code = FLAG_ALIASES[tok] || tok;
    if (seen.has(code)) continue;
    seen.add(code);
    results.push(
      ARMING_FLAG_DB[code] || {
        code,
        bit: -1,
        severity: "INFO",
        titleTr: `Bilinmeyen Flag: ${code}`,
        titleEn: `Unknown Flag: ${code}`,
        fixTr: "Betaflight `status` çıktısını ve Modes sekmesini kontrol edin.",
        fixEn: "Inspect Betaflight `status` output and Modes tab.",
      }
    );
  }
  return results;
}

export function parseBetaflightDiff(text) {
  const parsed = {
    firmwareName: "",
    firmwareVersion: "",
    boardName: "",
    targetName: "",
    gyroHardware: "",
    featuresEnabled: new Set(),
    featuresDisabled: new Set(),
    serialPorts: [],
    masterSettings: {},
    profileSettings: {},
    auxRules: [],
    vtxtableLines: [],
    armingDisableFlagsRaw: "",
  };

  let section = "master";
  let currentProfile = 0;

  for (const rawLine of (text || "").split(/\r?\n/)) {
    const line = rawLine.trim();
    if (!line) continue;

    const mVer = line.match(/^#\s*(Betaflight|INAV|EmuFlight)\s*\/\s*([^\s]+)(?:\s*\([^\)]+\))?\s+([^\s]+)/i);
    if (mVer) {
      parsed.firmwareName = mVer[1];
      parsed.targetName = mVer[2];
      parsed.firmwareVersion = mVer[3];
      continue;
    }

    const mGyro = line.match(/(MPU6500|MPU6000|ICM42688P|ICM-42688-P|BMI270|LSM6DSK320X)/i);
    if (mGyro && !parsed.gyroHardware) {
      parsed.gyroHardware = mGyro[1].toUpperCase();
    }

    const mArm = line.match(/arming\s+disable\s+flags\s*:\s*(.+)$/i);
    if (mArm) {
      parsed.armingDisableFlagsRaw = mArm[1].trim();
      continue;
    }

    if (line.startsWith("#")) continue;

    const mBoard = line.match(/^board_name\s+(\S+)/i);
    if (mBoard) {
      parsed.boardName = mBoard[1];
      continue;
    }

    const mProf = line.match(/^profile\s+(\d+)$/i);
    if (mProf) {
      section = "profile";
      currentProfile = parseInt(mProf[1], 10);
      parsed.profileSettings[currentProfile] = parsed.profileSettings[currentProfile] || {};
      continue;
    }

    if (line.toLowerCase() === "master") {
      section = "master";
      continue;
    }

    const mFeat = line.match(/^feature\s+(-?)([A-Z0-9_]+)$/i);
    if (mFeat) {
      const feat = mFeat[2].toUpperCase();
      if (mFeat[1] === "-") {
        parsed.featuresDisabled.add(feat);
        parsed.featuresEnabled.delete(feat);
      } else {
        parsed.featuresEnabled.add(feat);
        parsed.featuresDisabled.delete(feat);
      }
      continue;
    }

    const mSer = line.match(/^serial\s+(-?\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)/);
    if (mSer) {
      const mask = parseInt(mSer[2], 10);
      parsed.serialPorts.push({
        portId: parseInt(mSer[1], 10),
        functionMask: mask,
        hasMsp: (mask & 1) !== 0,
        hasGps: (mask & 2) !== 0,
        hasSerialRx: (mask & 64) !== 0,
        hasSmartAudio: (mask & 1024) !== 0,
        hasTramp: (mask & 2048) !== 0,
        hasVtxMsp: (mask & 131072) !== 0,
      });
      continue;
    }

    const mSet = line.match(/^set\s+([a-zA-Z0-9_]+)\s*=\s*(.+)$/);
    if (mSet) {
      const k = mSet[1].trim();
      const v = mSet[2].trim();
      if (section === "profile") {
        parsed.profileSettings[currentProfile][k] = v;
      } else {
        parsed.masterSettings[k] = v;
      }
      continue;
    }

    if (line.startsWith("aux ")) parsed.auxRules.push(line);
    if (line.startsWith("vtxtable ")) parsed.vtxtableLines.push(line);
  }

  return parsed;
}

function getSetting(parsed, key) {
  if (key in parsed.masterSettings) return parsed.masterSettings[key];
  if (parsed.profileSettings[0] && key in parsed.profileSettings[0]) return parsed.profileSettings[0][key];
  return undefined;
}

export function analyzeBetaflightDiff(diffText, options = {}) {
  const parsed = parseBetaflightDiff(diffText);
  const issues = [];
  const patchLines = [];
  const addPatch = (lines) => {
    for (const ln of lines) {
      if (!patchLines.includes(ln)) patchLines.push(ln);
    }
  };

  const gpsEnabled =
    parsed.featuresEnabled.has("GPS") ||
    parsed.serialPorts.some((p) => p.hasGps) ||
    parsed.auxRules.some((a) => a.toUpperCase().includes("RESCUE")) ||
    getSetting(parsed, "gps_provider") !== undefined;

  if (/^2026\.12(\.|$)/.test(parsed.firmwareVersion) && gpsEnabled) {
    issues.push({
      id: "BF-2026-12-GPS-CRASH",
      severity: "CRITICAL",
      titleTr: "Betaflight 2026.12.x GPS Çökme Bug'ı Riski",
      titleEn: "Betaflight 2026.12.x GPS Crash Bug Risk",
      explanationTr: `Firmware ${parsed.firmwareVersion} ve GPS aktif. Aralık 2026 PSA uyarısına göre GPS verisi FC çökmesine yol açabilir; yamalı bugfix sürümüne geçin.`,
      explanationEn: `Firmware ${parsed.firmwareVersion} with GPS active. Known Dec 2026 PSA GPS crash bug; flash patched release before flight.`,
      fixCli: ["# Yamalı Betaflight 2026.12.x bugfix sürümüne güncelleyin"],
    });
  }

  if (parsed.gyroHardware.includes("MPU6500") || (diffText || "").toUpperCase().includes("MPU6500")) {
    issues.push({
      id: "BF-LEGACY-MPU6500",
      severity: "WARNING",
      titleTr: "Legacy Gyro (MPU6500) Gürültü & Filtre Uyarısı",
      titleEn: "Legacy Gyro (MPU6500) Filter Guidance",
      explanationTr: "MPU6500 yeni Betaflight sürümlerinde legacy işaretlidir; yüksek gürültü tabanı nedeniyle dinamik LPF alt sınırını 200 Hz altına düşürmeyin.",
      explanationEn: "MPU6500 is marked legacy in modern Betaflight; keep dynamic gyro LPF min >= 200 Hz.",
      fixCli: ["set gyro_lpf1_dyn_min_hz = 200"],
    });
  }

  const vtxMspPort = parsed.serialPorts.find((p) => p.hasVtxMsp) || parsed.serialPorts.find((p) => p.hasMsp && p.portId !== 20 && p.portId >= 0);
  const vcd = (getSetting(parsed, "vcd_video_system") || "").toUpperCase();
  const osdDev = (getSetting(parsed, "osd_displayport_device") || "").toUpperCase();
  const cw = getSetting(parsed, "osd_canvas_width");
  const ch = getSetting(parsed, "osd_canvas_height");
  const avatarContext = Boolean(options.avatarFirmware) || Boolean(options.symptomNoOsd) || vcd === "HD" || osdDev === "MSP" || Boolean(vtxMspPort);

  if (avatarContext) {
    const fixOsd = [];
    if (!parsed.featuresEnabled.has("OSD")) fixOsd.push("feature OSD");
    if (osdDev !== "MSP") fixOsd.push("set osd_displayport_device = MSP");
    if (vcd !== "HD") fixOsd.push("set vcd_video_system = HD");
    if (cw !== "53" || ch !== "20") {
      fixOsd.push("set osd_canvas_width = 53", "set osd_canvas_height = 20");
    }
    if (getSetting(parsed, "displayport_msp_serial") === undefined && vtxMspPort) {
      fixOsd.push(`set displayport_msp_serial = ${vtxMspPort.portId}`);
    }
    if (fixOsd.length > 0 || options.symptomNoOsd) {
      const finalFix = fixOsd.length > 0 ? fixOsd : ["feature OSD", "set osd_displayport_device = MSP", "set vcd_video_system = HD", "set osd_canvas_width = 53", "set osd_canvas_height = 20"];
      addPatch(finalFix);
      issues.push({
        id: "WS-AVATAR-MSP-OSD",
        severity: options.symptomNoOsd || osdDev !== "MSP" || vcd !== "HD" ? "CRITICAL" : "WARNING",
        titleTr: "Walksnail / Avatar HD (39.44.18+) MSP OSD & Canvas Yaması",
        titleEn: "Walksnail / Avatar HD (39.44.18+) MSP OSD & Canvas Fix",
        explanationTr: "Avatar HD 39.44.18+ sonrası kaybolan Betaflight OSD ve canvas ayarları için MSP DisplayPort + HD (53x20) yaması üretildi.",
        explanationEn: "Generated MSP DisplayPort + HD (53x20) patch for missing Betaflight OSD/canvas on Avatar HD 39.44.18+.",
        fixCli: finalFix,
      });
    }
  }

  const vbatSrc = (getSetting(parsed, "voltage_meter_source") || "ADC").toUpperCase();
  const vbatScale = parseInt(getSetting(parsed, "vbat_scale") || "110", 10);
  const scaleBad = Number.isNaN(vbatScale) || vbatScale < 50 || vbatScale > 200;
  if (options.symptom48vBug || vbatSrc !== "ADC" || scaleBad || (options.is2sBuild && avatarContext)) {
    const fixVolt = [
      "set voltage_meter_source = ADC",
      "set vbat_scale = 110",
      "set vbat_max_cell_voltage = 435",
      "set vbat_min_cell_voltage = 330",
      "set vbat_warning_cell_voltage = 350",
    ];
    addPatch(fixVolt);
    issues.push({
      id: "WS-AVATAR-2S-VOLT",
      severity: options.symptom48vBug || vbatSrc !== "ADC" ? "CRITICAL" : "WARNING",
      titleTr: "2S Avatar HD ~4.8V Sabit Voltaj Okuma Hatası",
      titleEn: "2S Avatar HD Constant ~4.8V Voltage Bug",
      explanationTr: `Voltaj kaynağı ${vbatSrc} (vbat_scale=${vbatScale}). 2S sistemlerde VTX 5V hattının ~4.8V görünmesini engellemek için ADC kaynağı zorlandı.`,
      explanationEn: `Voltage source is ${vbatSrc} (vbat_scale=${vbatScale}). Enforced FC ADC sensing to avoid 5V BEC ~4.8V reading.`,
      fixCli: fixVolt,
    });
  }

  const vtxPit = (getSetting(parsed, "vtx_pit_mode") || "").toUpperCase();
  const vtxPwr = getSetting(parsed, "vtx_power");
  const vtxLpd = (getSetting(parsed, "vtx_low_power_disarm") || getSetting(parsed, "tx_low_power_disarm") || "").toUpperCase();
  if (vtxPit === "ON" || vtxPwr === "1" || vtxLpd === "OFF" || vtxLpd === "" || options.symptomVtxCheck) {
    const fixVtx = [];
    if (vtxPit === "ON" || options.symptomVtxCheck) fixVtx.push("set vtx_pit_mode = OFF");
    if (vtxPwr === "1") fixVtx.push("set vtx_power = 3");
    if (vtxLpd === "OFF" || vtxLpd === "" || options.symptomVtxCheck) fixVtx.push("set vtx_low_power_disarm = ON");
    addPatch(fixVtx);
    issues.push({
      id: "VTX-THERMAL-PIT-GUARD",
      severity: vtxPit === "ON" ? "CRITICAL" : "WARNING",
      titleTr: "VTX PitMode / 25mW Kilit & Termal Koruma Denetimi",
      titleEn: "VTX PitMode / 25mW Lock & Thermal Guard",
      explanationTr: "PitMode (5m menzil çöküşü) kapatıldı ve masaüstü aşırı ısınmasına karşı `vtx_low_power_disarm = ON` eklendi.",
      explanationEn: "Cleared PitMode (5m range drop) and enabled `vtx_low_power_disarm = ON` against bench overheating.",
      fixCli: fixVtx,
    });
  }

  const rxProv = (getSetting(parsed, "serialrx_provider") || "").toUpperCase();
  if (rxProv === "CRSF" && !parsed.featuresEnabled.has("TELEMETRY")) {
    addPatch(["feature TELEMETRY"]);
    issues.push({
      id: "RX-ELRS-TELEMETRY-OFF",
      severity: "WARNING",
      titleTr: "ELRS / CRSF Telemetri Özelliği Kapalı",
      titleEn: "ELRS / CRSF Telemetry Disabled",
      explanationTr: "`serialrx_provider = CRSF` ancak `feature TELEMETRY` kapalı; kumandada pil telemetrisi görünmez.",
      explanationEn: "`serialrx_provider = CRSF` is set while `feature TELEMETRY` is disabled.",
      fixCli: ["feature TELEMETRY"],
    });
  }

  const rawFlags = (options.armingFlagsOverride || parsed.armingDisableFlagsRaw || "").trim();
  const armingFlags = decodeArmingFlags(rawFlags);

  const safeCliPatch = patchLines.length
    ? [
        "# === FPV Doctor Güvenli CLI Yaması (Önce `diff all` yedeği alın!) ===",
        ...patchLines,
        "# Hazır olduğunuzda kalıcı kayıt için: save",
      ].join("\n")
    : "# Kritik otomatik CLI yaması gerekmiyor.";

  return {
    parsed,
    issues,
    armingFlags,
    safeCliPatch,
  };
}
