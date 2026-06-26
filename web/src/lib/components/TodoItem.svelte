<script lang="ts">
  import SubtaskList from './SubtaskList.svelte';
  import DeadlineBadge from './DeadlineBadge.svelte';
  import { api } from '$lib/api';
  import { getDeadlineStatus } from '$lib/utils/deadline';
  import type { Todo, TodoUpdate } from '$lib/types';

  interface Props {
    todo: Todo;
    onToggle: (id: number, completed: boolean) => void | Promise<void>;
    onSave: (id: number, patch: TodoUpdate) => void | Promise<void>;
    onDelete: (id: number) => void | Promise<void>;
  }

  let { todo, onToggle, onSave, onDelete }: Props = $props();

  let editing = $state(false);
  let titleDraft = $state('');
  let descriptionDraft = $state('');
  let deadlineDraft = $state('');
  let recurrenceDraft = $state<'none' | 'daily' | 'weekly' | 'monthly'>('none');
  let showSubtasks = $state(false);
  let subtasks = $state<Todo[]>([]);
  let loadingSubtasks = $state(false);

  const deadlineStatus = $derived(getDeadlineStatus(todo.deadline));

  const borderClass = $derived(
    todo.completed
      ? 'border-slate-200'
      : deadlineStatus === 'overdue'
        ? 'border-red-400'
        : deadlineStatus === 'urgent'
          ? 'border-orange-400'
          : 'border-slate-200'
  );

  function isoToLocal(iso: string | null | undefined): string {
    if (!iso) return '';
    const d = new Date(iso);
    const pad = (n: number) => String(n).padStart(2, '0');
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
  }

  function startEdit() {
    titleDraft = todo.title;
    descriptionDraft = todo.description ?? '';
    deadlineDraft = isoToLocal(todo.deadline);
    recurrenceDraft = todo.recurrence ?? 'none';
    editing = true;
  }

  function cancelEdit() {
    editing = false;
  }

  async function save() {
    const trimmedTitle = titleDraft.trim();
    if (!trimmedTitle) return;
    const patch: TodoUpdate = {
      title: trimmedTitle,
      description: descriptionDraft.trim() || null,
      deadline: deadlineDraft ? new Date(deadlineDraft).toISOString() : null,
      recurrence: recurrenceDraft,
    };
    await onSave(todo.id, patch);
    editing = false;
  }

  function clearDeadline() {
    deadlineDraft = '';
    recurrenceDraft = 'none';
  }

  async function toggleSubtasks() {
    showSubtasks = !showSubtasks;
    if (showSubtasks && subtasks.length === 0) {
      loadingSubtasks = true;
      try {
        subtasks = await api.listSubtasks(todo.id);
      } finally {
        loadingSubtasks = false;
      }
    }
  }
</script>

<li
  class="group rounded-xl border bg-white p-4 shadow-sm transition hover:shadow-md {borderClass}"
>
  <div class="flex items-start gap-3">
    <input
      type="checkbox"
      checked={todo.completed}
      onchange={(e) => onToggle(todo.id, e.currentTarget.checked)}
      class="mt-1 h-5 w-5 shrink-0 cursor-pointer rounded border-slate-300 text-indigo-600 focus:ring-2 focus:ring-indigo-500"
      aria-label={`Mark ${todo.title} as ${todo.completed ? 'active' : 'completed'}`}
    />

    <div class="min-w-0 flex-1">
      {#if editing}
        <form
          onsubmit={(e) => { e.preventDefault(); save(); }}
          class="space-y-2"
        >
          <input
            type="text"
            bind:value={titleDraft}
            class="w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500 focus:outline-none"
            placeholder="Title"
            required
          />
          <textarea
            bind:value={descriptionDraft}
            rows="2"
            class="w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500 focus:outline-none"
            placeholder="Description (optional)"
          ></textarea>

          <div class="flex items-center gap-2">
            <label for="edit-deadline" class="text-xs text-slate-600 shrink-0">Deadline</label>
            <input
              id="edit-deadline"
              type="datetime-local"
              bind:value={deadlineDraft}
              class="flex-1 rounded-md border border-slate-300 px-2 py-1 text-sm focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500 focus:outline-none"
            />
            {#if deadlineDraft}
              <button
                type="button"
                onclick={clearDeadline}
                class="text-xs text-slate-400 hover:text-red-500"
                title="Supprimer la deadline"
              >✕</button>
            {/if}
          </div>

          <div class="flex items-center gap-2">
            <label for="edit-recurrence" class="text-xs text-slate-600 shrink-0">Récurrence</label>
            <select
              id="edit-recurrence"
              bind:value={recurrenceDraft}
              disabled={!deadlineDraft}
              class="rounded-md border border-slate-300 px-2 py-1 text-sm focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500 focus:outline-none disabled:opacity-40"
            >
              <option value="none">Aucune</option>
              <option value="daily">Quotidienne</option>
              <option value="weekly">Hebdomadaire</option>
              <option value="monthly">Mensuelle</option>
            </select>
          </div>

          <div class="flex gap-2">
            <button
              type="submit"
              class="rounded-md bg-indigo-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-indigo-700"
            >Save</button>
            <button
              type="button"
              onclick={cancelEdit}
              class="rounded-md border border-slate-300 px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >Cancel</button>
          </div>
        </form>
      {:else}
        <div class="flex items-center gap-2 flex-wrap">
          <p
            class="font-medium text-slate-900 break-words"
            class:line-through={todo.completed}
            class:text-slate-400={todo.completed}
          >{todo.title}</p>

          {#if !todo.completed}
            <DeadlineBadge deadline={todo.deadline} />
          {/if}

          {#if todo.assigned_user?.avatar_url}
            <img
              src={todo.assigned_user.avatar_url}
              alt={todo.assigned_user.email}
              title={todo.assigned_user.email}
              class="h-5 w-5 rounded-full object-cover ring-1 ring-slate-200"
            />
          {/if}
        </div>

        {#if todo.description}
          <p
            class="mt-1 text-sm text-slate-600 break-words"
            class:text-slate-400={todo.completed}
          >{todo.description}</p>
        {/if}

        {#if todo.deadline && !todo.completed}
          <p class="mt-1 text-xs text-slate-400">
            {new Date(todo.deadline).toLocaleString('fr-FR', { dateStyle: 'short', timeStyle: 'short' })}
            {#if todo.recurrence && todo.recurrence !== 'none'}
              · {todo.recurrence === 'daily' ? 'Quotidien' : todo.recurrence === 'weekly' ? 'Hebdo' : 'Mensuel'}
            {/if}
          </p>
        {/if}

        {#if (todo.progress ?? 0) > 0 && !todo.completed}
          <div class="mt-2 h-1.5 w-full rounded-full bg-slate-200">
            <div
              class="h-1.5 rounded-full bg-indigo-500 transition-all"
              style="width: {todo.progress}%"
            ></div>
          </div>
        {/if}
      {/if}
    </div>

    {#if !editing}
      <div class="flex gap-1 opacity-0 transition group-hover:opacity-100">
        <button
          type="button"
          onclick={toggleSubtasks}
          class="rounded-md p-2 text-slate-500 hover:bg-slate-100 hover:text-slate-700"
          aria-label="Toggle subtasks"
          title="Subtasks"
        >
          <svg xmlns="http://www.w3.org/2000/svg" class="h-4 w-4" viewBox="0 0 20 20" fill="currentColor">
            <path d="M5 3a2 2 0 00-2 2v2a2 2 0 002 2h2a2 2 0 002-2V5a2 2 0 00-2-2H5zM5 11a2 2 0 00-2 2v2a2 2 0 002 2h2a2 2 0 002-2v-2a2 2 0 00-2-2H5zM11 5a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V5zM14 11a1 1 0 011 1v1h1a1 1 0 110 2h-1v1a1 1 0 11-2 0v-1h-1a1 1 0 110-2h1v-1a1 1 0 011-1z"/>
          </svg>
        </button>
        <button
          type="button"
          onclick={startEdit}
          class="rounded-md p-2 text-slate-500 hover:bg-slate-100 hover:text-slate-700"
          aria-label="Edit task"
        >
          <svg xmlns="http://www.w3.org/2000/svg" class="h-4 w-4" viewBox="0 0 20 20" fill="currentColor">
            <path d="M17.414 2.586a2 2 0 00-2.828 0L7 10.172V13h2.828l7.586-7.586a2 2 0 000-2.828z"/>
            <path fill-rule="evenodd" d="M2 6a2 2 0 012-2h4a1 1 0 010 2H4v10h10v-4a1 1 0 112 0v4a2 2 0 01-2 2H4a2 2 0 01-2-2V6z" clip-rule="evenodd"/>
          </svg>
        </button>
        <button
          type="button"
          onclick={() => onDelete(todo.id)}
          class="rounded-md p-2 text-slate-500 hover:bg-red-50 hover:text-red-600"
          aria-label="Delete task"
        >
          <svg xmlns="http://www.w3.org/2000/svg" class="h-4 w-4" viewBox="0 0 20 20" fill="currentColor">
            <path fill-rule="evenodd" d="M9 2a1 1 0 00-.894.553L7.382 4H4a1 1 0 000 2v10a2 2 0 002 2h8a2 2 0 002-2V6a1 1 0 100-2h-3.382l-.724-1.447A1 1 0 0011 2H9zM7 8a1 1 0 012 0v6a1 1 0 11-2 0V8zm5-1a1 1 0 00-1 1v6a1 1 0 102 0V8a1 1 0 00-1-1z" clip-rule="evenodd"/>
          </svg>
        </button>
      </div>
    {/if}
  </div>

  {#if showSubtasks}
    {#if loadingSubtasks}
      <p class="mt-2 pl-8 text-xs text-slate-400">Loading subtasks…</p>
    {:else}
      <SubtaskList
        parentId={todo.id}
        {subtasks}
        onUpdate={(updated) => { subtasks = updated; }}
      />
    {/if}
  {/if}
</li>
