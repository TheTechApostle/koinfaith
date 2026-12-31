// Suggest members while typing an @handle for a prayer partner
(() => {
  let timer;
  document.addEventListener("input", e => {
    const box = e.target;
    if (!box.matches('#sp-pform input[name="handle"]')) return;
    let list = document.getElementById("handlelist");
    if (!list) { list = document.createElement("div"); list.id = "handlelist"; list.className = "list-group mt-2"; box.form.after(list); box.autocomplete = "off"; }
    clearTimeout(timer);
    timer = setTimeout(async () => {
      const q = box.value.trim(), found = await (await fetch("/api/handles?q=" + encodeURIComponent(q))).json();
      if (box.value.trim() !== q) return;
      list.textContent = q.replace("@", "") && !found.length ? "No member found." : "";
      for (const u of found) {
        const b = document.createElement("button");
        b.type = "button"; b.className = "list-group-item list-group-item-action"; b.textContent = `${u.name} · @${u.handle}`;
        b.onclick = () => { box.value = "@" + u.handle; list.textContent = ""; };
        list.append(b);
      }
    }, 250);
  });
})();
