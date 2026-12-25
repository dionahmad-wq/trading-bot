#!/usr/bin/env python3
"""Krypto-Trading-Bot (nur Spielgeld). Braucht nur Python 3.9+, keine Pakete.

  python3 bot.py backtest      Strategie auf alten Kursen testen
  python3 bot.py paper         live mit Spielgeld handeln (Strg+C beendet)
  python3 bot.py status        Spielgeld-Konto anzeigen
"""
import argparse, csv, json, os, time, urllib.error, urllib.parse, urllib.request
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

# ---------- Einstellungen ----------
SYMBOL = "BTCEUR"
INTERVALL = "1d"        # Kerzenlänge: 1h, 4h, 1d ...
SCHNELL, LANGSAM = 20, 50   # gleitende Durchschnitte (in Kerzen)
STOP = 0.15             # verkaufen, wenn der Kurs 15 % unter sein Hoch fällt
STARTGELD = 1000.0
GEBUEHR = 0.001         # 0,1 % pro Kauf/Verkauf
SLIPPAGE = 0.0005       # 0,05 % schlechterer Kurs als angezeigt
PAUSE = 60              # Sekunden zwischen zwei Kursabfragen
# -----------------------------------

HOSTS = ("https://data-api.binance.vision", "https://api.binance.com")
ORDNER = Path(__file__).resolve().parent


@dataclass
class Kerze:
    zeit: int       # Beginn in ms
    open: float
    high: float
    low: float
    close: float
    ende: int


@dataclass
class Konto:
    geld: float = STARTGELD
    menge: float = 0.0
    einsatz: float = 0.0     # bezahlter Betrag inkl. Gebühr
    hoch: float = 0.0        # höchster Kurs seit Kauf
    kaufzeit: int = 0
    gesperrt: bool = False   # nach Stop: auf neues Kaufsignal warten
    letzte_kerze: int = 0

    def wert(self, kurs):
        return self.geld + self.menge * kurs

    def kaufen(self, kurs, zeit):
        preis = kurs * (1 + SLIPPAGE)
        self.einsatz, self.menge = self.geld, self.geld * (1 - GEBUEHR) / preis
        self.geld, self.hoch, self.kaufzeit = 0.0, kurs, zeit

    def verkaufen(self, kurs):
        """Verkauft alles und gibt den Gewinn/Verlust zurück."""
        erloes = self.menge * kurs * (1 - SLIPPAGE) * (1 - GEBUEHR)
        gewinn = erloes - self.einsatz
        self.geld, self.menge, self.einsatz, self.hoch = self.geld + erloes, 0.0, 0.0, 0.0
        return gewinn


def trend_hoch(closes):
    """True = Aufwärtstrend, False = keiner, None = zu wenig Daten."""
    if len(closes) < LANGSAM:
        return None
    return sum(closes[-SCHNELL:]) / SCHNELL > sum(closes[-LANGSAM:]) / LANGSAM


def aktion(konto, trend):
    """Entscheidung nach einer fertigen Kerze: 'kaufen', 'verkaufen' oder None."""
    if trend is None:
        return None
    if not trend:
        konto.gesperrt = False
        return "verkaufen" if konto.menge else None
    return "kaufen" if not konto.menge and not konto.gesperrt else None


# ---------- Kursdaten ----------
def api(pfad, **parameter):
    fehler = None
    for host in HOSTS:
        try:
            url = f"{host}/api/v3/{pfad}?{urllib.parse.urlencode(parameter)}"
            with urllib.request.urlopen(url, timeout=15) as r:
                return json.load(r)
        except (OSError, ValueError) as e:
            fehler = e
    raise ConnectionError(f"Keine Kursdaten erreichbar: {fehler}")


def lade_kerzen(symbol, seit_ms=None, anzahl=1000):
    """Nur abgeschlossene Kerzen. Mit seit_ms: gesamte Historie ab dann."""
    roh = []
    if seit_ms is None:
        roh = api("klines", symbol=symbol, interval=INTERVALL, limit=anzahl)
    else:
        while True:
            teil = api("klines", symbol=symbol, interval=INTERVALL, limit=1000, startTime=seit_ms)
            roh += teil
            if len(teil) < 1000:
                break
            seit_ms = teil[-1][0] + 1
    jetzt = time.time() * 1000
    return [Kerze(k[0], *map(float, k[1:5]), k[6]) for k in roh if k[6] < jetzt]


def kurs_jetzt(symbol):
    return float(api("ticker/price", symbol=symbol)["price"])


# ---------- Backtest ----------
def backtest(kerzen):
    """Signal am Kerzenschluss, Ausführung erst zur nächsten Eröffnung."""
    if len(kerzen) <= LANGSAM + 1:
        raise ValueError(f"Zu wenig Kerzen: {len(kerzen)}, nötig sind über {LANGSAM + 1}")
    konto, gewinne, verlauf, stops = Konto(), [], [], 0
    closes = [k.close for k in kerzen]
    for i in range(LANGSAM, len(kerzen)):
        k = kerzen[i]
        was = aktion(konto, trend_hoch(closes[i - LANGSAM:i]))
        if was == "kaufen":
            konto.kaufen(k.open, k.zeit)
        elif was == "verkaufen":
            gewinne.append(konto.verkaufen(k.open))
        if konto.menge:
            grenze = konto.hoch * (1 - STOP)
            if k.low <= grenze:
                gewinne.append(konto.verkaufen(min(k.open, grenze)))
                konto.gesperrt = True
                stops += 1
            else:
                konto.hoch = max(konto.hoch, k.high)
        verlauf.append(konto.wert(k.close))
    # Vergleich: am selben Tag kaufen und einfach halten
    halten = Konto()
    halten.kaufen(kerzen[LANGSAM].open, 0)
    verlauf_halten = [halten.wert(c) for c in closes[LANGSAM:]]
    return {"von": kerzen[LANGSAM].zeit, "bis": kerzen[-1].zeit,
            "ende": verlauf[-1], "halten": verlauf_halten[-1],
            "drawdown": drawdown(verlauf), "drawdown_halten": drawdown(verlauf_halten),
            "trades": len(gewinne), "gewonnen": sum(g > 0 for g in gewinne), "stops": stops}


def drawdown(werte):
    hoch, schlimmster = STARTGELD, 0.0
    for w in werte:
        hoch = max(hoch, w)
        schlimmster = max(schlimmster, 1 - w / hoch)
    return schlimmster


def tag(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).strftime("%d.%m.%Y")


def zeige_backtest(symbol, e):
    proz = lambda w: f"{(w / STARTGELD - 1) * 100:+.1f} %"
    print(f"\n{symbol}  {tag(e['von'])} bis {tag(e['bis'])}, Start {STARTGELD:.2f}")
    print(f"  Bot:            {e['ende']:10.2f}  ({proz(e['ende'])}), größter Rückgang {e['drawdown']:.0%}")
    print(f"  Einfach halten: {e['halten']:10.2f}  ({proz(e['halten'])}), größter Rückgang {e['drawdown_halten']:.0%}")
    print(f"  Abgeschlossene Trades: {e['trades']}, davon {e['gewonnen']} mit Gewinn, {e['stops']} per Stop")


# ---------- Live mit Spielgeld ----------
def datei(symbol):
    return ORDNER / f"konto_{symbol}.json"


def lade_konto(symbol):
    d = datei(symbol)
    return Konto(**json.loads(d.read_text())) if d.exists() else Konto()


def speichern(konto, symbol):
    tmp = datei(symbol).with_suffix(".tmp")
    tmp.write_text(json.dumps(asdict(konto), indent=2))
    os.replace(tmp, datei(symbol))


def protokoll(symbol, was, kurs, konto, gewinn=None):
    d = ORDNER / f"trades_{symbol}.csv"
    neu = not d.exists()
    with d.open("a", newline="") as f:
        w = csv.writer(f)
        if neu:
            w.writerow(["zeit_utc", "aktion", "kurs", "kontowert", "gewinn"])
        w.writerow([datetime.now(timezone.utc).isoformat(timespec="seconds"), was, kurs,
                    round(konto.wert(kurs), 2), "" if gewinn is None else round(gewinn, 2)])
    print(f"*** {was.upper()} bei {kurs:.2f}" + ("" if gewinn is None else f", Ergebnis {gewinn:+.2f}"))


def schritt(konto, kerzen, kurs, symbol, jetzt_ms):
    """Ein Durchlauf: erst Stop prüfen, dann bei neuer Kerze das Signal."""
    if konto.menge:
        konto.hoch = max([konto.hoch, kurs] + [k.high for k in kerzen if k.zeit >= konto.kaufzeit])
        if kurs <= konto.hoch * (1 - STOP):
            gewinn = konto.verkaufen(kurs)
            konto.gesperrt = True
            protokoll(symbol, "stop", kurs, konto, gewinn)
    if kerzen and kerzen[-1].zeit > konto.letzte_kerze:
        konto.letzte_kerze = kerzen[-1].zeit
        was = aktion(konto, trend_hoch([k.close for k in kerzen]))
        if was == "kaufen":
            konto.kaufen(kurs, jetzt_ms)
            protokoll(symbol, was, kurs, konto)
        elif was == "verkaufen":
            gewinn = konto.verkaufen(kurs)
            protokoll(symbol, was, kurs, konto, gewinn)


def paper(symbol, einmal):
    konto = lade_konto(symbol)
    print(f"Spielgeld-Modus für {symbol}. Es wird kein echtes Geld bewegt.")
    while True:
        try:
            kerzen, kurs = lade_kerzen(symbol), kurs_jetzt(symbol)
        except ConnectionError as e:
            if einmal:
                raise SystemExit(str(e))
            print(f"{e} - neuer Versuch in {PAUSE} s")
        else:
            schritt(konto, kerzen, kurs, symbol, int(time.time() * 1000))
            speichern(konto, symbol)
            print(f"{datetime.now():%d.%m. %H:%M:%S}  Kurs {kurs:.2f}  Konto {konto.wert(kurs):.2f}  "
                  + ("investiert" if konto.menge else "wartet"))
        if einmal:
            return
        time.sleep(PAUSE)


def main():
    p = argparse.ArgumentParser(description="Krypto-Trading-Bot (nur Spielgeld)")
    p.add_argument("modus", choices=["backtest", "paper", "status"])
    p.add_argument("--symbol", default=SYMBOL, help="z. B. BTCEUR, ETHEUR")
    p.add_argument("--jahre", type=float, default=5, help="Zeitraum für den Backtest")
    p.add_argument("--einmal", action="store_true", help="paper: nur ein Durchlauf")
    a = p.parse_args()
    symbol = a.symbol.upper()
    if not symbol.isalnum():
        p.error("Symbol darf nur Buchstaben und Zahlen enthalten")
    try:
        if a.modus == "backtest":
            seit = int((time.time() - a.jahre * 365.25 * 86400) * 1000)
            zeige_backtest(symbol, backtest(lade_kerzen(symbol, seit)))
        elif a.modus == "paper":
            paper(symbol, a.einmal)
        else:
            konto, kurs = lade_konto(symbol), kurs_jetzt(symbol)
            print(f"{symbol}: Kontowert {konto.wert(kurs):.2f} (Start {STARTGELD:.2f}), "
                  + (f"hält {konto.menge:.6f} Stück" if konto.menge else "nicht investiert"))
    except (ConnectionError, ValueError) as e:
        raise SystemExit(str(e))
    except KeyboardInterrupt:
        print("\nBeendet. Der Kontostand ist gespeichert.")


if __name__ == "__main__":
    main()
