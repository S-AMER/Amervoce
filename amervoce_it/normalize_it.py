"""Normalizzazione del testo italiano per TTS (numeri, ordinali, date, ore, valute,
percentuali, unita', abbreviazioni, romani). Solo libreria standard, gira su CPU.
Scritto da zero per Amervoce; l'idea (normalizzare prima del modello) e' quella
dei fine-tune di riferimento, il codice non e' copiato.
"""
import re

_U = ["zero", "uno", "due", "tre", "quattro", "cinque", "sei", "sette", "otto", "nove", "dieci",
      "undici", "dodici", "tredici", "quattordici", "quindici", "sedici", "diciassette",
      "diciotto", "diciannove"]
_T = ["", "", "venti", "trenta", "quaranta", "cinquanta", "sessanta", "settanta", "ottanta", "novanta"]


def _below_100(n):
    if n < 20:
        return _U[n]
    t, u = divmod(n, 10)
    w = _T[t]
    if u == 0:
        return w
    if u in (1, 8):          # ventuno, ventotto (cade la vocale)
        w = w[:-1]
    return w + ("tré" if u == 3 else _U[u])


def _below_1000(n):
    h, r = divmod(n, 100)
    out = "" if h == 0 else ("cento" if h == 1 else _U[h] + "cento")
    if r == 0:
        return out
    rest = _below_100(r)
    if h and (r == 8 or 80 <= r <= 89):  # centotto, centottanta (cade la "o" di cento)
        out = out[:-1]
    return out + rest


def number_to_words(n):
    """Cardinale italiano: 0 .. 999.999.999.999."""
    if n == 0:
        return "zero"
    if n < 0:
        return "meno " + number_to_words(-n)
    if n < 1000:
        return _below_1000(n)
    if n < 1_000_000:
        k, r = divmod(n, 1000)
        head = "mille" if k == 1 else _below_1000(k) + "mila"
        return head + (_below_1000(r) if r else "")
    if n < 1_000_000_000:
        m, r = divmod(n, 1_000_000)
        head = "un milione" if m == 1 else _below_1000(m) + " milioni"
        return head + (" " + number_to_words(r) if r else "")
    b, r = divmod(n, 1_000_000_000)
    head = "un miliardo" if b == 1 else _below_1000(b) + " miliardi"
    return head + (" " + number_to_words(r) if r else "")


def _fix_tre(s):
    # "tré" serve solo a marcare il -tre finale composto; nel parlato si scrive "tre"
    return s.replace("tré", "tre")


def cardinal(n):
    return _fix_tre(number_to_words(n))


_ORD_IRR = {1: "primo", 2: "secondo", 3: "terzo", 4: "quarto", 5: "quinto", 6: "sesto",
            7: "settimo", 8: "ottavo", 9: "nono", 10: "decimo"}


def ordinal(n, fem=False):
    if n in _ORD_IRR:
        w = _ORD_IRR[n]
    else:
        c = cardinal(n)
        if c[-1] in "aeio" and not c.endswith(("tre", "sei")):
            c = c[:-1]
        w = c + "esimo"
    return w[:-1] + "a" if fem else w


_ROMAN = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}


def roman_to_int(s):
    tot, prev = 0, 0
    for ch in reversed(s):
        v = _ROMAN[ch]
        tot += -v if v < prev else v
        prev = max(prev, v)
    return tot


MONTHS = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto",
          "settembre", "ottobre", "novembre", "dicembre"]
_MONTH_RE = "|".join(MONTHS)

ABBR = {
    "sig.": "signor", "sig.ra": "signora", "dott.": "dottor", "dott.ssa": "dottoressa",
    "prof.": "professor", "prof.ssa": "professoressa", "ing.": "ingegner", "avv.": "avvocato",
    "ecc.": "eccetera", "es.": "esempio", "p.es.": "per esempio", "pag.": "pagina",
    "cfr.": "confronta", "n.": "numero", "tel.": "telefono", "via": "via", "s.p.a.": "esse pi a",
    "s.r.l.": "esse erre elle", "dr.": "dottor",
}
UNITS = {  # simbolo: (singolare, plurale)
    "km": ("chilometro", "chilometri"), "m": ("metro", "metri"), "cm": ("centimetro", "centimetri"),
    "mm": ("millimetro", "millimetri"), "kg": ("chilo", "chili"), "g": ("grammo", "grammi"),
    "l": ("litro", "litri"), "ml": ("millilitro", "millilitri"), "gb": ("gigabyte", "gigabyte"),
    "mb": ("megabyte", "megabyte"), "kw": ("chilowatt", "chilowatt"), "kwh": ("chilowattora", "chilowattora"),
    "h": ("ora", "ore"), "min": ("minuto", "minuti"), "s": ("secondo", "secondi"),
}


def _num_from_it(s):
    """'1.250' -> 1250 ; '3,5' -> (3, '5')."""
    s = s.replace(" ", "")
    if "," in s:
        ip, fp = s.split(",", 1)
        return int(ip.replace(".", "") or 0), fp
    return int(s.replace(".", "")), None


def _say_num(s, masc_noun=False):
    ip, fp = _num_from_it(s)
    w = cardinal(ip)
    if masc_noun and ip == 1 and fp is None:
        w = "un"
    if fp is not None:
        w += " virgola " + (" ".join(cardinal(int(d)) for d in fp) if fp.startswith("0") or len(fp) > 2
                             else cardinal(int(fp)))
    return w


def _year(y):
    return cardinal(y)


def _hour(h):
    return "l'una" if h == 1 else ("mezzanotte" if h == 0 else "le " + cardinal(h))


_MASC_A = {"problema", "programma", "sistema", "schema", "tema", "cinema", "panorama", "dilemma",
           "diploma", "clima", "pianeta", "poeta", "profeta", "papa", "e", "a", "per", "di"}


def normalize(text):
    t = text
    # abbreviazioni (parola intera, prima del punto di fine frase non e' un problema: solo liste note)
    for k in sorted(ABBR, key=len, reverse=True):
        if "." in k:
            t = re.sub(r"(?<![\w.])" + re.escape(k) + ("" if k.endswith(".") else r"(?!\w)"), ABBR[k], t, flags=re.I)
    # email e URL: "chiocciola", "punto", "slash"
    def _web(m):
        w = m[0]
        w = re.sub(r"^https?://", "", w)
        return (w.replace("@", " chiocciola ").replace(".", " punto ").replace("/", " slash ")
                 .replace("-", " trattino ").replace("_", " underscore "))
    t = re.sub(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b|\b(?:https?://)?www\.[\w.-]+(?:/\S*)?", _web, t)
    # telefoni italiani: +39 333 123 4567 / 0332 123456 -> cifre a gruppi, lette una per una
    def _tel(m):
        digits = re.sub(r"\D", "", m[0])
        pre = "più " if m[0].startswith("+") else ""
        if m[0].startswith("+") and digits.startswith("39"):
            return pre + "trentanove " + " ".join(cardinal(int(d)) for d in digits[2:])
        return pre + " ".join(cardinal(int(d)) for d in digits)
    t = re.sub(r"(?<![\d.,/])(?:\+39[ ]?)?\b3\d{2}[ ]?\d{3}[ ]?\d{3,4}\b|(?<![\d.,/])\b0\d{1,3}[ ]?\d{5,8}\b", _tel, t)
    # date numeriche gg/mm/aaaa
    def _date(m):
        d, mo, y = int(m[1]), int(m[2]), int(m[3])
        if not (1 <= d <= 31 and 1 <= mo <= 12):
            return m[0]
        y = y + 2000 if y < 100 else y
        return ("primo" if d == 1 else cardinal(d)) + " " + MONTHS[mo - 1] + " " + _year(y)
    t = re.sub(r"\b(\d{1,2})[/.](\d{1,2})[/.](\d{4}|\d{2})\b", _date, t)
    # '1 dicembre 2026' / '1º dicembre'
    t = re.sub(r"\b1\s*[º°]?\s+(" + _MONTH_RE + r")\b", r"primo \1", t, flags=re.I)
    t = re.sub(r"\b(\d{1,2})\s+(" + _MONTH_RE + r")\s+(\d{4})\b",
               lambda m: cardinal(int(m[1])) + " " + m[2] + " " + _year(int(m[3])), t, flags=re.I)
    # ore: "18:30", "alle 9.15", "alle ore 8:05"
    def _time(m):
        lead, h, mi = m[1] or "", int(m[2]), int(m[3])
        if h > 24 or mi > 59 or (not lead and ":" not in m[0]):
            return m[0]
        if h == 24:
            h = 0
        base = "mezzanotte" if h == 0 else ("l'una" if h == 1 else "le " + cardinal(h))
        if lead.lower().startswith("alle ore") and h == 1:
            base = "l'una"
        elif lead.lower().startswith("alle") and h != 1 and h != 0:
            base = cardinal(h)  # "alle diciotto"
        elif lead.lower().startswith("all'"):
            base = "una"
        pre = {"alle ": "alle ", "alle ore ": "alle ore ", "all'": "all'"}.get(lead.lower(), "")
        return pre + base + ("" if mi == 0 else " e " + cardinal(mi))
    t = re.sub(r"\b(alle ore |alle |all')?(\d{1,2})[:.](\d{2})\b(?!\d)", _time, t, flags=re.I)
    # valute
    def _eur(m):
        amt = m[1] or m[2]
        ip, fp = _num_from_it(amt)
        out = ("un euro" if ip == 1 else cardinal(ip) + " euro")
        if fp and int(fp[:2].ljust(2, "0")) > 0:
            c = int(fp[:2].ljust(2, "0"))
            out += " e " + ("un centesimo" if c == 1 else cardinal(c) + " centesimi")
        return out
    t = re.sub(r"€\s?(\d[\d.]*(?:,\d+)?)|(\d[\d.]*(?:,\d+)?)\s?€", lambda m: _eur(m), t)
    t = re.sub(r"\$\s?(\d[\d.]*(?:,\d+)?)", lambda m: _say_num(m[1]) + " dollari", t)
    # percentuali
    t = re.sub(r"(\d[\d.]*(?:,\d+)?)\s?%", lambda m: _say_num(m[1]) + " per cento", t)
    # temperature
    t = re.sub(r"(-?\d[\d.]*(?:,\d+)?)\s?°\s?C\b",
               lambda m: ("meno " if m[1].startswith("-") else "") + _say_num(m[1].lstrip("-")) + " gradi", t)
    # ordinali 1°, 2ª, 3º
    t = re.sub(r"\b(\d+)\s?[º°]", lambda m: ordinal(int(m[1])), t)
    t = re.sub(r"\b(\d+)\s?ª", lambda m: ordinal(int(m[1]), fem=True), t)
    # unita' dopo numero
    def _unit(m):
        key = m[2].lower()
        ip, fp = _num_from_it(m[1])
        sing, plur = UNITS[key]
        if ip == 1 and fp is None:
            return ("un'" + sing if sing[0] in "aeiou" else ("un " + sing)) if sing != "ora" else "un'ora"
        return _say_num(m[1]) + " " + plur
    t = re.sub(r"(\d[\d.]*(?:,\d+)?)\s?(kwh|km|kw|kg|gb|mb|cm|mm|ml|min|[mglhs])\b(?!\w)", _unit, t, flags=re.I)
    # re secoli/sovrani in numeri romani dopo parola chiave
    t = re.sub(r"\b(secolo|Papa [A-Z]\w+|Giovanni|Paolo|Luigi|Enrico|Carlo|Vittorio Emanuele)\s+([IVXLCDM]+)\b",
               lambda m: m[1] + " " + ordinal(roman_to_int(m[2])), t)
    # "1" davanti a un sostantivo: un / una / un' (euristica: -a femminile, tranne eccezioni maschili in -a)
    def _one(m):
        w = m[1]
        if w.lower() in _MASC_A or not w.lower().endswith("a"):
            return "un " + w
        return ("un'" if w[0].lower() in "aeiou" else "una ") + w
    t = re.sub(r"(?<![\d.,])1\s+(?!(?:" + _MONTH_RE + r")\b)([a-zàèéìòù]+)\b", _one, t)
    # numeri con decimali e migliaia (restano)
    t = re.sub(r"\b\d{1,3}(?:\.\d{3})+(?:,\d+)?\b|\b\d+,\d+\b|\b\d+\b", lambda m: _say_num(m[0]), t)
    return re.sub(r"[ \t]{2,}", " ", t)


if __name__ == "__main__":
    import sys
    print(normalize(sys.stdin.read()))
