; ===========================================================================
; The Swarm: arrivals, the formation, flight programs, dives, the snare
; ===========================================================================

prog_wrap:  .byte P_WRAP

; ---------------------------------------------------------------------------
; Stage set-up
; ---------------------------------------------------------------------------
reset_swarm:
  ldx #NE - 1
: stz e_state,x
  dex
  bpl :-
  stz arr_i
  stz arr_done
  lda #NCRAFT
  sta alive_n
  stz st_t
  stz st_t+1
  stz sway
  lda #1
  sta sway_d
  sta spread_d
  stz spread
  stz breathing
  stz beam_rows
  lda #$FF
  sta beam_w
  stz divers
  lda #150
  sta att_t
  rts

; ---------------------------------------------------------------------------
; Arrivals: every craft whose time has come
; ---------------------------------------------------------------------------
spawn_arrivals:
  ldx arr_i
  cpx #NCRAFT
  bcc @check
  lda #1
  sta arr_done
  rts
@check:
  lda sortie
  beq @normal
  lda stage
  and #4                              ; sorties alternate the two layouts
  bne @so1
  lda so0_time_hi,x
  cmp st_t+1
  bcc :+
  beq @far54_9
  jmp @rts
@far54_9:
  lda so0_time_lo,x
  cmp st_t
  beq :+
  bcc @far58_8
  jmp @rts
@far58_8:
: lda so0_rec,x
  tay
  lda so0_kind,x
  sta e_kind,y
  lda so0_mirror,x
  sta e_mir,y
  lda so0_path,x
  bra @spawn
@so1:
  lda so1_time_hi,x
  cmp st_t+1
  bcc :+
  beq @far71_7
  jmp @rts
@far71_7:
  lda so1_time_lo,x
  cmp st_t
  beq :+
  bcc @far75_6
  jmp @rts
@far75_6:
: lda so1_rec,x
  tay
  lda so1_kind,x
  sta e_kind,y
  lda so1_mirror,x
  sta e_mir,y
  lda so1_path,x
  bra @spawn
@normal:
  lda arr_time_hi,x
  cmp st_t+1
  bcc :+
  bne @rts
  lda arr_time_lo,x
  cmp st_t
  beq :+
  bcs @rts
: lda arr_slot,x
  tay
  phy
  lda slot_row,y
  tay
  lda row_kind,y
  ply
  sta e_kind,y
  lda stage
  and #1
  eor #1                              ; even stages come in from the other side
  eor arr_mirror,x
  sta e_mir,y
  lda arr_path,x
@spawn:
  ; Y = record, A = path
  phx
  tax
  lda path_lo,x
  sta e_pl,y
  lda path_hi,x
  sta e_ph,y
  tya
  tax
  lda #ES_PATH
  sta e_state,x
  lda #EM_ENTER
  ldy sortie
  beq :+
  lda #EM_SORTIE
: sta e_mode,x
  txa
  sta e_slot,x
  stz e_cnt,x
  stz e_age,x
  stz e_xl,x
  stz e_yl,x
  lda #$FF
  sta e_lead,x
  ldy e_kind,x
  lda kind_hp,y
  sta e_hp,x
  plx
  inx
  stx arr_i
  jmp spawn_arrivals
@rts:
  rts

; ---------------------------------------------------------------------------
; The formation: it sways while it fills, then breathes
; ---------------------------------------------------------------------------
update_formation:
  lda breathing
  bne @breathe
  lda frames
  and #3
  bne @rts
  lda sway
  clc
  adc sway_d
  sta sway
  beq @zero
  cmp #12
  beq @flip
  cmp #<-12
  bne @rts
@flip:
  lda sway_d
  eor #$FE                            ; 1 <-> -1
  sta sway_d
@rts:
  rts
@zero:
  lda arr_done
  beq @rts
  lda #1
  sta breathing
  rts
@breathe:
  lda frames
  and #7
  bne @rts
  lda spread
  clc
  adc spread_d
  sta spread
  beq :+
  cmp #FORM_SPREADS - 1
  bne @rts
: lda spread_d
  eor #$FE
  sta spread_d
  rts

mul10: .byte 0, 10, 20, 30, 40, 50, 60, 70, 80
mul5:  .byte 0, 5, 10, 15, 20, 25, 30, 35, 40

; Y = slot: cx, cy its place now. Keeps X.
slot_target:
  phx
  ldx spread
  lda slot_col,y
  clc
  adc mul10,x
  sta cx
  lda slot_row,y
  clc
  adc mul5,x
  tax
  lda form_y,x
  sta cy
  ldx cx
  lda form_x,x
  ldx breathing
  bne :+
  clc
  adc sway
: sta cx
  plx
  rts

; ---------------------------------------------------------------------------
; Every craft, every frame
; ---------------------------------------------------------------------------
update_enemies:
  stz divers
  stz busy
  ldx #0
@each:
  lda e_age,x
  inc a
  beq :+
  sta e_age,x
: lda e_state,x
  beq @next
  cmp #ES_FORM
  beq @form
  inc busy
  lda e_mode,x
  cmp #EM_DIVE
  bne :+
  inc divers
: lda e_state,x
  cmp #ES_PATH
  bne :+
  jsr run_program
  bra @next
: cmp #ES_HOME
  bne :+
  jsr home_step
  bra @next
: jsr snare_step
  bra @next
@form:
  ldy e_slot,x
  jsr slot_target
  lda cx
  sta e_x,x
  lda cy
  sta e_y,x
@next:
  inx
  cpx #NE
  bne @each
  rts

; X = craft: start flying home to its slot
start_home:
  lda #ES_HOME
  sta e_state,x
  stz e_xl,x
  stz e_yl,x
  rts

; X = craft: two pixels a frame toward its slot on each axis
home_step:
  ldy e_slot,x
  jsr slot_target
  ldy #1                              ; x step sign + 1
  lda e_x,x
  cmp cx
  beq @y
  bcs @left
  inc e_x,x
  iny
  lda e_x,x
  cmp cx
  beq @y
  inc e_x,x
  bra @y
@left:
  dec e_x,x
  dey
  lda e_x,x
  cmp cx
  beq @y
  dec e_x,x
@y:
  sty tmp
  ldy #1
  lda e_y,x
  cmp cy
  beq @face
  bcs @up
  inc e_y,x
  iny
  lda e_y,x
  cmp cy
  beq @face
  inc e_y,x
  bra @face
@up:
  dec e_y,x
  dey
  lda e_y,x
  cmp cy
  beq @face
  dec e_y,x
@face:
  ; index tmp * 3 + y
  sty tmp+1
  lda tmp
  asl a
  adc tmp
  adc tmp+1
  tay
  lda home_face,y
  sta e_face,x
  lda e_x,x
  cmp cx
  bne @rts
  lda e_y,x
  cmp cy
  bne @rts
  lda #ES_FORM
  sta e_state,x
  lda #EM_ENTER
  sta e_mode,x
  lda #$FF
  sta e_lead,x
@rts:
  rts

; ---------------------------------------------------------------------------
; Flight programs (DESIGN.md, "Paths")
; ---------------------------------------------------------------------------
run_program:
  lda e_pl,x
  sta pp
  lda e_ph,x
  sta pp+1
  lda e_mir,x
  sta mir
@again:
  lda e_cnt,x
  beq @fetch
  jmp @timed
@fetch:
  lda (pp)
  asl a
  tay
  lda @op_jump+1,y
  pha
  lda @op_jump,y
  pha
  rts                                 ; to the op's handler - 1
@op_jump:
  .word @end - 1, @turn - 1, @dir - 1, @aim - 1, @fire - 1, @wrap - 1, @snare - 1, @pos - 1
@end:
  lda e_mode,x
  cmp #EM_SORTIE
  beq :+
  jsr start_home
  jmp @save
: lda #OPT_COAST
  sta e_op,x
  lda #1
  sta e_cnt,x
  jmp @timed
@turn:
  ldy #1
  lda (pp),y
  sta e_cnt,x
  iny
  lda (pp),y
  sta e_turn,x
  lda #OPT_TURN
  sta e_op,x
  lda #3
  jsr pp_add
  lda e_cnt,x
  beq @again
  jmp @timed
@dir:
  ldy #1
  lda (pp),y
  sta e_dir,x
  lda #2
  jsr pp_add
  bra @again
@aim:
  ldy #1
  lda (pp),y
  sta e_cnt,x
  lda #OPT_AIM
  sta e_op,x
  lda #2
  jsr pp_add
  bra @timed
@fire:
  jsr enemy_fire
  lda #1
  jsr pp_add
  jmp @again
@wrap:
  lda #OPT_WRAP
  sta e_op,x
  lda #128
  sta e_dir,x
  lda #1
  sta e_cnt,x
  jsr pp_add
  bra @timed
@snare:
  lda #1
  jsr pp_add
  jsr save_pp
  jmp start_snare
@pos:
  ldy #1
  lda (pp),y
  ldy mir
  beq :+
  eor #$FF
  sec
  adc #240                            ; 240 - x: the mirror image
: sta e_x,x
  ldy #2
  lda (pp),y
  sta e_y,x
  lda #$80
  sta e_xl,x
  sta e_yl,x
  lda #3
  jsr pp_add
  jmp @again

@timed:
  lda e_op,x
  cmp #OPT_AIM
  beq @aimstep
  cmp #OPT_TURN
  bne @move                           ; wrap and coast never count down
  lda e_dir,x
  clc
  adc e_turn,x
  sta e_dir,x
  dec e_cnt,x
@move:
  jsr move_dir
  bra @after
@aimstep:
  dec e_cnt,x
  lda #128
  sta e_dir,x
  inc e_y,x
  inc e_y,x
  jsr player_cx                       ; A = stored x to aim at
  ldy e_lead,x
  bmi @aimx
  ; an escort keeps its place beside its warden: aim off by the slots' gap
  sta tmp
  lda e_slot,x
  tay
  lda slot_col,y
  ldy e_lead,x
  sec
  sbc slot_col,y
  asl a
  asl a
  asl a
  asl a
  clc
  adc tmp
@aimx:
  cmp e_x,x
  beq :+
  bcc @aleft
  inc e_x,x
  bra :+
@aleft:
  dec e_x,x
: lda #8
  sta e_face,x
@after:
  ; leaving the field
  lda e_mode,x
  cmp #EM_SORTIE
  beq @sortie
  cmp #EM_DIVE
  bne @save
  lda e_y,x
  cmp #BOTTOM_S
  bcc @save
  ; below the field: back in from the top above the slot
  ldy e_slot,x
  jsr slot_target
  lda cx
  sta e_x,x
  lda #8
  sta e_y,x
  jsr start_home
  bra @save
@sortie:
  lda e_age,x
  cmp #30
  bcc @save
  lda e_x,x
  cmp #4
  bcc @gone
  cmp #FIELD_W + SX
  bcs @gone
  lda e_y,x
  cmp #12
  bcc @gone
  cmp #BOTTOM_S
  bcc @save
@gone:
  stz e_state,x
  dec alive_n
  rts
@save:
save_pp:
  lda pp
  sta e_pl,x
  lda pp+1
  sta e_ph,x
  rts

; A = bytes: pp moves on
pp_add:
  clc
  adc pp
  sta pp
  bcc :+
  inc pp+1
: rts

; X = craft: one frame along its heading (mirrored when mir), and its face
move_dir:
  lda e_dir,x
  lsr a
  lsr a
  tay
  lda mir
  bne @neg
  clc
  lda e_xl,x
  adc vel_x_lo,y
  sta e_xl,x
  lda e_x,x
  adc vel_x_hi,y
  sta e_x,x
  bra @y
@neg:
  sec
  lda e_xl,x
  sbc vel_x_lo,y
  sta e_xl,x
  lda e_x,x
  sbc vel_x_hi,y
  sta e_x,x
@y:
  clc
  lda e_yl,x
  adc vel_y_lo,y
  sta e_yl,x
  lda e_y,x
  adc vel_y_hi,y
  sta e_y,x
  ; face: ((dir + 8) >> 4) & 15, mirrored when mir
  lda e_dir,x
  clc
  adc #8
  lsr a
  lsr a
  lsr a
  lsr a
  ldy mir
  beq :+
  eor #$FF
  inc a
  and #15
: sta e_face,x
  rts

; ---------------------------------------------------------------------------
; Attacks
; ---------------------------------------------------------------------------
attack:
  lda sortie
  beq @far578_5
  jmp @rts
@far578_5:
  lda arr_done
  bne @far580_4
  jmp @rts
@far580_4:
  lda p_state
  bne @rts                            ; only at a live Kestrel
  dec att_t
  bne @rts
  jsr rand
  and #31
  ldy diff
  clc
  adc dif_att,y
  sta att_t
  lda divers
  cmp dif_divers,y
  bcs @rts
  jsr rand
  sta tmp+3
  cmp #36
  bcs @warden
  jsr try_snare
  bcc @rts
@warden:
  lda tmp+3
  cmp #96
  bcs @single
  jsr try_warden
  bcc @rts
@single:
  jsr rand
  and #63
  cmp #NE
  bcc :+
  sbc #24
: tax
  ldy #NE
@scan:
  lda e_state,x
  cmp #ES_FORM
  bne @no
  lda e_kind,x
  cmp #K_WARDEN
  beq @no
  ; shards loop from stage 3 on, half the time
  lda e_kind,x
  beq @shard
  lda #PATH_D_SPINDLE
  bra @go
@shard:
  lda stage
  cmp #3
  bcc :+
  jsr rand
  and #1
  beq :+
  lda #PATH_D_LOOP
  bra @go
: lda #PATH_D_SHARD
@go:
  jmp start_dive
@no:
  inx
  cpx #NE
  bcc :+
  ldx #0
: dey
  bne @scan
@rts:
  rts

; a warden in formation, from a random start: X, carry clear; else carry set
find_warden:
  jsr rand
  and #3
  clc
  adc #3
  sta tmp
  ldy #4
@scan:
  ldx tmp
  lda e_state,x
  cmp #ES_FORM
  beq @found
  inx
  cpx #7
  bcc :+
  ldx #3
: stx tmp
  dey
  bne @scan
  sec
  rts
@found:
  clc
  rts

; a warden dives with up to two spindle escorts. Carry set if none could.
try_warden:
  ; the warden holding a snared ship goes half the time
  lda cap_state
  cmp #CAP_HELD
  bne @any
  ldx cap_w
  lda e_state,x
  cmp #ES_FORM
  bne @any
  jsr rand
  and #1
  bne @go
@any:
  jsr find_warden
  bcc @go
  rts
@go:
  stx tmp+2
  lda #PATH_D_WARDEN
  jsr start_dive
  ldx tmp+2
  lda e_mir,x
  sta tmp+1
  stz cnt
  ; row 1, columns c-1, c, c+1
  lda slot_col,x
  clc
  adc #9                              ; slot 10 + c - 1
  sta tmp
  ldy #3
@esc:
  ldx tmp
  lda e_state,x
  cmp #ES_FORM
  bne @noesc
  phy
  lda #PATH_D_WARDEN
  jsr start_dive
  ply
  lda tmp+1
  sta e_mir,x                         ; fly the warden's mirror image
  lda tmp+2
  sta e_lead,x
  inc cnt
  lda cnt
  cmp #2
  beq @done
@noesc:
  inc tmp
  dey
  bne @esc
@done:
  clc
  rts

; a warden dives to cast the snare. Carry set if it could not.
try_snare:
  lda beam_w
  cmp #$FF
  bne @no
  lda cap_state
  bne @no
  lda p_twin
  bne @no
  jsr find_warden
  bcs @no
  stx beam_w
  stz beam_got
  stz beam_rows
  lda p_x
  clc
  adc #SX
  cmp #40
  bcs :+
  lda #40
: cmp #192
  bcc :+
  lda #192
: sta beam_tx
  lda #PATH_D_SNARE
  jsr start_dive
  clc
  rts
@no:
  sec
  rts

; X = craft, A = dive path
start_dive:
  tay
  lda path_lo,y
  sta e_pl,x
  lda path_hi,y
  sta e_ph,x
  lda #ES_PATH
  sta e_state,x
  lda #EM_DIVE
  sta e_mode,x
  stz e_cnt,x
  stz e_xl,x
  stz e_yl,x
  lda #$FF
  sta e_lead,x
  lda slot_col,x
  cmp #5
  lda #0
  rol a                               ; mirror on the right half
  sta e_mir,x
  inc divers
  phx
  lda #SFX_ID_DIVE
  jsr sfx
  plx
  rts

; ---------------------------------------------------------------------------
; Shots from the Swarm (P_FIRE)
; ---------------------------------------------------------------------------
enemy_fire:
  lda phase
  cmp #PH_PLAY
  bne @rts
  lda sortie
  bne @rts
  lda p_state
  bne @rts
  lda e_y,x
  cmp #(150 + SY)
  bcs @rts
  ldy diff
  lda dif_bul,y
  sta tmp
  stz tmp+1
  ldy #NBUL - 1
: lda b_on,y
  beq :+
  inc tmp+1
: dey
  bpl :--
  lda tmp+1
  cmp tmp
  bcs @rts
  jsr rand
  ldy diff
  cmp dif_fire,y
  bcs @rts
  ldy #NBUL - 1
: lda b_on,y
  beq @free
  dey
  bpl :-
@rts:
  rts
@free:
  lda #1
  sta b_on,y
  lda e_x,x
  clc
  adc #4
  sta b_x,y
  lda #$80
  sta b_xl,y
  lda e_y,x
  clc
  adc #10
  sta b_y,y
  ; vx = (target - x) / 2, clamped to +-40, times 16 (8.8): about 0.85 of the way
  jsr player_cx
  clc
  adc #4
  sec
  sbc b_x,y
  ror a
  eor #$80
  bmi @neg
  cmp #40
  bcc :+
  lda #40
  bra :+
@neg:
  cmp #<-40
  bcs :+
  lda #<-40
: sta tmp
  stz tmp+1
  lda tmp
  bpl :+
  dec tmp+1
: asl tmp
  rol tmp+1
  asl tmp
  rol tmp+1
  asl tmp
  rol tmp+1
  asl tmp
  rol tmp+1
  lda tmp
  sta b_vx,y
  lda tmp+1
  sta b_vxh,y
  rts

; A = stored x of the Kestrel's left edge (the middle of a twin)
player_cx:
  lda p_twin
  beq :+
  lda #8
: clc
  adc p_x
  adc #SX
  rts

; ---------------------------------------------------------------------------
; The snare beam
; ---------------------------------------------------------------------------
start_snare:
  lda #ES_SNARE
  sta e_state,x
  stz e_op,x
  stz e_cnt,x
  lda #8
  sta e_face,x
  rts

snare_step:
  lda e_op,x
  bne @open
  ; down to the casting height, sliding over the target (2 px a frame)
  ldy #2
@slide:
  lda e_x,x
  cmp beam_tx
  beq :+
  bcc @r
  dec e_x,x
  bra :+
@r:
  inc e_x,x
: dey
  bne @slide
  lda #8
  sta e_face,x
  lda e_y,x
  cmp #SNARE_Y_S
  bcs :+
  inc e_y,x
  inc e_y,x
  rts
: lda e_x,x
  cmp beam_tx
  bne @rts
  lda #1
  sta e_op,x
  stz e_cnt,x
  stz beam_rows
  rts
@open:
  cmp #1
  bne @hold
  inc e_cnt,x
  lda e_cnt,x
  cmp #6
  bcc @rts
  stz e_cnt,x
  inc beam_rows
  lda beam_rows
  cmp #BEAM_H
  bcc @rts
  lda #2
  sta e_op,x
  lda #120
  sta e_cnt,x
  lda #SFX_ID_BEAM
  phx
  jsr sfx
  plx
@rts:
  rts
@hold:
  cmp #2
  bne @close
  lda cap_state
  cmp #CAP_PULL
  beq @rts                            ; hold until the ship is up
  lda e_cnt,x
  and #63
  bne :+
  phx
  lda #SFX_ID_BEAM
  jsr sfx
  plx
: ; a Kestrel under the open beam is caught
  lda beam_got
  bne @count
  lda p_state
  bne @count
  lda p_twin
  bne @count
  lda p_x
  clc
  adc #SX
  sec
  sbc e_x,x
  clc
  adc #14
  cmp #28
  bcs @count
  ; caught
  lda #1
  sta beam_got
  lda #P_SNARED
  sta p_state
  lda #CAP_PULL
  sta cap_state
  lda p_x
  clc
  adc #SX
  sta cap_x
  lda #PY_S
  sta cap_y
  stx cap_w
  stz b_on                            ; (no shots at a ship being pulled)
  rts
@count:
  dec e_cnt,x
  bne @rts
  lda #3
  sta e_op,x
  stz e_cnt,x
  rts
@close:
  inc e_cnt,x
  lda e_cnt,x
  cmp #4
  bcc @rts
  stz e_cnt,x
  dec beam_rows
  bne @rts
  lda #$FF
  sta beam_w
  lda beam_got
  beq @dive
  jmp start_home                      ; home with its prize
@dive:
  lda #<prog_wrap
  sta e_pl,x
  lda #>prog_wrap
  sta e_ph,x
  stz e_cnt,x
  lda #ES_PATH
  sta e_state,x
  rts

; ---------------------------------------------------------------------------
; X = craft hit (by a missile, or by ramming the Kestrel). Carry set if it
; was destroyed, clear if it only took a hit.
; ---------------------------------------------------------------------------
hit_enemy:
  lda e_hp,x
  cmp #2
  bne @kill
  dec e_hp,x
  phx
  lda #SFX_ID_HIT
  jsr sfx
  plx
  clc
  rts
@kill:
  ; points
  lda sortie
  beq :+
  inc hits
  stz pts_lo
  lda #$01
  sta pts_mid
  bra @add
: ldy e_kind,x
  lda e_state,x
  cmp #ES_FORM
  bne @diving
  lda form_lo,y
  sta pts_lo
  lda form_mid,y
  sta pts_mid
  bra @add
@diving:
  lda dive_lo,y
  sta pts_lo
  lda dive_mid,y
  sta pts_mid
  cpy #K_WARDEN
  bne @add
  ; a diving warden: 300, 600 with one escort, 1200 with two
  stz cnt
  stx tmp
  ldy #NE - 1
@esc:
  lda e_lead,y
  cmp tmp
  bne @en
  lda e_state,y
  beq @en
  cmp #ES_FORM
  beq @en
  inc cnt
@en:
  dey
  bpl @esc
  ldy cnt
  lda war_pts,y
  sta pts_mid
  tya
  jsr fx_points
@add:
  phx
  jsr add_score
  plx
  ; the snared ship
  lda cap_state
  cmp #CAP_HELD
  bne @nocap
  cpx cap_w
  bne @nocap
  lda e_state,x
  cmp #ES_FORM
  beq @flee
  lda p_state
  bne @flee
  lda p_twin
  bne @flee
  lda #CAP_FREE
  sta cap_state
  bra @nocap
@flee:
  lda #CAP_FLEE
  sta cap_state
@nocap:
  ; the beam
  cpx beam_w
  bne @nobeam
  stz beam_rows
  lda #$FF
  sta beam_w
  lda cap_state
  cmp #CAP_PULL
  bne @nobeam
  ; cut off mid-pull: the ship drops back into play
  stz cap_state
  stz p_state
  lda cap_x
  sec
  sbc #SX
  sta p_x
@nobeam:
  stz e_state,x
  dec alive_n
  lda e_x,x
  ldy e_y,x
  jsr fx_pop
  lda e_kind,x
  cmp #K_WARDEN
  beq :+
  lda #SFX_ID_POP
  bra :++
: lda #SFX_ID_BURST
: phx
  jsr sfx
  plx
  sec
  rts

war_pts: .byte $03, $06, $12
