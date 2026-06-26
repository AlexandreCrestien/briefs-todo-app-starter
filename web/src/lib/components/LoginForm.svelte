<script lang="ts">
  import { api } from '$lib/api';
  import { persistToken } from '$lib/auth';
  import type { User } from '$lib/types';

  interface Props {
    onLogin: (user: User) => void;
  }

  let { onLogin }: Props = $props();

  let mode = $state<'login' | 'register'>('login');
  let email = $state('');
  let pwd = $state('');
  let busy = $state(false);
  let err = $state<string | null>(null);

  async function submit(e: Event) {
    e.preventDefault();
    busy = true;
    err = null;
    try {
      if (mode === 'register') {
        const user = await api.register({ email, password: pwd });
        const tok = await api.login({ email, password: pwd });
        persistToken(tok.access_token);
        onLogin(user);
      } else {
        const tok = await api.login({ email, password: pwd });
        persistToken(tok.access_token);
        const user = await api.getMe();
        onLogin(user);
      }
    } catch (e) {
      err = e instanceof Error ? e.message : 'Authentication failed.';
    } finally {
      busy = false;
    }
  }
</script>

<div class="mx-auto max-w-sm rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
  <h2 class="mb-4 text-xl font-semibold text-slate-900">
    {mode === 'login' ? 'Sign in' : 'Create account'}
  </h2>

  <form onsubmit={submit} class="space-y-3">
    <input
      type="email"
      bind:value={email}
      placeholder="Email"
      required
      class="w-full rounded-lg border border-slate-300 px-4 py-2.5 text-sm focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500 focus:outline-none"
    />
    <input
      type="password"
      bind:value={pwd}
      placeholder="Password"
      required
      minlength="6"
      class="w-full rounded-lg border border-slate-300 px-4 py-2.5 text-sm focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500 focus:outline-none"
    />

    {#if err}
      <p class="text-sm text-red-600">{err}</p>
    {/if}

    <button
      type="submit"
      disabled={busy}
      class="w-full rounded-lg bg-indigo-600 py-2.5 text-sm font-medium text-white hover:bg-indigo-700 disabled:bg-slate-300"
    >
      {busy ? '…' : mode === 'login' ? 'Sign in' : 'Register'}
    </button>
  </form>

  <p class="mt-3 text-center text-sm text-slate-500">
    {mode === 'login' ? "Don't have an account?" : 'Already have an account?'}
    <button
      type="button"
      onclick={() => { mode = mode === 'login' ? 'register' : 'login'; err = null; }}
      class="ml-1 font-medium text-indigo-600 hover:underline"
    >
      {mode === 'login' ? 'Register' : 'Sign in'}
    </button>
  </p>
</div>
