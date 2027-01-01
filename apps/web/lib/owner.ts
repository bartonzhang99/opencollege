/** Queries that hold one person's data start with this key and `currentOwner()`. */
export const PERSONAL_KEY = "personal";
export const VISITOR = "visitor";

let owner = VISITOR;

/**
 * Whose data this device shows: a user id, or `VISITOR`. It changes before the screens do, so an
 * answer that arrives late can check that it still belongs to the same person before it is stored.
 */
export function currentOwner(): string {
  return owner;
}

export function setCurrentOwner(next: string): void {
  owner = next;
}
