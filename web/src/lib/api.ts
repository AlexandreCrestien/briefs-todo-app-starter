import { env } from '$env/dynamic/public';
import type {
  DependencyCreate,
  DependencyInfo,
  DependencyResponse,
  Todo,
  TodoCreate,
  TokenResponse,
  TodoUpdate,
  User,
  UserCreate
} from './types';

const BASE = env.PUBLIC_API_BASE || '/api';

let _token: string | null = null;

export function setToken(t: string | null) {
  _token = t;
}

export function getToken(): string | null {
  return _token;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(init?.headers as Record<string, string>)
  };
  if (_token) headers['Authorization'] = `Bearer ${_token}`;

  const res = await fetch(`${BASE}${path}`, { ...init, headers });
  if (!res.ok) {
    const detail = await res.text().catch(() => res.statusText);
    throw new Error(`${res.status} ${res.statusText}: ${detail}`);
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

async function requestForm<T>(path: string, body: FormData, method = 'POST'): Promise<T> {
  const headers: Record<string, string> = {};
  if (_token) headers['Authorization'] = `Bearer ${_token}`;
  const res = await fetch(`${BASE}${path}`, { method, headers, body });
  if (!res.ok) {
    const detail = await res.text().catch(() => res.statusText);
    throw new Error(`${res.status} ${res.statusText}: ${detail}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  // ── Auth ───────────────────────────────────────────────────────────────────
  register: (payload: UserCreate) =>
    request<User>('/auth/register', { method: 'POST', body: JSON.stringify(payload) }),

  login: (payload: UserCreate) =>
    request<TokenResponse>('/auth/login', { method: 'POST', body: JSON.stringify(payload) }),

  logout: () => request<{ message: string }>('/auth/logout', { method: 'POST' }),

  getMe: () => request<User>('/users/me'),

  uploadAvatar: (file: File) => {
    const form = new FormData();
    form.append('file', file);
    return requestForm<User>('/users/me/avatar', form);
  },

  // ── Todos ──────────────────────────────────────────────────────────────────
  listTodos: () => request<Todo[]>('/todos'),
  getTodo: (id: number) => request<Todo>(`/todos/${id}`),
  createTodo: (payload: TodoCreate) =>
    request<Todo>('/todos', { method: 'POST', body: JSON.stringify(payload) }),
  updateTodo: (id: number, payload: TodoUpdate) =>
    request<Todo>(`/todos/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  deleteTodo: (id: number) => request<void>(`/todos/${id}`, { method: 'DELETE' }),

  // ── Subtasks ───────────────────────────────────────────────────────────────
  listSubtasks: (parentId: number) => request<Todo[]>(`/todos/${parentId}/subtasks`),
  createSubtask: (parentId: number, payload: TodoCreate) =>
    request<Todo>(`/todos/${parentId}/subtasks`, {
      method: 'POST',
      body: JSON.stringify(payload)
    }),

  // ── Dependencies ───────────────────────────────────────────────────────────
  getDependencies: (todoId: number) => request<DependencyInfo>(`/todos/${todoId}/dependencies`),
  addDependency: (todoId: number, payload: DependencyCreate) =>
    request<DependencyResponse>(`/todos/${todoId}/dependencies`, {
      method: 'POST',
      body: JSON.stringify(payload)
    }),
  removeDependency: (depId: number) =>
    request<void>(`/todos/dependencies/${depId}`, { method: 'DELETE' })
};
