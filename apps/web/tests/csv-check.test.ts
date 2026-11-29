import { describe, expect, it } from "vitest";
import { CSV_HEADER, checkCsvFile, templateCsvHref } from "@/lib/csv";

const file = (name: string, size: number) => new File(["x".repeat(size)], name, { type: "text/csv" });

describe("checkCsvFile", () => {
  it("accepts a small .csv", () => {
    expect(checkCsvFile(file("rain.csv", 10))).toBeNull();
    expect(checkCsvFile(file("RAIN.CSV", 10))).toBeNull();
  });
  it("rejects other extensions", () => {
    expect(checkCsvFile(file("rain.xlsx", 10))).toMatch(/\.csv/);
  });
  it("rejects empty and oversized files", () => {
    expect(checkCsvFile(file("rain.csv", 0))).toMatch(/empty/i);
    expect(checkCsvFile(file("rain.csv", 2_097_153))).toMatch(/2 MB/);
  });
});

describe("template", () => {
  it("has the required header", () => {
    expect(CSV_HEADER).toBe("province_code,observation_month,rainfall_mm,spi3,data_source");
    expect(decodeURIComponent(templateCsvHref().split(",").slice(1).join(","))).toContain(CSV_HEADER);
  });
});
