"""Musik dan bunyi trailer, seluruhnya disintesis di sini supaya bebas hak cipta."""

import wave

import numpy as np

RATE = 48000
BEAT = 0.5
# Nada bergaya pelog di D, dimainkan seperti bonang.
CHORDS = [(38, (62, 65, 69)), (34, (62, 65, 70)), (41, (60, 65, 69)), (36, (60, 64, 67))]
MELODY = [74, 0, 77, 81, 0, 77, 74, 0, 72, 0, 74, 77, 0, 74, 69, 0]


def hz(note):
    return 440 * 2 ** ((note - 69) / 12)


def clock(seconds):
    return np.arange(int(seconds * RATE)) / RATE


def add(track, at, sound, pan=0.0):
    start = int(at * RATE)
    sound = sound[: max(0, len(track) - start)]
    track[start : start + len(sound), 0] += sound * (1 - max(0, pan))
    track[start : start + len(sound), 1] += sound * (1 + min(0, pan))


def noise(rng, seconds, low, high):
    """Derau yang dibatasi ke satu rentang frekuensi."""
    count = int(seconds * RATE)
    spectrum = np.fft.rfft(rng.standard_normal(count))
    freqs = np.fft.rfftfreq(count, 1 / RATE)
    spectrum[(freqs < low) | (freqs > high)] = 0
    sound = np.fft.irfft(spectrum, count)
    return sound / np.abs(sound).max()


def kick():
    t = clock(0.32)
    return np.sin(2 * np.pi * (48 * t + 9 * (1 - np.exp(-t * 28)))) * np.exp(-t * 11)


def bell(note, length=1.1):
    t, f = clock(length), hz(note)
    tones = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 9)
    return tones * np.exp(-t * 4.5) * np.minimum(1, t / 0.003)


def pad(notes, seconds):
    t = clock(seconds)
    sound = sum(
        np.sin(2 * np.pi * hz(n) * detune * t) + 0.25 * np.sin(4 * np.pi * hz(n) * detune * t)
        for n in notes
        for detune in (0.997, 1.003)
    )
    return sound * np.minimum(1, t / 0.15) * np.minimum(1, (seconds - t) / 0.15) / len(notes)


def pop(note):
    t = clock(0.14)
    return np.sin(2 * np.pi * hz(note) * (t + 0.6 * t**2)) * np.exp(-t * 32)


def compose(cues):
    rng = np.random.default_rng(1)
    total, drop = cues["duration"], cues["drop"]
    count = int(total * RATE)
    music, drums, effects = (np.zeros((count, 2)) for _ in range(3))

    # Pembuka: detak pelan yang makin kencang sampai kartu nama muncul.
    for i in range(int(drop / 0.125)):
        at = i * 0.125
        level = 0.03 + 0.12 * (at / drop) ** 2
        add(music, at, bell(62 if i % 4 else 74, 0.25) * level, 0.4 * (-1) ** i)
    rise = clock(drop)
    add(music, 0, pad((50, 57, 62), drop) * 0.16 * (rise / drop) ** 1.5)
    swell = noise(rng, 1.4, 400, 6000)
    add(effects, drop - 1.4, swell * np.linspace(0, 1, len(swell)) ** 3 * 0.32)

    # Bagian utama: empat akor, masing-masing dua detik.
    at, step = drop, 0
    while at < total:
        bass, notes = CHORDS[step % 4]
        length = min(2.0, total - at)
        add(music, at, pad(notes, length) * 0.17)
        t = clock(length)
        low = np.sin(2 * np.pi * hz(bass) * t) + 0.4 * np.sin(4 * np.pi * hz(bass) * t)
        add(music, at, low * 0.2 * np.minimum(1, t / 0.02) * np.minimum(1, (length - t) / 0.05))
        at, step = at + 2.0, step + 1
    for i in range(int((total - 1.5 - drop) / 0.25)):
        note = MELODY[i % len(MELODY)]
        if note:
            add(music, drop + i * 0.25, bell(note) * 0.11, 0.35 * (-1) ** i)
    duck = np.ones(count)
    dip = 1 - 0.55 * np.exp(-clock(0.4) * 9)
    for i in range(int((total - 1.5 - drop) / BEAT)):
        at = drop + i * BEAT
        add(drums, at, kick() * 0.5)
        hat = noise(rng, 0.06, 6000, 14000)
        add(drums, at + 0.25, hat * np.exp(-clock(0.06) * 70) * 0.05)
        start = int(at * RATE)
        duck[start : start + len(dip)] = dip[: count - start]
    music *= duck[:, None]

    # Bunyi yang mengikuti gambar.
    for i, at in enumerate(cues["pops"]):
        add(effects, at, pop(74 + [0, 3, 5, 7, 10, 12][i]) * 0.26, -0.5 + i * 0.2)
    for at in cues["cuts"]:
        whoosh = noise(rng, 0.3, 500, 5000)
        add(effects, at - 0.15, whoosh * np.sin(np.linspace(0, np.pi, len(whoosh))) ** 2 * 0.12)
    for at in cues["clicks"]:
        tap = noise(rng, 0.03, 1200, 5000)
        add(effects, at, tap * np.exp(-clock(0.03) * 160) * 0.6)
    for at in cues["keys"]:
        tap = noise(rng, 0.045, 700, 3800)
        add(effects, at, tap * np.exp(-clock(0.045) * 110) * rng.uniform(0.35, 0.5), rng.uniform(-0.2, 0.2))
    for i in range(14):
        add(effects, cues["grow"] + 0.55 + i * 0.07, pop(62 + [0, 3, 5, 7, 10][i % 5] + 12 * (i // 5)) * 0.13, 0.6 * (-1) ** i)

    mix = np.tanh((music + drums + effects) * 1.25)
    mix[-int(1.5 * RATE) :] *= np.linspace(1, 0, int(1.5 * RATE))[:, None] ** 1.5
    # Puncak 0,5 setara kira-kira -15 LUFS, volume yang umum di media sosial.
    return mix / np.abs(mix).max() * 0.5


def write(path, cues):
    samples = (compose(cues) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as file:
        file.setnchannels(2)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes(samples.tobytes())
