import { setToken } from './api';

const TOKEN_KEY = 'auth_token';

export function loadPersistedToken(): void {
  if (typeof localStorage === 'undefined') return;
  const t = localStorage.getItem(TOKEN_KEY);
  if (t) setToken(t);
}

export function persistToken(token: string): void {
  if (typeof localStorage === 'undefined') return;
  localStorage.setItem(TOKEN_KEY, token);
  setToken(token);
}

export function clearToken(): void {
  if (typeof localStorage === 'undefined') return;
  localStorage.removeItem(TOKEN_KEY);
  setToken(null);
}
