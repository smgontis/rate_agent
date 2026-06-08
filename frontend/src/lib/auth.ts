"use client";

export interface AuthUser {
  id: string;
  name: string;
  email: string;
}

const KEY = "rea_user";

export function getUser(): AuthUser | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = localStorage.getItem(KEY);
    return raw ? (JSON.parse(raw) as AuthUser) : null;
  } catch {
    return null;
  }
}

export function signIn(email: string, _password: string): AuthUser {
  const user: AuthUser = {
    id: btoa(email),
    name: email.split("@")[0],
    email,
  };
  localStorage.setItem(KEY, JSON.stringify(user));
  return user;
}

export function signUp(name: string, email: string, _password: string): AuthUser {
  const user: AuthUser = { id: btoa(email), name, email };
  localStorage.setItem(KEY, JSON.stringify(user));
  return user;
}

export function signOut(): void {
  localStorage.removeItem(KEY);
}
