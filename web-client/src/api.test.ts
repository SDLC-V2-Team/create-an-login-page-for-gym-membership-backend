import { login, register, fetchMe, TokenResponse, UserPublic } from './api';

const mockFetch = jest.fn();
global.fetch = mockFetch;

const mockUser: UserPublic = {
  id: 1,
  username: 'testuser',
  email: 'test@example.com',
  created_at: '2024-01-01T00:00:00Z',
};

const mockTokenResponse: TokenResponse = {
  access_token: 'test-access-token',
  token_type: 'bearer',
  expires_in: 3600,
  user: mockUser,
};

function makeResponse(body: unknown, ok: boolean, status = 200): Response {
  return {
    ok,
    status,
    json: jest.fn().mockResolvedValue(body),
  } as unknown as Response;
}

beforeEach(() => {
  mockFetch.mockReset();
});

describe('login', () => {
  it('happy path: returns TokenResponse on successful login', async () => {
    mockFetch.mockResolvedValue(makeResponse(mockTokenResponse, true, 200));

    const result = await login('testuser', 'password123');

    expect(mockFetch).toHaveBeenCalledTimes(1);
    const [url, options] = mockFetch.mock.calls[0];
    expect(url).toContain('/api/auth/login');
    expect(options.method).toBe('POST');
    expect(JSON.parse(options.body)).toEqual({ username: 'testuser', password: 'password123' });
    expect(result).toEqual(mockTokenResponse);
    expect(result.access_token).toBe('test-access-token');
    expect(result.user.username).toBe('testuser');
  });

  it('error path: throws with detail message on invalid credentials (401)', async () => {
    mockFetch.mockResolvedValue(
      makeResponse({ detail: 'Invalid username or password' }, false, 401),
    );

    await expect(login('wronguser', 'wrongpass')).rejects.toThrow(
      'Invalid username or password',
    );
  });

  it('error path: throws generic message when response body has no detail field', async () => {
    mockFetch.mockResolvedValue(makeResponse({}, false, 500));

    await expect(login('testuser', 'password123')).rejects.toThrow(
      'Request failed (500)',
    );
  });
});

describe('register', () => {
  it('happy path: returns UserPublic on successful registration', async () => {
    mockFetch.mockResolvedValue(makeResponse(mockUser, true, 201));

    const result = await register('testuser', 'test@example.com', 'password123');

    expect(mockFetch).toHaveBeenCalledTimes(1);
    const [url, options] = mockFetch.mock.calls[0];
    expect(url).toContain('/api/auth/register');
    expect(options.method).toBe('POST');
    expect(JSON.parse(options.body)).toEqual({
      username: 'testuser',
      email: 'test@example.com',
      password: 'password123',
    });
    expect(result).toEqual(mockUser);
    expect(result.email).toBe('test@example.com');
  });
});

describe('fetchMe', () => {
  it('happy path: returns UserPublic when valid token is provided', async () => {
    mockFetch.mockResolvedValue(makeResponse(mockUser, true, 200));

    const result = await fetchMe('valid-token');

    expect(mockFetch).toHaveBeenCalledTimes(1);
    const [url, options] = mockFetch.mock.calls[0];
    expect(url).toContain('/api/auth/me');
    expect(options.headers.Authorization).toBe('Bearer valid-token');
    expect(result).toEqual(mockUser);
    expect(result.id).toBe(1);
  });

  it('error path: throws when token is invalid or expired (401)', async () => {
    mockFetch.mockResolvedValue(
      makeResponse({ detail: 'Could not validate credentials' }, false, 401),
    );

    await expect(fetchMe('expired-token')).rejects.toThrow(
      'Could not validate credentials',
    );
  });
});