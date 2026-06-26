<script lang="ts">
  import { api } from '$lib/api';
  import type { Todo } from '$lib/types';

  interface Props {
    parentId: number;
    subtasks: Todo[];
    onUpdate: (subtasks: Todo[]) => void;
  }

  let { parentId, subtasks, onUpdate }: Props = $props();

  let newTitle = $state('');
  let adding = $state(false);
  let err = $state<string | null>(null);

  async function addSubtask(e: Event) {
    e.preventDefault();
    const title = newTitle.trim();
    if (!title || adding) return;
    adding = true;
    err = null;
    try {
      const created = await api.createSubtask(parentId, { title });
      onUpdate([...subtasks, created]);
      newTitle = '';
    } catch (e) {
      err = e instanceof Error ? e.message : 'Failed to add subtask.';
    } finally {
      adding = false;
    }
  }

  async function toggleSubtask(id: number, completed: boolean) {
    try {
      const updated = await api.updateTodo(id, { completed });
      onUpdate(subtasks.map((s) => (s.id === id ? updated : s)));
    } catch (e) {
      err = e instanceof Error ? e.message : 'Failed to update subtask.';
    }
  }

  const doneCount = $derived(subtasks.filter((s) => s.completed).length);
</script>

<div class="mt-2 space-y-1 pl-4 border-l-2 border-slate-200">
  <p class="text-xs font-medium text-slate-500 uppercase tracking-wide">
    Subtasks ({doneCount}/{subtasks.length})
  </p>

  {#each subtasks as sub (sub.id)}
    <div class="flex items-center gap-2">
      <input
        type="checkbox"
        checked={sub.completed}
        onchange={(e) => toggleSubtask(sub.id, e.currentTarget.checked)}
        class="h-4 w-4 rounded border-slate-300 text-indigo-600"
        aria-label={sub.title}
      />
      <span class="text-sm text-slate-700" class:line-through={sub.completed}>{sub.title}</span>
    </div>
  {/each}

  <form onsubmit={addSubtask} class="flex gap-2 mt-1">
    <input
      type="text"
      bind:value={newTitle}
      placeholder="Add subtask…"
      class="flex-1 rounded border border-slate-300 px-2 py-1 text-xs focus:border-indigo-500 focus:outline-none"
    />
    <button
      type="submit"
      disabled={adding || !newTitle.trim()}
      class="rounded bg-indigo-600 px-2 py-1 text-xs font-medium text-white hover:bg-indigo-700 disabled:bg-slate-300"
    >
      +
    </button>
  </form>

  {#if err}
    <p class="text-xs text-red-600">{err}</p>
  {/if}
</div>
