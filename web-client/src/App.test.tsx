import React from 'react';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import App from './App';
import * as auth from './auth';

// Mock child pages to isolate routing logic
jest.mock('./pages/Login', () => () => <div data-testid="login-page">Login Page</div>);
jest.mock('./pages/Dashboard', () => () => <div data-testid="dashboard-page">Dashboard Page</div>);
jest.mock('./auth', () => ({
  isAuthenticated: jest.fn(),
}));

const mockedIsAuthenticated = auth.isAuthenticated as jest.Mock;

describe('App routing', () => {
  afterEach(() => {
    jest.clearAllMocks();
  });

  it('renders the Login page when navigating to /login', () => {
    mockedIsAuthenticated.mockReturnValue(false);

    render(
      <MemoryRouter initialEntries={['/login']}>
        <App />
      </MemoryRouter>
    );

    expect(screen.getByTestId('login-page')).toBeInTheDocument();
    expect(screen.queryByTestId('dashboard-page')).not.toBeInTheDocument();
  });

  it('renders the Dashboard page when authenticated and navigating to /dashboard', () => {
    mockedIsAuthenticated.mockReturnValue(true);

    render(
      <MemoryRouter initialEntries={['/dashboard']}>
        <App />
      </MemoryRouter>
    );

    expect(screen.getByTestId('dashboard-page')).toBeInTheDocument();
    expect(screen.queryByTestId('login-page')).not.toBeInTheDocument();
  });

  it('redirects unauthenticated users from /dashboard to /login', () => {
    mockedIsAuthenticated.mockReturnValue(false);

    render(
      <MemoryRouter initialEntries={['/dashboard']}>
        <App />
      </MemoryRouter>
    );

    expect(screen.getByTestId('login-page')).toBeInTheDocument();
    expect(screen.queryByTestId('dashboard-page')).not.toBeInTheDocument();
  });

  it('redirects unknown routes to /login', () => {
    mockedIsAuthenticated.mockReturnValue(false);

    render(
      <MemoryRouter initialEntries={['/some/unknown/path']}>
        <App />
      </MemoryRouter>
    );

    expect(screen.getByTestId('login-page')).toBeInTheDocument();
    expect(screen.queryByTestId('dashboard-page')).not.toBeInTheDocument();
  });

  it('does not redirect authenticated users away from /dashboard', () => {
    mockedIsAuthenticated.mockReturnValue(true);

    render(
      <MemoryRouter initialEntries={['/dashboard']}>
        <App />
      </MemoryRouter>
    );

    expect(screen.getByTestId('dashboard-page')).toBeInTheDocument();
    expect(screen.queryByTestId('login-page')).not.toBeInTheDocument();
  });
});