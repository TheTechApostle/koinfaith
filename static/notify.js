// "Turn on notifications" button, and the forgot-password link
(() => {
  const pass = document.getElementById("lp");
  if (pass) pass.closest(".fld").insertAdjacentHTML("afterend", '<div class="d-flex justify-content-between align-items-center small mb-2"><label class="d-flex align-items-center gap-2 mb-0"><input type="checkbox" id="remember" checked> Remember me</label><a href="/forgot">Forgot password?</a></div>');
  if (!("serviceWorker" in navigator && "PushManager" in window)) return;
  const send = (path, body) => fetch("/api/push/" + path, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)});
  const save = async () => {
    const {key} = await (await fetch("/api/push/key")).json(); if (!key) throw new Error("Notifications are not set up on the server yet.");
    const reg = await navigator.serviceWorker.ready;
    const raw = Uint8Array.from(atob(key.replace(/-/g, "+").replace(/_/g, "/")), c => c.charCodeAt(0));
    const sub = await reg.pushManager.getSubscription() || await reg.pushManager.subscribe({userVisibleOnly: true, applicationServerKey: raw});
    if (!(await send("subscribe", sub)).ok) throw new Error("Could not turn on notifications.");
  };
  const btn = document.createElement("button");
  btn.id = "pushbtn"; btn.type = "button"; btn.hidden = true; btn.textContent = "🔔 Turn on notifications";
  document.body.append(btn);
  btn.onclick = async () => {
    try { if (await Notification.requestPermission() === "granted") await save(); btn.hidden = true; }
    catch (e) { alert(e.message); }
  };
  let done = false;
  const check = () => {
    const on = document.body.classList.contains("authed");
    btn.hidden = !on || Notification.permission !== "default";
    if (on && !done && Notification.permission === "granted") { done = true; save().catch(() => { done = false; }); }
    if (!on) done = false;
  };
  new MutationObserver(check).observe(document.body, {attributes: true, attributeFilter: ["class"]}); check();
  document.addEventListener("click", e => {
    if (e.target.closest('[data-a="logout"]')) navigator.serviceWorker.ready.then(r => r.pushManager.getSubscription()).then(s => s && s.unsubscribe());
  }, true);
})();
