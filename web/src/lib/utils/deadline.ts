import type { DeadlineStatus } from '$lib/types';

export function getDeadlineStatus(deadline: string | null | undefined): DeadlineStatus {
	if (!deadline) return 'normal';
	const now = new Date();
	const due = new Date(deadline);
	if (due < now) return 'overdue';
	const msUntilDue = due.getTime() - now.getTime();
	if (msUntilDue <= 24 * 60 * 60 * 1000) return 'urgent';
	return 'normal';
}
