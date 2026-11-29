; ===========================================================================
; Start, the title, the game and its stages
; ===========================================================================
game_start:
  sei                                 ; we own the machine
  cld
  ldx #$FF
  txs
  jsr clear_bss
  lda #$FF
  sta pad_prev
  lda #$A7
  sta seed
  lda #$3C
  sta seed+1
  lda #'K'
  sta SIGNATURE
  lda #'S'
  sta SIGNATURE+1
  stz SIGNATURE+2
  lda #$03                            ; top score 030000
  sta top+2

  ; assets
  Load PAL_MAIN
  UsePalettes PAL_MAIN
  Load CHR_SPRITES
  UseTileset CHR_SPRITES, #2
  Load CHR_UI
  UseTileset CHR_UI, #3
  Load CHR_SPACE
  UseTileset CHR_SPACE, #4
  Load BG_TITLE
  Load BG_SPACE
  Load SONG_TITLE
  Load SONG_START
  Load SONG_PATROL
  Load SONG_BONUS
  Load SONG_TALLY
  Load SONG_SNARED
  Load SONG_RESCUE
  Load SONG_GAMEOVER
  Load SFX_FIRE
  Load SFX_HIT
  Load SFX_POP
  Load SFX_BURST
  Load SFX_CRASH
  Load SFX_BEAM
  Load SFX_DIVE
  Load SFX_LIFE
  Load SFX_PAUSE
  Load SFX_SELECT
  Load SFX_TICK

  ; video
  SetViewport #0, #0
  SetScroll #0, #0
  SetSpriteCount #SPR_MAX
  SetChrBanks #4, #3, #3, #4, #2
  jsr setup_indexes
  jsr hide_all_sprites
  jsr clear_overlay
  SetLayers #(MIA_VIDEO_LAYER_BACKGROUND | MIA_VIDEO_LAYER_SPRITES | MIA_VIDEO_LAYER_OVERLAY)

; ===========================================================================
; Title
; ===========================================================================
title:
  lda #MODE_TITLE
  sta SIGNATURE+2
  jsr hide_all_sprites
  jsr clear_overlay
  stz scroll_y
  stz scroll_y+1
  SetScroll #0, #0
  DrawScreen BG_TITLE, #0, #0, #0
  jsr setup_indexes
  lda #PAL_HI
  sta text_attr
  ldx #TITLE_TOP_COL
  ldy #TITLE_TOP_ROW
  jsr ov_cursor
  jsr put_top
  lda #MUS_TITLE
  jsr play_music
  stz blink
  lda #$FF
  sta pad_prev
@loop:
  jsr frame_wait
  jsr rand                            ; stir while waiting
  jsr cycle_stars
  jsr title_roster
  inc blink
  lda blink
  and #31
  bne @keys
  lda blink
  and #32
  jsr title_press
@keys:
  lda pad_new
  and #(CL_PAD_START | CL_PAD_A)
  beq @loop
  lda #SFX_ID_SELECT
  jsr sfx
  jsr new_game
  jmp title

; A = 0: draw PUSH START, else blank it
title_press:
  pha
  jsr select_ours
  lda #PAL_HI
  sta text_attr
  ldx #(TITLE_PRESS_COL + (TITLE_PRESS_LEN - 10) / 2)
  ldy #TITLE_PRESS_ROW
  jsr ov_cursor
  pla
  bne @blank
  lda #<str_push
  sta ptr
  lda #>str_push
  sta ptr+1
  jmp put_str
@blank:
  ldx #10
: jsr put_space
  dex
  bne :-
  rts

; the three Swarm craft beside their points, wings beating
title_roster:
  jsr begin_sprites
  lda #(TITLE_ROSTER_Y + SY)
  sta cy
  ldx #0
@one:
  lda #(TITLE_ROSTER_X + SX)
  sta s_x
  lda cy
  sta s_y
  lda kind_pal,x
  sta s_a
  lda #2
  sta s_f
  lda kind_base,x
  sta s_t
  lda frames
  and #32
  beq :+
  lda s_t
  clc
  adc #20
  sta s_t
: jsr emit16
  lda cy
  clc
  adc #TITLE_ROSTER_DY
  sta cy
  inx
  cpx #3
  bne @one
  jmp end_sprites

; ===========================================================================
; A game
; ===========================================================================
new_game:
  stz score
  stz score+1
  stz score+2
  lda #2
  sta lives
  stz life_flags
  lda #1
  sta stage
  stz p_twin
  stz cap_state
  stz p_state
  lda #104
  sta p_x
  stz game_end
  stz paused
  ldx #NFX - 1
: stz fx_kind,x
  dex
  bpl :-
  jsr hide_all_sprites
  jsr clear_overlay
  DrawScreen BG_SPACE, #0, #0, #0
  jsr setup_indexes
  jsr hud_init
  lda #MODE_PLAY
  sta SIGNATURE+2
  lda #MUS_START
  ldx #<JINGLE_START_FRAMES
  ldy #>JINGLE_START_FRAMES
  jsr jingle
  jsr start_stage
  lda #<JINGLE_START_FRAMES
  sta ph_t
  lda #>JINGLE_START_FRAMES
  sta ph_t+1
  lda #PAL_HI
  sta text_attr
  lda #<str_player
  ldx #>str_player
  ldy #MSG_ROW - 2
  jsr show_msg
@loop:
  jsr play_frame
  lda game_end
  beq @loop
  jsr stop_music
  rts

; the next stage: the Swarm resets, a message, maybe the bonus jingle
start_stage:
  lda stage                           ; every 4th stage is a bonus sortie
  and #3
  beq :+
  stz sortie
  bra :++
: lda #1
  sta sortie
: lda stage
  dec a
  cmp #16
  bcc :+
  lda #15
: sta diff
  jsr reset_swarm
  jsr clear_shots
  stz cap_state
  stz hits
  lda #PH_INTRO
  sta phase
  lda #150
  sta ph_t
  stz ph_t+1
  jsr clear_msgs
  jsr hud_stage
  lda sortie
  bne @bonus
  lda #PAL_CYAN
  sta text_attr
  ldx #10
  ldy #MSG_ROW
  jsr ov_cursor
  lda #<str_stage
  sta ptr
  lda #>str_stage
  sta ptr+1
  jsr put_str
  jsr put_space
  lda stage
  jmp put_num
@bonus:
  lda #PAL_HI
  sta text_attr
  lda #<str_bonus
  ldx #>str_bonus
  ldy #MSG_ROW
  jsr show_msg
  lda #MUS_BONUS
  ldx #<JINGLE_BONUS_FRAMES
  ldy #>JINGLE_BONUS_FRAMES
  jsr jingle
  lda #<JINGLE_BONUS_FRAMES
  sta ph_t
  lda #>JINGLE_BONUS_FRAMES
  sta ph_t+1
  rts

; ---------------------------------------------------------------------------
; One frame of play
; ---------------------------------------------------------------------------
play_frame:
  jsr frame_wait
.if CHEATS
  lda pad_new
  and #CL_PAD_SELECT
  beq :+
  jsr cheat_clear
: lda pad_new
  and #CL_PAD_B
  beq :+
  lda p_state
  ora cap_state
  bne :+
  lda #1
  sta p_twin
  lda #3
  sta lives
:
.endif
  lda pad_new
  and #CL_PAD_START
  beq :+
  lda phase
  cmp #PH_OVER
  beq :+
  jsr pause
: ; the stars drift down
  lda frames
  and #1
  bne @scrolled
  lda scroll_y
  bne :+
  lda #200
: dec a
  sta scroll_y
  SetScroll #0, scroll_y
  jsr select_ours
@scrolled:
  jsr cycle_stars
  lda beam_rows
  beq :+
  jsr cycle_beam
: lda phase
  cmp #PH_OVER
  beq :+
  jsr tick_music
: jsr phase_step
  jsr update_player
  jsr update_missiles
  lda phase
  cmp #PH_PLAY
  bne :+
  inc st_t
  bne :+
  inc st_t+1
: lda phase
  cmp #PH_PLAY
  bne :+
  jsr spawn_arrivals
: jsr update_formation
  jsr update_enemies
  jsr attack
  jsr update_bullets
  jsr ram_check
  jsr cap_ram_check
  jsr update_captive
  jsr update_fx
  jsr respawn_check
  jsr draw_sprites
  jsr hud_tick
  lda msg_t
  beq :+
  dec msg_t
  bne :+
  jsr clear_msgs
: rts

.if CHEATS
cheat_clear:
  ldx #NE - 1
: stz e_state,x
  dex
  bpl :-
  stz alive_n
  lda #NCRAFT
  sta arr_i
  lda #1
  sta arr_done
  lda #$FF
  sta beam_w
  stz beam_rows
  lda cap_state
  cmp #CAP_PULL
  bne :+
  stz p_state
: stz cap_state
  rts
.endif

pause:
  jsr stop_music
  lda #SFX_ID_PAUSE
  jsr sfx
  lda #PAL_HI
  sta text_attr
  lda #<str_pause
  ldx #>str_pause
  ldy #MSG_ROW + 2
  jsr show_msg
@wait:
  jsr frame_wait
  lda pad_new
  and #CL_PAD_START
  beq @wait
  jsr clear_msgs
  stz mus_t
  stz mus_t+1
  lda #MUS_PATROL
  jmp play_music_force

; ---------------------------------------------------------------------------
; The stage's phases
; ---------------------------------------------------------------------------
; ph_t counts down; carry set when it reached 0
ph_count:
  lda ph_t
  bne :+
  lda ph_t+1
  beq @zero
  dec ph_t+1
: dec ph_t
  lda ph_t
  ora ph_t+1
  bne :+
@zero:
  sec
  rts
: clc
  rts

phase_step:
  lda phase
  cmp #PH_INTRO
  bne @play
  jsr ph_count
  bcc @rts
  jsr clear_msgs
  lda #PH_PLAY
  sta phase
  rts
@play:
  cmp #PH_PLAY
  bne @clear
  lda arr_done
  beq @rts
  lda alive_n
  bne @rts
  lda cap_state
  bne @rts
  lda p_state
  cmp #P_SNARED
  beq @rts
  lda sortie
  bne @result
  lda #PH_CLEAR
  sta phase
  lda #100
  sta ph_t
  stz ph_t+1
@rts:
  rts
@result:
  lda #PH_RESULT
  sta phase
  lda #<300
  sta ph_t
  lda #>300
  sta ph_t+1
  lda #PAL_CYAN
  sta text_attr
  ldx #7
  ldy #MSG_ROW - 2
  jsr ov_cursor
  lda #<str_hits
  sta ptr
  lda #>str_hits
  sta ptr+1
  jsr put_str
  jsr put_space
  jsr put_space
  lda hits
  jsr put_num
  lda #MUS_TALLY
  ldx #<JINGLE_TALLY_FRAMES
  ldy #>JINGLE_TALLY_FRAMES
  jmp jingle
@clear:
  cmp #PH_CLEAR
  bne @res
  jsr ph_count
  bcc @rts
@next:
  lda stage
  inc a
  bne :+
  lda #255
: sta stage
  jmp start_stage
@res:
  cmp #PH_RESULT
  bne @over
  lda ph_t+1
  bne :+
  lda ph_t
  cmp #200
  bne :+
  jsr show_bonus
: jsr ph_count
  bcc @rts
  bra @next
@over:
  jsr ph_count
  bcc @rts
  lda #1
  sta game_end
  rts

; the sortie's bonus: 100 a hit, 10,000 for all 40
show_bonus:
  lda hits
  cmp #NCRAFT
  beq @perfect
  lda #PAL_HI
  sta text_attr
  ldx #9
  ldy #MSG_ROW + 1
  jsr ov_cursor
  lda #<str_bonusp
  sta ptr
  lda #>str_bonusp
  sta ptr+1
  jsr put_str
  jsr put_space
  jsr put_space
  lda hits
  jsr put_num
  lda hits
  beq :+
  lda #'0'
  jsr put_char
  jsr put_char
: ; hits as BCD hundreds
  lda hits
  ldx #0
  sed
: cmp #0
  beq :+
  pha
  txa
  clc
  adc #1
  tax
  pla
  dec a
  bra :-
: cld
  stx pts_mid
  stz pts_lo
  jsr add_score
  lda #SFX_ID_TICK
  jmp sfx
@perfect:
  lda #PAL_HI
  sta text_attr
  lda #<str_perfect
  ldx #>str_perfect
  ldy #MSG_ROW + 1
  jsr show_msg
  lda #PAL_RED
  sta text_attr
  lda #<str_special
  ldx #>str_special
  ldy #MSG_ROW + 3
  jsr show_msg
  stz pts_lo
  lda #$50
  sta pts_mid
  jsr add_score
  jsr add_score
  lda #SFX_ID_LIFE
  jmp sfx

; ---------------------------------------------------------------------------
; A ship lost: the next comes when the sky is calm; none left ends the game
; ---------------------------------------------------------------------------
respawn_check:
  lda p_state
  cmp #P_GONE
  beq @far578_2
  jmp @rts
@far578_2:
  lda phase
  cmp #PH_OVER
  bne @far581_1
  jmp @rts
@far581_1:
  lda lives
  bne @have
  ; game over
  lda #PH_OVER
  sta phase
  lda #<300
  sta ph_t
  lda #>300
  sta ph_t+1
  lda #P_OFF
  sta p_state
  lda #MODE_OVER
  sta SIGNATURE+2
  stz mus_t
  stz mus_t+1
  lda #MUS_OVER
  jsr play_music_force
  stz msg_t
  jsr clear_msgs
  lda #PAL_RED
  sta text_attr
  lda #<str_over
  ldx #>str_over
  ldy #MSG_ROW
  jmp show_msg
@have:
  lda p_t
  bne @count
  ; wait for the divers to settle and the snared ship to be held
  lda busy
  bne @rts
  lda cap_state
  cmp #CAP_PULL
  beq @rts
  cmp #CAP_FREE
  beq @rts
  lda msg_t
  bne @rts
  lda #90
  sta p_t
  jsr clear_msgs
  lda #PAL_CYAN
  sta text_attr
  lda #<str_ready
  ldx #>str_ready
  ldy #MSG_ROW
  jmp show_msg
@count:
  dec p_t
  bne @rts
  dec lives
  stz p_state
  stz p_twin
  lda #104
  sta p_x
  jsr clear_msgs
@rts:
  rts
