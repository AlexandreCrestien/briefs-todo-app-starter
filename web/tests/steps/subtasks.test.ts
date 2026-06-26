import path from 'path';
import { fileURLToPath } from 'url';
import { afterEach, expect, vi } from 'vitest';
import { describeFeature, loadFeature } from '@amiceli/vitest-cucumber';
import { api } from '$lib/api';
import type { DependencyInfo, DependencyResponse, Todo } from '$lib/types';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const feature = await loadFeature(path.join(__dirname, '../features/subtasks_dependencies.feature'));

afterEach(() => {
  vi.unstubAllGlobals();
});

function jsonRes(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' }
  });
}

const BASE_TODO: Todo = {
  id: 1, title: 'Parent', description: null, completed: false,
  created_at: '2026-01-01T00:00:00Z', updated_at: null,
  parent_id: null, assigned_to: null, progress: 0, assigned_user: null
};

const SUBTASKS: Todo[] = [
  { ...BASE_TODO, id: 2, title: 'Sub 1', parent_id: 1 },
  { ...BASE_TODO, id: 3, title: 'Sub 2', parent_id: 1 }
];

const DEP_RESPONSE: DependencyResponse = { id: 1, blocker_id: 2, blocked_id: 1 };
const DEP_INFO: DependencyInfo = {
  blockers: [{ ...BASE_TODO, id: 2, title: 'Blocker' }],
  blocking: []
};

describeFeature(feature, ({ Scenario }) => {

  Scenario('List subtasks for a todo', ({ Given, When, Then }) => {
    let result: Todo[];

    Given('the fetch mock returns a list of 2 subtasks', () => {
      // mock applied in When
    });

    When('the api requests subtasks for todo id 1', async () => {
      vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonRes(SUBTASKS)));
      result = await api.listSubtasks(1);
    });

    Then('the result is an array of 2 items', () => {
      expect(Array.isArray(result)).toBe(true);
      expect(result).toHaveLength(2);
    });
  });

  Scenario('Create a subtask under a parent todo', ({ Given, When, Then }) => {
    let result: Todo;

    Given('the fetch mock returns a 201 subtask response', () => {
      // mock applied in When
    });

    When('the api creates a subtask under todo id 1', async () => {
      const subtask: Todo = { ...BASE_TODO, id: 2, title: 'Sub 1', parent_id: 1 };
      vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonRes(subtask, 201)));
      result = await api.createSubtask(1, { title: 'Sub 1' });
    });

    Then('the result has the correct title and parent id', () => {
      expect(result.title).toBe('Sub 1');
      expect(result.parent_id).toBe(1);
    });
  });

  Scenario('Add a dependency between two todos', ({ Given, When, Then }) => {
    let result: DependencyResponse;

    Given('the fetch mock returns a 201 dependency response', () => {
      // mock applied in When
    });

    When('the api adds blocker id 2 to todo id 1', async () => {
      vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonRes(DEP_RESPONSE, 201)));
      result = await api.addDependency(1, { blocker_id: 2 });
    });

    Then('the dependency response contains blocker and blocked ids', () => {
      expect(result.blocker_id).toBe(2);
      expect(result.blocked_id).toBe(1);
    });
  });

  Scenario('Get dependency info for a todo', ({ Given, When, Then }) => {
    let result: DependencyInfo;

    Given('the fetch mock returns a dependency info response', () => {
      // mock applied in When
    });

    When('the api requests dependency info for todo id 1', async () => {
      vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonRes(DEP_INFO)));
      result = await api.getDependencies(1);
    });

    Then('the response has blockers and blocking arrays', () => {
      expect(Array.isArray(result.blockers)).toBe(true);
      expect(Array.isArray(result.blocking)).toBe(true);
      expect(result.blockers).toHaveLength(1);
    });
  });

});
