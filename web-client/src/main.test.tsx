import React from 'react';
import { BrowserRouter } from 'react-router-dom';

// Mock ReactDOM
const mockRender = jest.fn();
const mockCreateRoot = jest.fn(() => ({ render: mockRender }));

jest.mock('react-dom/client', () => ({
  createRoot: mockCreateRoot,
}));

// Mock App component
jest.mock('./App', () => {
  const MockApp = () => <div data-testid="mock-app">Mock App</div>;
  MockApp.displayName = 'MockApp';
  return MockApp;
});

// Mock styles
jest.mock('./styles.css', () => ({}));

describe('main.tsx bootstrap', () => {
  let originalGetElementById: typeof document.getElementById;
  let rootElement: HTMLElement;

  beforeEach(() => {
    jest.clearAllMocks();
    originalGetElementById = document.getElementById.bind(document);

    rootElement = document.createElement('div');
    rootElement.id = 'root';
    document.body.appendChild(rootElement);

    document.getElementById = jest.fn((id: string) => {
      if (id === 'root') return rootElement;
      return originalGetElementById(id);
    });
  });

  afterEach(() => {
    document.getElementById = originalGetElementById;
    if (document.body.contains(rootElement)) {
      document.body.removeChild(rootElement);
    }
  });

  test('happy path: ReactDOM.createRoot is called with the root DOM element', () => {
    // Re-import main to trigger the bootstrap
    jest.isolateModules(() => {
      require('./main');
    });

    expect(mockCreateRoot).toHaveBeenCalledTimes(1);
    expect(mockCreateRoot).toHaveBeenCalledWith(rootElement);
  });

  test('happy path: render is called after createRoot', () => {
    jest.isolateModules(() => {
      require('./main');
    });

    expect(mockRender).toHaveBeenCalledTimes(1);
  });

  test('happy path: render is called with React.StrictMode wrapping BrowserRouter and App', () => {
    jest.isolateModules(() => {
      require('./main');
    });

    const renderedElement = mockRender.mock.calls[0][0];

    // Should be wrapped in React.StrictMode
    expect(renderedElement.type).toBe(React.StrictMode);

    // StrictMode child should be BrowserRouter
    const browserRouterElement = renderedElement.props.children;
    expect(browserRouterElement.type).toBe(BrowserRouter);

    // BrowserRouter child should be App
    const AppModule = require('./App');
    const AppComponent = AppModule.default || AppModule;
    const appElement = browserRouterElement.props.children;
    expect(appElement.type).toBe(AppComponent);
  });

  test('edge case: getElementById is called with "root"', () => {
    jest.isolateModules(() => {
      require('./main');
    });

    expect(document.getElementById).toHaveBeenCalledWith('root');
  });

  test('error path: throws when root element is null', () => {
    document.getElementById = jest.fn(() => null);

    // createRoot will receive null cast as HTMLElement, which should cause an error
    mockCreateRoot.mockImplementationOnce(() => {
      throw new Error('Target container is not a DOM element.');
    });

    expect(() => {
      jest.isolateModules(() => {
        require('./main');
      });
    }).toThrow('Target container is not a DOM element.');
  });
});