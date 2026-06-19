import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import Login from './Login';
import { login, register } from '../api';
import { saveToken } from '../auth';

jest.mock('../api');
jest.mock('../auth');
jest.mock('react-router-dom', () => ({
  ...jest.requireActual('react-router-dom'),
  useNavigate: () => mockNavigate,
}));

const mockNavigate = jest.fn();
const mockLogin = login as jest.MockedFunction<typeof login>;
const mockRegister = register as jest.MockedFunction<typeof register>;
const mockSaveToken = saveToken as jest.MockedFunction<typeof saveToken>;

function renderLogin() {
  return render(
    <MemoryRouter>
      <Login />
    </MemoryRouter>
  );
}

beforeEach(() => {
  jest.clearAllMocks();
});

describe('Login page', () => {
  it('happy path: logs in successfully and navigates to dashboard', async () => {
    mockLogin.mockResolvedValueOnce({ access_token: 'test-token-123' });

    renderLogin();

    await userEvent.type(screen.getByLabelText(/username/i), 'johndoe');
    await userEvent.type(screen.getByLabelText(/password/i), 'secretpass');
    fireEvent.submit(screen.getByRole('button', { name: /log in/i }));

    await waitFor(() => {
      expect(mockLogin).toHaveBeenCalledWith('johndoe', 'secretpass');
      expect(mockSaveToken).toHaveBeenCalledWith('test-token-123');
      expect(mockNavigate).toHaveBeenCalledWith('/dashboard', { replace: true });
    });
  });

  it('happy path: registers and then logs in, navigates to dashboard', async () => {
    mockRegister.mockResolvedValueOnce(undefined);
    mockLogin.mockResolvedValueOnce({ access_token: 'new-user-token' });

    renderLogin();

    // Switch to register mode
    fireEvent.click(screen.getByRole('button', { name: /need an account\? register/i }));

    expect(screen.getByText('Create your account')).toBeInTheDocument();

    await userEvent.type(screen.getByLabelText(/username/i), 'newuser');
    await userEvent.type(screen.getByLabelText(/email/i), 'newuser@gym.com');
    await userEvent.type(screen.getByLabelText(/password/i), 'password123');
    fireEvent.submit(screen.getByRole('button', { name: /register/i }));

    await waitFor(() => {
      expect(mockRegister).toHaveBeenCalledWith('newuser', 'newuser@gym.com', 'password123');
      expect(mockLogin).toHaveBeenCalledWith('newuser', 'password123');
      expect(mockSaveToken).toHaveBeenCalledWith('new-user-token');
      expect(mockNavigate).toHaveBeenCalledWith('/dashboard', { replace: true });
    });
  });

  it('error path: shows error message when login fails', async () => {
    mockLogin.mockRejectedValueOnce(new Error('Invalid credentials'));

    renderLogin();

    await userEvent.type(screen.getByLabelText(/username/i), 'baduser');
    await userEvent.type(screen.getByLabelText(/password/i), 'wrongpass');
    fireEvent.submit(screen.getByRole('button', { name: /log in/i }));

    await waitFor(() => {
      expect(screen.getByText('Invalid credentials')).toBeInTheDocument();
    });

    expect(mockNavigate).not.toHaveBeenCalled();
    expect(mockSaveToken).not.toHaveBeenCalled();
  });

  it('error path: shows generic error when non-Error is thrown during registration', async () => {
    mockRegister.mockRejectedValueOnce('network error');

    renderLogin();

    fireEvent.click(screen.getByRole('button', { name: /need an account\? register/i }));

    await userEvent.type(screen.getByLabelText(/username/i), 'someuser');
    await userEvent.type(screen.getByLabelText(/email/i), 'someuser@gym.com');
    await userEvent.type(screen.getByLabelText(/password/i), 'pass1234');
    fireEvent.submit(screen.getByRole('button', { name: /register/i }));

    await waitFor(() => {
      expect(screen.getByText('Something went wrong')).toBeInTheDocument();
    });

    expect(mockNavigate).not.toHaveBeenCalled();
  });

  it('edge case: toggling mode switches UI text and clears error', async () => {
    mockLogin.mockRejectedValueOnce(new Error('Bad login'));

    renderLogin();

    // Trigger an error first
    await userEvent.type(screen.getByLabelText(/username/i), 'user');
    await userEvent.type(screen.getByLabelText(/password/i), 'pass1234');
    fireEvent.submit(screen.getByRole('button', { name: /log in/i }));

    await waitFor(() => {
      expect(screen.getByText('Bad login')).toBeInTheDocument();
    });

    // Switch to register — error should be cleared
    fireEvent.click(screen.getByRole('button', { name: /need an account\? register/i }));

    expect(screen.queryByText('Bad login')).not.toBeInTheDocument();
    expect(screen.getByText('Create your account')).toBeInTheDocument();
    expect(screen.getByLabelText(/email/i)).toBeInTheDocument();

    // Switch back to login
    fireEvent.click(screen.getByRole('button', { name: /have an account\? log in/i }));

    expect(screen.getByText('Sign in to your account')).toBeInTheDocument();
    expect(screen.queryByLabelText(/email/i)).not.toBeInTheDocument();
  });

  it('edge case: button is disabled and shows loading text while submitting', async () => {
    let resolveLogin: (value: { access_token: string }) => void;
    mockLogin.mockImplementationOnce(
      () =>
        new Promise((resolve) => {
          resolveLogin = resolve;
        })
    );

    renderLogin();

    await userEvent.type(screen.getByLabelText(/username/i), 'testuser');
    await userEvent.type(screen.getByLabelText(/password/i), 'testpass1');
    fireEvent.submit(screen.getByRole('button', { name: /log in/i }));

    await waitFor(() => {
      expect(screen.getByRole('button', { name: /please wait/i })).toBeDisabled();
    });

    // Resolve login to complete the flow
    resolveLogin!({ access_token: 'tok' });

    await waitFor(() => {
      expect(mockNavigate).toHaveBeenCalledWith('/dashboard', { replace: true });
    });
  });
});