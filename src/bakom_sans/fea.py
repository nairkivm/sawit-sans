"""Menulis aturan `calt` dari daftar frasa dan pemicu. Lihat docs/ARCHITECTURE.md."""

from .glyphs import FLAG, GOV
from .phrases import CLEAR, EXCEPT, GENERAL, check_trigger


def _cls(glyphs):
    return "[" + " ".join(glyphs) + "]"


def _char(c):
    # Spasi di dalam frasa juga cocok dengan tanda hubung: "omon omon", "omon-omon".
    return "@GAP" if c == " " else f"@L_{c}"


def _marked(text, lookup=""):
    """Deret glyph yang diproses aturan, masing-masing menjalankan `lookup`."""
    suffix = f" lookup {lookup}" if lookup else ""
    return " ".join(f"{_char(c)}'{suffix}" for c in text)


def _plain(text):
    return " ".join(_char(c) for c in text)


def _apply(phrase, lookahead=""):
    """Aturan yang menandai (atau mengecualikan) satu frasa."""
    tail = f" {lookahead}" if lookahead else ""
    if phrase.kind == EXCEPT:
        return f"ignore sub {_marked(phrase.text)}{tail};"
    context = "@G " if phrase.kind == GENERAL else ""
    return f"sub {context}{_marked(phrase.text, 'FLAG')}{tail};"


def phrase_rules(phrases):
    """Aturan lookup PHR, dari frasa terpanjang.

    Setiap frasa didahului penjaga batas kata kanan. Penjaga hanya melewati satu
    glyph supaya frasa lain di dalamnya masih diperiksa. Kalau ada frasa lebih
    pendek yang mulai di titik yang sama ("gagal" di dalam "gagal totalnya"),
    frasa pendek itu dicoba dulu sebelum penjaga berlaku.
    """
    # Untuk teks yang sama, `kecuali` menang, lalu `jelas`.
    priority = {EXCEPT: 0, CLEAR: 1, GENERAL: 2}
    ordered = sorted(phrases, key=lambda p: (-len(p.text), priority[p.kind], p.text))
    by_text = {}
    for p in ordered:
        by_text.setdefault(p.text, p)

    rules = []
    for text, phrase in by_text.items():
        words = text.split(" ")
        for count in range(len(words) - 1, 0, -1):
            shorter = by_text.get(" ".join(words[:count]))
            if shorter:
                rest = text[len(shorter.text):]
                rules.append(_apply(shorter, f"{_plain(rest)} @LETTER"))
        after_first = f"{_plain(text[1:])} " if len(text) > 1 else ""
        rules.append(f"ignore sub {_marked(text[0])} {after_first}@LETTER;")
        rules.append(_apply(phrase))
    return rules


def build_fea(phrases, triggers, letters, body):
    """`letters` memetakan a-z ke glyph kecil dan besar, `body` semua glyph berkembaran."""
    all_letters = [n for pair in letters.values() for n in pair]
    lines = ["languagesystem DFLT dflt;", "languagesystem latn dflt;"]
    for c, pair in letters.items():
        lines.append(f"@L_{c} = {_cls([*pair, *(n + GOV for n in pair)])};")
    lines += [
        f"@GAP = [space space{GOV} hyphen hyphen{GOV}];",
        f"@LETTER = {_cls([*all_letters, *(n + GOV for n in all_letters)])};",
        f"@B = {_cls(body)};",
        f"@G = {_cls(n + GOV for n in body)};",
        "@BG = [@B @G];",
        f"@F = {_cls([n + FLAG for n in body] * 2)};",
        "lookup TOGOV { sub @B by @G; } TOGOV;",
        "lookup FLAG { sub @BG by @F; } FLAG;",
        "lookup TRIG {",
        "  ignore sub @LETTER @LETTER';",
        *(f"  sub {_marked(check_trigger(t), 'TOGOV')};" for t in triggers),
        "} TRIG;",
        "lookup PROP { sub @G @B' lookup TOGOV; } PROP;",
        "lookup PHR {",
        "  ignore sub @LETTER @LETTER';",
        *(f"  {rule}" for rule in phrase_rules(phrases)),
        "} PHR;",
        "lookup CLEAN { sub @G by @B; } CLEAN;",
        "feature calt { lookup TRIG; lookup PROP; lookup PHR; lookup CLEAN; } calt;",
    ]
    return "\n".join(lines) + "\n"
