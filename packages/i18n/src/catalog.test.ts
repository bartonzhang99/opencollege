/// <reference types="vite/client" />
import { describe, expect, it } from "vitest";
import { en, zhHans } from "./index";

const sources = Object.entries(
  import.meta.glob<string>(
    ["../../../apps/{web,mobile}/**/*.{ts,tsx}", "!**/node_modules/**", "!**/.next/**"],
    { query: "?raw", import: "default", eager: true },
  ),
).map(([, source]) => source);
const code = sources.join("\n");

type Entry = { readonly path: string; readonly text: string };

function entriesOf(value: unknown, path = ""): Entry[] {
  if (typeof value === "string") {
    return [{ path, text: value }];
  }
  if (typeof value !== "object" || value === null) {
    return [];
  }
  return Object.entries(value).flatMap(([key, item]) =>
    entriesOf(item, path ? `${path}.${key}` : key),
  );
}

const placeholdersOf = (text: string) => (text.match(/\{\w+\}/g) ?? []).sort();

/** A text is used when code names it, or passes on or indexes any group that contains it. */
function isUsed(path: string): boolean {
  const parts = path.split(".").filter((part) => !/^\d+$/.test(part));
  const names = parts.map((_, index) => parts.slice(0, index + 1).join("."));
  return names.some((name, index) => {
    const isWholePath = index === names.length - 1;
    const after = isWholePath ? "(?![\\w])" : "(?![\\w.])";
    return new RegExp(`\\bt\\.${name.replaceAll(".", "\\.")}${after}`).test(code);
  });
}

describe("translations", () => {
  const english = entriesOf(en);
  const chinese = new Map(entriesOf(zhHans).map(({ path, text }) => [path, text]));

  it("finds the app source", () => {
    expect(sources.length).toBeGreaterThan(30);
  });

  it("uses the same {placeholders} in every language", () => {
    const different = english.filter(
      ({ path, text }) =>
        placeholdersOf(text).join() !== placeholdersOf(chinese.get(path) ?? "").join(),
    );
    expect(different.map(({ path }) => path)).toEqual([]);
  });

  it("has no empty text", () => {
    const empty = [...english, ...entriesOf(zhHans)].filter(({ text }) => text.trim() === "");
    expect(empty.map(({ path }) => path)).toEqual([]);
  });

  it("has no text that the apps never show", () => {
    expect(english.map(({ path }) => path).filter((path) => !isUsed(path))).toEqual([]);
  });
});
