import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { fetchMe, UserPublic } from '../api';
import { clearToken, getToken } from '../auth';

export default function Dashboard() {
  const navigate = useNavigate();
  const [user, setUser] = useState<UserPublic | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const token = getToken();
    if (!token) {
      navigate('/login', { replace: true });
      return;
    }
    fetchMe(token)
      .then(setUser)
      .catch(() => {
        clearToken();
        navigate('/login', { replace: true });
      });
  }, [navigate]);

  function handleLogout() {
    clearToken();
    navigate('/login', { replace: true });
  }

  if (error) return <p className="error">{error}</p>;
  if (!user) return <p>Loading…</p>;

  return (
    <div className="auth-card">
      <h1>Welcome, {user.username}!</h1>
      <p className="subtitle">You are logged in as {user.email}.</p>
      <button onClick={handleLogout}>Log out</button>
    </div>
  );
}
