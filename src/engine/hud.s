; ===========================================================================
; Text on the overlay, the HUD, score
; ===========================================================================

; X = column, Y = row: window A at that overlay cell's tile, B at its attribute.
ov_cursor:
  txa
  clc
  adc row40_lo,y
  sta tmp
  lda row40_hi,y
  adc #0
  sta tmp+1
  lda #CFG_IDXA_ADDR_H
  sta CFG_SELECT
  lda #^OVNT
  sta CFG_PORT
  lda #CFG_IDXB_ADDR_H
  sta CFG_SELECT
  lda #^OVAT
  sta CFG_PORT
  clc
  lda tmp
  adc #<OVNT
  tax
  lda tmp+1
  adc #>OVNT
  ldy #CFG_IDXA_ADDR_M
  sty CFG_SELECT
  sta CFG_PORT
  lda #CFG_IDXA_ADDR_L
  sta CFG_SELECT
  stx CFG_PORT
  clc
  lda tmp
  adc #<OVAT
  tax
  lda tmp+1
  adc #>OVAT
  ldy #CFG_IDXB_ADDR_M
  sty CFG_SELECT
  sta CFG_PORT
  lda #CFG_IDXB_ADDR_L
  sta CFG_SELECT
  stx CFG_PORT
  rts

; A = tile, written with text_attr. Keeps X and Y.
put_char:
  sta IDXA_PORT
  lda text_attr
  sta IDXB_PORT
  rts

put_space:
  lda #' '
  bra put_char

; ptr = zero-terminated string
put_str:
  ldy #0
: lda (ptr),y
  beq :+
  jsr put_char
  iny
  bra :-
: rts

; A = BCD byte: two digits
put_bcd:
  pha
  lsr a
  lsr a
  lsr a
  lsr a
  ora #'0'
  jsr put_char
  pla
  and #$0F
  ora #'0'
  jmp put_char

; A = 0-255 as up to three digits, no leading zeros, left aligned
put_num:
  ldx #0
  stx tmp+2                           ; printed a digit
  ldx #'0'
: cmp #100
  bcc :+
  sbc #100
  inx
  bra :-
: cpx #'0'
  beq :+
  pha
  txa
  jsr put_char
  inc tmp+2
  pla
: ldx #'0'
: cmp #10
  bcc :+
  sbc #10
  inx
  bra :-
: pha
  lda tmp+2
  bne :+
  cpx #'0'
  beq :++
: txa
  jsr put_char
: pla
  ora #'0'
  jmp put_char

put_score:
  lda score+2
  jsr put_bcd
  lda score+1
  jsr put_bcd
  lda score
  jmp put_bcd

put_top:
  lda top+2
  jsr put_bcd
  lda top+1
  jsr put_bcd
  lda top
  jmp put_bcd

clear_overlay:
  jsr select_ours
  ldx #0
  ldy #0
  jsr ov_cursor
  stz text_attr
  ldx #250
: jsr put_space
  jsr put_space
  jsr put_space
  jsr put_space
  dex
  bne :-
  rts

; ptr = string, Y = row, text_attr set: centred over the field
msg_center:
  phy
  ldy #0
: lda (ptr),y
  beq :+
  iny
  bra :-
: tya
  eor #$FF
  sec
  adc #28                             ; 28 - length
  lsr a
  tax
  ply
  jsr ov_cursor
  jmp put_str

; the message rows over the field go blank
clear_msgs:
  jsr select_ours
  ldy #8
@row:
  phy
  ldx #0
  jsr ov_cursor
  stz text_attr
  ldx #28
: jsr put_space
  dex
  bne :-
  ply
  iny
  cpy #17
  bne @row
  rts

; A = string low, X = high, Y = row, text_attr: one message
show_msg:
  sta ptr
  stx ptr+1
  jsr select_ours
  jmp msg_center

; ---------------------------------------------------------------------------
; The HUD
; ---------------------------------------------------------------------------
hud_init:
  jsr select_ours
  lda #PAL_RED
  sta text_attr
  ldx #HUD_COL
  ldy #1
  jsr ov_cursor
  lda #<str_high
  sta ptr
  lda #>str_high
  sta ptr+1
  jsr put_str
  jsr hud_top
  jsr hud_1up
  jsr hud_score
  lda #$FF
  sta lives_shown
  jmp hud_lives

hud_top:
  jsr select_ours
  lda #PAL_UI
  sta text_attr
  ldx #HUD_COL + 2
  ldy #2
  jsr ov_cursor
  jmp put_top

; A = 0 shows 1UP, else blanks it
hud_1up:
  pha
  jsr select_ours
  lda #PAL_RED
  sta text_attr
  ldx #HUD_COL
  ldy #4
  jsr ov_cursor
  pla
  bne @blank
  lda #<str_1up
  sta ptr
  lda #>str_1up
  sta ptr+1
  jmp put_str
@blank:
  jsr put_space
  jsr put_space
  jmp put_space

hud_score:
  jsr select_ours
  lda #PAL_UI
  sta text_attr
  ldx #HUD_COL + 2
  ldy #5
  jsr ov_cursor
  jmp put_score

; ships in reserve: up to 5 icons on rows 8-9
hud_lives:
  lda lives
  cmp lives_shown
  bne :+
  rts
: sta lives_shown
  jsr select_ours
  ldy #8
@row:
  phy
  ldx #HUD_COL
  jsr ov_cursor
  ply
  phy
  lda #UI_LIFE
  cpy #8
  beq :+
  lda #UI_LIFE + 2
: sta tmp+3
  ldx #0
@icon:
  cpx lives
  bcs @blank
  lda #PAL_SHIP
  sta text_attr
  lda tmp+3
  jsr put_char
  inc a
  jsr put_char
  bra @next
@blank:
  stz text_attr
  jsr put_space
  jsr put_space
@next:
  inx
  cpx #5
  bne @icon
  ply
  iny
  cpy #10
  bne @row
  rts

; STAGE nn and its badges
hud_stage:
  jsr select_ours
  lda #PAL_CYAN
  sta text_attr
  ldx #HUD_COL
  ldy #19
  jsr ov_cursor
  lda #<str_stage
  sta ptr
  lda #>str_stage
  sta ptr+1
  jsr put_str
  jsr put_space
  lda stage
  jsr put_num
  jsr put_space
  jsr put_space
  ; badges: rows 21-22 from HUD_COL
  ldy #21
@clr:
  phy
  ldx #HUD_COL
  jsr ov_cursor
  stz text_attr
  ldx #11
: jsr put_space
  dex
  bne :-
  ply
  iny
  cpy #23
  bne @clr
  lda stage
  sta tmp+2                           ; left to show
  lda #HUD_COL
  sta tmp+3                           ; column
@next:
  lda tmp+2
  beq @done
  ldx #4
: lda tmp+2
  cmp badge_val,x
  bcs @fit
  dex
  bra :-
@fit:
  lda badge_w,x
  clc
  adc tmp+3
  cmp #41
  bcs @done                           ; no room left
  lda tmp+2
  sec
  sbc badge_val,x
  sta tmp+2
  phx
  jsr draw_badge
  plx
  lda badge_w,x
  clc
  adc tmp+3
  sta tmp+3
  bra @next
@done:
  rts

badge_val:  .byte 1, 5, 10, 20, 50
badge_w:    .byte 1, 1, 2, 2, 2
badge_t:    .byte UI_BADGE1, UI_BADGE5, UI_BADGE10, UI_BADGE20, UI_BADGE50

; X = badge kind at column tmp+3, rows 21-22
draw_badge:
  lda #PAL_BADGE
  sta text_attr
  lda badge_t,x
  sta cnt
  lda badge_w,x
  cmp #2
  beq @wide
  ldx tmp+3
  ldy #21
  jsr ov_cursor
  lda cnt
  jsr put_char
  ldx tmp+3
  ldy #22
  jsr ov_cursor
  lda cnt
  inc a
  jmp put_char
@wide:
  ldx tmp+3
  ldy #21
  jsr ov_cursor
  lda cnt
  jsr put_char
  inc a
  jsr put_char
  ldx tmp+3
  ldy #22
  jsr ov_cursor
  lda cnt
  clc
  adc #2
  jsr put_char
  inc a
  jmp put_char

; each frame: the score and lives when they changed, the 1UP blink
hud_tick:
  lda hud_dirty
  beq :+
  stz hud_dirty
  jsr hud_score
  jsr hud_top
: jsr hud_lives
  lda frames
  and #15
  bne :+
  lda frames
  and #16
  jsr hud_1up
: rts

; ---------------------------------------------------------------------------
; Score: pts_lo, pts_mid (BCD) added; the top score and extra ships follow
; ---------------------------------------------------------------------------
add_score:
  sed
  clc
  lda score
  adc pts_lo
  sta score
  lda score+1
  adc pts_mid
  sta score+1
  lda score+2
  adc #0
  sta score+2
  cld
  lda #1
  sta hud_dirty
  ; top
  lda score+2
  cmp top+2
  bcc @lives
  bne @newtop
  lda score+1
  cmp top+1
  bcc @lives
  bne @newtop
  lda score
  cmp top
  bcc @lives
@newtop:
  lda score
  sta top
  lda score+1
  sta top+1
  lda score+2
  sta top+2
@lives:
  ; 30,000 and 120,000
  lda life_flags
  and #1
  bne :+
  lda score+2
  cmp #$03
  bcc @rts
  lda life_flags
  ora #1
  sta life_flags
  bra @extra
: lda life_flags
  and #2
  bne @rts
  lda score+2
  cmp #$12
  bcc @rts
  lda life_flags
  ora #2
  sta life_flags
@extra:
  lda lives
  cmp #9
  bcs @rts
  inc lives
  lda #SFX_ID_LIFE
  jmp sfx
@rts:
  rts
