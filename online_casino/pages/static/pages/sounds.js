/* Casino sound effects.
 *
 * All sounds are synthesised in the browser with the Web Audio API, so there are
 * no audio files to download. Use it from any page:
 *
 *     Sfx.play('chip');
 *     Sfx.winTier(multiplier);       // picks win / bigWin / jackpot by size
 *
 * Sounds: click, chip, tick, drop, spin, reelStop, coin, thud, lose, error,
 *         win, bigWin, jackpot, card, dice, wheel
 *
 * The 🔊 button in the balance badge turns all sound on/off (remembered).
 * Browsers only allow sound after the first click on the page - that is normal.
 */
(function () {
  'use strict';

  const STORE_KEY = 'casino-sound';
  const VOLUME = 0.5;
  let ctx = null, master = null, noiseBuf = null;
  let on = true;
  try { on = localStorage.getItem(STORE_KEY) !== 'off'; } catch (e) { /* storage blocked: stay on */ }

  function audio() {
    if (!on) return null;
    if (!ctx) {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      try { ctx = new AC(); } catch (e) { return null; }
      master = ctx.createGain();
      master.gain.value = VOLUME;
      master.connect(ctx.destination);
    }
    if (ctx.state === 'suspended') ctx.resume();
    return ctx;
  }

  // The browser needs a click/key press before it lets us make sound.
  ['pointerdown', 'keydown'].forEach(ev => window.addEventListener(ev, () => audio(), { passive: true }));

  /* ---------- building blocks ---------- */
  function tone(o) {
    const c = audio(); if (!c) return;
    const t = c.currentTime + (o.when || 0), vol = o.vol === undefined ? 0.25 : o.vol;
    const osc = c.createOscillator(), g = c.createGain();
    osc.type = o.type || 'sine';
    osc.frequency.setValueAtTime(o.freq, t);
    if (o.to) osc.frequency.exponentialRampToValueAtTime(o.to, t + o.dur);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(vol, t + (o.attack || 0.005));
    g.gain.exponentialRampToValueAtTime(0.0001, t + o.dur);
    osc.connect(g); g.connect(master);
    osc.start(t); osc.stop(t + o.dur + 0.03);
  }

  function noise(o) {
    const c = audio(); if (!c) return;
    if (!noiseBuf) {
      noiseBuf = c.createBuffer(1, c.sampleRate, c.sampleRate);
      const d = noiseBuf.getChannelData(0);
      for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    }
    const t = c.currentTime + (o.when || 0);
    const src = c.createBufferSource(); src.buffer = noiseBuf; src.loop = true;
    const f = c.createBiquadFilter();
    f.type = o.filter || 'bandpass';
    f.Q.value = o.q || 1;
    f.frequency.setValueAtTime(o.freq || 2000, t);
    if (o.to) f.frequency.exponentialRampToValueAtTime(o.to, t + o.dur);
    const g = c.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(o.vol || 0.2, t + (o.attack || 0.005));
    g.gain.exponentialRampToValueAtTime(0.0001, t + o.dur);
    src.connect(f); f.connect(g); g.connect(master);
    src.start(t); src.stop(t + o.dur + 0.03);
  }

  function sparkle(count, span, vol) {
    for (let i = 0; i < count; i++) {
      tone({ freq: 1800 + Math.random() * 2400, type: 'sine', dur: 0.09, vol: vol, when: Math.random() * span });
    }
  }

  /* ---------- the sounds ---------- */
  const SOUNDS = {
    click()    { tone({ freq: 700, type: 'triangle', dur: 0.04, vol: 0.12 }); },
    chip()     { noise({ freq: 3200, q: 3, dur: 0.05, vol: 0.25 }); tone({ freq: 1800, type: 'square', dur: 0.03, vol: 0.05 }); },
    tick()     { tone({ freq: 1100 + Math.random() * 500, type: 'sine', dur: 0.035, vol: 0.1 }); },
    drop()     { tone({ freq: 520, to: 260, type: 'sine', dur: 0.08, vol: 0.15 }); },
    spin()     { noise({ freq: 300, to: 2500, q: 2, dur: 0.45, vol: 0.18 }); tone({ freq: 180, to: 420, type: 'sawtooth', dur: 0.4, vol: 0.05 }); },
    reelStop() { tone({ freq: 200, to: 90, type: 'sine', dur: 0.09, vol: 0.3 }); noise({ freq: 1500, q: 1, dur: 0.03, vol: 0.12 }); },
    coin(o)    { const k = o.pitch || 1; tone({ freq: 988 * k, type: 'square', dur: 0.07, vol: 0.08 }); tone({ freq: 1319 * k, type: 'square', dur: 0.25, vol: 0.08, when: 0.07 }); },
    thud()     { tone({ freq: 140, to: 60, type: 'sine', dur: 0.12, vol: 0.3 }); },
    lose()     { tone({ freq: 300, to: 150, type: 'sawtooth', dur: 0.28, vol: 0.1 }); tone({ freq: 230, to: 110, type: 'sawtooth', dur: 0.3, vol: 0.08, when: 0.12 }); },
    error()    { tone({ freq: 160, type: 'square', dur: 0.16, vol: 0.12 }); },
    win()      { [523, 659, 784].forEach((f, i) => tone({ freq: f, type: 'triangle', dur: 0.2, vol: 0.22, when: i * 0.09 })); },
    bigWin()   { [523, 659, 784, 1047, 1319].forEach((f, i) => tone({ freq: f, type: 'triangle', dur: 0.24, vol: 0.24, when: i * 0.08 })); sparkle(6, 0.5, 0.05); },
    jackpot()  {
      [523, 523, 523, 659, 784, 1047].forEach((f, i) => tone({ freq: f, type: 'square', dur: i === 5 ? 0.7 : 0.14, vol: 0.14, when: i * 0.13 }));
      [1047, 1319, 1568].forEach(f => tone({ freq: f, type: 'triangle', dur: 0.8, vol: 0.12, when: 0.78 }));
      sparkle(16, 1.2, 0.05);
    },
    card()     { noise({ filter: 'highpass', freq: 2500, dur: 0.07, vol: 0.2 }); },
    dice()     { for (let i = 0; i < 7; i++) noise({ freq: 1200 + Math.random() * 1500, q: 2, dur: 0.03, vol: 0.2, when: i * 0.06 + Math.random() * 0.03 }); },
    // roulette wheel: clicks that slow down over `dur` seconds
    wheel(o)   {
      const total = o.dur || 6; let t = 0, gap = 0.035;
      while (t < total) { tone({ freq: 1500 + Math.random() * 300, type: 'sine', dur: 0.025, vol: 0.09, when: t }); t += gap; gap *= 1.06; }
    },
  };

  // minimum time between two plays of the same sound (ms) so many balls / machines do not turn into noise
  const COOLDOWN = { tick: 28, drop: 30, chip: 20, coin: 50, thud: 40, reelStop: 40, spin: 90, win: 100, bigWin: 100, jackpot: 100, lose: 120, card: 30 };
  const last = {};

  function play(name, opts) {
    if (!on) return;
    const fn = SOUNDS[name]; if (!fn) return;
    const gap = COOLDOWN[name];
    if (gap) { const now = performance.now(); if (last[name] && now - last[name] < gap) return; last[name] = now; }
    try { fn(opts || {}); } catch (e) { /* a sound must never break a game */ }
  }

  function winTier(multiplier) { play(multiplier >= 50 ? 'jackpot' : multiplier >= 10 ? 'bigWin' : 'win'); }

  function setOn(value) {
    on = !!value;
    try { localStorage.setItem(STORE_KEY, on ? 'on' : 'off'); } catch (e) { /* ignore */ }
    if (master && ctx) master.gain.setTargetAtTime(on ? VOLUME : 0, ctx.currentTime, 0.01);
    if (on) audio();
  }

  window.Sfx = { play, winTier, isOn: () => on, setOn, toggle: () => { setOn(!on); return on; } };
})();
