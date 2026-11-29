; ===========================================================================
; Missiles, Swarm shots, collisions, effects
; ===========================================================================

update_missiles:
  ldx #NMIS - 1
@each:
  lda m_on,x
  beq @next
  lda m_y,x
  sec
  sbc #MIS_SPEED
  sta m_y,x
  cmp #10
  bcs :+
  stz m_on,x
  bra @next
: jsr missile_hits
@next:
  dex
  bpl @each
  rts

; X = missile: against every craft and the snared ship. Keeps X.
missile_hits:
  stx cnt
  lda m_x,x
  sta cx
  lda m_y,x
  sta cy
  ldy #NE - 1
@each:
  lda e_state,y
  beq @next
  lda cx
  sec
  sbc e_x,y
  clc
  adc #3
  cmp #14
  bcs @next
  lda cy
  sec
  sbc e_y,y
  clc
  adc #3
  cmp #16
  bcs @next
  ; hit
  ldx cnt
  stz m_on,x
  tya
  tax
  jsr hit_enemy
  ldx cnt
  rts
@next:
  dey
  bpl @each
  ; the snared ship (held, or fleeing)
  lda cap_state
  cmp #CAP_HELD
  beq :+
  cmp #CAP_FLEE
  bne @rts
: lda cx
  sec
  sbc cap_x
  clc
  adc #3
  cmp #14
  bcs @rts
  lda cy
  sec
  sbc cap_y
  clc
  adc #3
  cmp #16
  bcs @rts
  ldx cnt
  stz m_on,x
  stz cap_state
  lda cap_x
  ldy cap_y
  jsr fx_pop
  lda #SFX_ID_BURST
  jsr sfx
  ldx cnt
@rts:
  rts

; ---------------------------------------------------------------------------
; Swarm shots
; ---------------------------------------------------------------------------
update_bullets:
  ldx #NBUL - 1
@each:
  lda b_on,x
  beq @next
  clc
  lda b_xl,x
  adc b_vx,x
  sta b_xl,x
  lda b_x,x
  adc b_vxh,x
  sta b_x,x
  cmp #6
  bcc @off
  cmp #(FIELD_W + SX)
  bcs @off
  lda b_y,x
  clc
  adc #BUL_SPEED
  sta b_y,x
  cmp #BOTTOM_S
  bcs @off
  ; the Kestrel: centre (x + 4, y + 3) within 5 of a ship's centre
  lda p_state
  bne @next
  lda b_y,x
  sec
  sbc #(PY_S - 1)
  cmp #12
  bcs @next
  lda p_x
  clc
  adc #SX
  sta cx
  lda b_x,x
  sec
  sbc cx
  clc
  adc #1
  cmp #10
  bcc @hit1
  lda p_twin
  beq @next
  lda b_x,x
  sec
  sbc cx
  sec
  sbc #16
  clc
  adc #1
  cmp #10
  bcs @next
  lda #1
  bra @hit
@hit1:
  lda #0
  ldy p_twin
  bne @hit
  lda #1
@hit:
  stz b_on,x
  phx
  jsr player_hit
  plx
  bra @next
@off:
  stz b_on,x
@next:
  dex
  bmi @far164_10
  jmp @each
@far164_10:
  rts

; ---------------------------------------------------------------------------
; Craft ramming the Kestrel
; ---------------------------------------------------------------------------
ram_check:
  lda p_state
  bne @rts
  lda p_x
  clc
  adc #SX
  sta cx
  ldx #NE - 1
@each:
  lda e_state,x
  beq @next
  cmp #ES_FORM
  beq @next
  lda e_y,x
  sec
  sbc #(PY_S - 11)
  cmp #23
  bcs @next
  lda e_x,x
  sec
  sbc cx
  clc
  adc #11
  cmp #23
  bcc @hit0
  lda p_twin
  beq @next
  lda e_x,x
  sec
  sbc cx
  sec
  sbc #5                              ; 16 - 11
  cmp #23
  bcs @next
  lda #1
  bra @hit
@hit0:
  lda #0
  ldy p_twin
  bne @hit
  lda #1
@hit:
  pha
  lda #1
  sta e_hp,x                          ; a ram destroys outright
  jsr hit_enemy
  pla
  phx
  jsr player_hit
  plx
  lda p_state
  bne @rts
@next:
  dex
  bpl @each
@rts:
  rts

; the snared ship coming down to dock, or diving with its warden, rams too
; (only while it is held: it flies the warden's dive with it)
cap_ram_check:
  lda p_state
  bne @rts
  lda cap_state
  cmp #CAP_HELD
  bne @rts
  ldx cap_w
  lda e_state,x
  cmp #ES_FORM
  beq @rts
  lda cap_y
  sec
  sbc #(PY_S - 11)
  cmp #23
  bcs @rts
  lda p_x
  clc
  adc #SX
  sta cx
  lda cap_x
  sec
  sbc cx
  clc
  adc #11
  cmp #23
  bcs @rts
  stz cap_state
  lda cap_x
  ldy cap_y
  jsr fx_pop
  lda #1
  jmp player_hit
@rts:
  rts

draw_shots:
  lda #PAL_FX
  sta s_a
  lda #SP_MISSILE
  sta s_t
  ldx #NMIS - 1
: lda m_on,x
  beq :+
  lda m_x,x
  sta s_x
  lda m_y,x
  sta s_y
  jsr emit8
: dex
  bpl :--
  lda #SP_BULLET
  sta s_t
  ldx #NBUL - 1
: lda b_on,x
  beq :+
  lda b_x,x
  sta s_x
  lda b_y,x
  sta s_y
  jsr emit8
: dex
  bpl :--
  rts

clear_shots:
  ldx #NBUL - 1
: stz b_on,x
  dex
  bpl :-
  ldx #NMIS - 1
: stz m_on,x
  dex
  bpl :-
  rts

; ---------------------------------------------------------------------------
; Effects
; ---------------------------------------------------------------------------
; A = kind: Y = a free effect slot (carry clear), or carry set
fx_alloc:
  ldy #NFX - 1
: lda fx_kind,y
  beq :+
  dey
  bpl :-
  sec
  rts
: clc
  rts

; A = stored x, Y = stored y: a craft bursts. Keeps X.
fx_pop:
  sta tmp
  sty tmp+1
  jsr fx_alloc
  bcs @rts
  lda #FX_POP
  sta fx_kind,y
  lda tmp
  sta fx_x,y
  lda tmp+1
  sta fx_y,y
  lda #16
  sta fx_t,y
@rts:
  rts

; A = ship x (field): the Kestrel explodes. Keeps X.
fx_crash:
  clc
  adc #SX
  sta tmp
  jsr fx_alloc
  bcs @rts
  lda #FX_CRASH
  sta fx_kind,y
  lda tmp
  sta fx_x,y
  lda #PY_S
  sta fx_y,y
  lda #48
  sta fx_t,y
@rts:
  rts

; A = points index (0 300, 1 600, 2 1200, 3 1000) at craft X. Keeps X.
fx_points:
  sta tmp
  jsr fx_alloc
  bcs @rts
  lda #FX_POINTS
  sta fx_kind,y
  lda tmp
  sta fx_aux,y
  lda e_x,x
  sta fx_x,y
  lda e_y,x
  clc
  adc #4
  sta fx_y,y
  lda #50
  sta fx_t,y
@rts:
  rts

update_fx:
  ldx #NFX - 1
: lda fx_kind,x
  beq :+
  dec fx_t,x
  bne :+
  stz fx_kind,x
: dex
  bpl :--
  rts

draw_fx:
  ldx #NFX - 1
@each:
  lda fx_kind,x
  bne :+
  jmp @next
: cmp #FX_POP
  bne @crash
  lda fx_x,x
  sta s_x
  lda fx_y,x
  sta s_y
  lda #16
  sec
  sbc fx_t,x
  and #$0C                            ; frame * 4
  clc
  adc #SP_POP
  sta s_t
  lda #PAL_FX
  sta s_a
  stz s_f
  jsr emit16
  bra @next
@crash:
  cmp #FX_CRASH
  bne @points
  ; 32 x 32, frame (48 - t) / 16, centred on the ship
  lda #48
  sec
  sbc fx_t,x
  lsr a
  lsr a
  lsr a
  lsr a
  asl a
  asl a
  asl a
  asl a
  clc
  adc #SP_CRASH
  sta s_t
  lda #PAL_FX
  sta s_a
  stz cnt
@cell:
  lda cnt
  and #3
  asl a
  asl a
  asl a
  clc
  adc fx_x,x
  sec
  sbc #8
  sta s_x
  lda cnt
  and #$0C
  asl a
  clc
  adc fx_y,x
  sec
  sbc #8
  sta s_y
  jsr emit8
  inc s_t
  inc cnt
  lda cnt
  cmp #16
  bne @cell
  bra @next
@points:
  lda fx_x,x
  sta s_x
  lda fx_y,x
  sta s_y
  lda #PAL_FX
  sta s_a
  lda fx_aux,x
  asl a
  adc #SP_POINTS
  sta s_t
  jsr emit8
  lda s_x
  clc
  adc #8
  sta s_x
  inc s_t
  jsr emit8
@next:
  dex
  bmi :+
  jmp @each
: rts
