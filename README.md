# Trading-Bot

Krypto-Bot, der nur mit Spielgeld handelt. Er kann keine echten Käufe ausführen.

- **App (iPad, Handy, Computer):** `index.html`, Handelslogik in `strategie.js`, Liste aller Kryptos, Aktien und ETFs in `katalog.js`. Verpasste Tage werden beim Öffnen nachgerechnet.
- **Autopilot:** Betrag eingeben, der Bot verteilt ihn auf fünf ETFs und handelt sie selbst. Nur Spielgeld.
- **Liste erneuern:** `python3 katalog_bauen.py`
- **Python-Version:** `python3 bot.py backtest`, `paper` oder `status`
- **Tests:** `python3 -m unittest` (der Vergleich von App und Python braucht Node.js)

Regel: kaufen, wenn der 20-Tage-Schnitt über dem 50-Tage-Schnitt liegt. Verkaufen, wenn er darunter fällt oder der Kurs 15 % unter sein Hoch seit dem Kauf fällt.
