"use client";
import {
  createContext,
  useContext,
  useState,
  useEffect,
  useRef,
  ReactNode,
} from "react";
type Identity = { id: string; tenant: string; username: string; role: string };
type Member = Identity & { active: boolean };
const Session = createContext<Identity | null>(null);
export function useIdentity() {
  return useContext(Session)!;
}
export const roles = ["viewer", "engineer", "admin"];
async function send(path: string, method = "GET", body?: object) {
  const res = await fetch("/api/" + path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    cache: "no-store",
  });
  if (res.status === 401 && path !== "auth/login" && path !== "auth/me")
    location.reload();
  const data = await res.json();
  if (!res.ok) throw Error(data.detail || "Request failed");
  return data;
}
export default function Gate({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<Identity | null>();
  const [error, setError] = useState("");
  useEffect(() => {
    send("auth/me")
      .then(setUser)
      .catch((e) => {
        setUser(null);
        if (e.message !== "Sign in required")
          setError("Session unavailable. Try signing in again.");
      });
  }, []);
  if (user === undefined) return <p className="p-10">Checking session…</p>;
  if (user) return <Session.Provider value={user}>{children}</Session.Provider>;
  return (
    <div className="grid min-h-dvh place-items-center bg-[#eff5f0] p-5">
      <form
        className="identity"
        onSubmit={async (e) => {
          e.preventDefault();
          const form = Object.fromEntries(new FormData(e.currentTarget));
          try {
            await send("auth/login", "POST", form);
            setUser(await send("auth/me"));
          } catch (err) {
            setError((err as Error).message);
          }
        }}
      >
        <b>EnterpriseRAG</b>
        <h1>Sign in to your workspace</h1>
        <label>
          Workspace
          <input name="tenant" defaultValue="local" required />
        </label>
        <label>
          Username
          <input name="username" autoComplete="username" required />
        </label>
        <label>
          Password
          <input
            name="password"
            type="password"
            autoComplete="current-password"
            minLength={12}
            required
          />
        </label>
        {error && <p role="alert">{error}</p>}
        <button className="primary">Sign in</button>
      </form>
    </div>
  );
}
export function Account() {
  const user = useIdentity(),
    dialog = useRef<HTMLDialogElement>(null);
  const [members, setMembers] = useState<Member[]>([]),
    [error, setError] = useState("");
  async function refresh(action?: () => Promise<unknown>) {
    setError("");
    try {
      await action?.();
      setMembers(await send("members"));
      return true;
    } catch (e) {
      setError((e as Error).message);
      return false;
    }
  }
  function change(m: Member, role: string, active: boolean) {
    void refresh(() => send("members/" + m.id, "PATCH", { role, active }));
  }
  return (
    <div className="text-sm break-all">
      <b>
        {user.tenant} / {user.username} · {user.role}
      </b>
      <div className="flex flex-wrap gap-3">
        {user.role !== "viewer" && <a href="/operations">Operations</a>}
        {user.role === "admin" && (
          <button
            onClick={() => {
              dialog.current?.showModal();
              void refresh();
            }}
          >
            Members
          </button>
        )}
        <button
          onClick={() =>
            send("auth/logout", "POST")
              .then(() => location.replace("/"))
              .catch(() => location.reload())
          }
        >
          Sign out
        </button>
      </div>
      <dialog
        ref={dialog}
        className="m-auto rounded-xl max-h-[90dvh] backdrop:bg-black/30"
      >
        <div className="identity">
          <button className="ml-auto" onClick={() => dialog.current?.close()}>
            Close
          </button>
          <h1>Workspace members</h1>
          {members.map((m) => (
            <div className="flex gap-3 items-center" key={m.id}>
              <span className="grow">{m.username}</span>
              <select
                aria-label={"Role for " + m.username}
                disabled={m.id === user.id}
                value={m.role}
                onChange={(e) => change(m, e.target.value, m.active)}
              >
                {roles.map((r) => (
                  <option key={r}>{r}</option>
                ))}
              </select>
              <button
                disabled={m.id === user.id}
                onClick={() => change(m, m.role, !m.active)}
              >
                {m.active ? "Disable" : "Enable"}
              </button>
            </div>
          ))}
          <form
            className="newMember"
            onSubmit={async (e) => {
              e.preventDefault();
              const f = e.currentTarget,
                data = Object.fromEntries(new FormData(f));
              if (await refresh(() => send("members", "POST", data))) f.reset();
            }}
          >
            <b>Register a member</b>
            <label>
              Username
              <input name="username" required />
            </label>
            <label>
              Password
              <input
                type="password"
                autoComplete="new-password"
                name="password"
                minLength={12}
                required
              />
            </label>
            <label>
              Role
              <select name="role">
                {roles.map((r) => (
                  <option key={r}>{r}</option>
                ))}
              </select>
            </label>
            <button className="primary">Add member</button>
          </form>
          {error && <p role="alert">{error}</p>}
        </div>
      </dialog>
    </div>
  );
}
