; ---------------------------------------------------------------------------
; Tables and strings
; ---------------------------------------------------------------------------
row40_lo:
  .repeat 25, i
    .byte <(i * 40)
  .endrepeat
row40_hi:
  .repeat 25, i
    .byte >(i * 40)
  .endrepeat

slot_col:
  .repeat NE, i
    .byte i .mod 10
  .endrepeat
slot_row:
  .repeat NE, i
    .byte i / 10
  .endrepeat
row_kind:   .byte K_WARDEN, K_SPINDLE, K_SPINDLE, K_SHARD, K_SHARD

; 16 headings: rotation frame and flips (bit 0 x, bit 1 y)
head_frame: .byte 0, 1, 2, 3, 4, 3, 2, 1, 0, 1, 2, 3, 4, 3, 2, 1
head_flip:  .byte 0, 0, 0, 0, 0, 2, 2, 2, 2, 3, 3, 3, 1, 1, 1, 1
meta_flip:  .byte 0, SP_FLIPX, SP_FLIPY, SP_FLIPX | SP_FLIPY

kind_base:  .byte SP_SHARD, SP_SPINDLE, SP_WARDEN
kind_pal:   .byte PAL_SHARD, PAL_SPINDLE, PAL_WARDEN
kind_hp:    .byte 1, 1, 2
; points, BCD: formation / diving (low byte, middle byte)
form_lo:    .byte $30, $50, $00
form_mid:   .byte $00, $00, $01
dive_lo:    .byte $60, $00, $00
dive_mid:   .byte $00, $01, $03

; homing heading from the step signs: index (sx + 1) * 3 + (sy + 1)
home_face:  .byte 14, 12, 10, 0, 8, 8, 2, 4, 6

; difficulty by stage (0-15)
dif_divers: .byte 2, 3, 3, 3, 4, 4, 4, 5, 5, 5, 6, 6, 6, 7, 7, 7
dif_att:    .byte 60, 56, 52, 48, 45, 42, 40, 38, 36, 34, 32, 30, 28, 27, 26, 25
dif_fire:   .byte 110, 125, 140, 150, 160, 170, 180, 190, 200, 210, 220, 225, 230, 235, 240, 245
dif_bul:    .byte 2, 3, 3, 4, 4, 4, 5, 5, 5, 6, 6, 6, 7, 7, 8, 8

str_high:   .byte "HIGH SCORE", 0
str_1up:    .byte "1UP", 0
str_stage:  .byte "STAGE", 0
str_ready:  .byte "READY", 0
str_over:   .byte "GAME OVER", 0
str_pause:  .byte "PAUSE", 0
str_push:   .byte "PUSH START", 0
str_bonus:  .byte "BONUS SORTIE", 0
str_snared: .byte "KESTREL SNARED", 0
str_hits:   .byte "TARGETS HIT", 0
str_bonusp: .byte "BONUS", 0
str_perfect: .byte "PERFECT!", 0
str_special: .byte "SPECIAL BONUS 10000", 0
str_player: .byte "PLAYER 1", 0
str_twin:   .byte "TWIN KESTREL!", 0
