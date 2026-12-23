<!-- PinPad.svelte: PinVeil in Svelte (an action, no compiler plugin). npm install @kalpalabs/pinveil -->
<script>
  import { onMount } from "svelte";
  import { pinveil } from "@kalpalabs/pinveil/svelte";
  let s = null, status = "";
  const post = (url, body) => fetch(url, { method: "POST", credentials: "same-origin", headers: { "content-type": "application/json" }, body: JSON.stringify(body || {}) }).then((r) => r.json());
  const refresh = () => post("/api/pinveil/session");
  onMount(async () => { s = await refresh(); });
  async function onDone({ session }) {
    // never trust this event alone: your server asks PinVeil
    const r = await post("/api/pinveil/result", { session });
    status = r.ok ? "PIN accepted." : "PIN not accepted.";
  }
</script>

{#if s}<div use:pinveil={{ session: s.session, token: s.token, pairUrl: s.pairUrl, refresh, onDone }}></div>{/if}
<p role="status" aria-live="polite">{status}</p>
