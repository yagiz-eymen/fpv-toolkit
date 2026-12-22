/**
 * Browser & Node ES Module for Explainable Blackbox & DJI O4 Lite Jello Tuner.
 */

export const GUARDRAILS = {
  dyn_notch_min_hz: [70, 180],
  dyn_notch_max_hz: [350, 650],
  dyn_notch_count: [2, 5],
  dyn_notch_q: [250, 500],
  gyro_lpf1_dyn_min_hz: [175, 300],
  dterm_lpf1_dyn_min_hz: [60, 110],
  simplified_dterm_filter_multiplier: [80, 130],
  simplified_pi_gain: [80, 120],
  simplified_d_gain: [75, 120],
};

export function clampCliValue(name, val) {
  const [lo, hi] = GUARDRAILS[name];
  return Math.max(lo, Math.min(hi, Math.round(val)));
}

function nextPow2(n) {
  let p = 1;
  while (p < n) p <<= 1;
  return p;
}

export function fftRadix2(re, im) {
  const n = re.length;
  const aRe = Float64Array.from(re);
  const aIm = Float64Array.from(im);

  let j = 0;
  for (let i = 1; i < n; i++) {
    let bit = n >> 1;
    while (j & bit) {
      j ^= bit;
      bit >>= 1;
    }
    j ^= bit;
    if (i < j) {
      [aRe[i], aRe[j]] = [aRe[j], aRe[i]];
      [aIm[i], aIm[j]] = [aIm[j], aIm[i]];
    }
  }

  for (let len = 2; len <= n; len <<= 1) {
    const angle = (-2 * Math.PI) / len;
    const wLenRe = Math.cos(angle);
    const wLenIm = Math.sin(angle);
    const half = len >> 1;
    for (let i = 0; i < n; i += len) {
      let wRe = 1;
      let wIm = 0;
      for (let k = 0; k < half; k++) {
        const uRe = aRe[i + k];
        const uIm = aIm[i + k];
        const vRe = aRe[i + k + half] * wRe - aIm[i + k + half] * wIm;
        const vIm = aRe[i + k + half] * wIm + aIm[i + k + half] * wRe;
        aRe[i + k] = uRe + vRe;
        aIm[i + k] = uIm + vIm;
        aRe[i + k + half] = uRe - vRe;
        aIm[i + k + half] = uIm - vIm;
        const nextWRe = wRe * wLenRe - wIm * wLenIm;
        wIm = wRe * wLenIm + wIm * wLenRe;
        wRe = nextWRe;
      }
    }
  }
  return { re: aRe, im: aIm };
}

export function computePsd(signal, sampleRateHz, nfft = 512) {
  if (!signal || signal.length === 0 || sampleRateHz <= 0) {
    return { freqsHz: [], magnitudes: [] };
  }
  const segLen = Math.min(nfft, nextPow2(signal.length));
  const step = Math.max(1, segLen >> 1);
  const hann = new Float64Array(segLen);
  let winSum = 0;
  for (let i = 0; i < segLen; i++) {
    hann[i] = 0.5 * (1 - Math.cos((2 * Math.PI * i) / Math.max(1, segLen - 1)));
    winSum += hann[i];
  }
  winSum = winSum || 1;

  let mean = 0;
  for (let i = 0; i < signal.length; i++) mean += signal[i];
  mean /= signal.length;

  const halfBins = (segLen >> 1) + 1;
  const acc = new Float64Array(halfBins);
  let segments = 0;

  const runSeg = (offset) => {
    const re = new Float64Array(segLen);
    const im = new Float64Array(segLen);
    for (let i = 0; i < segLen; i++) {
      const idx = offset + i;
      const val = idx < signal.length ? signal[idx] - mean : 0;
      re[i] = val * hann[i];
    }
    const spec = fftRadix2(re, im);
    for (let k = 0; k < halfBins; k++) {
      const mag = Math.hypot(spec.re[k], spec.im[k]);
      const scale = k > 0 && k < segLen >> 1 ? 2 : 1;
      acc[k] += (mag * scale) / winSum;
    }
    segments += 1;
  };

  if (signal.length < segLen) {
    runSeg(0);
  } else {
    for (let start = 0; start <= signal.length - segLen; start += step) {
      runSeg(start);
    }
  }

  const freqsHz = [];
  const magnitudes = [];
  for (let k = 0; k < halfBins; k++) {
    freqsHz.push((k * sampleRateHz) / segLen);
    magnitudes.push(acc[k] / Math.max(1, segments));
  }
  return { freqsHz, magnitudes };
}

export function bandMetrics(psd, lowHz, highHz) {
  let peakHz = 0;
  let peakAmp = 0;
  let sumSq = 0;
  let count = 0;
  for (let i = 0; i < psd.freqsHz.length; i++) {
    const f = psd.freqsHz[i];
    if (f >= lowHz && f <= highHz) {
      const m = psd.magnitudes[i];
      if (m > peakAmp) {
        peakAmp = m;
        peakHz = f;
      }
      sumSq += m * m;
      count += 1;
    }
  }
  return {
    peakHz: Number(peakHz.toFixed(1)),
    peakAmp: Number(peakAmp.toFixed(4)),
    bandRms: Number((count ? Math.sqrt(sumSq / count) : 0).toFixed(4)),
  };
}

export function parseBlackboxCsv(text) {
  const lines = (text || "").split(/\r?\n/).filter((l) => l.trim().length > 0);
  const headers = {};
  let csvStart = 0;
  for (let i = 0; i < lines.length; i++) {
    const ln = lines[i];
    if (ln.startsWith("H ")) {
      const idx = ln.indexOf(":");
      if (idx > 2) headers[ln.slice(2, idx).trim()] = ln.slice(idx + 1).trim();
      csvStart = i + 1;
    } else if (ln.includes(",") && !ln.startsWith("#")) {
      csvStart = i;
      break;
    }
  }

  if (csvStart >= lines.length || !lines[csvStart].includes(",")) {
    if (Object.keys(headers).length > 0) {
      return {
        sourceFormat: "bbl_header",
        headers,
        sampleRateHz: 2000,
        timeS: [],
        gyroRoll: [],
        dtermRoll: [],
        setpointRoll: [],
      };
    }
    throw new Error("Blackbox CSV sütun başlıkları bulunamadı.");
  }

  const cols = lines[csvStart].split(",").map((c) => c.trim().toLowerCase());
  const idxOf = (cands) => {
    for (const c of cands) {
      const idx = cols.indexOf(c.toLowerCase());
      if (idx !== -1) return idx;
    }
    return -1;
  };

  const tIdx = idxOf(["time (us)", "time", "time_us"]);
  const grIdx = idxOf(["gyroadc[0]", "gyrounfilt[0]", "gyro_roll"]);
  const drIdx = idxOf(["axisd[0]", "dterm_roll"]);
  const spIdx = idxOf(["setpoint[0]", "rccommand[0]", "setpoint_roll"]);
  if (grIdx === -1) throw new Error("`gyroADC[0]` sütunu bulunamadı.");

  const timeS = [];
  const gyroRoll = [];
  const dtermRoll = [];
  const setpointRoll = [];

  for (let i = csvStart + 1; i < lines.length; i++) {
    const parts = lines[i].split(",");
    if (parts.length <= grIdx) continue;
    const tUs = tIdx !== -1 ? parseFloat(parts[tIdx]) || i * 500 : i * 500;
    timeS.push(tUs / 1e6);
    gyroRoll.push(parseFloat(parts[grIdx]) || 0);
    dtermRoll.push(drIdx !== -1 ? parseFloat(parts[drIdx]) || 0 : 0);
    setpointRoll.push(spIdx !== -1 ? parseFloat(parts[spIdx]) || 0 : 0);
  }

  let sampleRateHz = 2000;
  if (timeS.length >= 2) {
    let dtSum = 0;
    let dtCount = 0;
    for (let i = 1; i < Math.min(timeS.length, 500); i++) {
      const dt = timeS[i] - timeS[i - 1];
      if (dt > 0) {
        dtSum += dt;
        dtCount += 1;
      }
    }
    if (dtCount > 0) sampleRateHz = Math.round(1 / (dtSum / dtCount));
  }

  return {
    sourceFormat: "csv",
    headers,
    sampleRateHz,
    timeS,
    gyroRoll,
    dtermRoll,
    setpointRoll,
  };
}

export function generateSyntheticBlackboxCsv(profile = "o4_jello", durationS = 1.5, sampleRateHz = 2000) {
  const n = Math.floor(durationS * sampleRateHz);
  const rows = [
    "H Product:Blackbox flight data recorder by Nicholas Sherlock",
    "H Firmware revision:Betaflight 4.5.1",
    `H looptime:${Math.round(1e6 / sampleRateHz)}`,
    "loopIteration,time (us),rcCommand[3],setpoint[0],gyroADC[0],axisD[0]",
  ];
  let seed = 42;
  const randGauss = () => {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    const u1 = Math.max(1e-7, (seed & 0xffff) / 65536);
    seed = (seed * 1664525 + 1013904223) >>> 0;
    const u2 = (seed & 0xffff) / 65536;
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };

  for (let i = 0; i < n; i++) {
    const t = i / sampleRateHz;
    const sp = t >= 0.55 && t <= 0.8 ? 320 : 0;
    const th = t > 0.8 && t < 1.15 ? 1120 : 1480;
    let gr = sp * 0.96 + randGauss() * 2.2;
    let dr = randGauss() * 3.8;
    if (profile === "o4_jello") {
      gr += 24 * Math.sin(2 * Math.PI * 185 * t) + 14 * Math.sin(2 * Math.PI * 245 * t);
      dr += 16 * Math.sin(2 * Math.PI * 185 * t);
    } else if (profile === "propwash" && t >= 0.8 && t <= 1.25) {
      gr += 28 * Math.sin(2 * Math.PI * 52 * t);
    } else if (profile === "dterm_hot") {
      dr += 34 * Math.sin(2 * Math.PI * 290 * t) + randGauss() * 16;
      gr += 12 * Math.sin(2 * Math.PI * 290 * t);
    } else if (profile === "bounceback" && t > 0.8 && t < 1.05) {
      gr += 85 * Math.exp(-12 * (t - 0.8)) * Math.sin(2 * Math.PI * 14 * (t - 0.8));
    }
    rows.push(`${i},${Math.round(t * 1e6)},${th},${sp},${gr.toFixed(3)},${dr.toFixed(3)}`);
  }
  return rows.join("\n");
}

function rms(arr) {
  if (!arr.length) return 0;
  let mean = 0;
  for (const v of arr) mean += v;
  mean /= arr.length;
  let s = 0;
  for (const v of arr) s += (v - mean) ** 2;
  return Math.sqrt(s / arr.length);
}

export function analyzeBlackboxAndBuildReport(log) {
  if (log.gyroRoll.length < 32) {
    return {
      sourceFormat: log.sourceFormat,
      sampleCount: log.gyroRoll.length,
      sampleRateHz: log.sampleRateHz,
      o4JelloLevel: "NONE",
      o4JelloPeakHz: 0,
      propwashLevel: "LOW",
      dtermHeatRisk: "LOW",
      bouncebackLevel: "LOW",
      gyroNoiseRms: 0,
      spectrumFreqsHz: [],
      spectrumGyroMag: [],
      spectrumDtermMag: [],
      findingsTr: ["İkili .bbl/.bfl başlıkları okundu; tam FFT için CSV export yükleyin veya sentetik log deneyin."],
      findingsEn: ["Binary .bbl/.bfl headers parsed; export CSV via `blackbox_decode` or run synthetic sample for full FFT."],
      safeCliDiff: "# CSV log gerekli",
      cliParams: {},
    };
  }

  const gyroPsd = computePsd(log.gyroRoll, log.sampleRateHz, 512);
  const dtermPsd = computePsd(log.dtermRoll, log.sampleRateHz, 512);

  const gyroHf = bandMetrics(gyroPsd, 80, Math.min(500, log.sampleRateHz / 2));
  const propBand = bandMetrics(gyroPsd, 20, 100);
  const jelloBand = bandMetrics(gyroPsd, 100, 350);
  const dHf = bandMetrics(dtermPsd, 150, Math.min(500, log.sampleRateHz / 2));
  const dRms = rms(log.dtermRoll);

  const o4JelloLevel = jelloBand.peakAmp >= 10 || jelloBand.bandRms >= 3 ? "HIGH" : jelloBand.peakAmp >= 4.5 ? "MODERATE" : "NONE";
  const propwashLevel = propBand.bandRms >= 5.5 ? "HIGH" : propBand.bandRms >= 2.5 ? "MODERATE" : "LOW";
  const dtermHeatRisk = dHf.bandRms >= 4 || dRms >= 26 ? "HIGH" : dHf.bandRms >= 1.8 || dRms >= 15 ? "MODERATE" : "LOW";

  let bbPeak = 0;
  const win = Math.max(5, Math.floor(0.18 * log.sampleRateHz));
  for (let i = 5; i < log.setpointRoll.length - win; i++) {
    if (Math.abs(log.setpointRoll[i - 3]) > 120 && Math.abs(log.setpointRoll[i]) < 25) {
      for (let j = i + 1; j < Math.min(log.gyroRoll.length, i + win); j++) {
        bbPeak = Math.max(bbPeak, Math.abs(log.gyroRoll[j] - log.setpointRoll[j]));
      }
      i += win;
    }
  }
  const bouncebackLevel = bbPeak >= 45 ? "HIGH" : bbPeak >= 22 ? "MODERATE" : "LOW";

  const cliParams = {
    dyn_notch_min_hz: clampCliValue("dyn_notch_min_hz", o4JelloLevel !== "NONE" ? Math.max(85, Math.min(140, jelloBand.peakHz - 40)) : 100),
    dyn_notch_max_hz: clampCliValue("dyn_notch_max_hz", o4JelloLevel !== "NONE" ? Math.max(400, jelloBand.peakHz + 150) : 450),
    dyn_notch_count: clampCliValue("dyn_notch_count", o4JelloLevel === "HIGH" ? 4 : 3),
    dyn_notch_q: clampCliValue("dyn_notch_q", o4JelloLevel !== "NONE" ? 300 : 350),
    gyro_lpf1_dyn_min_hz: clampCliValue("gyro_lpf1_dyn_min_hz", gyroHf.bandRms >= 4 ? 200 : 250),
    dterm_lpf1_dyn_min_hz: clampCliValue("dterm_lpf1_dyn_min_hz", dtermHeatRisk === "HIGH" ? 65 : 75),
    simplified_dterm_filter_multiplier: clampCliValue("simplified_dterm_filter_multiplier", dtermHeatRisk === "HIGH" ? 85 : 100),
    simplified_pi_gain: clampCliValue("simplified_pi_gain", propwashLevel === "HIGH" ? 110 : 100),
    simplified_d_gain: clampCliValue("simplified_d_gain", dtermHeatRisk === "HIGH" ? 90 : bouncebackLevel !== "LOW" ? 110 : 100),
    feedforward_averaging: bouncebackLevel !== "LOW" ? "2_POINT" : "OFF",
  };

  const findingsTr = [
    o4JelloLevel !== "NONE"
      ? `[O4 Lite Jello - ${o4JelloLevel}] 100–350 Hz bandında ${jelloBand.peakHz} Hz tepe tespit edildi; TPU soft-mount + ND8/ND16 (1/100 shutter) ve dinamik notch önerildi.`
      : "[O4 Lite Jello - TEMİZ] 100–350 Hz bandında kritik jello rezonansı görülmedi.",
    `[D-Term Isınma Riski - ${dtermHeatRisk}] Yüksek frekans D-term RMS: ${dHf.bandRms}.`,
    `[Propwash - ${propwashLevel}] 20–100 Hz tepe ${propBand.peakHz} Hz (RMS ${propBand.bandRms}).`,
    `[Bounceback - ${bouncebackLevel}] Stick duruş aşımı: ${bbPeak.toFixed(1)} deg/s.`,
    `[Gyro Gürültü Tabanı] >80 Hz RMS: ${gyroHf.bandRms}.`,
  ];

  const findingsEn = [
    o4JelloLevel !== "NONE"
      ? `[O4 Lite Jello - ${o4JelloLevel}] Resonance peak at ${jelloBand.peakHz} Hz inside 100–350 Hz; TPU soft-mount + ND8/16 (1/100 shutter) + dynamic notch recommended.`
      : "[O4 Lite Jello - CLEAN] No critical resonance peak in 100–350 Hz.",
    `[D-Term Heat Risk - ${dtermHeatRisk}] High-freq D-term RMS: ${dHf.bandRms}.`,
    `[Propwash - ${propwashLevel}] 20–100 Hz peak ${propBand.peakHz} Hz (RMS ${propBand.bandRms}).`,
    `[Bounceback - ${bouncebackLevel}] Stick-stop overshoot: ${bbPeak.toFixed(1)} deg/s.`,
    `[Gyro Noise Floor] >80 Hz RMS: ${gyroHf.bandRms}.`,
  ];

  const spectrumFreqsHz = [];
  const spectrumGyroMag = [];
  const spectrumDtermMag = [];
  for (let i = 0; i < gyroPsd.freqsHz.length; i++) {
    if (gyroPsd.freqsHz[i] > 500) break;
    spectrumFreqsHz.push(Number(gyroPsd.freqsHz[i].toFixed(1)));
    spectrumGyroMag.push(Number(gyroPsd.magnitudes[i].toFixed(4)));
    spectrumDtermMag.push(Number((dtermPsd.magnitudes[i] || 0).toFixed(4)));
  }

  const safeCliDiff = [
    "# === Explainable Blackbox Tuner (Guardrailed Betaflight CLI Diff) ===",
    ...Object.entries(cliParams).map(([k, v]) => `set ${k} = ${v}`),
    "simplified_tuning apply",
    "# Ilk ucustan sonra 30 sn hover yapip motor sicakligini kontrol edin; hazirsaniz: save",
  ].join("\n");

  return {
    sourceFormat: log.sourceFormat,
    sampleCount: log.gyroRoll.length,
    sampleRateHz: log.sampleRateHz,
    o4JelloLevel,
    o4JelloPeakHz: jelloBand.peakHz,
    propwashLevel,
    dtermHeatRisk,
    bouncebackLevel,
    gyroNoiseRms: gyroHf.bandRms,
    spectrumFreqsHz,
    spectrumGyroMag,
    spectrumDtermMag,
    findingsTr,
    findingsEn,
    cliParams,
    safeCliDiff,
  };
}
