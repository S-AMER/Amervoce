"""Suddivisione del testo italiano lungo in blocchi per TTS, con pause.
Protegge abbreviazioni (Sig., Dott., ecc.), numeri decimali e iniziali, rispetta
paragrafi (pausa lunga), a capo (media), puntini di sospensione, frasi, virgole.
Restituisce [(testo, pausa_dopo_in_secondi), ...]. Solo libreria standard.
"""
import re

PAUSE = {"paragraph": 0.75, "line": 0.45, "ellipsis": 0.5, "sentence": 0.25, "clause": 0.12, "word": 0.0}
_ABBR = ("sig", "sigg", "dott", "prof", "ing", "avv", "dr", "ecc", "es", "pag", "cfr", "tel", "ca", "art",
         "sig.ra", "ss", "s", "n", "p", "pp", "vol", "cap", "fig")
_PROT = re.compile(r"\b(" + "|".join(re.escape(a) for a in _ABBR) + r")\.(?=\s*[a-zà-ù0-9A-Z])", re.I)
_SENT = re.compile(r"(?<=[.!?])\s+(?=[\"'«“(]?[A-ZÀ-Ù0-9])")
_CLAUSE = re.compile(r"(?<=[,;:])\s+")
_HARD = re.compile(r"(\n[ \t]*\n\s*)|([ \t]*\n[ \t]*)|(\s*(?:\.{3}|…)\s+)")

# parole con cui un blocco NON deve finire: il taglio spezzerebbe la frase
# (es. "...dodici euro e cinquanta" | "centesimi...", bug visto nel benchmark GPU)
_BAD_END = set("""e o di a da in con su per tra fra il lo la i gli le un uno una del dello della
dei degli delle al allo alla ai agli alle dal dallo dalla dai dagli dalle nel nello nella nei negli
nelle sul sullo sulla sui sugli sulle che come se non numero ore euro dollari sterline virgola
zero uno due tre quattro cinque sei sette otto nove dieci undici dodici tredici quattordici quindici
sedici diciassette diciotto diciannove venti trenta quaranta cinquanta sessanta settanta ottanta
novanta cento mille mila milioni miliardi primo prima secondo seconda terzo terza quarto quarta
quinto quinta sesto sesta settimo settima ottavo ottava nono nona decimo decima""".split())


def _safe_cut(words):
    """Indice di taglio entro words: arretra se l'ultima parola e' una parola
    da non lasciare in coda a un blocco. Mai sotto 1, mai piu' di 12 arretramenti."""
    cut = len(words)
    tries = 0
    while cut > 1 and words[cut - 1].lower().strip(".,;:!?") in _BAD_END and tries < 12:
        cut -= 1
        tries += 1
    return cut


def _units(seg, budget):
    prot = _PROT.sub(lambda m: m[1] + "\u0001", seg)
    out = []
    for s in _SENT.split(prot):
        s = s.replace("\u0001", ".").strip()
        if not s:
            continue
        if len(s) <= budget:
            out.append((s, PAUSE["sentence"]))
            continue
        for c in _CLAUSE.split(s):
            c = c.strip()
            if not c:
                continue
            if len(c) <= budget:
                out.append((c, PAUSE["clause"]))
                continue
            buf = []
            for w in c.split():
                if buf and len(" ".join(buf)) + 1 + len(w) > budget:
                    cut = _safe_cut(buf)
                    out.append((" ".join(buf[:cut]), PAUSE["word"]))
                    buf = buf[cut:]
                buf.append(w)
            if buf:
                out.append((" ".join(buf), PAUSE["clause"]))
    return out


def plan_chunks(text, first_max=110, max_chars=220, min_chars=25):
    text = (text or "").replace("\r\n", "\n").strip()
    if not text:
        return []
    pieces, pos = [], 0
    for m in _HARD.finditer(text):
        seg = text[pos:m.start()].strip()
        kind = "paragraph" if m.group(1) else "line" if m.group(2) else "ellipsis"
        if seg:
            pieces.append([seg + ("..." if kind == "ellipsis" else ""), PAUSE[kind]])
        elif pieces:
            pieces[-1][1] = max(pieces[-1][1], PAUSE[kind])
        pos = m.end()
    if text[pos:].strip():
        pieces.append([text[pos:].strip(), 0.0])
    chunks = []
    for seg, pause in pieces:
        budget = first_max if not chunks else max_chars
        buf, bp = "", 0.0
        for unit, up in _units(seg, budget):
            budget = first_max if not chunks else max_chars
            if buf and len(buf) + 1 + len(unit) > budget:
                chunks.append((buf, bp))
                buf = unit
            else:
                buf = (buf + " " + unit).strip()
            bp = up
        if buf:
            chunks.append((buf, pause if pause else bp))
    # unisce frammenti troppo corti con il successivo
    merged = []
    for t, p in chunks:
        if merged and len(merged[-1][0]) < min_chars and not merged[-1][0].endswith((".", "!", "?")):
            pt, _ = merged.pop()
            t = pt.rstrip(",; ") + ", " + t
        merged.append((t, p))
    if merged:
        merged[-1] = (merged[-1][0], 0.0)
    return merged
