// ---- KOIN: mobile polish (bottom sheets, search, install, keyboard, offline)
if (window.bootstrap) bootstrap.Dropdown.Default.popperConfig = c => ({...c, strategy: "fixed"});

// dim the page behind dropdown sheets
document.body.insertAdjacentHTML("beforeend", '<div id="ddback"></div>');
document.addEventListener("show.bs.dropdown", () => document.body.classList.add("dd-open"));
document.addEventListener("hidden.bs.dropdown", () => document.body.classList.remove("dd-open"));

// search icon opens a full-width search row on phones
$("#qbtn").onclick = () => { const t = $(".topbar"); t.classList.toggle("qopen"); if (t.classList.contains("qopen")) $("#q").focus(); };
document.addEventListener("click", e => { if (!e.target.closest(".topbar")) $(".topbar").classList.remove("qopen"); });
addEventListener("hashchange", () => $(".topbar").classList.remove("qopen"));

// More sheet: close it when something inside is tapped
$("#moreSheet").addEventListener("click", e => { if (e.target.closest("a.tile, button.tile")) { const o = bootstrap.Offcanvas.getInstance($("#moreSheet")); if (o) o.hide(); } });


// hide the bottom bar while the on-screen keyboard is open
if (window.visualViewport) visualViewport.addEventListener("resize", () => document.body.classList.toggle("kb", visualViewport.height < innerHeight * 0.78));

// install as an app (Android/Chrome prompt, iPhone instructions) and offline notices
let dip = null; const tile = $("#tileinstall"), standalone = matchMedia("(display-mode: standalone)").matches || navigator.standalone;
addEventListener("beforeinstallprompt", e => { e.preventDefault(); dip = e; tile.classList.remove("d-none"); });
if (/iphone|ipad|ipod/i.test(navigator.userAgent) && !standalone) tile.classList.remove("d-none");
tile.onclick = async () => { if (dip) { dip.prompt(); await dip.userChoice; dip = null; tile.classList.add("d-none"); } else note("Tap the Share button, then “Add to Home Screen”."); };
addEventListener("appinstalled", () => tile.classList.add("d-none"));
addEventListener("offline", () => note("You’re offline. Some things won’t load."));
addEventListener("online", () => note("You’re back online."));
if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});

// ---- right column as a pop-up "Discover" sheet on phones and tablets (it used to be hidden)
const discSet = on => document.body.classList.toggle("disc-open", on);
document.addEventListener("click", e => { const t = e.target.closest("[data-disc]"); if (t) discSet(t.dataset.disc === "open"); });
addEventListener("hashchange", () => discSet(false));
addEventListener("keydown", e => { if (e.key === "Escape") discSet(false); });
const rc = $("#rightcol"); if (rc) { let y0 = null; rc.addEventListener("touchstart", e => { y0 = rc.scrollTop <= 0 ? e.touches[0].clientY : null; }, {passive: true}); rc.addEventListener("touchend", e => { if (y0 !== null && e.changedTouches[0].clientY - y0 > 90) discSet(false); y0 = null; }); }
// sticky offsets follow the real top-bar height
const tbh = () => { const t = $(".topbar"); if (t) document.documentElement.style.setProperty("--tbh", t.offsetHeight + "px"); };
tbh(); addEventListener("resize", tbh); if (document.fonts && document.fonts.ready) document.fonts.ready.then(tbh);

// ---- Create sheet (the + button on phones)
document.addEventListener("click", e => {
  const t = e.target.closest("[data-create]"); if (!t) return;
  const o = bootstrap.Offcanvas.getInstance($("#createSheet")); if (o) o.hide();
  const k = t.dataset.create;
  if (k === "live") return void (location.hash = "#/live");
  if (location.hash !== "#/feed" && location.hash !== "") location.hash = "#/feed";
  if (k === "lamp") return void setTimeout(() => lampMaker(), 250);
  if (k === "photo") { $("#pimg").click(); return; }
  const b = document.querySelector(`#kinds [data-k="${k}"]`); if (b) b.click();
  setTimeout(() => { $("#ptext").focus({preventScroll: true}); $("#composer").scrollIntoView({block: "center", behavior: "smooth"}); }, 700);
});

// ---- composer: grows while typing
const cmp = $("#ptext"), cbox = $("#composer");
const cfit = () => { const has = cmp.value.trim().length > 0 || !!$("#cprev").innerHTML.trim(); cbox.classList.toggle("has", has); cmp.style.height = has ? Math.min(Math.max(cmp.scrollHeight, 96), 280) + "px" : ""; };
cmp.addEventListener("input", cfit); cmp.addEventListener("blur", () => setTimeout(cfit, 150)); $("#ppost").addEventListener("click", () => setTimeout(cfit, 900));

// ---- light / dark theme
const themeNow = () => document.documentElement.getAttribute("data-bs-theme") || "light";
const themeSync = () => { const d = themeNow() === "dark"; document.querySelectorAll("[data-theme-toggle]").forEach(b => { const i = b.querySelector("i"), s = b.querySelector("span"); if (i) i.className = "fa-solid " + (d ? "fa-sun" : "fa-moon") + (i.className.includes("me-2") ? " me-2" : ""); if (s) s.textContent = d ? "Light mode" : "Dark mode"; }); const m = document.querySelector('meta[name="theme-color"]'); if (m) m.content = d ? "#18191a" : "#ffffff"; };
const themeSet = t => { document.documentElement.setAttribute("data-bs-theme", t); try { localStorage.setItem("koin_theme", t); } catch (_) {} themeSync(); };
document.addEventListener("click", e => { if (e.target.closest("[data-theme-toggle]")) themeSet(themeNow() === "dark" ? "light" : "dark"); });
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", e => { try { if (!localStorage.getItem("koin_theme")) themeSet(e.matches ? "dark" : "light"); } catch (_) {} });
themeSync(); new MutationObserver(themeSync).observe($("#left"), {childList: true});
