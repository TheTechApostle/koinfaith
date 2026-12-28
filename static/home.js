// KOIN home page: today's devotional, and tidy empty side panels
(() => {
  const $ = s => document.querySelector(s);

  const hideEmpty = () => [["#ppl", "No suggestions yet"], ["#trend", "to start a topic"]].forEach(([s, text]) => { const el = $(s); if (el) el.closest(".card").classList.toggle("d-none", !el.textContent.trim() || el.textContent.includes(text)); });
  new MutationObserver(hideEmpty).observe($("#rightcol"), {childList: true, subtree: true}); hideEmpty();

  let loaded = false;
  async function devotional() {
    if (loaded || !document.body.classList.contains("authed")) return;
    loaded = true;
    try {
      const r = await fetch("/api/spiritual/devotional"); if (!r.ok) throw 0;
      const d = (await r.json()).devotional;
      $("#rightcol .disc-head").insertAdjacentHTML("afterend", `<div class="card p-3 mb-3" id="dcard"><b>Today’s devotional</b><div class="dtitle"></div><div class="small text-muted dref"></div><a class="btn btn-sm mt-3" href="#/growth">Read devotional</a></div>`);
      $("#dcard .dtitle").textContent = d.title; $("#dcard .dref").textContent = d.scripture_reference || d.ref || "";
    } catch (_) { loaded = false; }
  }
  new MutationObserver(devotional).observe(document.body, {attributes: true, attributeFilter: ["class"]}); devotional();
})();
