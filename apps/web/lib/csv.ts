/** Matches the API's csv_max_bytes default (2 MB). The API re-checks; this only saves a round trip. */
export const CSV_MAX_BYTES = 2_097_152;
export const CSV_HEADER = "province_code,observation_month,rainfall_mm,spi3,data_source";

/** null when the file may be sent for validation, otherwise the reason it cannot. */
export function checkCsvFile(file: File): string | null {
  if (!/\.csv$/i.test(file.name)) return "Choose a .csv file.";
  if (file.size === 0) return "This file is empty.";
  if (file.size > CSV_MAX_BYTES) return "This file is larger than 2 MB. Split it into smaller files.";
  return null;
}

/** Header-only template, built in the browser so it never drifts from CSV_HEADER. */
export function templateCsvHref(): string {
  return "data:text/csv;charset=utf-8," + encodeURIComponent(CSV_HEADER + "\n");
}
