<!-- Example: PinVeil in Svelte with the action (no extra compiler plugin).
     Your server creates the session (secret key stays there) and verifies the result. -->
<script>
  import { pinveil } from "@kalpalabs/pinveil/svelte";
  export let session;   // from your server: POST /sessions
  export let token;
  export let pairUrl = undefined; // veil mode only
  let status = "";

  async function onDone({ session }) {
    status = "Checking…";
    // Ask YOUR server: it calls POST /verify with the secret key. Never trust this event alone.
    const r = await fetch("/api/pinveil/result", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ session }) });
    status = (await r.json()).ok ? "Welcome back." : "PIN not accepted.";
  }
  async function refresh() {
    const r = await fetch("/api/pinveil/session", { method: "POST" });
    return r.json(); // { session, token, pairUrl? }
  }
</script>

<div use:pinveil={{ session, token, pairUrl, onDone, refresh }}></div>
<p role="status">{status}</p>
