import type { AuthState } from "../types";

/** A local LeeView server has one user and no sign-in, so the overlay is always ready. */
export const LOCAL_AUTH: AuthState = { status: "signed_in", email: null, userId: "local", token: "" };

export function useAuth(): AuthState {
  return LOCAL_AUTH;
}
