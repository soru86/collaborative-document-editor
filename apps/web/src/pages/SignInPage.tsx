/**
 * Sign-in screen. Seeded accounts and the shared password are printed here
 * so a reviewer can enter as Ava, Ben, or Casey in one tap.
 */

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { BookOpen, LogIn, UserRound } from "lucide-react";
import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";

import { ApiError, login } from "../api/client";
import { loginSchema } from "../api/schemas";

const DEMO_PASSWORD = "FolioDemo123";
const ACCOUNTS = [
  { email: "ava@ajaia.test", name: "Ava", purpose: "Owner in the demo" },
  { email: "ben@ajaia.test", name: "Ben", purpose: "Person Ava shares with" },
  { email: "casey@ajaia.test", name: "Casey", purpose: "No access" },
] as const;

export function SignInPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState(DEMO_PASSWORD);
  const [formError, setFormError] = useState("");

  const mutation = useMutation({
    mutationFn: () => login(email, password),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["me"] });
      navigate("/");
    },
    onError: (error: unknown) => {
      setFormError(error instanceof ApiError ? error.message : "Could not sign in.");
    },
  });

  function submit(event: FormEvent) {
    event.preventDefault();
    const parsed = loginSchema.safeParse({ email, password });
    if (!parsed.success) {
      setFormError(parsed.error.issues[0]?.message ?? "Check the form.");
      return;
    }
    setFormError("");
    mutation.mutate();
  }

  async function signInAs(accountEmail: string) {
    setEmail(accountEmail);
    setPassword(DEMO_PASSWORD);
    setFormError("");
    try {
      await login(accountEmail, DEMO_PASSWORD);
      await queryClient.invalidateQueries({ queryKey: ["me"] });
      navigate("/");
    } catch (error) {
      setFormError(error instanceof ApiError ? error.message : "Could not sign in.");
    }
  }

  return (
    <main className="signin-page">
      <section className="signin-brand">
        <div>
          <h1>
            <BookOpen aria-hidden="true" />
            Folio
          </h1>
          <p>Write together, leave comments, and restore an earlier draft.</p>
        </div>
        <p>Internal editor for shared notes.</p>
      </section>
      <section className="signin-main">
        <div className="signin-card">
          <div>
            <h2>Sign in</h2>
            <p className="muted">Shared password for every demo account: {DEMO_PASSWORD}</p>
          </div>
          <div className="demo-grid">
            {ACCOUNTS.map((account) => (
              <button
                key={account.email}
                type="button"
                onClick={() => void signInAs(account.email)}
              >
                <span className="demo-account">
                  <UserRound aria-hidden="true" />
                  Continue as {account.name}
                </span>
                <span>{account.purpose}</span>
              </button>
            ))}
          </div>
          <form onSubmit={submit}>
            <label>
              Email
              <input value={email} onChange={(event) => setEmail(event.target.value)} />
            </label>
            <label>
              Password
              <input
                type="password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
              />
            </label>
            {formError ? <p className="field-error">{formError}</p> : null}
            <button type="submit" disabled={mutation.isPending}>
              <LogIn aria-hidden="true" />
              Sign in
            </button>
          </form>
        </div>
      </section>
    </main>
  );
}
