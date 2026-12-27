/**
 * Google Apps Script — FPV Toolkit Cloud Report -> Google Drive Auto-Sync
 *
 * Kurulum (1 dakika, bilgisayar kapalıyken bile her gün bulutta çalışır):
 * 1. https://script.google.com/ adresinde "Yeni Proje" açın.
 * 2. Bu kodu yapıştırıp kaydedin.
 * 3. Sol menüden "Tetikleyiciler" (Triggers) -> "Tetikleyici Ekle":
 *    - Fonksiyon: syncFpvDailyReportToDrive
 *    - Olay kaynağı: Zamana dayalı (Time-driven) -> Günlük zamanlayıcı -> 10:00 - 11:00 (Istanbul)
 * 4. Bir kez manuel çalıştırıp Google Drive iznini onaylayın.
 *
 * Bu yöntem GitHub'a hiçbir OAuth anahtarı/şifresi koymadan çalışır.
 */

const DRIVE_FOLDER_ID = "17Lrt0Fqlw9doimuDmvO6W9PP9UYtWAoc";
const REPORT_RAW_URL =
  "https://raw.githubusercontent.com/yagiz-eymen/fpv-toolkit/main/reports/latest.md";
const REPORT_JSON_URL =
  "https://raw.githubusercontent.com/yagiz-eymen/fpv-toolkit/main/reports/latest.json";

function upsertFile_(folder, filename, content, mimeType) {
  const existing = folder.getFilesByName(filename);
  if (existing.hasNext()) {
    const file = existing.next();
    file.setContent(content);
    return file.getUrl();
  }
  const created = folder.createFile(filename, content, mimeType);
  return created.getUrl();
}

function syncFpvDailyReportToDrive() {
  const folder = DriveApp.getFolderById(DRIVE_FOLDER_ID);
  const mdResp = UrlFetchApp.fetch(REPORT_RAW_URL, { muteHttpExceptions: true });
  if (mdResp.getResponseCode() !== 200) {
    throw new Error("latest.md alınamadı: HTTP " + mdResp.getResponseCode());
  }
  const mdText = mdResp.getContentText("UTF-8");
  const today = Utilities.formatDate(new Date(), "Europe/Istanbul", "yyyy-MM-dd");

  upsertFile_(folder, "latest.md", mdText, "text/markdown");
  upsertFile_(folder, "fpv-report-" + today + ".md", mdText, "text/markdown");

  const jsonResp = UrlFetchApp.fetch(REPORT_JSON_URL, { muteHttpExceptions: true });
  if (jsonResp.getResponseCode() === 200) {
    upsertFile_(folder, "latest.json", jsonResp.getContentText("UTF-8"), "application/json");
  }
}
