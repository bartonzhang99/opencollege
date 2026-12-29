export type SaveQueue<Input> = {
  /** Replaces any save that has not been sent yet, so `input` must be the full record. */
  readonly schedule: (input: Input, options?: { readonly immediate?: boolean }) => void;
  /** True while an edit is waiting or being sent. */
  readonly isBusy: () => boolean;
};

/**
 * Sends saves one at a time and reports only the reply to the latest edit.
 * An older reply must never replace a newer edit on screen.
 */
export function createSaveQueue<Input, Result>({
  send,
  onSaved,
  onError,
  delayMs,
}: {
  readonly send: (input: Input) => Promise<Result>;
  readonly onSaved: (result: Result) => void;
  readonly onError: () => void;
  readonly delayMs: number;
}): SaveQueue<Input> {
  let waiting: { readonly input: Input } | null = null;
  let timer: ReturnType<typeof setTimeout> | null = null;
  let sending = false;

  const stopTimer = () => {
    if (timer !== null) {
      clearTimeout(timer);
      timer = null;
    }
  };

  const flush = async () => {
    stopTimer();
    if (sending || !waiting) {
      return;
    }
    const { input } = waiting;
    waiting = null;
    sending = true;
    let report: () => void;
    try {
      const result = await send(input);
      report = () => onSaved(result);
    } catch {
      report = onError;
    }
    sending = false;
    if (!waiting) {
      report();
    } else if (timer === null) {
      void flush();
    }
  };

  return {
    schedule: (input, { immediate = false } = {}) => {
      waiting = { input };
      stopTimer();
      if (immediate) {
        void flush();
      } else {
        timer = setTimeout(() => void flush(), delayMs);
      }
    },
    isBusy: () => sending || waiting !== null,
  };
}
