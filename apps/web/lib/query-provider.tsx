"use client";

import { ApiError } from "@opencollege/api-client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useState, type ReactNode } from "react";

/** Queries that hold one person's data start with this key and the person's id. */
export const PERSONAL_KEY = "personal";
export const VISITOR = "visitor";

// Trying again helps with an outage, but not when the API understood the request and refused it.
const shouldRetry = (failures: number, error: Error) =>
  failures < 1 && !(error instanceof ApiError && error.status < 500);

function createQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: {
        retry: shouldRetry,
        refetchOnWindowFocus: false,
        // The default waits silently while offline. Pages must show an error with a retry instead.
        networkMode: "always",
      },
    },
  });
}

export function QueryProvider({ children }: { readonly children: ReactNode }) {
  const [client] = useState(createQueryClient);
  return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
}
