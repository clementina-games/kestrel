; ===========================================================================
; The Kestrel and the snared ship
; ===========================================================================

update_player:
  lda p_state
  beq @alive
  cmp #P_DEAD
  bne @rts
  dec p_t
  bne @rts
  lda #P_GONE
  sta p_state
  stz p_t
@rts:
  rts
@alive:
  lda pad
  and #CL_PAD_LEFT
  beq :+
  lda p_x
  sec
  sbc #2
  bcs @setx
  lda #0
@setx:
  sta p_x
: lda pad
  and #CL_PAD_RIGHT
  beq @clamp
  lda p_x
  clc
  adc #2
  sta p_x
@clamp:
  lda #PX_MAX
  ldy p_twin
  beq :+
  lda #PX_MAX2
: cmp p_x
  bcs :+
  sta p_x
: lda pad_new
  and #CL_PAD_A
  beq @rts
  ; fire: one missile, a pair for the twin; two volleys at most
  lda phase
  cmp #PH_PLAY
  beq :+
  cmp #PH_INTRO
  bne @rts
: ldx #0
  ldy #0
: lda m_on,x
  bne :+
  iny
: inx
  cpx #NMIS
  bne :--
  lda p_twin
  beq @single
  cpy #2
  bcc @rts
  lda p_x
  jsr launch
  lda p_x
  clc
  adc #16
  jsr launch
  bra @sound
@single:
  cpy #NMIS - 1                       ; two of four slots in flight at most
  bcc @rts
  lda p_x
  jsr launch
@sound:
  lda #SFX_ID_FIRE
  jmp sfx

; A = ship x: a missile from its nose
launch:
  ldx #NMIS - 1
: ldy m_on,x
  beq :+
  dex
  bpl :-
  rts
: clc
  adc #(SX + 4)
  sta m_x,x
  lda #(PY_S - 6)
  sta m_y,x
  lda #1
  sta m_on,x
  rts

; A = 0 the left ship of the pair was hit, 1 the right one (or the only one)
player_hit:
  ldy p_twin
  beq @last
  ; the twin loses one ship
  stz p_twin
  cmp #0
  bne @right
  lda p_x
  pha
  clc
  adc #16
  sta p_x
  pla
  bra @boom
@right:
  lda p_x
  clc
  adc #16
@boom:
  jsr fx_crash
  lda #SFX_ID_CRASH
  jmp sfx
@last:
  lda #P_DEAD
  sta p_state
  lda #60
  sta p_t
  lda p_x
  bra @boom

draw_player:
  lda p_state
  bne @rts
  lda p_x
  clc
  adc #SX
  sta s_x
  lda #PY_S
  sta s_y
  lda #SP_SHIP
  sta s_t
  lda #PAL_SHIP
  sta s_a
  stz s_f
  jsr emit16
  lda p_twin
  beq @rts
  lda p_x
  clc
  adc #(SX + 16)
  sta s_x
  lda #PAL_SHIP
  sta s_a
  stz s_f
  jmp emit16
@rts:
  rts

; ---------------------------------------------------------------------------
; The snared ship
; ---------------------------------------------------------------------------
update_captive:
  lda cap_state
  bne :+
  rts
: cmp #CAP_PULL
  bne @held
  ; up the beam, spinning, toward the warden
  ldx cap_w
  lda cap_x
  cmp e_x,x
  beq :+
  bcc @r
  dec cap_x
  bra :+
@r:
  inc cap_x
: dec cap_y
  lda frames
  lsr a
  lsr a
  and #15
  sta cap_face
  lda e_y,x
  clc
  adc #2
  cmp cap_y
  bcc @rts
  ; caught: held above the warden
  lda #CAP_HELD
  sta cap_state
  lda #P_GONE
  sta p_state
  stz p_t
  lda #MUS_SNARED
  ldx #<JINGLE_SNARED_FRAMES
  ldy #>JINGLE_SNARED_FRAMES
  jsr jingle
  lda #PAL_RED
  sta text_attr
  lda #<str_snared
  ldx #>str_snared
  ldy #MSG_ROW
  jsr show_msg
  lda #150
  sta msg_t
@rts:
  rts
@held:
  cmp #CAP_HELD
  bne @free
  ldx cap_w
  lda e_x,x
  sta cap_x
  lda e_y,x
  sec
  sbc #16
  sta cap_y
  lda #8
  ldy e_state,x
  cpy #ES_FORM
  beq :+
  lda e_face,x
: sta cap_face
  rts
@free:
  cmp #CAP_FREE
  beq @far225_3
  jmp @flee
@far225_3:
  ; down to dock at the Kestrel's right
  lda frames
  lsr a
  lsr a
  and #15
  sta cap_face
  lda p_state
  bne @alone
  lda p_x
  cmp #PX_MAX2
  bcc :+
  lda #PX_MAX2
  sta p_x
: clc
  adc #(SX + 16)
  bra @goto
@alone:
  lda cap_x
@goto:
  sta cx
  ldx #2
@step:
  lda cap_x
  cmp cx
  beq :++
  bcc :+
  dec cap_x
  bra :++
: inc cap_x
: lda cap_y
  cmp #PY_S
  beq :+
  inc cap_y
: dex
  bne @step
  lda cap_y
  cmp #PY_S
  bne @rts
  lda cap_x
  cmp cx
  bne @rts
  ; docked
  stz cap_state
  lda p_state
  beq @twin
  ; nobody to dock with: it becomes the Kestrel
  stz p_state
  lda cap_x
  sec
  sbc #SX
  sta p_x
  rts
@twin:
  lda #1
  sta p_twin
  lda #MUS_RESCUE
  ldx #<JINGLE_RESCUE_FRAMES
  ldy #>JINGLE_RESCUE_FRAMES
  jsr jingle
  lda #PAL_HI
  sta text_attr
  lda #<str_twin
  ldx #>str_twin
  ldy #MSG_ROW
  jsr show_msg
  lda #120
  sta msg_t
  stz pts_lo
  lda #$10
  sta pts_mid
  jmp add_score
@flee:
  ; away off the top
  stz cap_face
  lda cap_y
  sec
  sbc #3
  sta cap_y
  cmp #8
  bcs :+
  stz cap_state
: rts

draw_captive:
  lda cap_state
  beq @rts
  lda cap_x
  sta s_x
  lda cap_y
  sta s_y
  ldy cap_face
  lda head_flip,y
  sta s_f
  lda head_frame,y
  asl a
  asl a
  adc #SP_SHIP
  sta s_t
  lda #PAL_SNARED
  ldy cap_state
  cpy #CAP_HELD
  beq :+
  cpy #CAP_FLEE
  beq :+
  lda #PAL_SHIP
: sta s_a
  jmp emit16
@rts:
  rts
