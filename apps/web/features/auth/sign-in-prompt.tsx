"use client";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useAuth } from "@/features/auth/auth-provider";

/** Invites a signed-out visitor to create an account. Shows nothing to anyone else. */
export function SignInPrompt({
  message,
  action,
  className = "",
}: {
  readonly message: string;
  readonly action: string;
  /** Layout only, such as margin. */
  readonly className?: string;
}) {
  const { signedOut, openAuth } = useAuth();
  return signedOut ? (
    <Card padding="compact" className={className}>
      <p className="text-[15px] leading-6">{message}</p>
      <Button onClick={() => openAuth("signup")} className="mt-3">
        {action}
      </Button>
    </Card>
  ) : null;
}
