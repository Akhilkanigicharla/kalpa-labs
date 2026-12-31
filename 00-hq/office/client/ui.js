// Buttons in the bar at the top of both pages: sign out of this device, or of every device.
document.addEventListener("click", async e => {
  const b = e.target.closest("[data-signout]"); if (!b) return;
  if (b.dataset.sure !== "1") { b.dataset.sure = "1"; b.textContent = "Tap again to sign out"; setTimeout(() => { b.dataset.sure = ""; b.textContent = "Sign out"; }, 4000); return; }
  b.disabled = true; await fetch("/signout", { method: "POST", headers: { "content-type": "application/json" }, body: '{"all":true}' }); location.replace("/");
});
