; ===========================================================================
; Sprites: streamed into OAM every frame
; ===========================================================================

; Points window A at OAM record 0.
begin_sprites:
  stz spr_n
  lda #IDX_S
  sta IDXA_SELECT
  lda #CFG_IDXA_ADDR_H
  sta CFG_SELECT
  lda #^OAM
  sta CFG_PORT
  lda #CFG_IDXA_ADDR_M
  sta CFG_SELECT
  lda #>OAM
  sta CFG_PORT
  lda #CFG_IDXA_ADDR_L
  sta CFG_SELECT
  lda #<OAM
  sta CFG_PORT
  rts

; Hides the records used last frame but not this one.
end_sprites:
  lda spr_n
  pha
@hide:
  lda spr_n
  cmp spr_prev
  bcs @done
  jsr emit_hidden
  bra @hide
@done:
  pla
  sta spr_prev
  jmp select_ours

emit_hidden:
  stz IDXA_PORT
  stz IDXA_PORT
  stz IDXA_PORT
  stz IDXA_PORT
  lda #MIA_VIDEO_SPRITE_EXT_DISABLE
  sta IDXA_PORT
  inc spr_n
  rts

hide_all_sprites:
  jsr cl_wait
  jsr begin_sprites
  ldx #SPR_MAX
: jsr emit_hidden
  dex
  bne :-
  stz spr_prev
  jmp select_ours

; A 16 x 16 metasprite: tiles s_t..+3 (TL TR BL BR) at stored s_x, s_y,
; attribute s_a, s_f bit 0 mirror x, bit 1 mirror y. Keeps X.
emit16:
  lda spr_n
  cmp #(SPR_MAX - 4)
  bcc @far64_13
  jmp @rts
@far64_13:
  lda s_y
  cmp #(200 + SY)
  bcc @far67_12
  jmp @rts                            ; below the field
@far67_12:
  lda s_x
  cmp #(FIELD_W + SX)
  bcc @far70_11
  jmp @rts                            ; under the panel
@far70_11:
  ; screen x of the two columns, with the 10-bit high bits
  sec
  sbc #SX
  sta x0
  lda #0
  sbc #0
  and #3
  sta xh0
  lda s_x
  sec
  sbc #(SX - 8)
  sta x1
  lda #0
  sbc #0
  and #3
  sta xh1
  lda s_y
  sec
  sbc #SY
  sta y0
  lda #0
  sbc #0
  and #4
  sta yh0
  lda s_y
  sec
  sbc #(SY - 8)
  sta y1
  lda #0
  sbc #0
  and #4
  sta yh1
  ldy s_f
  lda s_a
  ora meta_flip,y
  sta s_a
  ; TL
  tya
  clc
  adc s_t
  sta IDXA_PORT
  lda x0
  sta IDXA_PORT
  lda y0
  sta IDXA_PORT
  lda s_a
  sta IDXA_PORT
  lda xh0
  ora yh0
  sta IDXA_PORT
  ; TR
  tya
  eor #1
  clc
  adc s_t
  sta IDXA_PORT
  lda x1
  sta IDXA_PORT
  lda y0
  sta IDXA_PORT
  lda s_a
  sta IDXA_PORT
  lda xh1
  ora yh0
  sta IDXA_PORT
  ; BL
  tya
  eor #2
  clc
  adc s_t
  sta IDXA_PORT
  lda x0
  sta IDXA_PORT
  lda y1
  sta IDXA_PORT
  lda s_a
  sta IDXA_PORT
  lda xh0
  ora yh1
  sta IDXA_PORT
  ; BR
  tya
  eor #3
  clc
  adc s_t
  sta IDXA_PORT
  lda x1
  sta IDXA_PORT
  lda y1
  sta IDXA_PORT
  lda s_a
  sta IDXA_PORT
  lda xh1
  ora yh1
  sta IDXA_PORT
  lda spr_n
  clc
  adc #4
  sta spr_n
@rts:
  rts

; One 8 x 8 sprite: tile s_t at stored s_x, s_y, attribute s_a. Keeps X, Y.
emit8:
  lda spr_n
  cmp #SPR_MAX
  bcs @rts
  lda s_y
  cmp #(200 + SY)
  bcs @rts
  lda s_x
  cmp #(FIELD_W + SX)
  bcs @rts
  lda s_t
  sta IDXA_PORT
  lda s_x
  sec
  sbc #SX
  sta IDXA_PORT
  lda #0
  sbc #0
  and #3
  sta x0
  lda s_y
  sec
  sbc #SY
  sta IDXA_PORT
  lda #0
  sbc #0
  and #4
  ora x0
  pha
  lda s_a
  sta IDXA_PORT
  pla
  sta IDXA_PORT
  inc spr_n
@rts:
  rts

; ---------------------------------------------------------------------------
; The frame's sprites
; ---------------------------------------------------------------------------
draw_sprites:
  jsr begin_sprites
  jsr draw_player
  jsr draw_shots
  jsr draw_fx
  jsr draw_captive
  jsr draw_enemies
  jsr draw_beam
  jmp end_sprites

; X = craft: its sprite
draw_enemies:
  ldx #0
@each:
  lda e_state,x
  beq @next
  lda e_x,x
  sta s_x
  lda e_y,x
  sta s_y
  ldy e_kind,x
  lda kind_pal,y
  sta s_a
  cpy #K_WARDEN
  bne :+
  lda e_hp,x
  cmp #2
  beq :+
  lda #PAL_WARDEN2
  sta s_a
: lda kind_base,y
  sta s_t
  lda e_state,x
  cmp #ES_FORM
  bne @turned
  ; in formation: facing down, wings beating
  lda #2
  sta s_f
  txa
  asl a
  asl a
  adc frames
  and #32
  beq :+
  lda s_t
  clc
  adc #20                             ; frame 5
  sta s_t
: jsr emit16
  bra @next
@turned:
  ldy e_face,x
  lda head_flip,y
  sta s_f
  lda head_frame,y
  asl a
  asl a
  clc
  adc s_t
  sta s_t
  jsr emit16
@next:
  inx
  cpx #NE
  bne @each
  rts

; the snare beam under its warden
draw_beam:
  lda beam_rows
  beq @rts
  ldx beam_w
  lda e_x,x
  sec
  sbc #16                             ; 24 px left of the warden's centre
  sta cx
  lda e_y,x
  clc
  adc #14
  sta cy
  lda #PAL_BEAM
  sta s_a
  stz cnt                             ; tile index
  ldy #0                              ; row
@row:
  lda cy
  sta s_y
  lda cx
  sta s_x
  ldx #BEAM_W
@tile:
  phx
  ldx cnt
  lda beam_mask,x
  beq :+
  txa
  clc
  adc #SP_BEAM
  sta s_t
  jsr emit8
: plx
  inc cnt
  lda s_x
  clc
  adc #8
  sta s_x
  dex
  bne @tile
  lda cy
  clc
  adc #8
  sta cy
  iny
  cpy beam_rows
  bne @row
@rts:
  rts
