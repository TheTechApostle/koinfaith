// Gentle generated background music and answer sounds (no audio files needed)
(() => {
  let on = true, ctx, master, loop, step = 0;
  try { on = localStorage.getItem("koinsound") !== "off"; } catch (_) {}
  const tone = (freq, length, volume, delay = 0, type = "sine") => {
    const t = ctx.currentTime + delay, o = ctx.createOscillator(), a = ctx.createGain();
    o.type = type; o.frequency.value = freq;
    a.gain.setValueAtTime(0, t); a.gain.linearRampToValueAtTime(volume, t + Math.min(.6, length / 3)); a.gain.exponentialRampToValueAtTime(.0001, t + length);
    o.connect(a).connect(master); o.start(t); o.stop(t + length);
  };
  const CHORDS = [[261.6, 329.6, 392], [220, 261.6, 329.6], [174.6, 220, 261.6], [196, 246.9, 293.7]];
  const bar = () => { const c = CHORDS[step++ % 4]; c.forEach(f => tone(f / 2, 4.4, .035)); [0, 1, 2, 1].forEach((n, i) => tone(c[n] * 2, 1.4, .018, i, "triangle")); };
  const music = () => {
    clearInterval(loop); loop = null;
    if (!ctx) return;
    if (!on || document.hidden) return void ctx.suspend();
    ctx.resume(); bar(); loop = setInterval(bar, 4000);
  };
  const start = () => {
    if (ctx) return;
    const AC = window.AudioContext || window.webkitAudioContext; if (!AC) return;
    ctx = new AC(); master = ctx.createGain(); master.connect(ctx.destination); music();
  };
  const toggle = document.createElement("button");
  toggle.id = "sound"; toggle.type = "button";
  const label = () => { toggle.textContent = on ? "🔊 Sound on" : "🔇 Sound off"; toggle.setAttribute("aria-pressed", on); };
  toggle.onclick = () => { on = !on; try { localStorage.setItem("koinsound", on ? "on" : "off"); } catch (_) {} label(); if (ctx) music(); else start(); };
  label(); document.body.append(toggle);
  document.addEventListener("pointerdown", e => { if (e.target !== toggle) start(); });
  document.addEventListener("visibilitychange", music);
  let last = 0;
  new MutationObserver(list => {
    const hit = list.map(m => m.target).find(x => x.tagName === "BUTTON" && /\b(ok|no)\b/.test(x.className));
    if (!hit || !ctx || !on || Date.now() - last < 250) return;
    last = Date.now();
    if (/\bok\b/.test(hit.className)) { tone(660, .25, .12); tone(880, .4, .12, .12); } else tone(160, .35, .15, 0, "square");
  }).observe(document.body, {subtree: true, attributes: true, attributeFilter: ["class"]});
})();
