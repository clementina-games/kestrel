; KESTREL - a formation-and-dive shooter for the Clementina 6502 computer.
;
; The SDK's generated BASIC loader (BOOT.BAS) BRUNs this program, which then
; owns the machine. Graphics, screens, songs and sound effects come from the
; card's ASSETS folder through the Clementina library.
;
; Video: background table 0 holds the starfield (columns 0-27) and the HUD
; panel (28-39); it scrolls vertically so the stars drift. The overlay
; carries the HUD text and the messages. Every craft is a 16 x 16
; metasprite (four hardware sprites), drawn at one of 16 headings from five
; rotation frames and flips.
; Audio: songs play on all four voices; sound effects borrow voice 3.
;
; DESIGN.md is the contract with the generated art, music and path data.
.setcpu "65C02"
.include "assets.inc"
.include "clementina.inc"
.include "gen/music.inc"
.import __BSS_RUN__, __BSS_SIZE__
.import cl_wait
.export game_start, frame_wait, fw_after

.ifndef CHEATS
CHEATS = 0
.endif

.include "engine/defs.s"
.include "engine/vars.s"

.segment "RODATA"
.include "gen/art.inc"
.include "gen/paths.inc"
.include "engine/tables.s"

.segment "CODE"
.include "engine/game.s"
.include "engine/player.s"
.include "engine/enemies.s"
.include "engine/shots.s"
.include "engine/sprites.s"
.include "engine/hud.s"
.include "engine/system.s"
