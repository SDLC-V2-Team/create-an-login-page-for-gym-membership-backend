import { defineConfig } from 'vite';
import config from './vite.config';

jest.mock('vite', () => ({
  defineConfig: jest.fn((cfg) => cfg),
}));

jest.mock('@vitejs/plugin-react', () => ({
  __esModule: true,
  default: jest.fn(() => ({ name: 'vite:react-babel' })),
}));

describe('vite.config.ts', () => {
  it('should export a configuration object', () => {
    expect(config).toBeDefined();
    expect(typeof config).toBe('object');
    expect(config).not.toBeNull();
  });

  it('should include the react plugin in the plugins array', () => {
    expect(config).toHaveProperty('plugins');
    const plugins = (config as any).plugins as unknown[];
    expect(Array.isArray(plugins)).toBe(true);
    expect(plugins.length).toBeGreaterThan(0);
    const reactPlugin = plugins[0] as { name: string };
    expect(reactPlugin).toHaveProperty('name', 'vite:react-babel');
  });

  it('should configure the dev server to run on port 5173', () => {
    expect(config).toHaveProperty('server');
    const server = (config as any).server as { port: number };
    expect(server).toHaveProperty('port', 5173);
  });

  it('should call defineConfig with the expected shape', () => {
    expect(defineConfig).toHaveBeenCalledWith(
      expect.objectContaining({
        plugins: expect.any(Array),
        server: expect.objectContaining({
          port: 5173,
        }),
      })
    );
  });
});