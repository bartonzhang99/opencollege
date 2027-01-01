import { useCallback, useState } from "react";
import { useLanguage } from "@/features/language/language-provider";

/** Tracks one save at a time: whether it is running, and the message to show if it failed. */
export function useSave() {
  const { t } = useLanguage();
  const failedMessage = t.portfolio.saveError;
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  /** Returns what `run` returned, or null if it failed. */
  const save = useCallback(
    async <Result>(run: () => Promise<Result>): Promise<Result | null> => {
      setPending(true);
      setError(null);
      try {
        return await run();
      } catch {
        setError(failedMessage);
        return null;
      } finally {
        setPending(false);
      }
    },
    [failedMessage],
  );

  return { pending, error, setError, save };
}
