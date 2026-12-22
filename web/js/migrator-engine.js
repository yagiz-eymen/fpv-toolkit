/**
 * Browser & Node ES Module for ELRS 4 & EdgeTX Safe Migration Assistant.
 */

export const ELRS4_HARDWARE_DB = [
  {
    key: "radiomaster-pocket",
    name: "RadioMaster Pocket (Internal ELRS 2.4GHz)",
    category: "Transmitter",
    mcu: "ESP32 + SX1280",
    status: "SUPPORTED",
    lua: "elrsV4.lua",
    notesTr: "ELRS 4.x tam destekli. Önce EdgeTX MODELS/*.yml yedekleyin ve elrsV3.lua yerine elrsV4.lua koyun.",
    notesEn: "Fully supported on ELRS 4.x. Back up MODELS/*.yml and upgrade elrsV3.lua -> elrsV4.lua.",
  },
  {
    key: "radiomaster-gx10",
    name: "RadioMaster GX10",
    category: "Transmitter",
    mcu: "Dual-band / ESP32",
    status: "SUPPORTED",
    lua: "elrsV4.lua",
    notesTr: "EdgeTX renkli dokunmatik; AETR kanal sırasını ve CH5 arm mikserini doğrulayın.",
    notesEn: "EdgeTX touchscreen; verify AETR channel order and CH5 arm mix.",
  },
  {
    key: "radiomaster-gx12",
    name: "RadioMaster GX12 (Gemini Xrossband)",
    category: "Transmitter",
    mcu: "LR1121 Dual-Band",
    status: "SUPPORTED",
    lua: "elrsV4.lua",
    notesTr: "Gemini Xrossband için alıcı/kumanda ELRS 3.5+/4.x + güncel elrsV4.lua eşleştirin.",
    notesEn: "Match ELRS 3.5+/4.x and latest elrsV4.lua for Gemini Xrossband.",
  },
  {
    key: "radiomaster-tx15-max",
    name: "RadioMaster TX15 / TX15 Max",
    category: "Transmitter",
    mcu: "ESP32 Internal ELRS",
    status: "SUPPORTED",
    lua: "elrsV4.lua",
    notesTr: "ELRS 4 destekli. Donanım notu: erken seri güç tuşu takılı kalma riskine karşı fiziksel tuşu test edin.",
    notesEn: "ELRS 4 supported. Hardware QA note: test power button tactile return on early units.",
  },
  {
    key: "jumper-t15",
    name: "Jumper T15",
    category: "Transmitter",
    mcu: "ESP32 Internal ELRS",
    status: "SUPPORTED",
    lua: "elrsV4.lua",
    notesTr: "ELRS 4 destekli. PC bağlantısında veri USB-C kablosu ve EdgeTX USB Serial/Storage seçimi gerekir.",
    notesEn: "ELRS 4 supported. Ensure data USB-C cable and EdgeTX USB mode selection on PC.",
  },
  {
    key: "betafpv-literadio-3-pro",
    name: "BetaFPV LiteRadio 3 Pro",
    category: "Transmitter",
    mcu: "Custom STM32/ESP / 1MB Flash",
    status: "CAUTION",
    lua: "LiteRadio / ELRS 3.x",
    notesTr: "DİKKAT: Özel/1MB-kısıtlı donanım revizyonu bulunabilir; ELRS 4 flashlamadan önce hedef uyumluluğunu doğrulayın.",
    notesEn: "CAUTION: May have custom/1MB-limited hardware; verify target before flashing ELRS 4.",
  },
  {
    key: "spi-1mb-flash-rx",
    name: "SPI ELRS / 1MB Flash AIO FC (e.g. F411 SPI)",
    category: "AIO / RX",
    mcu: "Betaflight SPI SX1280",
    status: "INCOMPATIBLE",
    lua: "elrsV3.lua (Stay on 3.x)",
    notesTr: "UYUMSUZ: Dahili SPI ELRS alıcıları ELRS 4 çalıştırmaz. Harici UART ELRS alıcıya geçin veya 3.x'te kalın.",
    notesEn: "INCOMPATIBLE: Betaflight SPI ELRS cannot run ELRS 4.x. Add external UART RX or stay on 3.x.",
  },
  {
    key: "betafpv-matrix-1s-5in1-ii",
    name: "BetaFPV Matrix 1S 5in1 II AIO (Serial ELRS)",
    category: "AIO / RX",
    mcu: "Serial UART ELRS",
    status: "SUPPORTED",
    lua: "elrsV4.lua",
    notesTr: "Serial UART sürümü ELRS 4 uyumludur; Betaflight'ta `serialrx_provider = CRSF` ve `feature TELEMETRY` açın.",
    notesEn: "Serial UART edition supports ELRS 4; verify `serialrx_provider = CRSF` and `feature TELEMETRY`.",
  },
];

export function parseEdgeTxYaml(text) {
  const root = {};
  const stack = [{ indent: -1, container: root }];
  const lines = (text || "").split(/\r?\n/);

  const coerce = (raw) => {
    const v = raw.trim();
    if (!v) return "";
    if ((v.startsWith('"') && v.endsWith('"')) || (v.startsWith("'") && v.endsWith("'"))) return v.slice(1, -1);
    if (v === "true") return true;
    if (v === "false") return false;
    if (/^-?\d+$/.test(v)) return parseInt(v, 10);
    if (/^-?\d+\.\d+$/.test(v)) return parseFloat(v);
    return v;
  };

  for (let i = 0; i < lines.length; i++) {
    const raw = lines[i];
    const trimmed = raw.trim();
    if (!trimmed || trimmed.startsWith("#")) continue;
    const indent = raw.length - raw.trimStart().length;

    while (stack.length > 1 && indent <= stack[stack.length - 1].indent) {
      stack.pop();
    }
    const parent = stack[stack.length - 1].container;

    if (trimmed.startsWith("- ")) {
      const rest = trimmed.slice(2).trim();
      if (!Array.isArray(parent)) continue;
      if (rest.includes(":") && !rest.startsWith('"')) {
        const idx = rest.indexOf(":");
        const entry = { [rest.slice(0, idx).trim()]: coerce(rest.slice(idx + 1)) };
        parent.push(entry);
        stack.push({ indent: indent + 2, container: entry });
      } else {
        parent.push(coerce(rest));
      }
      continue;
    }

    const colon = trimmed.indexOf(":");
    if (colon === -1) continue;
    const key = trimmed.slice(0, colon).trim().replace(/^['"]|['"]$/g, "");
    const rest = trimmed.slice(colon + 1).trim();

    if (rest === "") {
      let nextIsList = false;
      for (let j = i + 1; j < lines.length; j++) {
        const nt = lines[j].trim();
        if (!nt || nt.startsWith("#")) continue;
        nextIsList = nt.startsWith("- ");
        break;
      }
      const box = nextIsList ? [] : {};
      if (!Array.isArray(parent)) {
        parent[key] = box;
        stack.push({ indent, container: box });
      }
    } else if (!Array.isArray(parent)) {
      parent[key] = coerce(rest);
    }
  }
  return root;
}

export function auditEdgeTxFiles(fileMap, targetElrs = "4.2.0") {
  // fileMap: { "MODELS/model1.yml": text, "RADIO/radio.yml": text, "SCRIPTS/TOOLS/elrsV3.lua": text }
  let radioOrder = "AETR";
  const radioKey = Object.keys(fileMap).find((k) => k.toUpperCase().endsWith("RADIO/RADIO.YML"));
  if (radioKey) {
    const r = parseEdgeTxYaml(fileMap[radioKey]);
    if (typeof r.defaultChannelOrder === "string") radioOrder = r.defaultChannelOrder.toUpperCase();
  }

  const models = [];
  const issues = [];
  const idBuckets = {};

  for (const [path, content] of Object.entries(fileMap)) {
    const up = path.toUpperCase();
    if (!up.includes("MODELS/") || !up.endsWith(".YML") || up.endsWith("MODELS.YML")) continue;
    const data = parseEdgeTxYaml(content);
    const header = typeof data.header === "object" && data.header ? data.header : {};
    const name = String(header.name || data.name || path.split("/").pop());
    const intMod = typeof data.internalModule === "object" && data.internalModule ? data.internalModule : {};
    const extMod = typeof data.externalModule === "object" && data.externalModule ? data.externalModule : {};
    const modelId = extMod.modelId ?? intMod.modelId ?? header.modelId ?? null;
    const tlmRatio = String(data.tlm_ratio || extMod.tlmRatio || intMod.tlmRatio || "UNSPECIFIED");
    const telemetryOk = Boolean(data.telemetrySensors || (tlmRatio && tlmRatio.toUpperCase() !== "OFF" && tlmRatio !== "UNSPECIFIED"));
    const chOrder = String(data.channelOrder || radioOrder).toUpperCase();

    models.push({ path, name, modelId, tlmRatio, channelOrder: chOrder, telemetryOk });

    if (modelId === null || modelId === undefined) {
      issues.push({
        id: "EDGETX-MISSING-MODEL-ID",
        severity: "WARNING",
        model: name,
        titleTr: "Model ID Tanımsız",
        titleEn: "Missing Model ID",
        detailTr: `${name} modelinde \`modelId\` bulunamadı.`,
        detailEn: `No \`modelId\` found in ${name}.`,
      });
    } else {
      idBuckets[modelId] = idBuckets[modelId] || [];
      idBuckets[modelId].push(name);
    }

    if (tlmRatio.toUpperCase() === "OFF" || !telemetryOk) {
      issues.push({
        id: "ELRS-BNF-TELEMETRY-OFF",
        severity: "WARNING",
        model: name,
        titleTr: "BNF Telemetri Eksik / tlm_ratio = OFF",
        titleEn: "Missing BNF Telemetry / tlm_ratio = OFF",
        detailTr: `${name} için \`tlm_ratio=${tlmRatio}\` veya sensör eksik (Meteor75 II telemetri kaybı sebebi).`,
        detailEn: `${name} has \`tlm_ratio=${tlmRatio}\` or missing telemetry sensors.`,
      });
    }

    if (chOrder !== "AETR") {
      issues.push({
        id: "EDGETX-CHANNEL-ORDER",
        severity: "WARNING",
        model: name,
        titleTr: `Kanal Sırası ${chOrder} (AETR Değil)`,
        titleEn: `Channel Order ${chOrder} (Not AETR)`,
        detailTr: `${name} \`${chOrder}\` kullanıyor; Betaflight varsayılanı AETR1234'tür.`,
        detailEn: `${name} uses \`${chOrder}\` instead of Betaflight default AETR1234.`,
      });
    }
  }

  for (const [mid, names] of Object.entries(idBuckets)) {
    if (names.length > 1) {
      issues.push({
        id: "ELRS-MODEL-ID-COLLISION",
        severity: "CRITICAL",
        model: names.join(", "),
        titleTr: `KRİTİK: model_id = ${mid} Çakışması`,
        titleEn: `CRITICAL: model_id = ${mid} Collision`,
        detailTr: `Şu modeller aynı model_id (${mid}) paylaşıyor: ${names.join(", ")}. ELRS 4 geçişinde Model Match çakışmasına yol açar!`,
        detailEn: `Models share model_id (${mid}): ${names.join(", ")}. Causes Model Match conflicts in ELRS 4.`,
      });
    }
  }

  // Lua check
  const targetMajor = (targetElrs.match(/^v?(\d+)/i) || ["", "4"])[1];
  const luaEntries = Object.entries(fileMap).filter(([p]) => /SCRIPTS\/TOOLS\/.*elrs.*\.lua$/i.test(p));
  let luaStatus = "MISSING";
  let luaMessageTr = "SD kartta ELRS Lua script bulunamadı.";
  let luaMessageEn = "No ELRS Lua script found on SD card.";

  if (luaEntries.length > 0) {
    const matched = luaEntries.some(([p, txt]) => {
      const m = txt.match(/(?:version|elrs)\s*[=: ]+\s*['"]?v?(\d+)/i);
      const vMaj = m ? m[1] : p.toLowerCase().includes("v4") ? "4" : p.toLowerCase().includes("v3") ? "3" : "";
      return vMaj === targetMajor;
    });
    if (matched) {
      luaStatus = "OK";
      luaMessageTr = `ELRS ${targetElrs} ile uyumlu Lua script doğrulandı (${luaEntries.map(([p]) => p.split("/").pop()).join(", ")}).`;
      luaMessageEn = `Compatible ELRS ${targetElrs} Lua script verified (${luaEntries.map(([p]) => p.split("/").pop()).join(", ")}).`;
    } else {
      luaStatus = "MISMATCH";
      luaMessageTr = `SÜRÜM UYUŞMAZLIĞI: Mevcut Lua (${luaEntries.map(([p]) => p.split("/").pop()).join(", ")}) ELRS ${targetElrs} ile uyuşmuyor ('loading channel' donma riski)!`;
      luaMessageEn = `VERSION MISMATCH: Installed Lua does not match ELRS ${targetElrs} (causes 'loading channel' freeze)!`;
    }
  }

  return {
    radioOrder,
    models,
    issues,
    idBuckets,
    safeToMigrate: !issues.some((i) => i.severity === "CRITICAL"),
    luaStatus,
    luaMessageTr,
    luaMessageEn,
    recommendedLua: targetMajor === "4" ? "elrsV4.lua" : "elrsV3.lua",
  };
}

export function filterHardwareDb(query) {
  const q = (query || "").trim().toLowerCase();
  if (!q) return ELRS4_HARDWARE_DB;
  const tokens = q.replace(/-/g, " ").split(/\s+/).filter(Boolean);
  return ELRS4_HARDWARE_DB.filter((item) => {
    const hay = `${item.key} ${item.name} ${item.category} ${item.mcu} ${item.notesTr} ${item.notesEn}`.toLowerCase();
    return tokens.every((t) => hay.includes(t));
  });
}

// Pure-JS Store-mode ZIP builder for instant client-side EdgeTX SD backup downloads
const CRC_TABLE = (() => {
  const tbl = new Uint32Array(256);
  for (let i = 0; i < 256; i++) {
    let c = i;
    for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    tbl[i] = c >>> 0;
  }
  return tbl;
})();

function crc32(bytes) {
  let c = 0xffffffff;
  for (let i = 0; i < bytes.length; i++) c = CRC_TABLE[(c ^ bytes[i]) & 0xff] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}

export function buildZipUint8Array(fileMap) {
  const enc = new TextEncoder();
  const localParts = [];
  const centralParts = [];
  let offset = 0;

  for (const [name, content] of Object.entries(fileMap)) {
    const nameBytes = enc.encode(name);
    const dataBytes = typeof content === "string" ? enc.encode(content) : content;
    const crc = crc32(dataBytes);

    const lh = new Uint8Array(30 + nameBytes.length);
    const lv = new DataView(lh.buffer);
    lv.setUint32(0, 0x04034b50, true);
    lv.setUint16(4, 20, true);
    lv.setUint32(14, crc, true);
    lv.setUint32(18, dataBytes.length, true);
    lv.setUint32(22, dataBytes.length, true);
    lv.setUint16(26, nameBytes.length, true);
    lh.set(nameBytes, 30);

    const ch = new Uint8Array(46 + nameBytes.length);
    const cv = new DataView(ch.buffer);
    cv.setUint32(0, 0x02014b50, true);
    cv.setUint16(4, 20, true);
    cv.setUint16(6, 20, true);
    cv.setUint32(16, crc, true);
    cv.setUint32(20, dataBytes.length, true);
    cv.setUint32(24, dataBytes.length, true);
    cv.setUint16(28, nameBytes.length, true);
    cv.setUint32(42, offset, true);
    ch.set(nameBytes, 46);

    localParts.push(lh, dataBytes);
    centralParts.push(ch);
    offset += lh.length + dataBytes.length;
  }

  let cdSize = 0;
  for (const c of centralParts) cdSize += c.length;
  const eocd = new Uint8Array(22);
  const ev = new DataView(eocd.buffer);
  ev.setUint32(0, 0x06054b50, true);
  ev.setUint16(8, centralParts.length, true);
  ev.setUint16(10, centralParts.length, true);
  ev.setUint32(12, cdSize, true);
  ev.setUint32(16, offset, true);

  const total = offset + cdSize + eocd.length;
  const out = new Uint8Array(total);
  let pos = 0;
  for (const p of [...localParts, ...centralParts, eocd]) {
    out.set(p, pos);
    pos += p.length;
  }
  return out;
}
