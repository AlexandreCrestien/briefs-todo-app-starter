<script lang="ts">
	import { getDeadlineStatus } from '$lib/utils/deadline';

	let { deadline }: { deadline: string | null | undefined } = $props();

	const status = $derived(getDeadlineStatus(deadline));

	const label = $derived(
		status === 'overdue' ? 'En retard' : status === 'urgent' ? 'Urgent' : ''
	);

	const cls = $derived(
		status === 'overdue'
			? 'bg-red-100 text-red-700 border border-red-300'
			: status === 'urgent'
				? 'bg-orange-100 text-orange-700 border border-orange-300'
				: ''
	);
</script>

{#if status !== 'normal'}
	<span class="inline-block rounded px-1.5 py-0.5 text-xs font-semibold {cls}">{label}</span>
{/if}
