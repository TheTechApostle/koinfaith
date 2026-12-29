// Phones: Discover, Dark mode, Install app and Log out live on your own profile page
(() => {
  const opts = [["[data-disc]", "fa-compass", "Discover"], ["[data-theme-toggle]", "fa-moon", "Dark mode"], ["#tileinstall", "fa-mobile-screen", "Install app"], ['[data-a="logout"]', "fa-right-from-bracket", "Log out"]];
  const real = s => document.querySelector("#moreSheet " + s);
  function add() {
    const edit = document.getElementById("editp");
    if (!edit || document.getElementById("myopts")) return;
    const box = document.createElement("div");
    box.id = "myopts"; box.className = "d-md-none";
    for (const [sel, icon, label] of opts) {
      const target = real(sel);
      if (!target || (sel === "#tileinstall" && target.classList.contains("d-none"))) continue;
      const b = document.createElement("button");
      b.type = "button"; b.className = "btn btn-light btn-sm" + (label === "Log out" ? " text-danger" : "");
      const dark = document.documentElement.getAttribute("data-bs-theme") === "dark";
      const text = label === "Dark mode" && dark ? "Light mode" : label;
      b.innerHTML = `<i class="fa-solid ${icon} me-1"></i><span>${text}</span>`;
      b.onclick = e => {
        e.stopPropagation(); target.click();
        if (label === "Dark mode") b.querySelector("span").textContent = document.documentElement.getAttribute("data-bs-theme") === "dark" ? "Light mode" : "Dark mode";
      };
      box.append(b);
    }
    edit.parentElement.append(box);
  }
  new MutationObserver(add).observe(document.body, {childList: true, subtree: true});
  add();
})();
