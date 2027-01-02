// Occasional "people you may know" strip on Home, and a side-by-side chat layout
(() => {
  const EVERY = 2 * 864e5; // show at most once every two days
  const feed = document.getElementById("feed"), chats = document.getElementById("v-messages");
  const make = (tag, cls, text, to) => { const n = document.createElement(tag); n.className = cls; if (text) n.textContent = text; to?.append(n); return n; };
  let strip = null, busy = false, position = 1 + Math.floor(Math.random() * 3);

  const place = () => { if (strip && feed && !feed.contains(strip)) feed.insertBefore(strip, feed.children[position] || null); };
  async function offer() {
    const home = ["", "#/", "#/feed"].includes(location.hash);
    if (!home || busy || strip || !window.me?.id && !document.body.classList.contains("authed") || !feed?.children.length) return;
    let key, last = 0;
    try { key = "koinsuggest:" + (typeof me === "object" ? me.id : ""); last = +localStorage.getItem(key) || 0; } catch (_) {}
    if (Date.now() - last < EVERY) return;
    busy = true;
    try {
      const d = await api("friends");
      const people = [...(d.incoming || []).map(p => [p, true]), ...(d.suggestions || []).map(p => [p, false])].slice(0, 10);
      if (!people.length) return;
      strip = make("section", "card p-3 mb-3 fstrip");
      const head = make("div", "d-flex justify-content-between align-items-center mb-2", "", strip);
      make("b", "", "People you may know", head);
      const close = make("button", "btn-close", "", head); close.type = "button"; close.setAttribute("aria-label", "Hide suggestions");
      close.onclick = () => strip.remove() || (strip = document.createElement("span"));
      const row = make("div", "fslide", "", strip);
      for (const [p, asked] of people) {
        const c = make("div", "fcard", "", row);
        c.insertAdjacentHTML("beforeend", av(p.name, 64, p.photo));
        const a = make("a", "fname", p.name, c); a.href = "#/profile/" + p.id;
        make("small", "text-muted", asked ? "Sent you a request" : "Suggested for you", c);
        const act = (label, cls, path, after) => { const b = make("button", "btn btn-sm w-100 " + cls, label, c); b.type = "button"; b.onclick = async () => {
          c.querySelectorAll("button").forEach(x => x.disabled = true);
          try { if (path) await api(path, "POST"); after ? b.textContent = after : c.remove(); if (!row.children.length) strip.classList.add("d-none"); }
          catch (e) { c.querySelectorAll("button").forEach(x => x.disabled = false); alert(e.message); }
        }; };
        if (asked) { act("Accept", "btn-mcw", `friends/${p.id}/accept`, "Friends ✓"); act("Decline", "btn-light", `friends/${p.id}/decline`); }
        else { act("Add friend", "btn-mcw", `friends/${p.id}`, "Request sent"); act("Not now", "btn-light"); }
      }
      place();
      try { localStorage.setItem(key, Date.now()); } catch (_) {}
    } catch (_) {} finally { busy = false; }
  }
  if (feed) new MutationObserver(() => { place(); offer(); }).observe(feed, {childList: true});

  // chat: when a person is chosen, the list folds to the side and the conversation sits next to it
  const layout = () => {
    if (!chats) return;
    const open = /^#\/messages\/\d+/.test(location.hash), row = chats.querySelector(".row");
    chats.classList.toggle("chatopen", open && !!row);
    const thread = chats.querySelector("#thread");
    if (open && thread && !chats.querySelector(".chatback")) { const a = make("a", "chatback", "← All chats"); a.href = "#/messages"; row.before(a); }
    if (!open) chats.querySelector(".chatback")?.remove();
  };
  if (chats) new MutationObserver(layout).observe(chats, {childList: true});
  addEventListener("hashchange", layout); layout(); offer();
})();

// long posts get "See more"; highlighted posts get a gold frame
(() => {
  let ids = new Set(), timer, loaded = 0;
  const paint = async () => {
    if (document.body.classList.contains("authed") && Date.now() - loaded > 20000) {
      loaded = Date.now();
      try { ids = new Set(await (await fetch("/api/highlights")).json()); } catch (_) {}
    }
    document.querySelectorAll("[data-post-card]").forEach(c => c.classList.toggle("phigh", ids.has(+c.dataset.postCard)));
    document.querySelectorAll(".pwrap.clampable:not([data-seen])").forEach(w => {
      if (!w.offsetParent) return;
      w.dataset.seen = 1;
      if (w.scrollHeight <= 380) return;
      w.classList.add("clamped");
      const b = document.createElement("button");
      b.type = "button"; b.className = "btn btn-link p-0 fw-bold seemore"; b.textContent = "See more";
      b.onclick = () => { const shut = w.classList.toggle("clamped"); b.textContent = shut ? "See more" : "See less"; };
      w.after(b);
    });
  };
  const later = () => { clearTimeout(timer); timer = setTimeout(paint, 150); };
  new MutationObserver(later).observe(document.body, {childList: true, subtree: true});
  later();
})();
