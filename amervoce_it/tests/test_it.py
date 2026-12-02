import sys, os, re, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from normalize_it import normalize, cardinal, ordinal
from chunk_it import plan_chunks


class Norm(unittest.TestCase):
    def test_cardinals(self):
        for n, w in {0: "zero", 1: "uno", 13: "tredici", 21: "ventuno", 28: "ventotto", 33: "trentatre",
                     100: "cento", 101: "centouno", 108: "centotto", 180: "centottanta", 1000: "mille",
                     2000: "duemila", 2026: "duemilaventisei", 21000: "ventunomila",
                     1250000: "un milione duecentocinquantamila", 1000000000: "un miliardo"}.items():
            self.assertEqual(cardinal(n), w)

    def test_ordinals(self):
        for n, w in {1: "primo", 10: "decimo", 11: "undicesimo", 21: "ventunesimo", 23: "ventitreesimo",
                     26: "ventiseiesimo", 100: "centesimo", 1000: "millesimo"}.items():
            self.assertEqual(ordinal(n), w)

    def cases(self, d):
        for a, b in d.items():
            self.assertEqual(normalize(a), b, a)

    def test_dates_times(self):
        self.cases({
            "Il 1 dicembre 2026": "Il primo dicembre duemilaventisei",
            "il 15/03/2025": "il quindici marzo duemilaventicinque",
            "alle 18:30": "alle diciotto e trenta",
            "alle 9.15": "alle nove e quindici",
            "alle 18:00": "alle diciotto",
        })

    def test_money_percent_units(self):
        self.cases({
            "12,50 €": "dodici euro e cinquanta centesimi",
            "€ 1": "un euro",
            "15%": "quindici per cento",
            "3,5 km": "tre virgola cinque chilometri",
            "1 km": "un chilometro",
            "21 kg": "ventuno chili",
            "-3°C": "meno tre gradi",
            "1.250 persone": "milleduecentocinquanta persone",
            "22° piano": "ventiduesimo piano",
        })

    def test_abbr_roman(self):
        self.cases({
            "Sig. Rossi": "signor Rossi",
            "Dott.ssa Bianchi": "dottoressa Bianchi",
            "nel secolo XIX": "nel secolo diciannovesimo",
            "Luigi XIV": "Luigi quattordicesimo",
        })

    def test_article_one(self):
        self.cases({"1 problema": "un problema", "1 casa": "una casa", "1 ora": "un'ora"})

    def test_web_phone(self):
        self.cases({
            "mario.rossi@example.com": "mario punto rossi chiocciola example punto com",
            "333 123 4567": "tre tre tre uno due tre quattro cinque sei sette",
        })

    def test_no_digits_left(self):
        t = "Nel 2026, 3 amici hanno speso 1.250,75 € il 12/12/2025 alle 7:05, il 40% in 3,5 ore."
        self.assertIsNone(re.search(r"\d", normalize(t)))


LONG = ("Il Sig. Rossi, ingegnere di Varese, arrivò alle 9:30 con un'idea semplice. Voleva raccontare la storia "
        "della sua città, dalle origini fino ad oggi, senza dimenticare nessuno... Ma il tempo, come spesso accade, "
        "era poco!\n\nIl secondo paragrafo parla di numeri: 3,5 km di strada, 1.250 persone e il 15% del bilancio, "
        "cioè circa 12 mila euro, ecc. Poi basta.")


class Chunk(unittest.TestCase):
    def test_budget_and_text_preserved(self):
        ch = plan_chunks(LONG, first_max=110, max_chars=220)
        self.assertTrue(all(len(t) <= 220 for t, _ in ch))
        self.assertLessEqual(len(ch[0][0]), 110)
        words = lambda s: re.sub(r"[^\w]", "", s.lower())
        self.assertEqual(words(" ".join(t for t, _ in ch)), words(LONG))

    def test_abbreviation_not_split(self):
        ch = [t for t, _ in plan_chunks("Il Sig. Rossi e il Dott. Bianchi arrivano. Poi vanno via.", 200, 200)]
        self.assertTrue(any("Sig. Rossi" in t and "Dott. Bianchi" in t for t in ch))

    def test_paragraph_pause_and_last_zero(self):
        ch = plan_chunks(LONG)
        self.assertTrue(any(p >= 0.75 for _, p in ch))
        self.assertEqual(ch[-1][1], 0.0)

    def test_empty(self):
        self.assertEqual(plan_chunks("  "), [])

    def test_amount_not_split(self):
        # regressione: su GPU il taglio spezzava "dodici euro e cinquanta | centesimi"
        t = ("Il primo dicembre duemilaventisei alle diciotto e trenta il signor Rossi ha pagato dodici euro "
             "e cinquanta centesimi per tre virgola cinque chilometri di strada. Nel duemilaventicinque erano "
             "milleduecentocinquanta persone, oggi il quindici per cento in piu.")
        ch = [t for t, _ in plan_chunks(t)]
        self.assertTrue(any("dodici euro e cinquanta centesimi" in t for t in ch))
        from chunk_it import _BAD_END
        for t in ch[:-1]:
            last = re.sub(r"[^\w]", "", t.split()[-1].lower())
            self.assertNotIn(last, _BAD_END)


if __name__ == "__main__":
    unittest.main(verbosity=2)
