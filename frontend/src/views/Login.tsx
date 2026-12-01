import { useState, type FormEvent } from "react";
import { useApp } from "../store.tsx";
import { Field, Message, errorText } from "../ui.tsx";

export function Login() {
  const { auth, authError, login, setup } = useApp();
  const [password, setPassword] = useState("");
  const [again, setAgain] = useState("");
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const needSetup = auth?.setup_required === true;

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    if (needSetup && password !== again) { setError("Die beiden Passwörter sind nicht gleich."); return; }
    setBusy(true);
    try { if (needSetup) await setup(password, code.trim()); else await login(password); }
    catch (err) { setError(errorText(err)); }
    finally { setBusy(false); }
  };

  return (
    <div className="login">
      <h1>Peercoin Solo Pool</h1>
      {authError ? <Message tone="bad">{authError}</Message> : null}
      {!auth && !authError ? <p className="muted">Verbinde …</p> : null}
      {auth ? (
        <form onSubmit={submit} aria-label={needSetup ? "Ersteinrichtung" : "Anmeldung"}>
          {needSetup ? (
            <Message tone="info">
              Erster Start: Lege das Administrator-Passwort fest. Den Einrichtungscode findest du im Protokoll des Pool-Containers
              (Zeile „Einrichtungscode“) beziehungsweise in der Datei <code>setup-code.txt</code> im Datenordner.
            </Message>
          ) : null}
          <Field id="pw" label="Passwort" help={needSetup ? "Mindestens 10 Zeichen." : undefined}>
            <input id="pw" type="password" autoComplete={needSetup ? "new-password" : "current-password"} value={password} onChange={(e: { target: { value: string } }) => setPassword(e.target.value)} required />
          </Field>
          {needSetup ? (
            <>
              <Field id="pw2" label="Passwort wiederholen">
                <input id="pw2" type="password" autoComplete="new-password" value={again} onChange={(e: { target: { value: string } }) => setAgain(e.target.value)} required />
              </Field>
              <Field id="code" label="Einrichtungscode">
                <input id="code" type="text" autoComplete="off" value={code} onChange={(e: { target: { value: string } }) => setCode(e.target.value)} required />
              </Field>
            </>
          ) : null}
          {error ? <Message tone="bad">{error}</Message> : null}
          <button className="btn" type="submit" disabled={busy || !password}>{busy ? "Bitte warten …" : needSetup ? "Einrichten" : "Anmelden"}</button>
        </form>
      ) : null}
    </div>
  );
}
