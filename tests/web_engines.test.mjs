import test from "node:test";
import assert from "node:assert/strict";

import { analyzeBetaflightDiff, decodeArmingFlags } from "../web/js/doctor-engine.js";
import {
  GUARDRAILS,
  analyzeBlackboxAndBuildReport,
  generateSyntheticBlackboxCsv,
  parseBlackboxCsv,
} from "../web/js/blackbox-engine.js";
import { auditEdgeTxFiles, buildZipUint8Array, filterHardwareDb } from "../web/js/migrator-engine.js";

test("doctor-engine detects BF 2026.12 GPS crash, MPU6500, Avatar OSD/4.8V & PitMode", () => {
  const sample = `
# Betaflight / STM32F405 (S405) 2026.12.1 Dec 20 2026 / 09:00:00
# MPU6500
feature -OSD
feature GPS
serial 0 131072 115200 57600 0 115200
set osd_displayport_device = MAX7456
set vcd_video_system = AUTO
set voltage_meter_source = MSP
set vtx_pit_mode = ON
set vtx_low_power_disarm = OFF
# Arming disable flags: RXLOSS THROTTLE
`;
  const res = analyzeBetaflightDiff(sample, { avatarFirmware: "39.44.18", is2sBuild: true });
  const ids = new Set(res.issues.map((i) => i.id));
  assert.ok(ids.has("BF-2026-12-GPS-CRASH"));
  assert.ok(ids.has("BF-LEGACY-MPU6500"));
  assert.ok(ids.has("WS-AVATAR-MSP-OSD"));
  assert.ok(ids.has("WS-AVATAR-2S-VOLT"));
  assert.ok(ids.has("VTX-THERMAL-PIT-GUARD"));
  assert.match(res.safeCliPatch, /set osd_displayport_device = MSP/);
  assert.match(res.safeCliPatch, /set vtx_low_power_disarm = ON/);
  assert.equal(res.armingFlags.length, 2);
});

test("doctor-engine decodes hex arming bitmask", () => {
  const flags = decodeArmingFlags("0x84");
  assert.deepEqual(
    flags.map((f) => f.code).sort(),
    ["RXLOSS", "THROTTLE"]
  );
});

test("blackbox-engine detects O4 Lite 100-350 Hz jello and respects guardrails", () => {
  const csv = generateSyntheticBlackboxCsv("o4_jello", 1.5, 2000);
  const parsed = parseBlackboxCsv(csv);
  const report = analyzeBlackboxAndBuildReport(parsed);

  assert.equal(report.o4JelloLevel, "HIGH");
  assert.ok(report.o4JelloPeakHz >= 165 && report.o4JelloPeakHz <= 210);
  for (const [k, [lo, hi]] of Object.entries(GUARDRAILS)) {
    const val = Number(report.cliParams[k]);
    assert.ok(val >= lo && val <= hi, `${k}=${val} out of [${lo}, ${hi}]`);
  }
});

test("migrator-engine detects model_id collision, Lua mismatch and builds valid ZIP header", () => {
  const files = {
    "RADIO/radio.yml": "defaultChannelOrder: AETR\nstickMode: 2\n",
    "MODELS/model1.yml": "header:\n  name: QuadA\n  modelId: 4\ninternalModule:\n  tlmRatio: OFF\nchannelOrder: TAER\n",
    "MODELS/model2.yml": "header:\n  name: QuadB\n  modelId: 4\nexternalModule:\n  tlmRatio: 1:16\ntelemetrySensors:\n  - name: RxBt\n",
    "SCRIPTS/TOOLS/elrsV3.lua": '-- version = "3.5.0"\n',
  };
  const audit = auditEdgeTxFiles(files, "4.2.0");
  assert.equal(audit.safeToMigrate, false);
  assert.equal(audit.luaStatus, "MISMATCH");
  const ids = new Set(audit.issues.map((i) => i.id));
  assert.ok(ids.has("ELRS-MODEL-ID-COLLISION"));
  assert.ok(ids.has("ELRS-BNF-TELEMETRY-OFF"));
  assert.ok(ids.has("EDGETX-CHANNEL-ORDER"));

  const zipBytes = buildZipUint8Array(files);
  assert.equal(zipBytes[0], 0x50); // 'P'
  assert.equal(zipBytes[1], 0x4b); // 'K'
  assert.ok(filterHardwareDb("SPI").some((x) => x.status === "INCOMPATIBLE"));
});
