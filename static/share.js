// Share sends a link that opens that exact post
(() => {
  const POST = /^#\/post\/\d+$/;
  function panel(title, text, url) {
    document.getElementById("sharebox")?.remove();
    const box = document.createElement("div"); box.id = "sharebox"; box.setAttribute("role", "dialog"); box.setAttribute("aria-label", title);
    const card = document.createElement("div"); box.append(card);
    const h = document.createElement("b"); h.textContent = title; card.append(h);
    const all = encodeURIComponent(text + "\n" + url), link = encodeURIComponent(url);
    for (const [label, href] of [["WhatsApp", "https://wa.me/?text=" + all], ["Facebook", "https://www.facebook.com/sharer/sharer.php?u=" + link], ["Telegram", `https://t.me/share/url?url=${link}&text=${encodeURIComponent(text)}`]]) {
      const a = document.createElement("a"); a.href = href; a.target = "_blank"; a.rel = "noopener"; a.className = "btn btn-light w-100"; a.textContent = label; card.append(a);
    }
    const input = document.createElement("input"); input.className = "form-control"; input.readOnly = true; input.value = url; card.append(input);
    const copy = document.createElement("button"); copy.type = "button"; copy.className = "btn btn-mcw w-100"; copy.textContent = "Copy link";
    copy.onclick = async () => { input.select(); try { await navigator.clipboard.writeText(url); } catch (_) { document.execCommand("copy"); } copy.textContent = "Link copied ✓"; };
    const close = document.createElement("button"); close.type = "button"; close.className = "btn btn-link w-100"; close.textContent = "Close"; close.onclick = () => box.remove();
    card.append(copy, close);
    box.onclick = e => { if (e.target === box) box.remove(); };
    document.body.append(box);
  }
  // runs before the older copy-only handler and replaces it
  window.addEventListener("click", e => {
    const b = e.target.closest?.('[data-a="share"][data-id]');
    if (!b) return;
    e.preventDefault(); e.stopImmediatePropagation();
    const url = `${location.origin}/#/post/${b.dataset.id}`;
    let text = (b.dataset.txt || "").replace("[[KOIN_DEVOTIONAL]]", "").trim();
    if (text.length > 120) text = text.slice(0, 120).trimEnd() + "…";
    if (navigator.share) navigator.share({title: "KOIN post", text, url}).catch(err => { if (err.name !== "AbortError") panel("Share this post", text, url); });
    else panel("Share this post", text, url);
  }, true);
  // someone who opens a shared link while signed out reaches the post after logging in
  const remember = () => { try { if (POST.test(location.hash)) sessionStorage.setItem("koinpost", location.hash); } catch (_) {} };
  const resume = () => {
    if (!document.body.classList.contains("authed")) return;
    try { const h = sessionStorage.getItem("koinpost"); sessionStorage.removeItem("koinpost"); if (h && location.hash !== h) location.hash = h; } catch (_) {}
  };
  remember();
  new MutationObserver(resume).observe(document.body, {attributes: true, attributeFilter: ["class"]});
})();
