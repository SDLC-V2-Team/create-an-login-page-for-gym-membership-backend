import { saveToken, getToken, clearToken, isAuthenticated } from './auth';

const TOKEN_KEY = 'gym_auth_token';

describe('auth token helpers', () => {
  beforeEach(() => {
    localStorage.clear();
    jest.clearAllMocks();
  });

  describe('saveToken', () => {
    it('should save the token to localStorage under the correct key', () => {
      const testToken = 'test-gym-token-abc123';

      saveToken(testToken);

      expect(localStorage.getItem(TOKEN_KEY)).toBe(testToken);
    });
  });

  describe('getToken', () => {
    it('should retrieve the token that was previously saved', () => {
      const testToken = 'member-session-token-xyz';
      localStorage.setItem(TOKEN_KEY, testToken);

      const result = getToken();

      expect(result).toBe(testToken);
    });

    it('should return null when no token is stored', () => {
      const result = getToken();

      expect(result).toBeNull();
    });
  });

  describe('clearToken', () => {
    it('should remove the token from localStorage', () => {
      localStorage.setItem(TOKEN_KEY, 'some-token-to-remove');

      clearToken();

      expect(localStorage.getItem(TOKEN_KEY)).toBeNull();
    });
  });

  describe('isAuthenticated', () => {
    it('should return true when a valid token exists in localStorage', () => {
      saveToken('valid-gym-member-token');

      const result = isAuthenticated();

      expect(result).toBe(true);
    });

    it('should return false when no token is present in localStorage', () => {
      localStorage.clear();

      const result = isAuthenticated();

      expect(result).toBe(false);
    });
  });
});