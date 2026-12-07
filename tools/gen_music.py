#!/usr/bin/env python3
"""Generates every audio asset of KESTREL from code.

Run from anywhere:  python3 tools/gen_music.py

Writes the instruments, the songs and the sound effects as Clementina JSON
assets, and src/gen/music.inc (jingle lengths and the largest compiled song).
All music is original to this project.

Voices in every song: 0 lead, 1 harmony / arpeggio / counter-line, 2 bass,
3 percussion. Sound effects borrow voice 3 during play, so voice 3 only
carries rhythm and uses pan 0.

The compiled sizes come from a port of compileSong in the SDK's
@clementina/assets package (packages/assets/src/audio.ts): opcode for opcode,
the same bytes the Builder uploads to MIA. Sound sizes follow encodeSoundFile.
"""
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BAR = 16          # every song: 4/4, 4 steps a beat
SPB = 4
SLOT_BYTES = 6144
SOUND_MAX_BYTES = 1024


def write(path, obj):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w") as f:
        json.dump(obj, f, separators=(",", ":"))
        f.write("\n")


# ---------------------------------------------------------------------------
# Pitches: semitones from C0 (A4 = 57), as the song format counts them.
# ---------------------------------------------------------------------------
NAMES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def n(s):
    base = NAMES[s[0]]
    i = 1
    while s[i] in "#b":
        base += 1 if s[i] == "#" else -1
        i += 1
    return base + 12 * int(s[i:])


def pc_of(s):
    base = NAMES[s[0]]
    for ch in s[1:]:
        base += 1 if ch == "#" else -1
    return base % 12


# ---------------------------------------------------------------------------
# Instruments. wave: WAVEFORM bits, combinable.
# Rates (MIA): attack 0 = 2 ms, 1 = 8, 2 = 16, 3 = 24, 4 = 38 ... ms;
# decay/release 1 = 24 ms, 2 = 48, 3 = 72, 4 = 114, 5 = 168, 6 = 204,
# 7 = 240, 8 = 300 ms. Sustain is a level 0..15.
# ---------------------------------------------------------------------------
# WAVEFORM bits.
SINE, TRI, SAW, PULSE, NOISE = 0x08, 0x10, 0x20, 0x40, 0x80

INSTR = {
    # leads: brass for the fanfares, softer ones under gameplay
    "brass":  dict(wave=PULSE, pulse=100, attack=1, decay=5, sustain=10, release=3, volume=160),
    "horn":   dict(wave=PULSE, pulse=116, attack=1, decay=5, sustain=8, release=3, volume=118),
    "reed":   dict(wave=PULSE, pulse=44, attack=1, decay=5, sustain=9, release=3, volume=100),
    "flute":  dict(wave=TRI, pulse=128, attack=2, decay=6, sustain=10, release=5, volume=215),
    "grit":   dict(wave=SAW, pulse=128, attack=0, decay=5, sustain=8, release=3, volume=92),
    # harmony
    "pluck":  dict(wave=PULSE, pulse=64, attack=0, decay=3, sustain=0, release=2, volume=105),
    "arp":    dict(wave=PULSE, pulse=48, attack=0, decay=3, sustain=4, release=2, volume=82),
    "clank":  dict(wave=PULSE, pulse=24, attack=0, decay=2, sustain=2, release=1, volume=100),
    "bell":   dict(wave=SINE, pulse=128, attack=0, decay=6, sustain=2, release=5, volume=150),
    "pad":    dict(wave=TRI, pulse=128, attack=6, decay=8, sustain=10, release=7, volume=150),
    # bass
    "bass":   dict(wave=TRI, pulse=128, attack=0, decay=4, sustain=10, release=2, volume=240),
    "bassp":  dict(wave=TRI, pulse=128, attack=0, decay=3, sustain=5, release=2, volume=245),
    "bsaw":   dict(wave=SAW, pulse=128, attack=0, decay=3, sustain=7, release=2, volume=118),
    # percussion (voice 3). Snare, ghost and hats share one envelope, so
    # moving between them costs a volume byte; the kick's wave and envelope
    # differ, so each kick and the hit after it re-send the voice settings,
    # and after a sound effect has used voice 3 the kit is whole again by
    # the next kick.
    "kick":   dict(wave=TRI, pulse=128, attack=0, decay=3, sustain=0, release=1, volume=255),
    "snare":  dict(wave=NOISE, pulse=128, attack=0, decay=2, sustain=0, release=2, volume=125),
    "ghost":  dict(wave=NOISE, pulse=128, attack=0, decay=2, sustain=0, release=2, volume=72),
    "hat":    dict(wave=NOISE, pulse=128, attack=0, decay=2, sustain=0, release=2, volume=50),
    "ohat":   dict(wave=NOISE, pulse=128, attack=0, decay=4, sustain=0, release=3, volume=50),
}
for name, v in INSTR.items():
    write("assets/instruments/%s.instrument.json" % name,
          dict(format="clementina-instrument", version=2, id="instrument:" + name,
               name=name.capitalize(), **v))

RELEASE_MS = [6, 24, 48, 72, 114, 168, 204, 240, 300, 750, 1500, 2400, 3000, 9000, 15000, 24000]


# ---------------------------------------------------------------------------
# Notation. A part is text: tokens "C5:4" (pitch : steps), "r:2" (rest);
# the duration may be left out to repeat the previous one; "^" before a note
# makes it legato (a TIE: new pitch, no new attack); "|" checks a bar line.
# ---------------------------------------------------------------------------
def parse(text):
    out, dur, total = [], None, 0
    for tok in text.split():
        if tok == "|":
            assert total % BAR == 0, "bar line at step %d in: %s" % (total, text[:70])
            continue
        legato = tok.startswith("^")
        tok = tok.lstrip("^")
        if ":" in tok:
            name, d = tok.split(":")
            dur = int(d)
        else:
            name = tok
        out.append((None if name == "r" else n(name), dur, legato))
        total += dur
    return out


class Voice:
    def __init__(self, pan=0):
        self.pan = pan
        self.notes = []
        self.step = 0

    def note(self, pitch, length, instr, legato=False):
        if pitch is not None:
            assert 0 <= pitch <= 95, pitch
            nt = {"step": self.step, "length": length, "pitch": pitch, "instrumentId": "instrument:" + instr}
            if legato:
                nt["legato"] = True
            self.notes.append(nt)
        self.step += length

    def add(self, text, instr, tr=0):
        for p, d, leg in parse(text):
            self.note(None if p is None else p + tr, d, instr, leg)

    def rest(self, steps):
        self.step += steps

    def asset(self):
        return {"pan": self.pan, "notes": self.notes}


QUALITIES = [("maj7", [0, 4, 7, 11]), ("m7b5", [0, 3, 6, 10]), ("m7", [0, 3, 7, 10]), ("dim", [0, 3, 6]),
             ("sus4", [0, 5, 7]), ("sus2", [0, 2, 7]), ("m", [0, 3, 7]),
             ("7", [0, 4, 7, 10]), ("5", [0, 7]), ("", [0, 4, 7])]


def chord(name):
    bass = None
    if "/" in name:
        name, bass = name.split("/")
    i = 1
    while i < len(name) and name[i] in "#b":
        i += 1
    root = pc_of(name[:i])
    rest = name[i:]
    for q, iv in QUALITIES:
        if rest == q:
            pcs = [(root + x) % 12 for x in iv]
            return root, pcs, (pc_of(bass) if bass else root), iv
    raise ValueError(name)


def near(pc, center):
    return center - 6 + ((pc - (center - 6)) % 12)


def voiced(name, center):
    _, pcs, _, _ = chord(name)
    return sorted(near(pc, center) for pc in pcs)


def prog(text, tr=0):
    """'C:16 G/B:8 Am:8' -> [(name, steps)]; '|' checks bars."""
    out, total = [], 0
    for tok in text.split():
        if tok == "|":
            assert total % BAR == 0, "progression bar line at %d" % total
            continue
        name, d = tok.split(":")
        out.append((name, int(d)))
        total += int(d)
    return out


def arp(voice, chords, pattern, rate, instr, center, hold=False):
    """Chord tones near center, one per `rate` steps, picked by pattern
    (index k >= tones wraps up an octave; None is silence, or with hold the
    previous note carries on). The pattern runs on the song's clock."""
    for name, steps in chords:
        tones = voiced(name, center)
        end = voice.step + steps
        while voice.step < end:
            k = pattern[(voice.step // rate) % len(pattern)]
            ln = min(rate, end - voice.step)
            if k is None:
                voice.rest(ln)
                continue
            if hold:
                while voice.step + ln < end and pattern[((voice.step + ln) // rate) % len(pattern)] is None:
                    ln += min(rate, end - voice.step - ln)
            pitch = tones[k % len(tones)] + 12 * (k // len(tones))
            voice.note(pitch, ln, instr)


def guide(voice, chords, rate, instr, start):
    """A counter-line of held chord tones: at each chord the tone nearest the
    one before (a common tone stays), struck again every `rate` steps."""
    prev = start
    for name, steps in chords:
        _, pcs, _, _ = chord(name)
        cands = [near(pc, prev) for pc in pcs]
        prev = min(cands, key=lambda p: (abs(p - prev), p))
        left = steps
        while left > 0:
            ln = min(rate, left)
            voice.note(prev, ln, instr)
            left -= ln


def bassline(voice, chords, pattern, instr, low=28):
    """pattern: [(degree, steps)], restarting at each chord. Degrees: R root,
    O octave, 5 fifth, 3 third, 7 seventh, L5 fifth below, r rest. The root
    sits in [low, low+11]; a slash chord's bass replaces R."""
    for name, steps in chords:
        root, pcs, bass_pc, iv = chord(name)
        r = low + ((bass_pc - low) % 12)
        rr = low + ((root - low) % 12)
        third = rr + (iv[1] if len(iv) > 2 else 4)
        fifth = rr + (6 if iv[:3] == [0, 3, 6] else 7)
        seventh = rr + (iv[3] if len(iv) > 3 and iv[3] > 7 else 10)
        deg = {"R": r, "O": r + 12, "5": fifth, "3": third, "7": seventh, "L5": fifth - 12, "O5": fifth + 12}
        used = 0
        while used < steps:
            for d, ln in pattern:
                if used >= steps:
                    break
                ln = min(ln, steps - used)
                if d == "r":
                    voice.rest(ln)
                else:
                    voice.note(deg[d], ln, instr)
                used += ln


# Drum kit: char -> (instrument, pitch).
KIT = {
    "k": ("kick", 31), "t": ("kick", 43), "T": ("kick", 36),
    "s": ("snare", 40), "g": ("ghost", 38), "h": ("hat", 47), "x": ("hat", 34), "o": ("ohat", 47),
}


def drums(voice, bars):
    """bars: 16-char strings, one char a step: a hit, or '.' to let the last
    hit ring (the kit's sustain is 0, so the track needs no rests)."""
    for b in bars:
        assert len(b) % BAR == 0 or len(bars) == 1, b
    text = "".join(bars)
    start = voice.step
    hits = [(i, c) for i, c in enumerate(text) if c != "."]
    if hits[0][0] > 0:
        voice.rest(hits[0][0])
    for j, (i, c) in enumerate(hits):
        end = hits[j + 1][0] if j + 1 < len(hits) else len(text)
        instr, pitch = KIT[c]
        voice.step = start + i
        voice.note(pitch, end - i, instr)
    voice.step = start + len(text)


# ---------------------------------------------------------------------------
# Song compiler size: a port of compileSong (SDK packages/assets/src/audio.ts).
# ---------------------------------------------------------------------------
TICKS = 24000
OP_END, OP_NOTE, OP_REST, OP_WAVE, OP_ADSR, OP_PAN, OP_VOL, OP_PULSE, OP_JUMP, OP_TIE = range(10)


def js_round(x):
    return int(math.floor(x + 0.5))


def note_freq(p):
    return min(65535, max(0, js_round(440 * 2 ** ((p - 57) / 12) * 16)))


def compile_song(s):
    at = lambda step: js_round(step * TICKS * 60 / (s["bpm"] * s["stepsPerBeat"]))
    length, loop = s["length"], s.get("loopStart")
    tracks = []
    for v in s["voices"]:
        if not v["notes"]:
            tracks.append(b"")
            continue
        segs, cur = [], 0
        for nt in v["notes"]:
            if nt["step"] > cur:
                segs.append([cur, nt["step"], None, False])
            segs.append([nt["step"], nt["step"] + nt["length"], nt, False])
            cur = nt["step"] + nt["length"]
        if cur < length:
            segs.append([cur, length, None, False])
        loop_seg = 0
        if loop is not None:
            for k, sg in enumerate(segs):
                if sg[0] < loop < sg[1]:
                    segs[k:k + 1] = [[sg[0], loop, sg[2], sg[3]], [loop, sg[1], sg[2], True]]
                    break
            loop_seg = next(k for k, sg in enumerate(segs) if sg[0] >= loop)
        out = [OP_PAN, v["pan"] & 255]
        state, gate, loop_off = {}, False, None

        def timed(op, samples, freq=0):
            while samples > 0:
                out.append(op)
                if op != OP_REST:
                    out.extend([freq & 255, freq >> 8])
                d = min(samples, 0xFFFFFF)
                out.extend([d & 255, (d >> 8) & 255, (d >> 16) & 255])
                samples -= 0xFFFFFF
                if op == OP_NOTE:
                    op = OP_TIE

        for k, (a, b, nt, cont) in enumerate(segs):
            if loop is not None and k == loop_seg:
                loop_off = len(out)
                state, gate = {}, None
            samples = at(b) - at(a)
            if nt is None:
                timed(OP_REST, samples)
                gate = False
                continue
            ins = INSTR[nt["instrumentId"].split(":")[1]]
            tie = (cont or nt.get("legato", False)) and gate is not False
            for key, op, vals in (("wave", OP_WAVE, [ins["wave"]]),
                                  ("adsr", OP_ADSR, [ins["attack"] << 4 | ins["decay"], ins["sustain"] << 4 | ins["release"]]),
                                  ("pulse", OP_PULSE, [ins["pulse"]]), ("volume", OP_VOL, [ins["volume"]])):
                val = tuple(vals)
                if state.get(key) == val:
                    continue
                state[key] = val
                out.append(op)
                out.extend(vals)
            timed(OP_TIE if tie else OP_NOTE, samples, note_freq(nt["pitch"]))
            gate = True
        if loop_off is not None:
            out.append(OP_JUMP)
            rel = (loop_off - (len(out) + 3)) & 0xFFFFFF
            out.extend([rel & 255, (rel >> 8) & 255, (rel >> 16) & 255])
        else:
            out.append(OP_END)
        tracks.append(bytes(out))
    return tracks


# ---------------------------------------------------------------------------
# A check of the note lists: lead and harmony notes on a beat that last a
# beat or more should be chord tones (or a 9th); lead against harmony should
# not hold a minor 2nd / major 7th / tritone together on a beat.
# ---------------------------------------------------------------------------
WARNINGS = []


def check(ident, voices, chords):
    timeline = []
    for name, steps in chords:
        timeline += [chord(name)[1]] * steps
    for vi in (0, 1):
        for nt in voices[vi].notes:
            st = nt["step"]
            if st >= len(timeline) or st % 4 or nt["length"] < 4:
                continue
            pcs = timeline[st]
            pc = nt["pitch"] % 12
            ok = pc in pcs or (pc - pcs[0]) % 12 == 2
            if not ok:
                WARNINGS.append("%s v%d step %d (bar %d): pitch %d not in chord %s" % (
                    ident, vi, st, st // BAR, nt["pitch"], pcs))

    def sounding(v, step):
        for nt in v.notes:
            if nt["step"] <= step < nt["step"] + nt["length"]:
                return nt["pitch"]
        return None
    for step in range(0, voices[0].step, 4):
        a, b = sounding(voices[0], step), sounding(voices[1], step)
        if a is not None and b is not None and abs(a - b) % 12 in (1, 11, 6):
            WARNINGS.append("%s step %d (bar %d): lead %d vs harmony %d" % (ident, step, step // BAR, a, b))


SONGS = {}


def song(ident, name, bpm, voices, chords, loop=None):
    length = voices[0].step
    for i, v in enumerate(voices):
        assert v.step == length, (ident, i, v.step, length)
    assert len(voices) == 4 and all(v.notes for v in voices), ident
    assert sum(s for _, s in chords) == length, (ident, sum(s for _, s in chords), length)
    assert voices[3].pan == 0
    assert all(nt["instrumentId"].split(":")[1] in ("kick", "snare", "ghost", "hat", "ohat")
               for nt in voices[3].notes), ident
    check(ident, voices, chords)
    s = {"format": "clementina-song", "version": 1, "id": "song:" + ident, "name": name, "bpm": bpm,
         "stepsPerBeat": SPB, "beatsPerBar": 4, "length": length,
         "voices": [v.asset() for v in voices]}
    if loop is not None:
        s["loopStart"] = loop
    write("assets/songs/%s.song.json" % ident, s)
    tracks = compile_song(s)
    size = sum(len(t) for t in tracks)
    seconds = length * 60.0 / (bpm * SPB)
    rel = max(RELEASE_MS[INSTR[nt["instrumentId"].split(":")[1]]["release"]]
              for v in s["voices"] for nt in v["notes"])
    SONGS[ident] = dict(name=name, bpm=bpm, steps=length, seconds=seconds, loop=loop,
                        loop_seconds=(length - loop) * 60.0 / (bpm * SPB) if loop is not None else None,
                        bytes=size, tracks=[len(t) for t in tracks], release_ms=rel)


def four():
    """lead (left), harmony (right), bass (centre), percussion (centre)."""
    return Voice(-16), Voice(20), Voice(0), Voice(0)


# ===========================================================================
# TITLE - E minor, a climbing call over i-VI-III-VII, lifting to G major in
# B. 116 bpm. Intro 2, A 8, B 8, A 8; loops to A.
# ===========================================================================
TITLE_A = ("B4:2 E5:2 G5:2 B5:6 A5:2 G5:2 | A5:3 G5:1 E5:4 C5:8 | D5:2 G5:2 B5:2 D6:6 A5:2 B5:2 |"
           " A5:8 F#5:4 D5:4 | E5:2 G5:2 B5:2 E6:6 D6:2 B5:2 | C6:3 B5:1 A5:4 E5:8 |"
           " F#5:3 G5:1 A5:2 B5:2 C6:2 B5:2 A5:2 F#5:2 | E5:12 r:4 |")
TITLE_PA = "Em:16 | C:16 | G:16 | D:16 | Em:16 | Am:16 | D:16 | Em:16"


def title():
    m, h, b, d = four()
    I = "Em:16 | Em:16"
    B = "C:16 | D:16 | Bm:16 | Em:16 | C:16 | D:16 | B7:16 | B7:16"
    m.add("r:16 | r:8 B4:2 D5:2 E5:2 F#5:2 |", "flute")
    m.add(TITLE_A, "brass")
    m.add("G5:4 E5:4 C6:6 B5:2 | A5:4 F#5:4 D6:6 C6:2 | B5:4 F#5:4 D5:4 F#5:4 | G5:4 B5:4 E6:8 |"
          " E6:4 D6:4 C6:4 G5:4 | A5:4 D6:4 F#6:6 E6:2 | D#6:4 B5:4 F#5:4 A5:4 | B5:8 D#6:4 F#6:4 |", "brass")
    m.add(TITLE_A, "brass")
    arp(h, prog(I), [0, 1, 2, 3, 2, 1, 0, 1], 2, "bell", 64)
    arp(h, prog(TITLE_PA), [None, 0, 1, 2, None, 2, 1, 0], 2, "arp", 60)
    guide(h, prog(B), 8, "pad", 62)
    arp(h, prog(TITLE_PA), [0, 1, 2, 3, 2, 1, 2, 1], 2, "arp", 62)
    bassline(b, prog(I), [("R", 8), ("5", 8)], "bass", low=28)
    bassline(b, prog(TITLE_PA), [("R", 3), ("R", 3), ("5", 2), ("O", 4), ("5", 4)], "bass", low=28)
    bassline(b, prog(B), [("R", 6), ("5", 2), ("O", 4), ("5", 4)], "bass", low=28)
    bassline(b, prog(TITLE_PA), [("R", 2), ("O", 2)], "bass", low=28)
    beat, alt, fill = "k...s..kk...s...", "k...s..kk.k.s..s", "k...s..kk.s.ssss"
    space = "k.h.h.h.s.h.h.h."
    drums(d, ["k...............", "k.......s.s.ssss"])
    drums(d, [beat, beat, beat, alt, beat, beat, beat, fill])
    drums(d, [space, space, space, space, space, space, "k.s.k.s.k.s.ssss", "s.s.s.s.ssssssss"])
    drums(d, [beat, beat, beat, alt, beat, beat, beat, fill])
    song("title", "Title", 116, [m, h, b, d], prog(I + " | " + TITLE_PA + " | " + B + " | " + TITLE_PA),
         loop=2 * BAR)


# ===========================================================================
# PATROL - A minor / D dorian colour, quiet and steady under the shooting.
# 100 bpm. A 8, B 8, A 8; loops to 0 (57.6 s).
# ===========================================================================
def patrol():
    m, h, b, d = four()
    A = "Am:16 | F:16 | G:16 | Em:16 | Am:16 | F:16 | Dm:16 | E:16"
    B = "Dm:16 | Am:16 | Bb:16 | F:16 | Dm:16 | Am:16 | Bb:16 | E:16"
    melA = ("A4:8 C5:4 E5:4 | F5:8 C5:4 A4:4 | D5:8 B4:4 G4:4 | E5:12 r:4 | A5:8 E5:4 C5:4 |"
            " F5:6 E5:2 C5:8 | D5:4 F5:4 A5:4 F5:4 | E5:8 G#4:8 |")
    m.add(melA, "flute")
    m.add("D5:4 F5:4 A5:8 | E5:4 A5:4 C6:8 | D6:6 C6:2 Bb5:4 F5:4 | A5:8 F5:4 C5:4 | D5:4 A5:4 F5:8 |"
          " E5:4 C5:4 A4:8 | Bb4:4 D5:4 F5:4 D5:4 | E5:8 B4:4 G#4:4 |", "horn")
    m.add(melA, "flute")
    arp(h, prog(A), [0, None, 2, None, 1, None, 2, None], 2, "bell", 64)
    arp(h, prog(B), [0, 1, 2, 1], 2, "arp", 60)
    arp(h, prog(A), [None, 2, None, 1, None, 0, None, 1], 2, "bell", 64)
    bassline(b, prog(A), [("R", 2), ("R", 2), ("O", 2), ("R", 2)], "bassp", low=28)
    bassline(b, prog(B), [("R", 2), ("O", 2), ("5", 2), ("O", 2)], "bassp", low=26)
    bassline(b, prog(A), [("R", 2), ("R", 2), ("O", 2), ("R", 2)], "bassp", low=28)
    p, q = "k.h.x.h.k.h.x.hh", "k.h.x.h.k.kkx.h."
    drums(d, [p, p, p, q, p, p, p, "k.h.x.h.k.x.x.xx"])
    drums(d, [p, q, p, q, p, q, p, "k.x.k.x.x.x.xxxx"])
    drums(d, [p, p, p, q, p, p, p, "k.h.x.h.k.x.x.xx"])
    song("patrol", "Patrol", 100, [m, h, b, d], prog(A + " | " + B + " | " + A), loop=0)


# ===========================================================================
# Jingles (no loop).
# ===========================================================================
def jingles():
    # START: E minor rising to an E major close, 144 bpm, 3 bars (5.0 s)
    m, h, b, d = four()
    m.add("E5:2 E5:1 E5:1 G5:2 B5:2 E6:4 D6:2 B5:2 | C6:2 C6:1 C6:1 E6:2 G6:2 F#6:4 D6:4 | E6:16", "brass")
    h.add("B4:2 B4:1 B4:1 E5:2 G5:2 B5:4 G5:2 E5:2 | G5:2 G5:1 G5:1 C6:2 E6:2 D6:4 A5:4 | G#5:16", "pluck")
    b.add("E2:4 B2:4 E2:4 B2:4 | C3:4 G2:4 D3:4 A2:4 | E2:16", "bass")
    drums(d, ["k...s.s.k.k.s.ss", "k.k.s.k.k.k.ssss", "k..............."])
    song("start", "Start", 144, [m, h, b, d], prog("Em:8 G:8 | C:8 D:8 | E:16"))

    # BONUS: bright G major call, 140 bpm, 2 bars (3.4 s)
    m, h, b, d = four()
    m.add("G5:2 A5:2 B5:2 D6:2 G6:4 D6:2 B5:2 | C6:2 E6:2 G6:2 E6:2 D6:8", "brass")
    h.add("B4:4 D5:4 G5:4 D5:4 | E5:4 G5:4 F#5:8", "pluck")
    b.add("G2:4 D3:4 G2:4 D3:4 | C3:4 C3:4 D3:8", "bass")
    drums(d, ["k.h.s.h.k.h.s.ss", "k.s.k.s.k...s..."])
    song("bonus", "Bonus", 140, [m, h, b, d], prog("G:16 | C:8 D:8"))

    # TALLY: E minor to a B major half close, 132 bpm, 2 bars (3.6 s)
    m, h, b, d = four()
    m.add("E5:2 G5:2 B5:2 E6:2 D6:2 B5:2 G5:4 | A5:2 C6:2 E6:2 A6:2 B5:8", "horn")
    h.add("B4:4 G4:4 B4:4 D5:4 | C5:4 E5:4 D#5:8", "pluck")
    b.add("E2:4 B2:4 G2:4 D3:4 | A2:4 E3:4 B2:8", "bassp")
    drums(d, ["k.h.s.h.k.h.s.h.", "k.h.s.s.k......."])
    song("tally", "Tally", 132, [m, h, b, d], prog("Em:8 G:8 | Am:8 B:8"))

    # SNARED: an uneasy E minor turn, 90 bpm, 1 bar (2.7 s)
    m, h, b, d = four()
    m.add("E5:3 D#5:1 E5:2 F5:2 E5:4 B4:4", "reed")
    h.add("G4:8 G4:4 F#4:4", "pad")
    b.add("E2:8 C2:4 B1:4", "bass")
    drums(d, ["k.......T...T.T."])
    song("snared", "Snared", 90, [m, h, b, d], prog("Em:8 C:4 B:4"))

    # RESCUE: D major leap and trill, 150 bpm, 1.5 bars (2.4 s)
    m, h, b, d = four()
    m.add("D5:2 F#5:2 A5:2 D6:2 F#6:4 E6:2 F#6:2 | A6:8", "brass")
    h.add("A4:4 D5:4 F#5:4 A5:4 | D6:8", "pluck")
    b.add("D2:4 A2:4 D3:4 A2:4 | D2:8", "bassp")
    drums(d, ["k.h.s.h.k.h.s.ssk.s.s..."])
    song("rescue", "Rescue", 150, [m, h, b, d], prog("D:16 | D:8"))

    # GAMEOVER: the Title's call falling in E minor, 76 bpm, 1.5 bars (4.7 s)
    m, h, b, d = four()
    m.add("E5:3 D5:1 B4:2 G4:2 A4:4 F#4:4 | E4:8", "horn")
    h.add("G4:8 C5:4 D#5:4 | B4:8", "pad")
    b.add("E2:8 A2:4 B1:4 | E2:8", "bass")
    drums(d, ["k.......T.T.T...k......."])
    song("gameover", "GameOver", 76, [m, h, b, d], prog("Em:8 Am:4 B:4 | Em:8"))


title()
patrol()
jingles()



# ---------------------------------------------------------------------------
# Sound effects (60 frames a second). freq is Hz x 16. They play on voice 3,
# with sustain 15 so each frame's volume is the level.
# ---------------------------------------------------------------------------
def hz(f):
    return min(65535, max(1, int(round(f * 16))))


def fr(f, vol=160, wave=PULSE, pulse=128, gate=True):
    # Noise takes 16 new values a cycle; its f is how many it takes a second.
    freq = round(hz(f) / 16) if wave & NOISE else hz(f)
    return {"freq": freq, "volume": max(0, min(255, int(vol))), "pulse": pulse, "wave": wave, "gate": gate}


def note_hz(name):
    return 440 * 2 ** ((n(name) - 57) / 12)




def fire():
    # a short laser chirp: narrow pulse sweeping down, 6 frames
    return [fr(f, v, PULSE, 28) for f, v in ((2600, 150), (2000, 140), (1500, 120), (1150, 95), (880, 70), (700, 40))]


def hit():
    # a metallic clink: two inharmonic partials, alternating, fading
    return [fr(1870 if i % 2 == 0 else 2810, 190 * (0.78 ** i), PULSE, 14) for i in range(11)]


def pop():
    # glass shattering: bright noise falling, with sparkle pings
    out = []
    for i in range(16):
        if i in (3, 7, 11):
            out.append(fr(4200 - 600 * (i // 4), 120 - 6 * i, PULSE, 12))
        else:
            out.append(fr(max(700, 6000 * 0.86 ** i), 210 * (1 - i / 16.0) + 10, NOISE))
    return out


def burst():
    # a warden bursting: a crack, a falling noise roar, low thumps
    out = [fr(5200, 230, NOISE), fr(3800, 230, NOISE)]
    for i in range(30):
        t = i / 30.0
        if i % 7 == 3:
            out.append(fr(70, 220 * (1 - t) + 10, TRI))
        else:
            out.append(fr(max(160, 3000 * 0.9 ** i), 230 * (1 - t) ** 1.3 + 6, NOISE))
    return out


def crash():
    # the Kestrel destroyed: a long blast with low rumbles and a dying whine
    out = []
    for i in range(74):
        t = i / 74.0
        vol = 255 * (1 - t) ** 1.15 + 4
        if i % 6 == 5 and i < 60:
            out.append(fr(48 + 18 * (i % 12 == 5), vol, TRI))
        elif i % 9 == 4 and i < 50:
            out.append(fr(1400 - 18 * i, vol * 0.6, PULSE, 40))
        else:
            out.append(fr(max(100, 3600 * 0.935 ** i), vol, NOISE))
    return out


def beam():
    # the snare beam: a slow warbling hum with a rising shimmer on top
    out = []
    for i in range(60):
        base = 220 + 60 * math.sin(i * 0.55)
        if i % 4 == 3:
            out.append(fr(880 + 14 * i, 70, PULSE, 20 + (i * 7) % 90))
        else:
            out.append(fr(base, 150 - 40 * abs(math.sin(i * 0.25)), SAW))
    return out


def dive():
    # a craft peels off: a falling whistle
    return [fr(2400 * 0.955 ** i * (1.0 + 0.02 * (i % 2)), 30 + 90 * min(1.0, i / 4.0) * (1 - i / 26.0), SINE)
            for i in range(24)]


def life():
    # an extra ship: a bright arpeggio up and a trill
    out = []
    for p in ["E5", "G#5", "B5", "E6", "G#6", "B6"]:
        out += [fr(note_hz(p), 150, PULSE, 96)] * 4
    for i in range(10):
        out.append(fr(note_hz("E7" if i % 2 == 0 else "B6"), 150 - 11 * i, PULSE, 96))
    return out


SFX = {
    "fire": fire(),
    "hit": hit(),
    "pop": pop(),
    "burst": burst(),
    "crash": crash(),
    "beam": beam(),
    "dive": dive(),
    "life": life(),
    "pause": [fr(note_hz("B5"), 140, PULSE, 64)] * 5 + [fr(note_hz("B5"), 0, PULSE, 64, False)] * 3
             + [fr(note_hz("E6"), 140, PULSE, 64)] * 8,
    "select": [fr(1319, 120, PULSE, 64)] * 3 + [fr(1976, 110, PULSE, 64)] * 3,
    "tick": [fr(2637, 130, PULSE, 48), fr(2637, 70, PULSE, 48)],
}

SFX_NAMES = {}
SFX_INFO = {}
for name, frames in SFX.items():
    snd = {"format": "clementina-sound", "version": 2, "id": "sound:" + name,
           "name": SFX_NAMES.get(name, name.capitalize()),
           "attack": 0, "decay": 0, "sustain": 15, "release": 1, "pan": 0, "frames": frames}
    write("assets/sounds/%s.sound.json" % name, snd)
    # encodeSoundFile: per entry a count byte and (register, value) pairs;
    # the entry after the last frame releases the gate.
    size, prev = 0, None
    for f in frames:
        w = 0
        if prev is None or prev["freq"] != f["freq"]:
            w += 2
        if prev is None or prev["pulse"] != f["pulse"]:
            w += 1
        if prev is None:
            w += 3     # attack/decay, sustain/release, pan
        if prev is None or prev["wave"] != f["wave"]:
            w += 1
        if prev is None or prev["volume"] != f["volume"]:
            w += 1
        if prev is None or prev["gate"] != f["gate"]:
            w += 1
        size += 1 + 2 * w
        prev = f
    size += 3 if prev["gate"] else 1
    assert size < SOUND_MAX_BYTES, (name, size)
    SFX_INFO[name] = (size, len(frames) + 1)
assert len(SFX["fire"]) + 1 <= 8 and len(SFX["tick"]) + 1 <= 3


# ---------------------------------------------------------------------------
# src/gen/music.inc
# ---------------------------------------------------------------------------
def jingle_frames(ident):
    """The song plus the longest release tail it can leave, rounded up."""
    s = SONGS[ident]
    return int(math.ceil(s["seconds"] * 60 + s["release_ms"] * 60 / 1000.0 - 1e-9))


JINGLES = ["start", "bonus", "tally", "snared", "rescue", "gameover"]
lines = ["; Generated by tools/gen_music.py. Do not edit.", "",
         "; Jingle lengths in 60 Hz frames: the song plus its release tail."]
for j in JINGLES:
    lines.append("JINGLE_%s_FRAMES = %d" % (j.upper(), jingle_frames(j)))
lines += ["", "; Largest compiled song (all four voice tracks), bytes; each fits a %d-byte slot." % SLOT_BYTES,
          "SONG_MAX_BYTES = %d" % max(s["bytes"] for s in SONGS.values()), ""]
for ident, s in SONGS.items():
    lines.append("; %-8s %5d bytes (voices %s), %.1f s" % (s["name"], s["bytes"], "/".join(map(str, s["tracks"])),
                                                         s["seconds"]))
os.makedirs(os.path.join(ROOT, "src/gen"), exist_ok=True)
with open(os.path.join(ROOT, "src/gen/music.inc"), "w") as f:
    f.write("\n".join(lines) + "\n")

for ident, s in SONGS.items():
    print("%-9s %3d bpm %5d steps %5.1f s loop=%-4s (%s s) %5d bytes %s" % (
        ident, s["bpm"], s["steps"], s["seconds"], s["loop"],
        "%.1f" % s["loop_seconds"] if s["loop_seconds"] else "-", s["bytes"], s["tracks"]))
for name, (size, entries) in SFX_INFO.items():
    print("sfx %-8s %4d bytes %3d frames (%.3f s)" % (name, size, entries, entries / 60.0))
print("jingles:", ", ".join("%s %d" % (j, jingle_frames(j)) for j in JINGLES))
for w in WARNINGS:
    print("warning:", w, file=sys.stderr)
for ident, s in SONGS.items():
    assert s["bytes"] <= SLOT_BYTES, "%s compiles to %d bytes, over the %d-byte slot" % (ident, s["bytes"], SLOT_BYTES)
