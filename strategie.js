// Handelslogik der App. Gleiche Regeln wie in bot.py (Tageskerzen, nur Spielgeld).
"use strict";
const REGELN = { schnell: 20, langsam: 50, stop: 0.15, gebuehr: 0.001, slippage: 0.0005 };

function schnitt(kerzen, ende, n) {
  let s = 0;
  for (let i = ende - n; i < ende; i++) s += kerzen[i].close;
  return s / n;
}

// Trend aus den n Kerzen vor Index i. Kerze i selbst zählt nicht mit.
function trendHoch(kerzen, i) {
  if (i < REGELN.langsam) return null;
  return schnitt(kerzen, i, REGELN.schnell) > schnitt(kerzen, i, REGELN.langsam);
}

/* Spielt den Bot ab Kerze `ab` durch.
   startKurs gesetzt = Konto wurde mitten in Kerze `ab` eröffnet: Kauf zu diesem Kurs,
   und der Stop gilt erst ab der nächsten Kerze (Hoch/Tief von vorher zählen nicht). */
function simuliere(kerzen, ab, startgeld, startKurs = null) {
  const { stop, gebuehr, slippage } = REGELN;
  let geld = startgeld, menge = 0, einsatz = 0, hoch = 0, gesperrt = false;
  const trades = [], verlauf = [];
  const kaufen = (kurs, zeit) => {
    einsatz = geld; menge = geld * (1 - gebuehr) / (kurs * (1 + slippage)); geld = 0; hoch = kurs;
    trades.push({ art: "kauf", kurs, zeit });
  };
  const verkaufen = (kurs, zeit, art) => {
    const erloes = menge * kurs * (1 - slippage) * (1 - gebuehr);
    trades.push({ art, kurs, zeit, gewinn: erloes - einsatz });
    geld += erloes; menge = 0; hoch = 0;
  };
  for (let i = ab; i < kerzen.length; i++) {
    const k = kerzen[i], mitten = i === ab && startKurs !== null;
    const open = mitten ? startKurs : k.open, trend = trendHoch(kerzen, i);
    if (trend === false) {
      gesperrt = false;
      if (menge) verkaufen(open, k.zeit, "trend");
    } else if (trend && !menge && !gesperrt) kaufen(open, k.zeit);
    if (menge && !mitten) {
      const grenze = hoch * (1 - stop);
      if (k.low <= grenze) { verkaufen(Math.min(open, grenze), k.zeit, "stop"); gesperrt = true; }
      else hoch = Math.max(hoch, k.high);
    }
    verlauf.push(geld + menge * k.close);
  }
  const erster = startKurs ?? kerzen[ab].open, letzter = kerzen[kerzen.length - 1].close;
  const halteMenge = startgeld * (1 - gebuehr) / (erster * (1 + slippage));
  const halteVerlauf = kerzen.slice(ab).map(k => halteMenge * k.close);
  return {
    verlauf, halteVerlauf,
    ende: geld + menge * letzter, halten: halteMenge * letzter,
    drawdown: rueckgang(verlauf, startgeld),
    drawdownHalten: rueckgang(halteVerlauf, startgeld),
    trades, investiert: menge > 0, gesperrt, stopKurs: menge ? hoch * (1 - stop) : null,
  };
}

function rueckgang(werte, start) {
  let hoch = start, max = 0;
  for (const w of werte) { hoch = Math.max(hoch, w); max = Math.max(max, 1 - w / hoch); }
  return max;
}

if (typeof module !== "undefined") module.exports = { REGELN, simuliere, trendHoch, schnitt };
