import {
  FLIP_OVER_CHECKLIST,
  analyzeBetaflightDiff,
  decodeArmingFlags,
} from "./doctor-engine.js";
import {
  analyzeBlackboxAndBuildReport,
  generateSyntheticBlackboxCsv,
  parseBlackboxCsv,
} from "./blackbox-engine.js";
import {
  auditEdgeTxFiles,
  buildZipUint8Array,
  filterHardwareDb,
} from "./migrator-engine.js";

const SAMPLE_DIFF = `# Betaflight / STM32F405 (S405) 2026.12.0 Dec 18 2026 / 14:22:00
# gyro_to_use = FIRST (MPU6500)
board_name SPEEDYBEEF405V4

feature -OSD
feature GPS
feature -TELEMETRY

serial 0 131072 115200 57600 0 115200
serial 2 64 115200 57600 0 115200

set serialrx_provider = CRSF
set osd_displayport_device = MAX7456
set vcd_video_system = AUTO
set osd_canvas_width = 30
set osd_canvas_height = 13
set voltage_meter_source = MSP
set vbat_scale = 25
set vtx_pit_mode = ON
set vtx_power = 1
set vtx_low_power_disarm = OFF

# Arming disable flags: RXLOSS CLI MSP`;

const SAMPLE_SD_FILES = {
  "RADIO/radio.yml": "stickMode: 2\ndefaultChannelOrder: AETR\n",
  "MODELS/model1.yml": `header:
  name: "Meteor75 Pro O4"
  modelId: 3
internalModule:
  type: TYPE_CROSSFIRE
  modelId: 3
  tlmRatio: OFF
channelOrder: TAER
`,
  "MODELS/model2.yml": `header:
  name: "Apex 5in Freestyle"
  modelId: 3
externalModule:
  type: TYPE_CROSSFIRE
  modelId: 3
  tlmRatio: 1:16
telemetrySensors:
  - name: RxBt
channelOrder: AETR
`,
  "SCRIPTS/TOOLS/elrsV3.lua": '-- version = "3.5.2"\nlocal function run() end\n',
};

const I18N = {
  tr: {
    skip: "Ana içeriğe atla",
    tagline: "2026 Açık Kaynak Uçuş Teşhis, Blackbox & ELRS 4 Göç Paketi",
    themeBtn: "Tema",
    heroTitle: "FPV Tezgah & Saha Teşhis Merkezi",
    heroDesc: "Tüm analizler %100 tarayıcınızda yerel çalışır; hiçbir uçuş logu, CLI yedeği veya EdgeTX SD kart dosyası sunucuya gönderilmez.",
    tabDoctor: "FPV Doctor & Auto-Fixer",
    tabBlackbox: "Blackbox & O4 Lite Tuner",
    tabMigrator: "ELRS 4 & EdgeTX Migrator",
    docHeading: "Betaflight diff all Analizörü, Avatar HD & VTX Koruması",
    docSub: "2026.12.x GPS bug'ı, MPU6500 legacy, Avatar HD 39.44.18+ eksik OSD / 2S ~4.8V hatası ve PitMode denetimi.",
    btnWebSerial: "WebSerial ile FC Bağla",
    btnLoadSample: "Örnek Sorunlu Diff Yükle",
    diffLabel: "Betaflight CLI `diff all` veya `status` çıktısı",
    diffHint: "CLI sekmesinden kopyalayıp yapıştırın veya .txt dosyası seçin.",
    uploadDiff: ".txt Dosyası Seç",
    optAvatar: "Avatar HD 39.44.18+",
    opt2s: "2S (~4.8V Kontrolü)",
    optVtx: "VTX PitMode / Termal",
    btnAnalyzeDiff: "Teşhis Et & Güvenli CLI Yaması Üret",
    armingTitle: "Arming Disable Flags Çözümleyici",
    armingLabel: "Flag isimleri veya hex/sayısal maske (ör. RXLOSS THROTTLE veya 0x84)",
    btnDecode: "Çözümle",
    flipTitle: "60 sn Kalkışta Takla Önleme Kontrol Listesi",
    findingsTitle: "Teşhis Bulguları",
    patchTitle: "Güvenli CLI Yaması",
    btnCopy: "Kopyala",
    usbTitle: "Windows Zero-Zadig STM32 / VCP / DFU Sürücü Teşhisi",
    usbDesc: "Tarayıcı güvenlik kısıtı nedeniyle Windows PnP sürücü taraması yerel PowerShell/Python betiğiyle salt-okunur çalışır:",
    bbHeading: "Explainable Blackbox & DJI O4 Lite Jello Analizörü",
    bbSub: "Tarayıcı içi Radix-2 FFT ile Gyro gürültüsü, D-term ısınması, propwash (20–100 Hz), bounceback ve O4 Lite jello (100–350 Hz) tespiti.",
    uploadBb: ".CSV / .BBL Yükle",
    btnRunSynthetic: "Analiz Et",
    kpiJello: "O4 Lite Jello (100–350 Hz)",
    kpiDterm: "D-Term Isınma Riski",
    kpiPropwash: "Propwash (20–100 Hz)",
    kpiBounce: "Bounceback",
    spectrumTitle: "Gyro & D-Term FFT Spektrumu (0–500 Hz)",
    spectrumCaption: "Sarı bant: Propwash (20–100 Hz) • Kırmızı/Turuncu bant: DJI O4 Lite Jello (100–350 Hz)",
    bbCliTitle: "Güvenli Sınırlandırılmış (Guardrailed) PID/Filtre CLI",
    migHeading: "ELRS 4 & EdgeTX Güvenli Göç Asistanı",
    migSub: "EdgeTX SD kart (`MODELS/*.yml`), `model_id` çakışmaları, BNF `tlm_ratio`, Lua sürüm kilidi ve donanım uyumluluğu.",
    selectSdFolder: "EdgeTX SD Klasörü Seç",
    btnLoadSdSample: "Örnek SD Kart Yükle",
    btnDownloadZip: ".ZIP Tam Yedek İndir",
    targetElrsLabel: "Hedef ExpressLRS Sürümü:",
    modelsTableTitle: "Taranan Modeller & `model_id` Haritası",
    modelsCap: "EdgeTX model listesi ve ELRS Model Match ID durumu",
    colModel: "Model",
    colOrder: "Kanal",
    noSdLoaded: "Henüz SD kart veya örnek yüklenmedi.",
    migIssuesTitle: "Göç Riskleri & Uyarılar",
    hwDbTitle: "ELRS 4 Donanım Uyumluluk Veritabanı",
    hwCap: "Kumanda, dahili modül ve alıcı ELRS 4.x uyumluluk listesi",
    colDevice: "Donanım",
    colStatus: "Durum",
    colNotes: "Notlar",
    footerSafety: "Uyarı: Tüm CLI değişikliklerini uygulamadan önce diff all yedeği alın ve masaüstü testlerinde pervaneleri sökün.",
  },
  en: {
    skip: "Skip to main content",
    tagline: "2026 Open-Source FPV Diagnostics, Blackbox & ELRS 4 Migration Suite",
    themeBtn: "Theme",
    heroTitle: "FPV Bench & Field Diagnostic Workbench",
    heroDesc: "100% client-side execution: your flight logs, CLI dumps, and EdgeTX SD files never leave your browser.",
    tabDoctor: "FPV Doctor & Auto-Fixer",
    tabBlackbox: "Blackbox & O4 Lite Tuner",
    tabMigrator: "ELRS 4 & EdgeTX Migrator",
    docHeading: "Betaflight diff all Analyzer, Avatar HD & VTX Protection",
    docSub: "Checks 2026.12.x GPS crash PSA, MPU6500 legacy, Avatar HD 39.44.18+ missing OSD / 2S ~4.8V bug & VTX PitMode.",
    btnWebSerial: "Connect FC via WebSerial",
    btnLoadSample: "Load Problematic Sample Diff",
    diffLabel: "Betaflight CLI `diff all` or `status` output",
    diffHint: "Paste from Betaflight CLI or pick a .txt dump file.",
    uploadDiff: "Choose .txt File",
    optAvatar: "Avatar HD 39.44.18+",
    opt2s: "2S (~4.8V Check)",
    optVtx: "VTX PitMode / Thermal",
    btnAnalyzeDiff: "Diagnose & Generate Safe CLI Patch",
    armingTitle: "Arming Disable Flags Decoder",
    armingLabel: "Flag names or hex/decimal bitmask (e.g. RXLOSS THROTTLE or 0x84)",
    btnDecode: "Decode",
    flipTitle: "60s Flip-Over-on-Takeoff Checklist",
    findingsTitle: "Diagnostic Findings",
    patchTitle: "Safe CLI Patch",
    btnCopy: "Copy",
    usbTitle: "Windows Zero-Zadig STM32 / VCP / DFU Diagnostic",
    usbDesc: "Run our read-only local PowerShell diagnostic script on Windows to inspect PnP/WinUSB/VCP drivers safely:",
    bbHeading: "Explainable Blackbox & DJI O4 Lite Jello Analyzer",
    bbSub: "In-browser Radix-2 FFT for gyro noise floor, D-term heating, propwash (20–100 Hz), bounceback & O4 jello (100–350 Hz).",
    uploadBb: "Upload .CSV / .BBL",
    btnRunSynthetic: "Analyze",
    kpiJello: "O4 Lite Jello (100–350 Hz)",
    kpiDterm: "D-Term Heat Risk",
    kpiPropwash: "Propwash (20–100 Hz)",
    kpiBounce: "Bounceback",
    spectrumTitle: "Gyro & D-Term FFT Spectrum (0–500 Hz)",
    spectrumCaption: "Amber band: Propwash (20–100 Hz) • Coral band: DJI O4 Lite Jello (100–350 Hz)",
    bbCliTitle: "Guardrailed Betaflight PID/Filter CLI",
    migHeading: "ELRS 4 & EdgeTX Safe Migration Assistant",
    migSub: "EdgeTX SD scanner (MODELS/*.yml), model_id collisions, BNF tlm_ratio, Lua mismatch guard & ELRS 4 hardware DB.",
    selectSdFolder: "Select EdgeTX SD Folder",
    btnLoadSdSample: "Load Sample SD Card",
    btnDownloadZip: "Download Full .ZIP Backup",
    targetElrsLabel: "Target ExpressLRS Version:",
    modelsTableTitle: "Scanned Models & model_id Map",
    modelsCap: "EdgeTX model inventory and ELRS Model Match ID status",
    colModel: "Model",
    colOrder: "Channel",
    noSdLoaded: "No SD folder or sample loaded yet.",
    migIssuesTitle: "Migration Risks & Warnings",
    hwDbTitle: "ELRS 4 Hardware Compatibility Database",
    hwCap: "Transmitter, module and receiver ELRS 4.x compatibility matrix",
    colDevice: "Hardware",
    colStatus: "Status",
    colNotes: "Notes",
    footerSafety: "Safety: Always keep a diff all backup and remove propellers on the bench.",
  },
};

let currentLang = "tr";
let currentSdFiles = null;
let lastDoctorResult = null;
let lastBlackboxReport = null;

function showToast(msg) {
  const el = document.getElementById("toast-live");
  el.textContent = msg;
  el.hidden = false;
  clearTimeout(showToast._timer);
  showToast._timer = setTimeout(() => {
    el.hidden = true;
  }, 2400);
}

function applyI18n() {
  document.documentElement.lang = currentLang;
  const dict = I18N[currentLang];
  for (const el of document.querySelectorAll("[data-i18n]")) {
    const key = el.dataset.i18n;
    if (dict[key]) el.textContent = dict[key];
  }
  renderFlipChecklist();
  renderHardwareTable(document.getElementById("hw-search").value);
  if (lastDoctorResult) renderDoctorResults(lastDoctorResult);
  if (lastBlackboxReport) renderBlackboxReport(lastBlackboxReport);
  if (currentSdFiles) runEdgeTxAudit();
  renderArmingResults();
}

// Accessible Tabs (Selection follows focus + ArrowLeft/Right/Home/End)
const tabs = Array.from(document.querySelectorAll('[role="tab"]'));
const panels = Array.from(document.querySelectorAll('[role="tabpanel"]'));

function activateTab(tab, moveFocus = false) {
  for (const t of tabs) {
    const selected = t === tab;
    t.setAttribute("aria-selected", String(selected));
    t.tabIndex = selected ? 0 : -1;
  }
  for (const p of panels) {
    const active = p.getAttribute("aria-labelledby") === tab.id;
    p.hidden = !active;
  }
  if (moveFocus) tab.focus();
}

tabs.forEach((tab, idx) => {
  tab.addEventListener("click", () => activateTab(tab));
  tab.addEventListener("keydown", (e) => {
    let next = -1;
    if (e.key === "ArrowRight") next = (idx + 1) % tabs.length;
    else if (e.key === "ArrowLeft") next = (idx - 1 + tabs.length) % tabs.length;
    else if (e.key === "Home") next = 0;
    else if (e.key === "End") next = tabs.length - 1;
    if (next !== -1) {
      e.preventDefault();
      activateTab(tabs[next], true);
    }
  });
});

// Theme Toggle (2-state system/override per Modern Web Guidance)
const themeMeta = document.querySelector('meta[name="color-scheme"]');
document.getElementById("theme-toggle").addEventListener("click", () => {
  const sysDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
  const currentRenderedDark =
    themeMeta.content === "dark" || (themeMeta.content === "light dark" && sysDark);
  const target = currentRenderedDark ? "light" : "dark";
  const matchesSys = (target === "dark") === sysDark;
  try {
    if (matchesSys) {
      localStorage.removeItem("color-scheme");
      themeMeta.content = "light dark";
    } else {
      localStorage.setItem("color-scheme", target);
      themeMeta.content = target;
    }
  } catch {
    themeMeta.content = matchesSys ? "light dark" : target;
  }
});

document.getElementById("lang-toggle").addEventListener("click", () => {
  currentLang = currentLang === "tr" ? "en" : "tr";
  applyI18n();
});

// === TAB 1: FPV DOCTOR ===
function renderFlipChecklist() {
  const box = document.getElementById("flip-checklist");
  const prevChecked = new Set(
    Array.from(box.querySelectorAll("input:checked")).map((i) => i.dataset.step)
  );
  box.innerHTML = "";
  for (const item of FLIP_OVER_CHECKLIST) {
    const label = document.createElement("label");
    label.className = "checklist-step";
    const cb = document.createElement("input");
    cb.type = "checkbox";
    cb.dataset.step = item.step;
    cb.checked = prevChecked.has(item.step);
    cb.addEventListener("change", updateFlipProgress);
    const body = document.createElement("div");
    const strong = document.createElement("strong");
    strong.textContent = `${item.step}. ${currentLang === "tr" ? item.titleTr : item.titleEn}`;
    const p = document.createElement("p");
    p.className = "muted small-note";
    p.textContent = currentLang === "tr" ? item.detailTr : item.detailEn;
    body.append(strong, p);
    label.append(cb, body);
    box.append(label);
  }
  updateFlipProgress();
}

function updateFlipProgress() {
  const cbs = Array.from(document.querySelectorAll("#flip-checklist input[type=checkbox]"));
  const done = cbs.filter((c) => c.checked).length;
  const el = document.getElementById("flip-progress");
  el.textContent =
    currentLang === "tr"
      ? `Tamamlanan adım: ${done}/${cbs.length} ${done === cbs.length ? "— Kalkış doğrulaması hazır!" : ""}`
      : `Completed steps: ${done}/${cbs.length} ${done === cbs.length ? "— Ready for hover test!" : ""}`;
}

function renderArmingResults() {
  const raw = document.getElementById("arming-input").value;
  const flags = decodeArmingFlags(raw);
  const container = document.getElementById("arming-results");
  container.innerHTML = "";
  if (!flags.length) {
    const p = document.createElement("p");
    p.className = "muted small-note";
    p.textContent = currentLang === "tr" ? "Arming engeli bulunamadı." : "No arming flags entered.";
    container.append(p);
    return;
  }
  for (const f of flags) {
    const div = document.createElement("div");
    div.className = `issue-item sev-${f.severity}`;
    const badge = document.createElement("span");
    badge.className = `badge badge-${f.severity}`;
    badge.textContent = `${f.severity} • ${f.code}`;
    const title = document.createElement("strong");
    title.textContent = currentLang === "tr" ? f.titleTr : f.titleEn;
    const desc = document.createElement("p");
    desc.className = "muted small-note";
    desc.textContent = currentLang === "tr" ? f.fixTr : f.fixEn;
    div.append(badge, title, desc);
    container.append(div);
  }
}

function renderDoctorResults(res) {
  lastDoctorResult = res;
  const out = document.getElementById("doctor-output");
  out.hidden = false;
  const list = document.getElementById("doctor-issues");
  list.innerHTML = "";
  if (!res.issues.length) {
    const ok = document.createElement("div");
    ok.className = "issue-item sev-OK";
    ok.textContent = currentLang === "tr" ? "Kritik hata tespit edilmedi!" : "No critical issues detected!";
    list.append(ok);
  } else {
    for (const issue of res.issues) {
      const div = document.createElement("div");
      div.className = `issue-item sev-${issue.severity}`;
      const badge = document.createElement("span");
      badge.className = `badge badge-${issue.severity}`;
      badge.textContent = `${issue.severity} • ${issue.id}`;
      const title = document.createElement("strong");
      title.textContent = currentLang === "tr" ? issue.titleTr : issue.titleEn;
      const desc = document.createElement("p");
      desc.className = "muted small-note";
      desc.textContent = currentLang === "tr" ? issue.explanationTr : issue.explanationEn;
      div.append(badge, title, desc);
      list.append(div);
    }
  }
  document.getElementById("doctor-patch").textContent = res.safeCliPatch;
}

document.getElementById("btn-load-diff-sample").addEventListener("click", () => {
  document.getElementById("diff-input").value = SAMPLE_DIFF;
  document.getElementById("opt-avatar").checked = true;
  document.getElementById("opt-2s").checked = true;
  document.getElementById("opt-vtx").checked = true;
  document.getElementById("btn-analyze-diff").click();
});

document.getElementById("diff-file").addEventListener("change", async (e) => {
  const file = e.target.files?.[0];
  if (!file) return;
  document.getElementById("diff-input").value = await file.text();
  document.getElementById("btn-analyze-diff").click();
});

document.getElementById("btn-analyze-diff").addEventListener("click", () => {
  const text = document.getElementById("diff-input").value;
  const res = analyzeBetaflightDiff(text, {
    avatarFirmware: document.getElementById("opt-avatar").checked ? "39.44.18" : "",
    is2sBuild: document.getElementById("opt-2s").checked,
    symptomVtxCheck: document.getElementById("opt-vtx").checked,
    armingFlagsOverride: document.getElementById("arming-input").value,
  });
  if (res.parsed.armingDisableFlagsRaw) {
    document.getElementById("arming-input").value = res.parsed.armingDisableFlagsRaw;
  }
  renderArmingResults();
  renderDoctorResults(res);
});

document.getElementById("btn-decode-arming").addEventListener("click", renderArmingResults);

// WebSerial Betaflight CLI reader
document.getElementById("btn-webserial").addEventListener("click", async () => {
  if (!("serial" in navigator)) {
    showToast(
      currentLang === "tr"
        ? "WebSerial için Chrome veya Edge kullanın; ya da diff all yapıştırın."
        : "Use Chrome/Edge for WebSerial, or paste diff all output."
    );
    return;
  }
  try {
    const port = await navigator.serial.requestPort();
    await port.open({ baudRate: 115200 });
    const encoder = new TextEncoderStream();
    const writableClosed = encoder.readable.pipeTo(port.writable);
    const writer = encoder.writable.getWriter();
    const decoder = new TextDecoderStream();
    const readableClosed = port.readable.pipeTo(decoder.writable);
    const reader = decoder.readable.getReader();

    await writer.write("#\n");
    await new Promise((r) => setTimeout(r, 250));
    await writer.write("status\ndiff all\n");

    let collected = "";
    const deadline = Date.now() + 2000;
    while (Date.now() < deadline) {
      const readPromise = reader.read();
      const timeoutPromise = new Promise((r) => setTimeout(() => r({ done: true }), 400));
      const { value, done } = await Promise.race([readPromise, timeoutPromise]);
      if (value) collected += value;
      if (done) break;
    }
    reader.releaseLock();
    writer.releaseLock();
    await port.close().catch(() => {});
    void writableClosed;
    void readableClosed;

    if (collected.trim()) {
      document.getElementById("diff-input").value = collected;
      document.getElementById("btn-analyze-diff").click();
      showToast(currentLang === "tr" ? "FC CLI verisi okundu!" : "FC CLI data captured!");
    }
  } catch (err) {
    showToast(`WebSerial: ${err.message}`);
  }
});

// === TAB 2: BLACKBOX & O4 LITE TUNER ===
function drawSpectrumCanvas(report) {
  const canvas = document.getElementById("fft-canvas");
  const ctx = canvas.getContext("2d");
  const w = canvas.width;
  const h = canvas.height;
  ctx.clearRect(0, 0, w, h);

  ctx.fillStyle = "#0d1117";
  ctx.fillRect(0, 0, w, h);

  const padL = 42;
  const padR = 14;
  const padT = 18;
  const padB = 28;
  const plotW = w - padL - padR;
  const plotH = h - padT - padB;
  const xForHz = (hz) => padL + (Math.min(500, Math.max(0, hz)) / 500) * plotW;

  // Highlight Propwash (20-100Hz) & O4 Lite Jello (100-350Hz) bands
  ctx.fillStyle = "rgba(251, 191, 36, 0.14)";
  ctx.fillRect(xForHz(20), padT, xForHz(100) - xForHz(20), plotH);
  ctx.fillStyle = "rgba(248, 113, 113, 0.14)";
  ctx.fillRect(xForHz(100), padT, xForHz(350) - xForHz(100), plotH);

  // Grid lines
  ctx.strokeStyle = "rgba(148, 163, 184, 0.22)";
  ctx.lineWidth = 1;
  ctx.font = "11px monospace";
  ctx.fillStyle = "#94a3b8";
  for (let hz = 0; hz <= 500; hz += 100) {
    const x = xForHz(hz);
    ctx.beginPath();
    ctx.moveTo(x, padT);
    ctx.lineTo(x, padT + plotH);
    ctx.stroke();
    ctx.fillText(`${hz}Hz`, x - 14, h - 8);
  }

  const freqs = report.spectrumFreqsHz || [];
  const gyro = report.spectrumGyroMag || [];
  const dterm = report.spectrumDtermMag || [];
  if (!freqs.length) return;

  const maxMag = Math.max(1, ...gyro, ...dterm);
  const drawLine = (arr, color) => {
    ctx.strokeStyle = color;
    ctx.lineWidth = 2;
    ctx.beginPath();
    for (let i = 0; i < freqs.length; i++) {
      const x = xForHz(freqs[i]);
      const y = padT + plotH - (arr[i] / maxMag) * plotH;
      if (i === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    }
    ctx.stroke();
  };

  drawLine(dterm, "#f59e0b");
  drawLine(gyro, "#38bdf8");

  // Legend
  ctx.fillStyle = "#38bdf8";
  ctx.fillText("Gyro", padL + 6, padT + 14);
  ctx.fillStyle = "#f59e0b";
  ctx.fillText("D-Term", padL + 52, padT + 14);
  ctx.fillStyle = "#f87171";
  ctx.fillText("O4 Jello (100-350Hz)", xForHz(120), padT + 14);
}

function renderBlackboxReport(report) {
  lastBlackboxReport = report;
  document.getElementById("kpi-jello").textContent =
    report.o4JelloLevel === "NONE" ? "CLEAN" : `${report.o4JelloLevel} (${report.o4JelloPeakHz} Hz)`;
  document.getElementById("kpi-dterm").textContent = report.dtermHeatRisk;
  document.getElementById("kpi-propwash").textContent = report.propwashLevel;
  document.getElementById("kpi-bounce").textContent = report.bouncebackLevel;

  const list = document.getElementById("bb-findings");
  list.innerHTML = "";
  const lines = currentLang === "tr" ? report.findingsTr : report.findingsEn;
  for (const txt of lines) {
    const div = document.createElement("div");
    div.className = "issue-item sev-INFO";
    div.textContent = txt;
    list.append(div);
  }
  document.getElementById("bb-cli-output").textContent = report.safeCliDiff;
  drawSpectrumCanvas(report);
}

document.getElementById("btn-run-synthetic").addEventListener("click", () => {
  const profile = document.getElementById("bb-synthetic-select").value;
  const csv = generateSyntheticBlackboxCsv(profile, 1.5, 2000);
  const parsed = parseBlackboxCsv(csv);
  const report = analyzeBlackboxAndBuildReport(parsed);
  renderBlackboxReport(report);
});

document.getElementById("bb-file").addEventListener("change", async (e) => {
  const file = e.target.files?.[0];
  if (!file) return;
  try {
    const text = await file.text();
    const parsed = parseBlackboxCsv(text);
    const report = analyzeBlackboxAndBuildReport(parsed);
    renderBlackboxReport(report);
  } catch (err) {
    showToast(err.message);
  }
});

// === TAB 3: ELRS 4 & EDGETX MIGRATOR ===
function runEdgeTxAudit() {
  if (!currentSdFiles) return;
  const targetElrs = document.getElementById("target-elrs").value;
  const audit = auditEdgeTxFiles(currentSdFiles, targetElrs);

  const luaBadge = document.getElementById("lua-status-badge");
  luaBadge.className = `badge badge-${audit.luaStatus === "OK" ? "OK" : "MISMATCH"}`;
  luaBadge.textContent = `Lua: ${audit.luaStatus}`;
  document.getElementById("lua-status-text").textContent =
    currentLang === "tr" ? audit.luaMessageTr : audit.luaMessageEn;

  const tbody = document.getElementById("models-tbody");
  tbody.innerHTML = "";
  for (const m of audit.models) {
    const tr = document.createElement("tr");
    const collision = m.modelId !== null && (audit.idBuckets[m.modelId]?.length || 0) > 1;

    const tdName = document.createElement("td");
    const strong = document.createElement("strong");
    strong.textContent = m.name;
    tdName.append(strong);

    const tdId = document.createElement("td");
    tdId.textContent = String(m.modelId ?? "—") + " ";
    if (collision) {
      const colBadge = document.createElement("span");
      colBadge.className = "badge badge-CRITICAL";
      colBadge.textContent = "COLLISION";
      tdId.append(colBadge);
    }

    const tdTlm = document.createElement("td");
    tdTlm.textContent = m.tlmRatio;

    const tdOrder = document.createElement("td");
    tdOrder.textContent = m.channelOrder;

    tr.append(tdName, tdId, tdTlm, tdOrder);
    tbody.append(tr);
  }

  const issueBox = document.getElementById("migrator-issues");
  issueBox.innerHTML = "";
  if (!audit.issues.length) {
    const ok = document.createElement("div");
    ok.className = "issue-item sev-OK";
    ok.textContent =
      currentLang === "tr"
        ? "Tüm model_id ve EdgeTX kontrolleri temiz; ELRS 4 geçişine hazır!"
        : "All model_id and EdgeTX checks passed; ready for ELRS 4 migration!";
    issueBox.append(ok);
  } else {
    for (const iss of audit.issues) {
      const div = document.createElement("div");
      div.className = `issue-item sev-${iss.severity}`;
      const badge = document.createElement("span");
      badge.className = `badge badge-${iss.severity}`;
      badge.textContent = `${iss.severity} • ${iss.model}`;
      const title = document.createElement("strong");
      title.textContent = currentLang === "tr" ? iss.titleTr : iss.titleEn;
      const detail = document.createElement("p");
      detail.className = "muted small-note";
      detail.textContent = currentLang === "tr" ? iss.detailTr : iss.detailEn;
      div.append(badge, title, detail);
      issueBox.append(div);
    }
  }
  document.getElementById("btn-download-zip").disabled = false;
}

function renderHardwareTable(query = "") {
  const rows = filterHardwareDb(query);
  const tbody = document.getElementById("hw-tbody");
  tbody.innerHTML = "";
  for (const item of rows) {
    const tr = document.createElement("tr");
    const note = currentLang === "tr" ? item.notesTr : item.notesEn;

    const tdName = document.createElement("td");
    const strong = document.createElement("strong");
    strong.textContent = item.name;
    tdName.append(strong);

    const tdMcu = document.createElement("td");
    tdMcu.textContent = item.mcu;

    const tdStatus = document.createElement("td");
    const badge = document.createElement("span");
    badge.className = `badge badge-${item.status}`;
    badge.textContent = item.status;
    tdStatus.append(badge);

    const tdLua = document.createElement("td");
    const code = document.createElement("code");
    code.textContent = item.lua;
    tdLua.append(code);

    const tdNote = document.createElement("td");
    tdNote.textContent = note;

    tr.append(tdName, tdMcu, tdStatus, tdLua, tdNote);
    tbody.append(tr);
  }
}

document.getElementById("btn-load-sd-sample").addEventListener("click", () => {
  currentSdFiles = { ...SAMPLE_SD_FILES };
  runEdgeTxAudit();
});

document.getElementById("edgetx-folder").addEventListener("change", async (e) => {
  const files = Array.from(e.target.files || []);
  if (!files.length) return;
  const loaded = {};
  for (const f of files) {
    const rel = (f.webkitRelativePath || f.name).replace(/^[^/]+\//, "");
    if (/^(MODELS|RADIO|SCRIPTS\/TOOLS)\//i.test(rel) && /\.(yml|lua)$/i.test(rel)) {
      loaded[rel] = await f.text();
    }
  }
  currentSdFiles = loaded;
  runEdgeTxAudit();
});

document.getElementById("target-elrs").addEventListener("change", runEdgeTxAudit);
document.getElementById("hw-search").addEventListener("input", (e) => renderHardwareTable(e.target.value));

document.getElementById("btn-download-zip").addEventListener("click", () => {
  if (!currentSdFiles) return;
  const zipBytes = buildZipUint8Array(currentSdFiles);
  const blob = new Blob([zipBytes], { type: "application/zip" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  const stamp = new Date().toISOString().slice(0, 19).replace(/[:T]/g, "-");
  a.href = url;
  a.download = `edgetx-backup-${stamp}.zip`;
  a.click();
  URL.revokeObjectURL(url);
});

// Copy helpers
async function copyTextFrom(elId) {
  const txt = document.getElementById(elId).textContent || "";
  await navigator.clipboard.writeText(txt);
  showToast(currentLang === "tr" ? "Panoya kopyalandı!" : "Copied to clipboard!");
}

document.getElementById("btn-copy-patch").addEventListener("click", () => copyTextFrom("doctor-patch"));
document.getElementById("btn-copy-bb").addEventListener("click", () => copyTextFrom("bb-cli-output"));
document.getElementById("btn-copy-ps").addEventListener("click", () => copyTextFrom("ps-cmd"));

// Initial render
applyI18n();
// Pre-run synthetic O4 Jello demo so canvas is immediately informative
document.getElementById("btn-run-synthetic").click();
