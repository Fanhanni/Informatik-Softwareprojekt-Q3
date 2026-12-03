"""Hooks the sound effects (pages/static/pages/sounds.js) into the games.

Run from the online_casino folder:   python3 add_sounds.py
Every change is a small exact-text edit. If a line is not found (because the file
was changed) that edit is skipped and reported - nothing else is touched.
"""
import pathlib

done = skipped = 0


def patch(path, old, new, label):
    global done, skipped
    p = pathlib.Path(path)
    if not p.exists():
        print(f"SKIPPED  {label}: {path} not found"); skipped += 1; return
    s = p.read_text()
    if new in s:
        print(f"already  {label}"); return
    if s.count(old) != 1:
        print(f"SKIPPED  {label}: expected 1 match, found {s.count(old)}"); skipped += 1; return
    p.write_text(s.replace(old, new))
    print(f"ok       {label}"); done += 1


# ---------------------------------------------------------------- balance badge
W = "pages/templates/pages/_wallet_bar.html"
s = pathlib.Path(W).read_text() if pathlib.Path(W).exists() else ""
if "sounds.js" not in s and s:
    pathlib.Path(W).write_text("{% load static %}\n<script src=\"{% static 'pages/sounds.js' %}\"></script>\n" + s)
    print("ok       badge: load sounds.js"); done += 1
elif s:
    print("already  badge: load sounds.js")
patch(W, '    <button id="wallet-refill"',
         '    <button id="sound-toggle" class="sound-toggle" type="button" title="Sound on/off" aria-label="Sound on/off">🔊</button>\n    <button id="wallet-refill"',
      "badge: sound button")
patch(W, '    .wallet-refill[hidden] { display: none; }',
         '''    .wallet-refill[hidden] { display: none; }
    .sound-toggle {
        font: inherit;
        font-size: 0.95rem;
        line-height: 1;
        padding: 0.1rem 0.35rem;
        border-radius: 999px;
        border: 1px solid rgba(255, 255, 255, 0.35);
        background: transparent;
        color: inherit;
        cursor: pointer;
    }
    .sound-toggle:hover { background: rgba(255, 255, 255, 0.15); }''',
      "badge: sound button style")
patch(W, "        const refillBtn = document.getElementById('wallet-refill');",
         '''        const refillBtn = document.getElementById('wallet-refill');
        const soundBtn = document.getElementById('sound-toggle');
        function showSound() { soundBtn.textContent = (window.Sfx && Sfx.isOn()) ? '🔊' : '🔇'; }
        soundBtn.addEventListener('click', () => {
            if (!window.Sfx) return;
            Sfx.toggle(); showSound();
            if (Sfx.isOn()) Sfx.play('click');
        });
        showSound();''',
      "badge: sound button code")
patch(W, '''                } else {
                    set(data.balance);
                }''',
         '''                } else {
                    set(data.balance);
                    if (window.Sfx) Sfx.play('coin');
                }''',
      "badge: coin sound on refill")

# ---------------------------------------------------------------- slot machine page
S = "casino/templates/casino/slots.html"
patch(S, "            spinButton.disabled = true;\n",
         "            spinButton.disabled = true;\n            Sfx.play('spin');\n", "slots: spin sound")
patch(S, "                document.getElementById('result-message').textContent = errorMessage;\n",
         "                document.getElementById('result-message').textContent = errorMessage;\n                Sfx.play('error');\n", "slots: error sound")
patch(S, "            const maxReelDelay = (data.reels.length - 1) * 0.2;\n",
         "            const maxReelDelay = (data.reels.length - 1) * 0.2;\n"
         "            data.reels.forEach((_, i) => setTimeout(() => Sfx.play('reelStop'), (1.1 + i * 0.2) * 1000));\n",
      "slots: reel stop sounds")
patch(S, "                    slotMachineEl.classList.add('win-flash');",
         "                    Sfx.winTier(data.win_amount / data.bet_amount);\n                    slotMachineEl.classList.add('win-flash');",
      "slots: win sound")

# ---------------------------------------------------------------- slot dashboard (12 machines: only spin, error, win)
D = "casino/templates/casino/dashboard.html"
patch(D, "                if (spinBtn) spinBtn.disabled = true;\n",
         "                if (spinBtn) spinBtn.disabled = true;\n                Sfx.play('spin');\n", "dashboard: spin sound")
patch(D, "                    this.container.querySelector('.result-msg').textContent = errorMessage;\n",
         "                    this.container.querySelector('.result-msg').textContent = errorMessage;\n                    Sfx.play('error');\n", "dashboard: error sound")
patch(D, "                        this.container.classList.add('win-flash');",
         "                        Sfx.winTier(data.win_amount / cfg.bet_cost);\n                        this.container.classList.add('win-flash');",
      "dashboard: win sound")

# ---------------------------------------------------------------- plinko
P = "casino/templates/casino/plinko.html"
patch(P, "  msg('');\n  queue.push({ rows, bet });",
         "  msg('');\n  Sfx.play('drop');\n  queue.push({ rows, bet });", "plinko: drop sound")
patch(P, "  const from = i ? b.ends[i - 1] : 0;",
         "  if (i !== b.lastI) { b.lastI = i; if (i >= 1) Sfx.play('tick'); }     // ball hits a peg\n  const from = i ? b.ends[i - 1] : 0;",
      "plinko: peg ticks")
patch(P, "  totalWon += b.payout;\n",
         "  totalWon += b.payout;\n"
         "  if (b.mult >= 10) Sfx.winTier(b.mult);\n"
         "  else if (b.mult > 1) Sfx.play('coin', { pitch: Math.min(1.6, 0.9 + b.mult * 0.15) });\n"
         "  else Sfx.play('thud');\n",
      "plinko: landing sounds")
patch(P, "queue.length = 0; msg(problem);",
         "queue.length = 0; msg(problem); Sfx.play('error');", "plinko: error sound")

# ---------------------------------------------------------------- roulette
R = "casino/templates/casino/roulette.html"
patch(R, "  const b = add(numbers, anchor, chipValue);",
         "  const b = add(numbers, anchor, chipValue); Sfx.play('chip');", "roulette: chip sound")
patch(R, "  await animateTo(data.number);",
         "  Sfx.play('wheel', { dur: reduce ? 0.6 : 6.2 });\n  await animateTo(data.number);", "roulette: wheel sound")
patch(R, "  Wallet.set(data.balance);  // update the balance only once the wheel has stopped\n",
         "  Wallet.set(data.balance);  // update the balance only once the wheel has stopped\n"
         "  Sfx.play('thud');\n"
         "  if (data.net > 0) Sfx.winTier(data.total_return / Math.max(1, data.total_bet));\n"
         "  else if (data.total_return > 0) Sfx.play('coin');\n"
         "  else Sfx.play('lose');\n",
      "roulette: result sounds")

# ---------------------------------------------------------------- poker: tell the sound script who "you" are
patch("casino/templates/casino/poker_table.html", '{% include "pages/_wallet_bar.html" %}',
      '{% include "pages/_wallet_bar.html" %}\n  <script>window.SFX_ME = "{{ request.user.username|escapejs }}";</script>',
      "poker table: player name for the win sound")

print(f"\n{done} change(s) made, {skipped} skipped.")
