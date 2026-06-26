export interface User {
  id: number;
  email: string;
  avatar_url: string | null;
  created_at: string;
}

export type DeadlineStatus = 'normal' | 'urgent' | 'overdue';

export interface Todo {
  id: number;
  title: string;
  description: string | null;
  completed: boolean;
  created_at: string;
  updated_at: string | null;
  parent_id?: number | null;
  assigned_to?: number | null;
  progress?: number;
  assigned_user?: User | null;
  deadline?: string | null;
  recurrence?: 'none' | 'daily' | 'weekly' | 'monthly';
}

export interface TodoCreate {
  title: string;
  description?: string | null;
  completed?: boolean;
  parent_id?: number | null;
  assigned_to?: number | null;
  deadline?: string | null;
  recurrence?: 'none' | 'daily' | 'weekly' | 'monthly';
}

export interface TodoUpdate {
  title?: string;
  description?: string | null;
  completed?: boolean;
  assigned_to?: number | null;
  deadline?: string | null;
  recurrence?: 'none' | 'daily' | 'weekly' | 'monthly';
}

export interface UserCreate {
  email: string;
  password: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
}

export interface DependencyCreate {
  blocker_id: number;
}

export interface DependencyResponse {
  id: number;
  blocker_id: number;
  blocked_id: number;
}

export interface DependencyInfo {
  blockers: Todo[];
  blocking: Todo[];
}

export type Filter = 'all' | 'active' | 'completed';
