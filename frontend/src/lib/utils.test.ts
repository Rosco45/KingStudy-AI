import { describe, expect, it } from "vitest";
import { formatBytes, formatDuration } from "./utils";

describe("utils", () => {
  it("formats bytes cleanly", () => {
    expect(formatBytes(0)).toBe("0 o");
    expect(formatBytes(1024)).toBe("1 Ko");
    expect(formatBytes(1024 * 1024)).toBe("1 Mo");
  });

  it("formats duration cleanly", () => {
    expect(formatDuration(45)).toBe("45s");
    expect(formatDuration(125)).toBe("2 min");
    expect(formatDuration(3665)).toBe("1h 1m");
  });
});
