<!-- PinPad.vue: PinVeil in Vue 3. npm install @kalpalabs/pinveil -->
<script setup>
import { ref, onMounted } from "vue";
import { PinVeilPad } from "@kalpalabs/pinveil/vue";

const emit = defineEmits(["verified"]);
const s = ref(null), status = ref("");
const post = (url, body) => fetch(url, { method: "POST", credentials: "same-origin", headers: { "content-type": "application/json" }, body: JSON.stringify(body || {}) }).then((r) => r.json());
const refresh = () => post("/api/pinveil/session");
onMounted(async () => { s.value = await refresh(); });
async function done({ session }) {
  // never trust this event alone: your server asks PinVeil
  const r = await post("/api/pinveil/result", { session });
  status.value = r.ok ? "PIN accepted." : "PIN not accepted.";
  if (r.ok) emit("verified");
}
</script>

<template>
  <PinVeilPad v-if="s" :session="s.session" :token="s.token" :pair-url="s.pairUrl" :refresh="refresh" @done="done" />
  <p role="status" aria-live="polite">{{ status }}</p>
</template>
