# KESTREL music

Everything here comes from `tools/gen_music.py` (`python3 tools/gen_music.py`).
All pieces are original. Every song is 4/4, 4 steps a beat, and uses all four
voices: 0 lead (pan -16), 1 harmony / arpeggio / counter-line (pan +20),
2 bass (centre), 3 percussion (pan 0, rhythm only; sound effects borrow it).

| Song | Key | Tempo | Form (bars) | Length | Lead / harmony / bass |
| --- | --- | --- | --- | --- | --- |
| Title | E minor, lifting to G major in B | 116 | intro 2, A 8, B 8, A 8; loops to A | 53.8 s (loop 49.7 s) | flute pickup then a brass call climbing in arpeggios / bell and pulse arpeggios, a held pad in B / triangle bass |
| Start | E minor to E major | 144 | 3 bars, no loop | 5.0 s | brass fanfare in dotted triplets / pluck in thirds and sixths / bass |
| Patrol | A minor, B in D minor and Bb | 100 | A 8, B 8, A 8; loops to 0 | 57.6 s | soft triangle flute, horn in B / sparse sine bells, pulse arpeggio in B / pumping 8th bass; kick and hats only |
| Bonus | G major | 140 | 2 bars, no loop | 3.4 s | brass / pluck / bass |
| Tally | E minor to B major | 132 | 2 bars, no loop | 3.6 s | horn / pluck / bass |
| Snared | E minor | 90 | 1 bar, no loop | 2.7 s | nasal reed turning around E with a b2 / pad / bass falling to B |
| Rescue | D major | 150 | 1.5 bars, no loop | 2.4 s | brass leap and run to A6 / pluck / bass |
| GameOver | E minor | 76 | 1.5 bars, no loop | 4.7 s | the Title call falling / pad / bass; timpani-like toms |

Patrol plays under the shooting, so its lead is soft and its percussion is
kick and hats (Fire borrows voice 3 on every shot).

Sound effects (voice 3, sustain 15 so each frame's volume is the level):
Fire (0.12 s laser chirp), Hit (two-partial metallic clink), Pop (glass
shatter: falling noise with pings), Burst (crack, noise roar, thumps),
Crash (1.25 s blast with rumbles and a dying whine), Beam (1 s warbling saw
hum with a rising shimmer; the engine restarts it while the beam is open),
Dive (falling sine whistle), Life (E major arpeggio and trill), Pause,
Select, Tick. All are well under 1 KiB compiled.

`src/gen/music.inc`: `JINGLE_START_FRAMES`, `JINGLE_BONUS_FRAMES`,
`JINGLE_TALLY_FRAMES`, `JINGLE_SNARED_FRAMES`, `JINGLE_RESCUE_FRAMES`,
`JINGLE_GAMEOVER_FRAMES` (song plus its longest release tail, rounded up to
60 Hz frames) and `SONG_MAX_BYTES`. The script asserts every song fits a
6144-byte slot; its size port matches the SDK's `compileSong` byte for byte.
