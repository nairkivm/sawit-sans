"""Memadatkan GSUB yang sudah melewati 64 KB. Lihat docs/ARCHITECTURE.md.

Kalau aturan tidak muat dalam 64 KB, fontTools memindahkannya ke lookup Extension.
Di sana setiap aturan membawa salinan tabel Coverage (daftar glyph) sendiri, jadi
ukurannya melonjak. Modul ini menulis ulang isi Extension supaya aturan yang
berdekatan berbagi satu salinan. Aturan dan urutannya tidak berubah.
"""

import struct
from dataclasses import dataclass

from fontTools.ttLib.tables.DefaultTable import DefaultTable

EXTENSION = 7
SINGLE = 1
CHAIN = 6
# Offset ke Coverage hanya 16 bit, dihitung dari awal aturan.
MAX_OFFSET = 0xFFFF


@dataclass
class Rule:
    pointer: int  # letak subtabel Extension yang menunjuk ke aturan ini
    start: int  # letak aturan di data asal
    body: bytearray
    coverages: list  # pasangan (letak offset di body, isi Coverage)


def _u16(data, at):
    return struct.unpack_from(">H", data, at)[0]


def _coverage(data, at):
    kind, count = _u16(data, at), _u16(data, at + 2)
    return data[at : at + 4 + (2 if kind == 1 else 6) * count]


def _read_rule(data, pointer):
    kind = _u16(data, pointer + 2)
    start = pointer + struct.unpack_from(">I", data, pointer + 4)[0]
    form = _u16(data, start)
    if kind == SINGLE and form in (1, 2):
        slots = [2]
        end = start + 6 + (2 * _u16(data, start + 4) if form == 2 else 0)
    elif kind == CHAIN and form == 3:
        slots = []
        at = start + 2
        for _ in ("belakang", "masukan", "depan"):
            count = _u16(data, at)
            slots += [at + 2 + 2 * i - start for i in range(count)]
            at += 2 + 2 * count
        end = at + 2 + 4 * _u16(data, at)
    else:
        raise ValueError(f"GSUB tipe {kind} format {form} belum bisa dipadatkan")
    coverages = [(slot, _coverage(data, start + _u16(data, start + slot))) for slot in slots]
    return Rule(pointer, start, bytearray(data[start:end]), coverages)


def _extension_rules(data):
    lookups = _u16(data, 8)
    rules = []
    for i in range(_u16(data, lookups)):
        lookup = lookups + _u16(data, lookups + 2 + 2 * i)
        if _u16(data, lookup) == EXTENSION:
            rules += [
                _read_rule(data, lookup + _u16(data, lookup + 6 + 2 * j))
                for j in range(_u16(data, lookup + 4))
            ]
    return rules


def _groups(rules):
    """Membagi aturan ke kelompok yang masing-masing muat dalam jangkauan 16 bit."""
    group, seen, size = [], set(), 0
    for rule in rules:
        fresh = {c for _, c in rule.coverages} - seen
        added = len(rule.body) + sum(map(len, fresh))
        if group and size + added > MAX_OFFSET:
            yield group
            group, seen, size = [], set(), 0
            fresh = {c for _, c in rule.coverages}
            added = len(rule.body) + sum(map(len, fresh))
        group.append(rule)
        seen |= fresh
        size += added
    if group:
        yield group


def compact_gsub(data):
    """Mengembalikan data GSUB dengan aturan yang sama dan Coverage yang dipakai bersama."""
    data = bytes(data)
    rules = _extension_rules(data)
    if not rules:
        return data
    # fontTools menaruh semua isi Extension di ujung tabel.
    cut = min(rule.start for rule in rules)
    if any(rule.pointer >= cut for rule in rules):
        raise ValueError("Susunan GSUB tidak dikenali, isi Extension tidak berada di ujung")

    out = bytearray(data[:cut])
    for group in _groups(rules):
        base = len(out)
        places, shared = {}, bytearray()
        shared_start = sum(len(rule.body) for rule in group)
        for rule in group:
            for _, coverage in rule.coverages:
                if coverage not in places:
                    places[coverage] = shared_start + len(shared)
                    shared += coverage
        at = 0
        for rule in group:
            for slot, coverage in rule.coverages:
                struct.pack_into(">H", rule.body, slot, places[coverage] - at)
            struct.pack_into(">I", out, rule.pointer + 4, base + at - rule.pointer)
            out += rule.body
            at += len(rule.body)
        out += shared
    return bytes(out)


def compact_font(font):
    """Mengganti GSUB di `font` dengan versi padat.

    Tabelnya disimpan sebagai data jadi. Kalau disimpan sebagai objek GSUB biasa,
    fontTools akan mengompilasinya lagi dan salinannya kembali.
    """
    table = DefaultTable("GSUB")
    table.data = compact_gsub(font["GSUB"].compile(font))
    font["GSUB"] = table
