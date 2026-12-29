"use client";

import { useId, useLayoutEffect, useRef, type ReactNode } from "react";
import { useLanguage } from "@/features/language/language-provider";

type DialogProps = {
  readonly title: string;
  readonly onClose: () => void;
  readonly children: ReactNode;
  readonly error?: string | null;
};

/** Uses the browser's modal dialog, which keeps keyboard focus inside and returns it on close. */
export function Dialog({ open, ...props }: DialogProps & { readonly open: boolean }) {
  return open ? <OpenDialog {...props} /> : null;
}

function OpenDialog({ title, onClose, children, error }: DialogProps) {
  const { t } = useLanguage();
  const titleId = useId();
  const dialogRef = useRef<HTMLDialogElement>(null);
  const pressedBackdropRef = useRef(false);

  useLayoutEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) {
      return;
    }
    dialog.showModal();
    dialog.querySelector<HTMLElement>("input, select, textarea, [data-autofocus]")?.focus();
    return () => dialog.close();
  }, []);

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby={titleId}
      className="m-auto max-h-[min(92dvh,44rem)] w-[calc(100%-1.5rem)] max-w-lg overflow-y-auto rounded-3xl bg-paper p-0 text-ink shadow-xl backdrop:bg-ink/40 max-sm:mb-3"
      onPointerDown={(event) => {
        pressedBackdropRef.current = event.target === event.currentTarget;
      }}
      onClick={(event) => {
        // Selecting text can end outside the dialog, so the press must start there too.
        if (pressedBackdropRef.current && event.target === event.currentTarget) {
          onClose();
        }
      }}
      onCancel={(event) => {
        event.preventDefault();
        onClose();
      }}
      onClose={(event) => {
        // Development mode mounts twice, so ignore a close that was followed by a reopen.
        if (!event.currentTarget.open) {
          onClose();
        }
      }}
    >
      <div className="p-5">
        <div className="flex items-start justify-between gap-3">
          <h2 id={titleId} className="text-[22px] font-semibold tracking-tight">
            {title}
          </h2>
          <button
            type="button"
            onClick={onClose}
            className="touch inline-flex shrink-0 items-center justify-center rounded-full px-3 text-[14px] text-mute"
          >
            {t.common.close}
          </button>
        </div>
        <div className="mt-4">{children}</div>
        {error ? (
          <p className="mt-3 text-[14px] leading-6" role="alert">
            {error}
          </p>
        ) : null}
      </div>
    </dialog>
  );
}

export function ConfirmDialog({
  title,
  message,
  confirmLabel,
  pending,
  error,
  onConfirm,
  onClose,
}: {
  readonly title: string;
  readonly message: string;
  readonly confirmLabel: string;
  readonly pending: boolean;
  readonly error: string | null;
  readonly onConfirm: () => void;
  readonly onClose: () => void;
}) {
  const { t } = useLanguage();
  return (
    <Dialog open title={title} onClose={onClose} error={error}>
      <p className="text-[15px] leading-7">{message}</p>
      <div className="mt-4 flex flex-wrap gap-2">
        <button
          type="button"
          disabled={pending}
          onClick={onConfirm}
          className="touch rounded-full bg-ink px-4 text-[14px] text-white disabled:opacity-60"
        >
          {confirmLabel}
        </button>
        <button
          type="button"
          data-autofocus
          onClick={onClose}
          className="touch rounded-full border border-line px-4 text-[14px]"
        >
          {t.common.cancel}
        </button>
      </div>
    </Dialog>
  );
}
