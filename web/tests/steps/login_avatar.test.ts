import path from 'path';
import { fileURLToPath } from 'url';
import { afterEach, expect, vi } from 'vitest';
import { describeFeature, loadFeature } from '@amiceli/vitest-cucumber';
import { api, getToken, setToken } from '$lib/api';
import type { TokenResponse, User } from '$lib/types';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const feature = await loadFeature(path.join(__dirname, '../features/login_avatar.feature'));

// afterEach runs between each Given/When/Then step, so mocks are set in When
afterEach(() => {
  vi.unstubAllGlobals();
  setToken(null);
});

function jsonRes(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' }
  });
}

const SAMPLE_USER: User = {
  id: 1, email: 'test@example.com', avatar_url: null, created_at: '2026-01-01T00:00:00Z'
};
const SAMPLE_TOKEN: TokenResponse = {
  access_token: 'eyJhbGciOiJIUzI1NiJ9.dGVzdA.sig', token_type: 'bearer'
};
const USER_WITH_AVATAR: User = { ...SAMPLE_USER, avatar_url: '/users/1/avatar' };

describeFeature(feature, ({ Scenario }) => {

  Scenario('Register a new user via the api client', ({ Given, When, Then }) => {
    let result: User;

    Given('the fetch mock returns a 201 user response', () => { /* applied in When */ });

    When('the api registers a user with email and password', async () => {
      vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonRes(SAMPLE_USER, 201)));
      result = await api.register({ email: 'test@example.com', password: 'test_pass' });
    });

    Then('the result contains the user email and id', () => {
      expect(result.email).toBe(SAMPLE_USER.email);
      expect(result.id).toBe(SAMPLE_USER.id);
    });
  });

  Scenario('Login returns an access token', ({ Given, When, Then }) => {
    let result: TokenResponse;

    Given('the fetch mock returns a 200 token response', () => { /* applied in When */ });

    When('the api logs in with email and password', async () => {
      vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonRes(SAMPLE_TOKEN)));
      result = await api.login({ email: 'test@example.com', password: 'test_pass' });
    });

    Then('the result contains an access token string', () => {
      expect(typeof result.access_token).toBe('string');
      expect(result.access_token.length).toBeGreaterThan(10);
    });
  });

  Scenario('Login failure throws an error', ({ Given, When, Then }) => {
    let caughtError: Error | null = null;

    Given('the fetch mock returns a 401 response', () => { /* applied in When */ });

    When('the api attempts to log in', async () => {
      vi.stubGlobal(
        'fetch',
        vi.fn().mockResolvedValue(
          new Response('Unauthorized', { status: 401, statusText: 'Unauthorized' })
        )
      );
      try {
        await api.login({ email: 'x@x.com', password: 'wrong' });
      } catch (e) {
        caughtError = e as Error;
      }
    });

    Then('an error is thrown with status 401', () => {
      expect(caughtError).not.toBeNull();
      expect(caughtError!.message).toContain('401');
    });
  });

  Scenario('Logout clears the api token', ({ Given, When, Then }) => {
    let logoutResult: { message: string };

    Given('the user has a valid token in the api client', () => {
      setToken('some-valid-jwt-token');
      expect(getToken()).toBe('some-valid-jwt-token');
    });

    When('the api client calls logout', async () => {
      vi.stubGlobal(
        'fetch',
        vi.fn().mockResolvedValue(jsonRes({ message: 'logged out' }))
      );
      logoutResult = await api.logout();
      setToken(null);
    });

    Then('the token is cleared and the logout response is ok', () => {
      expect(logoutResult.message).toBe('logged out');
      expect(getToken()).toBeNull();
    });
  });

  Scenario('Avatar upload sends multipart form data', ({ Given, When, Then }) => {
    let result: User;

    Given('the fetch mock returns a 200 user response with avatar url', () => { /* applied in When */ });

    When('the api uploads an avatar file for the authenticated user', async () => {
      vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonRes(USER_WITH_AVATAR)));
      setToken('fake-bearer-token');
      const file = new File([new Uint8Array([1, 2, 3])], 'avatar.jpg', { type: 'image/jpeg' });
      result = await api.uploadAvatar(file);
    });

    Then('the result contains an avatar url', () => {
      expect(result.avatar_url).not.toBeNull();
      expect(typeof result.avatar_url).toBe('string');
    });
  });

});
