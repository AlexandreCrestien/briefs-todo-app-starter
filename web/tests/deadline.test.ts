import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest';
import { getDeadlineStatus } from '../src/lib/utils/deadline';

describe('getDeadlineStatus', () => {
	const NOW = new Date('2026-06-26T12:00:00Z');

	beforeEach(() => {
		vi.useFakeTimers();
		vi.setSystemTime(NOW);
	});

	afterEach(() => {
		vi.useRealTimers();
	});

	it('returns normal when no deadline', () => {
		expect(getDeadlineStatus(null)).toBe('normal');
		expect(getDeadlineStatus(undefined)).toBe('normal');
	});

	it('returns overdue when deadline is in the past', () => {
		expect(getDeadlineStatus('2026-06-25T12:00:00Z')).toBe('overdue');
	});

	it('returns urgent when deadline is within 24h', () => {
		expect(getDeadlineStatus('2026-06-27T10:00:00Z')).toBe('urgent');
	});

	it('returns normal when deadline is beyond 24h', () => {
		expect(getDeadlineStatus('2026-06-28T12:00:00Z')).toBe('normal');
	});
});
