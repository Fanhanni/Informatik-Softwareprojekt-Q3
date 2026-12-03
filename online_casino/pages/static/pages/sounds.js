/* Casino sound effects (version 2: only rewarding sounds).
 *
 * Everything is synthesised in the browser with the Web Audio API - no audio files.
 * Bells, a little reverb and a compressor make the sounds full and loud without clipping.
 *
 * Rules of this sound design:
 *   - Wins get bigger, brighter celebrations the bigger they are, and several wins in a
 *     row climb higher in pitch (win streak).
 *   - There is NO losing sound. A loss is silent (Sfx.miss() just resets the streak).
 *   - Small things (chips, cards, dice, pegs) sound pleasant, never harsh.
 *
 * Use from any page:   Sfx.play('chip');   Sfx.winTier(multiplier);   Sfx.miss();
 * Blackjack, craps, baccarat and poker are hooked up automatically at the bottom of this file.
 * The speaker button in the balance badge turns the sound on/off (remembered).
 */
(function () {
  'use strict';

  const STORE_KEY = 'casino-sound';
  const VOLUME = 0.6;
  const C5 = 523.25;
  const PENT = [0, 2, 4, 7, 9, 12, 14, 16, 19, 21, 24];      // major pentatonic: every note sounds good together
  const note = semis => C5 * Math.pow(2, semis / 12);

  let ctx = null, master = null, verbIn = null, noiseBuf = null, pending = null;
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
      const comp = ctx.createDynamicsCompressor();
      comp.threshold.value = -16; comp.ratio.value = 5; comp.attack.value = 0.003; comp.release.value = 0.2;
      master.connect(comp); comp.connect(ctx.destination);
      // a small generated "room" for the reverb
      const len = Math.floor(ctx.sampleRate * 1.6), buf = ctx.createBuffer(2, len, ctx.sampleRate);
      for (let ch = 0; ch < 2; ch++) {
        const d = buf.getChannelData(ch);
        for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / len, 2.6);
      }
      const conv = ctx.createConvolver(); conv.buffer = buf;
      verbIn = ctx.createGain();
      const verbOut = ctx.createGain(); verbOut.gain.value = 0.5;
      verbIn.connect(conv); conv.connect(verbOut); verbOut.connect(master);
    }
    if (ctx.state === 'suspended') ctx.resume();
    return ctx;
  }

  function flushPending() {
    if (pending && ctx && ctx.state === 'running') { const n = pending; pending = null; setTimeout(() => play(n), 40); }
  }
  // The browser needs a click/key press before it allows sound.
  ['pointerdown', 'keydown'].forEach(ev => window.addEventListener(ev, () => { audio(); flushPending(); }, { passive: true }));

  function out(node, verb) {
    node.connect(master);
    if (verb) { const send = ctx.createGain(); send.gain.value = verb; node.connect(send); send.connect(verbIn); }
  }

  /* ---------- building blocks ---------- */
  function tone(o) {
    const c = audio(); if (!c) return;
    const t = c.currentTime + (o.when || 0), vol = o.vol === undefined ? 0.2 : o.vol;
    const osc = c.createOscillator(), g = c.createGain();
    osc.type = o.type || 'sine';
    osc.frequency.setValueAtTime(o.freq, t);
    if (o.to) osc.frequency.exponentialRampToValueAtTime(o.to, t + o.dur);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(vol, t + (o.attack || 0.006));
    g.gain.exponentialRampToValueAtTime(0.0001, t + o.dur);
    osc.connect(g); out(g, o.verb);
    osc.start(t); osc.stop(t + o.dur + 0.03);
  }

  // FM bell: a bright metallic strike that rings out - the main "reward" sound
  function bell(freq, o) {
    const c = audio(); if (!c) return;
    o = o || {};
    const t = c.currentTime + (o.when || 0), dur = o.dur || 0.5, vol = o.vol === undefined ? 0.15 : o.vol;
    const car = c.createOscillator(), mod = c.createOscillator(), mg = c.createGain(), g = c.createGain();
    car.type = 'sine'; car.frequency.setValueAtTime(freq, t);
    mod.type = 'sine'; mod.frequency.setValueAtTime(freq * (o.ratio || 3.5), t);
    mg.gain.setValueAtTime(freq * (o.index || 1.6), t);
    mg.gain.exponentialRampToValueAtTime(freq * 0.01, t + dur * 0.8);
    mod.connect(mg); mg.connect(car.frequency);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(vol, t + 0.004);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    car.connect(g); out(g, o.verb === undefined ? 0.35 : o.verb);
    car.start(t); mod.start(t); car.stop(t + dur + 0.05); mod.stop(t + dur + 0.05);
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
    f.type = o.filter || 'bandpass'; f.Q.value = o.q || 1;
    f.frequency.setValueAtTime(o.freq || 2000, t);
    if (o.to) f.frequency.exponentialRampToValueAtTime(o.to, t + o.dur);
    const g = c.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(o.vol || 0.2, t + (o.attack || 0.004));
    g.gain.exponentialRampToValueAtTime(0.0001, t + o.dur);
    src.connect(f); f.connect(g); out(g, o.verb);
    src.start(t); src.stop(t + o.dur + 0.03);
  }

  function coinPing(pitch, when, vol) {
    bell(1568 * pitch, { dur: 0.09, vol: vol, when: when, ratio: 2.7, index: 1.1, verb: 0.2 });
    bell(2093 * pitch, { dur: 0.45, vol: vol, when: (when || 0) + 0.06, ratio: 2.7, index: 1.1, verb: 0.4 });
  }
  function sparkle(count, span, vol) {
    for (let i = 0; i < count; i++) bell(2200 + Math.random() * 3000, { dur: 0.2, vol: vol, when: Math.random() * span, ratio: 2, index: 0.8, verb: 0.5 });
  }
  function cardAt(when) {
    noise({ filter: 'highpass', freq: 6000, to: 2200, dur: 0.07, vol: 0.2, when: when });
    tone({ freq: 230, to: 120, type: 'sine', dur: 0.05, vol: 0.09, when: when });
  }

  /* ---------- win streak: several wins in a row climb in pitch ---------- */
  let streak = 0, lastWin = 0;
  function lift() {
    const now = performance.now();
    if (now - lastWin > 25000) streak = 0;
    lastWin = now; streak++;
    return [0, 0, 2, 4, 5, 7, 9, 12][Math.min(streak, 7)];
  }

  /* ---------- counters that make repeated sounds climb ---------- */
  let tickIdx = 0, tickAt = 0, reelIdx = 0, reelAt = 0;

  /* ---------- the sounds ---------- */
  const SOUNDS = {
    click()    { bell(note(12), { dur: 0.12, vol: 0.09, verb: 0.15 }); },
    chip()     {
      noise({ freq: 4200, q: 3, dur: 0.035, vol: 0.32 });
      noise({ freq: 2300, q: 3, dur: 0.05, vol: 0.2, when: 0.03 });
      bell(note(19), { dur: 0.15, vol: 0.06, when: 0.01, verb: 0.2 });
    },
    chips()    { for (let i = 0; i < 4; i++) { noise({ freq: 3600 + Math.random() * 800, q: 3, dur: 0.04, vol: 0.28, when: i * 0.05 }); bell(note(19 + i * 2), { dur: 0.14, vol: 0.05, when: i * 0.05 }); } },
    tick()     {                                            // plinko peg: climbs a pentatonic scale
      const now = performance.now();
      if (now - tickAt > 450) tickIdx = 0;
      tickAt = now;
      bell(note(PENT[tickIdx % PENT.length]), { dur: 0.17, vol: 0.11, verb: 0.3 });
      tickIdx++;
    },
    drop()     { tone({ freq: 380, to: 900, type: 'sine', dur: 0.09, vol: 0.16, verb: 0.2 }); },
    spin()     {
      noise({ freq: 400, to: 5000, q: 2, dur: 0.5, vol: 0.12, verb: 0.3 });
      tone({ freq: 220, to: 880, type: 'triangle', dur: 0.5, vol: 0.07, verb: 0.3 });
    },
    reelStop() {                                            // each reel stops a little higher than the last
      const now = performance.now();
      if (now - reelAt > 700) reelIdx = 0;
      reelAt = now;
      tone({ freq: 170, to: 80, type: 'sine', dur: 0.09, vol: 0.26 });
      noise({ freq: 2600, q: 2, dur: 0.025, vol: 0.14 });
      bell(note(PENT[Math.min(reelIdx, PENT.length - 1)] + 5), { dur: 0.35, vol: 0.12 });
      reelIdx++;
    },
    coin(o)    { coinPing(o.pitch || 1, 0, 0.1); },
    thud()     { tone({ freq: 480, to: 840, type: 'sine', dur: 0.07, vol: 0.13, verb: 0.2 }); bell(note(24), { dur: 0.12, vol: 0.05 }); },   // soft pop (kept the old name)
    lose()     { streak = 0; },                             // no losing sound - a loss is silent
    error()    { bell(note(7), { dur: 0.18, vol: 0.09 }); bell(note(12), { dur: 0.3, vol: 0.09, when: 0.09 }); },   // gentle "oops", not a buzzer
    win()      {
      const s = lift();
      [0, 4, 7, 12].forEach((st, i) => bell(note(st + s), { dur: 0.55, vol: 0.16, when: i * 0.07 }));
      coinPing(Math.pow(2, s / 12), 0.28, 0.1);
      sparkle(3, 0.4, 0.05);
    },
    bigWin()   {
      const s = lift();
      [0, 4, 7, 12, 16, 19, 24].forEach((st, i) => bell(note(st + s), { dur: 0.65, vol: 0.16, when: i * 0.065 }));
      for (let i = 0; i < 8; i++) coinPing(0.95 + Math.random() * 0.4, 0.3 + i * 0.09, 0.09);
      tone({ freq: 110, to: 220, type: 'sine', dur: 0.5, vol: 0.26, verb: 0.2 });
      sparkle(10, 0.9, 0.05);
    },
    jackpot()  {
      lift();
      [0, 0, 0, 4, 7, 12].forEach((st, i) => {
        tone({ freq: note(st), type: 'triangle', dur: i === 5 ? 0.9 : 0.15, vol: 0.18, when: i * 0.13, verb: 0.3 });
        bell(note(st + 12), { dur: i === 5 ? 1.0 : 0.3, vol: 0.14, when: i * 0.13 });
      });
      [12, 16, 19, 24].forEach(st => bell(note(st), { dur: 1.5, vol: 0.13, when: 0.8, verb: 0.5 }));
      for (let i = 0; i < 28; i++) coinPing(0.9 + Math.random() * 0.5, 0.8 + i * 0.075, 0.08);
      tone({ freq: 80, to: 160, type: 'sine', dur: 0.8, vol: 0.3, when: 0.75 });
      sparkle(22, 2.2, 0.05);
    },
    cashout()  { for (let i = 0; i < 6; i++) coinPing(0.95 + i * 0.05, i * 0.07, 0.09); },
    chime()    { bell(note(7), { dur: 0.5, vol: 0.13 }); bell(note(12), { dur: 0.7, vol: 0.14, when: 0.12 }); sparkle(2, 0.3, 0.04); },   // e.g. craps: point set
    card()     { cardAt(0); },
    deal(o)    { const n = o.n || 4; for (let i = 0; i < n; i++) cardAt(i * 0.12); },
    swish()    { noise({ filter: 'highpass', freq: 5000, to: 1500, dur: 0.16, vol: 0.12 }); },
    knock()    { tone({ freq: 430, to: 300, type: 'sine', dur: 0.07, vol: 0.28 }); noise({ freq: 1800, q: 2, dur: 0.02, vol: 0.14 }); },
    dice()     {                                            // rattle that slows down, ends with two clicks
      let t = 0, gap = 0.03;
      for (let i = 0; i < 11; i++) { noise({ freq: 1500 + Math.random() * 2000, q: 3, dur: 0.03, vol: 0.2, when: t }); tone({ freq: 700 + Math.random() * 500, type: 'triangle', dur: 0.03, vol: 0.06, when: t }); t += gap; gap *= 1.12; }
      tone({ freq: 300, to: 200, type: 'sine', dur: 0.08, vol: 0.2, when: t + 0.02 });
      tone({ freq: 340, to: 220, type: 'sine', dur: 0.08, vol: 0.2, when: t + 0.1 });
    },
    wheel(o)   {                                            // roulette: wooden clicks that slow down
      const total = o.dur || 6; let t = 0, gap = 0.035;
      while (t < total) { noise({ freq: 1800, q: 4, dur: 0.022, vol: 0.2, when: t }); tone({ freq: 1000 + Math.random() * 120, type: 'sine', dur: 0.02, vol: 0.07, when: t }); t += gap; gap *= 1.06; }
    },
  };

  // minimum time between two plays of the same sound (ms), so many balls / machines do not turn into noise
  const COOLDOWN = { tick: 28, drop: 30, chip: 20, coin: 50, thud: 40, reelStop: 40, spin: 90, win: 100, bigWin: 100, jackpot: 100, card: 30, error: 200 };
  const last = {};

  function play(name, opts) {
    if (!on) return;
    const fn = SOUNDS[name]; if (!fn) return;
    const gap = COOLDOWN[name];
    if (gap) { const now = performance.now(); if (last[name] && now - last[name] < gap) return; last[name] = now; }
    try { fn(opts || {}); } catch (e) { /* a sound must never break a game */ }
  }
  function later(name) {                                    // play now if the browser allows it, otherwise at the next click
    const c = audio();
    if (c && c.state === 'running') play(name); else pending = name;
  }
  function winTier(m) { play(m >= 50 ? 'jackpot' : m >= 10 ? 'bigWin' : 'win'); }
  function setOn(v) {
    on = !!v;
    try { localStorage.setItem(STORE_KEY, on ? 'on' : 'off'); } catch (e) { /* ignore */ }
    if (master && ctx) master.gain.setTargetAtTime(on ? VOLUME : 0, ctx.currentTime, 0.01);
    if (on) audio();
  }

  window.Sfx = { play, later, winTier, miss: () => { streak = 0; }, isOn: () => on, setOn, toggle: () => { setOn(!on); return on; } };

  /* ======================================================================
   * Automatic hooks for the games that are not hooked up page by page.
   * They listen to the game's own requests, so they keep working when a page changes.
   * ====================================================================== */
  const miss = () => { streak = 0; };
  const after = (ms, fn) => setTimeout(fn, ms);

  function blackjackResult(d) {
    const r = d.results || [];
    after(700, () => {
      if (r.indexOf('blackjack') >= 0) play('bigWin');
      else if (r.some(x => x === 'win' || x === 'dealer_bust')) play('win');
      else if (r.indexOf('push') >= 0) play('coin');
      else miss();
    });
  }

  const ROUTES = {
    'blackjack/deal':       { start() { play('deal', { n: 4 }); }, done(d) { if (d.finished) blackjackResult(d); } },
    'blackjack/hit':        { start() { play('card'); } },
    'blackjack/split':      { start() { play('chip'); after(120, () => play('card')); } },
    'blackjack/stand-hand': { start() { play('click'); } },
    'blackjack/advance':    { start() { play('card'); }, done(d) { if (d.finished) blackjackResult(d); } },
    'craps/roll':           { start() { play('dice'); },
                              done(d) { after(650, () => { if (d.status === 'win') play('win'); else if (d.status === 'point_set') play('chime'); else miss(); }); } },
    'craps/bet':            { start() { play('chip'); } },
    'baccarat/deal':        { start() { play('deal', { n: 4 }); },
                              done(d) { after(1400, () => { const p = Number(d.payout), b = Number(d.bet); if (p > b) winTier(p / b); else if (p === b) play('coin'); else miss(); }); } },
  };

  function route(url) {
    const m = /\/casino\/(blackjack|craps|baccarat)\/([a-z-]+)/.exec(url || '');
    return m ? ROUTES[m[1] + '/' + m[2]] : null;
  }

  if (typeof window.fetch === 'function') {
    const realFetch = window.fetch.bind(window);
    window.fetch = function (input, init) {
      let url = '', method = 'GET';
      try {
        url = typeof input === 'string' ? input : ((input && input.url) || '');
        method = ((init && init.method) || (input && input.method) || 'GET').toUpperCase();
      } catch (e) { /* ignore */ }
      const r = method === 'POST' ? route(url) : null;
      if (r && r.start) { try { r.start(); } catch (e) { /* ignore */ } }
      const p = realFetch(input, init);
      if (r && r.done) {
        p.then(res => { if (res.ok) res.clone().json().then(d => { try { r.done(d); } catch (e) { /* ignore */ } }).catch(() => {}); }).catch(() => {});
      }
      return p;
    };
  }

  // Poker works with normal forms (the page reloads), so react to the buttons being pressed.
  if (typeof document !== 'undefined') {
    document.addEventListener('submit', e => {
      if (!/\/casino\/poker\//.test(location.pathname)) return;
      const act = e.submitter && e.submitter.value, url = (e.target && e.target.action) || '';
      if (act === 'fold') play('swish');
      else if (act === 'check') play('knock');
      else if (act === 'call' || act === 'raise') play('chips');
      else if (/\/start\/$/.test(url)) play('deal', { n: 2 });
      else if (/\/quit\/$/.test(url)) play('cashout');
      else if (/\/poker\/play\/$/.test(url)) play('chips');
    }, true);

    document.addEventListener('DOMContentLoaded', () => {
      if (!/\/casino\/poker\/\d+\//.test(location.pathname)) return;
      const el = document.querySelector('.result'); if (!el) return;
      const text = el.textContent.trim(); let seen = null;
      try { seen = sessionStorage.getItem('sfx-poker-result'); } catch (e) { /* ignore */ }
      if (!text || text === seen) return;
      try { sessionStorage.setItem('sfx-poker-result', text); } catch (e) { /* ignore */ }
      if (window.SFX_ME && text.indexOf(window.SFX_ME + ' won') === 0) later('bigWin');
    });
  }
})();
