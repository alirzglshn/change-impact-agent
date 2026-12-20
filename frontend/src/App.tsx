import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { Link, Navigate, Route, Routes, useNavigate } from "react-router-dom";
import { api, message, RequestError } from "./api";
import type { User } from "./api";
import { Jobs } from "./Jobs";

function CredentialsForm({
  register,
  onLogin,
}: {
  register: boolean;
  onLogin: (user: User) => void;
}) {
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState("");
  const navigate = useNavigate();

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    const username = String(values.get("username"));
    const password = String(values.get("password"));
    setBusy(true);
    setFailure("");
    try {
      if (register) {
        await api.register(username, password);
      }
      await api.login(username, password);
      onLogin(await api.me());
      navigate("/jobs", { replace: true });
    } catch (error) {
      setFailure(message(error));
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="auth-layout">
      <section className="auth-panel" aria-labelledby="auth-title">
        <h1 id="auth-title">{register ? "Create an account" : "Sign in"}</h1>
        <form onSubmit={submit}>
          <label>
            Username
            <input
              name="username"
              autoComplete="username"
              required
              minLength={3}
              maxLength={64}
            />
          </label>
          <label>
            Password
            <input
              name="password"
              type="password"
              autoComplete={register ? "new-password" : "current-password"}
              required
              minLength={register ? 12 : 1}
              maxLength={128}
            />
          </label>
          {register && <p className="hint">Use at least 12 characters.</p>}
          {failure && (
            <p className="error" role="alert">
              {failure}
            </p>
          )}
          <button type="submit" disabled={busy}>
            {busy ? "Working…" : register ? "Create account" : "Sign in"}
          </button>
        </form>
        <p className="auth-link">
          <Link to={register ? "/sign-in" : "/register"}>
            {register ? "Sign in to an existing account" : "Create an account"}
          </Link>
        </p>
      </section>
    </main>
  );
}

export function App() {
  const [user, setUser] = useState<User | null | undefined>(undefined);
  const [failure, setFailure] = useState("");
  const [check, setCheck] = useState(0);

  useEffect(() => {
    let current = true;
    api
      .me()
      .then((active) => {
        if (current) setUser(active);
      })
      .catch((error: unknown) => {
        if (!current) return;
        if (error instanceof RequestError && error.status === 401)
          setUser(null);
        else setFailure(message(error));
      });
    return () => {
      current = false;
    };
  }, [check]);

  async function logout() {
    setFailure("");
    try {
      await api.logout();
      setUser(null);
    } catch (error) {
      setFailure(message(error));
    }
  }

  return (
    <>
      <header className="header">
        <Link className="brand" to={user ? "/jobs" : "/sign-in"}>
          Change Impact Tribunal
        </Link>
        {user && (
          <nav aria-label="Main navigation">
            <Link to="/jobs">Jobs</Link>
            <span>{user.username}</span>
            <button
              type="button"
              className="secondary small"
              onClick={() => void logout()}
            >
              Sign out
            </button>
          </nav>
        )}
      </header>
      {failure && (
        <div className="page-error" role="alert">
          {failure}
          {user === undefined && (
            <button
              className="secondary small"
              type="button"
              onClick={() => {
                setFailure("");
                setCheck(check + 1);
              }}
            >
              Retry
            </button>
          )}
        </div>
      )}
      {user === undefined ? (
        !failure && (
          <main className="loading" role="status">
            Checking session…
          </main>
        )
      ) : (
        <Routes>
          <Route
            path="/sign-in"
            element={
              user ? (
                <Navigate to="/jobs" replace />
              ) : (
                <CredentialsForm
                  key="login"
                  register={false}
                  onLogin={setUser}
                />
              )
            }
          />
          <Route
            path="/register"
            element={
              user ? (
                <Navigate to="/jobs" replace />
              ) : (
                <CredentialsForm key="register" register onLogin={setUser} />
              )
            }
          />
          <Route
            path="/jobs/:id?"
            element={
              user ? (
                <Jobs user={user} onSessionExpired={() => setUser(null)} />
              ) : (
                <Navigate to="/sign-in" replace />
              )
            }
          />
          <Route
            path="*"
            element={<Navigate to={user ? "/jobs" : "/sign-in"} replace />}
          />
        </Routes>
      )}
    </>
  );
}
