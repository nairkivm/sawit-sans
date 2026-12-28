"""Menulis aturan `calt` dari daftar frasa dan pemicu. Lihat docs/ARCHITECTURE.md."""

from .glyphs import END, FLAG, FLAGS, GOV, PRAISED, PRAISED_GOV
from .phrases import EXCEPT, GENERAL, SARCASM, NameTrigger, check_trigger, ordered_phrases

# Satu subtabel memakai offset 16 bit, jadi isinya harus di bawah 64 KB.
MAX_SUBTABLE = 48_000


def _cls(glyphs):
    return "[" + " ".join(glyphs) + "]"


def _marked(classes, lookup=""):
    """Deret glyph yang diproses aturan, masing-masing menjalankan `lookup`."""
    suffix = f" lookup {lookup}" if lookup else ""
    return " ".join(f"{name}'{suffix}" for name in classes)


def _phrase_classes(text):
    """Kelas glyph tiap karakter. Huruf terakhir setiap kata harus berupa `.end`."""
    return [
        # Spasi di dalam frasa juga cocok dengan tanda hubung: "omon omon", "omon-omon".
        "@GAP" if c == " " else f"@E_{c}" if after in ("", " ") else f"@L_{c}"
        for c, after in zip(text, [*text[1:], ""])
    ]


def phrase_rules(phrases):
    """Aturan lookup PHR, dari frasa terpanjang.

    Batas kata kanan sudah tersimpan di huruf `.end`, jadi tiap frasa cukup satu
    aturan. Kalau "gagal total" tidak cocok karena teksnya "gagal totalnya",
    "gagal" dicoba di urutan berikutnya.
    """
    rules, sizes, sarcastic = [], [], []
    for phrase in ordered_phrases(phrases):
        classes = _phrase_classes(phrase.text)
        if phrase.kind == SARCASM:
            sarcastic.append(f"sub @P {_marked(classes, f'FLAG{phrase.weight}')};")
            continue
        if phrase.kind == EXCEPT:
            rules.append(f"ignore sub {_marked(classes)};")
        else:
            context = "@G " if phrase.kind == GENERAL else ""
            rules.append(f"sub {context}{_marked(classes, f'FLAG{phrase.weight}')};")
        # Per glyph: 2 byte kelas dan 4 byte perintah FLAG. Sisanya kepala aturan.
        sizes.append(6 * len(classes) + 10)
    # @P dan @G sama-sama memuat `.duo`. Kalau keduanya di satu subtabel, fontTools
    # memakai format lambat untuk semua frasa.
    return [*sarcastic, *(["subtable;"] if sarcastic and rules else []), *_split(rules, sizes)]


def _split(rules, sizes):
    """Membagi aturan ke beberapa subtabel tanpa mengubah urutannya.

    Ukurannya dibuat rata, supaya tidak ada potongan yang mendekati batas.
    """
    total = sum(sizes)
    parts = -(-total // MAX_SUBTABLE)
    out, part, done = [], 0, 0
    for rule, size in zip(rules, sizes):
        if done * parts // total > part:
            part += 1
            out.append("subtable;")
        out.append(rule)
        done += size
    return out


def trigger_rules(triggers, lookup="TOGOV"):
    """Aturan lookup TRIG, BLOCK, dan PRAISE. Pemicu biasa boleh berakhiran, nama harus utuh.

    `ignore` milik sebuah nama juga menghentikan aturan sesudahnya, jadi nama yang
    menyambung hurufnya ("ayub" dan "ayu") harus lebih dulu. "ayu contoh" boleh
    belakangan: kalau "ayu" sudah cocok, konteksnya menyala sampai akhir kalimat.
    """
    names = {t for t in triggers if isinstance(t, NameTrigger)}
    plain = [t for t in triggers if not isinstance(t, NameTrigger)]
    rules = []
    # "{" dan "|" berada setelah "z".
    for text in plain + sorted(names, key=lambda n: n.replace(" ", "|") + "{"):
        classes = ["@GAP" if c == " " else f"@L_{c}" for c in check_trigger(text)]
        if text in names:
            rules.append(f"ignore sub {_marked(classes)} @LETTER;")
        rules.append(f"sub {_marked(classes, lookup)};")
    return rules


def _blocker_lookups(blockers):
    """Kata pemutus mematikan pemicu sampai akhir kalimat.

    Status "terputus" meminjam glyph `.flag`, yang belum dipakai sebelum PHR, jadi tidak
    butuh glyph baru. TRIG dan PROP tidak mengenali `.flag`, sehingga keduanya berhenti.
    """
    return [
        "lookup TOSTOP { sub @BODY by @S; } TOSTOP;",
        "lookup BLOCK {",
        "  ignore sub @LETTER @LETTER';",
        "  subtable;",
        *(f"  {rule}" for rule in trigger_rules(blockers, "TOSTOP")),
        "} BLOCK;",
        "lookup SPREAD { sub @S @BODY' lookup TOSTOP; } SPREAD;",
    ]


def _praise_lookups(praises):
    """Mengingat kata pujian di spasi, koma, angka, dan tanda hubung sesudahnya.

    Pujian disebarkan dengan `.gov` seperti pemicu, lalu KEEP memindahkannya ke `.puji`
    dan mengosongkan `.gov` untuk TRIG. Hurufnya tidak perlu mengingat, karena frasa
    selalu didahului salah satu glyph itu.
    """
    return [
        "lookup PRAISE {",
        "  ignore sub @LETTER @LETTER';",
        "  subtable;",
        *(f"  {rule}" for rule in trigger_rules(praises)),
        "} PRAISE;",
        "lookup PSPREAD { sub @G @B' lookup TOGOV; } PSPREAD;",
        "lookup KEEP { sub @LG by @PLAIN; sub @CG by @CP; } KEEP;",
    ]


def score_fea(body, upm):
    """Aturan GPOS `ss01`: huruf terakhir setiap frasa melebar 1 em per bobot.

    Selisih lebar teks dibagi ukuran huruf langsung menjadi skornya. Dua frasa selalu
    dipisah glyph tanpa tanda, jadi glyph bertanda terakhir adalah akhir frasanya.
    """
    lines = ["languagesystem DFLT dflt;", "languagesystem latn dflt;"]
    for weight, suffix in FLAGS.items():
        lines.append(f"@W{weight} = {_cls(n + suffix for n in body)};")
    for weight in FLAGS:
        lines.append(f"lookup ADD{weight} {{ pos @W{weight} <0 0 {weight * upm} 0>; }} ADD{weight};")
    lines += ["feature ss01 {", *(
        f"  ignore pos @W{w}' @W{w}; pos @W{w}' lookup ADD{w};" for w in FLAGS
    ), "} ss01;"]
    return "\n".join(lines) + "\n"


def build_fea(phrases, triggers, letters, body, blockers=(), praises=()):
    """`letters` memetakan a-z ke glyph kecil dan besar, `body` semua glyph berkembaran."""
    all_letters = [n for pair in letters.values() for n in pair]
    others = [n for n in body if n not in set(all_letters)]
    plain = [*body, *(n + PRAISED for n in others)]
    gov = [*(n + GOV for n in body), *(n + PRAISED_GOV for n in others)]
    originals = [*body, *others]  # pasangan `plain` dan `gov`, glyph demi glyph
    lines = ["languagesystem DFLT dflt;", "languagesystem latn dflt;"]
    for c, pair in letters.items():
        lines.append(f"@L_{c} = {_cls([*pair, *(n + GOV for n in pair)])};")
        lines.append(f"@E_{c} = {_cls(n + END for n in pair)};")
    # `subtable;` memisahkan penjaga batas kata kiri dari aturan lain. Tanpa itu kelas
    # @LETTER bertumpuk dengan @L_x, dan fontTools terpaksa menulis satu subtabel per
    # aturan, yang harus diperiksa satu per satu di setiap huruf.
    lines += [
        f"@GAP = {_cls(n + s for n in ('space', 'hyphen') for s in ('', GOV, PRAISED, PRAISED_GOV))};",
        f"@LETTER = {_cls([*all_letters, *(n + GOV for n in all_letters)])};",
        f"@PLAIN = {_cls(all_letters)};",
        f"@END = {_cls(n + END for n in all_letters)};",
        f"@C = {_cls(others)};",
        f"@LG = {_cls(n + GOV for n in all_letters)};",
        f"@CG = {_cls(n + GOV for n in others)};",
        f"@CP = {_cls(n + PRAISED for n in others)};",
        f"@P = {_cls(n + s for n in others for s in (PRAISED, PRAISED_GOV))};",
        f"@B = {_cls(plain)};",
        f"@G = {_cls(gov)};",
        f"@O = {_cls(originals)};",
        "@BG = [@B @G];",
        f"@BODY = {_cls(body)};",
        f"@S = {_cls(n + FLAG for n in body)};",
        "lookup TOGOV { sub @B by @G; } TOGOV;",
        f"lookup TOEND {{ sub @LETTER by {_cls([n + END for n in all_letters] * 2)}; }} TOEND;",
        *(f"lookup FLAG{weight} {{ sub @BG by {_cls([n + suffix for n in originals] * 2)}; "
          f"sub @END by {_cls(n + suffix for n in all_letters)}; }} FLAG{weight};"
          for weight, suffix in FLAGS.items()),
        *(_blocker_lookups(blockers) if blockers else ()),
        *(_praise_lookups(praises) if praises else ()),
        "lookup TRIG {",
        "  ignore sub @LETTER @LETTER';",
        "  subtable;",
        *(f"  {rule}" for rule in trigger_rules(triggers)),
        "} TRIG;",
        "lookup PROP { sub @G @B' lookup TOGOV; } PROP;",
        "lookup UNSTOP { sub @S by @BODY; } UNSTOP;",
        "lookup WORDEND {",
        "  ignore sub @LETTER' @LETTER;",
        "  sub @LETTER' lookup TOEND;",
        "} WORDEND;",
        "lookup PHR {",
        "  ignore sub @LETTER [@LETTER @END]';",
        "  subtable;",
        *(f"  {rule}" for rule in phrase_rules(phrases)),
        "} PHR;",
        "lookup CLEAN { sub @G by @O; sub @CP by @C; sub @END by @PLAIN; } CLEAN;",
        "feature calt {",
        "  lookup BLOCK; lookup SPREAD;" if blockers else "",
        "  lookup PRAISE; lookup PSPREAD; lookup KEEP;" if praises else "",
        "  lookup TRIG; lookup PROP; lookup UNSTOP; lookup WORDEND; lookup PHR; lookup CLEAN;",
        "} calt;",
    ]
    return "\n".join(lines) + "\n"
