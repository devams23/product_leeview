/** The one person using this install. Local LeeView has no accounts, so this never changes. */
export interface LocalUser {
  id: "local";
  name: string;
}

const LOCAL_USER: LocalUser = { id: "local", name: "You" };

export function useLocalUser(): LocalUser {
  return LOCAL_USER;
}
