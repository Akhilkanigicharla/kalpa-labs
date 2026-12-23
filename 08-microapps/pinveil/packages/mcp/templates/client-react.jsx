// PinPad.jsx: PinVeil in React. npm install @kalpalabs/pinveil
import { useEffect, useState } from "react";
import { PinVeilPad } from "@kalpalabs/pinveil/react";

const post = (url, body) => fetch(url, { method: "POST", credentials: "same-origin", headers: { "content-type": "application/json" }, body: JSON.stringify(body || {}) }).then((r) => r.json());

export default function PinPad({ onVerified }) {
  const [s, setS] = useState(null);
  const [status, setStatus] = useState("");
  useEffect(() => { post("/api/pinveil/session").then(setS); }, []);
  if (!s) return <p role="status">Loading…</p>;
  return (
    <>
      <PinVeilPad session={s.session} token={s.token} pairUrl={s.pairUrl}
        refresh={() => post("/api/pinveil/session")}
        onDone={async ({ session }) => {
          // never trust this event alone: your server asks PinVeil
          const r = await post("/api/pinveil/result", { session });
          setStatus(r.ok ? "PIN accepted." : "PIN not accepted.");
          if (r.ok && onVerified) onVerified();
        }} />
      <p role="status" aria-live="polite">{status}</p>
    </>
  );
}
