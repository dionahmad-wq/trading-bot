# Trading-Bot

Krypto-Bot, der nur mit Spielgeld handelt. Er kann keine echten Käufe ausführen.

- **App (iPad, Handy, Computer):** `index.html`, Handelslogik in `strategie.js`. Verpasste Tage werden beim Öffnen nachgerechnet.
- **Python-Version:** `python3 bot.py backtest`, `paper` oder `status`
- **Tests:** `python3 -m unittest` (der Vergleich von App und Python braucht Node.js)

Regel: kaufen, wenn der 20-Tage-Schnitt über dem 50-Tage-Schnitt liegt. Verkaufen, wenn er darunter fällt oder der Kurs 15 % unter sein Hoch seit dem Kauf fällt.
