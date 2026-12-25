import json, random, shutil, subprocess, tempfile, unittest
from pathlib import Path
import bot
from bot import Kerze, Konto


def reihe(kurse):
    return [Kerze(i + 1, c, c, c, c, i + 1) for i, c in enumerate(kurse)]


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.alt, bot.ORDNER = bot.ORDNER, Path(self.tmp.name)

    def tearDown(self):
        bot.ORDNER = self.alt
        self.tmp.cleanup()

    def test_kauf_verkauf_kostet_gebuehren(self):
        k = Konto()
        k.kaufen(100, 0)
        g = k.verkaufen(100)
        self.assertAlmostEqual(k.geld, 1000 * .999**2 * .9995 / 1.0005)
        self.assertAlmostEqual(g, k.geld - 1000)

    def test_steigend_macht_gewinn(self):
        e = bot.backtest(reihe([100 + i for i in range(200)]))
        self.assertGreater(e["ende"], 1000)
        self.assertAlmostEqual(e["ende"], 1000 * .999 / (150 * 1.0005) * 299 - 0, delta=8)

    def test_fallend_bleibt_draussen(self):
        e = bot.backtest(reihe([300 - i for i in range(200)]))
        self.assertEqual((e["ende"], e["trades"]), (1000, 0))

    def test_stop_mit_kursluecke_und_sperre(self):
        # Sturz unter den Stop: Verkauf zur Eröffnung, nicht zum besseren Stop-Kurs
        e = bot.backtest(reihe([100 + i for i in range(100)] + [120]))
        self.assertEqual(e["stops"], 1)
        self.assertLess(e["ende"], 1000)
        k = Konto(gesperrt=True)
        self.assertIsNone(bot.aktion(k, True))
        bot.aktion(k, False)
        self.assertEqual(bot.aktion(k, True), "kaufen")

    def test_kein_blick_in_die_zukunft(self):
        a = [100 + i for i in range(80)]
        gekauft = []
        orig = Konto.kaufen
        def spion(s, kurs, zeit):
            gekauft.append((kurs, zeit)); orig(s, kurs, zeit)
        Konto.kaufen = spion
        try:
            bot.backtest(reihe(a)); eins = gekauft[0]; gekauft.clear()
            bot.backtest(reihe(a[:60] + [1] * 20))
            self.assertEqual(eins, gekauft[0])
        finally:
            Konto.kaufen = orig

    def test_paper_kauf_stop_und_neustart(self):
        ks = reihe([100 + i for i in range(60)])
        k = Konto()
        bot.schritt(k, ks, 160, "TEST", 1000)
        self.assertGreater(k.menge, 0)
        bot.speichern(k, "TEST")
        k = bot.lade_konto("TEST")
        bot.schritt(k, ks, 200, "TEST", 1001)
        bot.schritt(k, ks, 169, "TEST", 1002)
        self.assertEqual(k.menge, 0)
        self.assertTrue(k.gesperrt)
        bot.schritt(k, ks, 170, "TEST", 1003)
        self.assertEqual(k.menge, 0)
        self.assertEqual(len((bot.ORDNER / "trades_TEST.csv").read_text().splitlines()), 3)

    @unittest.skipUnless(shutil.which("node"), "Node.js fehlt")
    def test_app_rechnet_wie_python(self):
        zufall = random.Random(1)
        for _ in range(20):
            kerzen, kurs = [], 100.0
            for i in range(600):
                o = kurs * zufall.uniform(.98, 1.02)
                kurs = o * zufall.uniform(.93, 1.075)
                kerzen.append(Kerze(i, o, max(o, kurs) * 1.01, min(o, kurs) * .99, kurs, i))
            js = """const {simuliere}=require(process.argv[1]);
                const k=JSON.parse(require('fs').readFileSync(0));
                console.log(JSON.stringify(simuliere(k,50,1000)))"""
            pfad = str(Path(bot.__file__).with_name("strategie.js"))
            r = json.loads(subprocess.run(["node", "-e", js, pfad], check=True, text=True, capture_output=True,
                                          input=json.dumps([vars(k) for k in kerzen])).stdout)
            e = bot.backtest(kerzen)
            self.assertAlmostEqual(r["ende"], e["ende"], places=6)
            self.assertAlmostEqual(r["halten"], e["halten"], places=6)
            self.assertAlmostEqual(r["drawdown"], e["drawdown"], places=9)
            self.assertEqual(sum(t["art"] != "kauf" for t in r["trades"]), e["trades"])


if __name__ == "__main__":
    unittest.main()
