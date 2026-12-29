import { beforeEach, describe, expect, it, vi } from "vitest";
import { createSaveQueue } from "./save-queue";

type Call = { input: string; resolve: (value: string) => void; reject: () => void };

function setup() {
  const calls: Call[] = [];
  const onSaved = vi.fn();
  const onError = vi.fn();
  const queue = createSaveQueue<string, string>({
    delayMs: 200,
    onSaved,
    onError,
    send: (input) =>
      new Promise((resolve, reject) => {
        calls.push({ input, resolve, reject: () => reject(new Error("offline")) });
      }),
  });
  return { queue, calls, onSaved, onError };
}

const settle = () => vi.advanceTimersByTimeAsync(0);

describe("createSaveQueue", () => {
  beforeEach(() => {
    vi.useFakeTimers();
    return () => vi.useRealTimers();
  });

  it("ignores the reply to an older edit and saves the newest one next", async () => {
    const { queue, calls, onSaved } = setup();
    queue.schedule("first", { immediate: true });
    queue.schedule("second", { immediate: true });
    queue.schedule("third", { immediate: true });
    expect(calls.map((call) => call.input)).toEqual(["first"]);

    calls[0]?.resolve("reply to first");
    await settle();
    expect(onSaved).not.toHaveBeenCalled();
    expect(calls.map((call) => call.input)).toEqual(["first", "third"]);

    calls[1]?.resolve("reply to third");
    await settle();
    expect(onSaved.mock.calls).toEqual([["reply to third"]]);
    expect(queue.isBusy()).toBe(false);
  });

  it("waits for typing to stop, even while a save is running", async () => {
    const { queue, calls, onSaved } = setup();
    queue.schedule("3", { immediate: true });
    queue.schedule("3.5");
    calls[0]?.resolve("reply to 3");
    await settle();
    expect(calls).toHaveLength(1);
    expect(onSaved).not.toHaveBeenCalled();
    queue.schedule("3.55");
    await vi.advanceTimersByTimeAsync(200);
    expect(calls.map((call) => call.input)).toEqual(["3", "3.55"]);
  });

  it("reports a failure only when no newer edit is waiting", async () => {
    const { queue, calls, onError } = setup();
    queue.schedule("first", { immediate: true });
    queue.schedule("second", { immediate: true });
    calls[0]?.reject();
    await settle();
    expect(onError).not.toHaveBeenCalled();
    calls[1]?.reject();
    await settle();
    expect(onError).toHaveBeenCalledOnce();
  });
});
