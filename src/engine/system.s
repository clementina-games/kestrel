; ===========================================================================
; Video setup, palettes, pacing, audio, utilities
; ===========================================================================

; Our descriptors: step 1 on write. Selects IDX_T in A and IDX_C in B.
setup_indexes:
  jsr cl_wait
  ldx #IDX_P
@each:
  stx IDXA_SELECT
  lda #CFG_IDXA_FLAGS
  sta CFG_SELECT
  lda #(1 << IDX_FLAG_W_STP_ENA)
  sta CFG_PORT
  lda #CFG_IDXA_STP_L
  sta CFG_SELECT
  lda #1
  sta CFG_PORT
  lda #CFG_IDXA_STP_H
  sta CFG_SELECT
  stz CFG_PORT
  lda #CFG_IDXA_ADDR_H
  sta CFG_SELECT
  stz CFG_PORT
  dex
  bpl @each
select_ours:
  lda #IDX_T
  sta IDXA_SELECT
  lda #IDX_C
  sta IDXB_SELECT
  rts

; A = palette RAM low byte (bank * 16 + colour * 2): window A's IDX_P there
pal_seek:
  pha
  lda #IDX_P
  sta IDXA_SELECT
  lda #CFG_IDXA_ADDR_H
  sta CFG_SELECT
  stz CFG_PORT
  lda #CFG_IDXA_ADDR_M
  sta CFG_SELECT
  lda #>PAL_RAM
  sta CFG_PORT
  lda #CFG_IDXA_ADDR_L
  sta CFG_SELECT
  pla
  sta CFG_PORT
  rts

; the stars twinkle: a new phase of bank 4 every 8 frames
cycle_stars:
  lda frames
  and #7
  bne @rts
  lda star_ph
  inc a
  and #7
  sta star_ph
  asl a
  asl a
  asl a
  asl a
  tax
  lda #(PAL_STARS * 16)
  jsr pal_seek
  ldy #16
: lda star_cycle,x
  sta IDXA_PORT
  inx
  dey
  bne :-
  jmp select_ours
@rts:
  rts

; the beam's bands run down: a new phase of bank 15 every 4 frames
cycle_beam:
  lda frames
  and #3
  bne @rts
  lda beam_ph
  inc a
  and #3
  sta beam_ph
  asl a
  asl a
  asl a
  asl a
  tax
  lda #(PAL_BEAM * 16)
  jsr pal_seek
  ldy #16
: lda beam_cycle,x
  sta IDXA_PORT
  inx
  dey
  bne :-
  jmp select_ours
@rts:
  rts

; ---------------------------------------------------------------------------
; Frame pacing and input
; ---------------------------------------------------------------------------
frame_wait:
  WaitTick
fw_after:
  sta ticks
  inc frames
  TickSound #VOICE_SFX
  ReadPad #0
  sta pad
  lda pad_prev
  eor #$FF
  and pad
  sta pad_new
  lda pad
  sta pad_prev
  lda sfx_t
  beq :+
  dec sfx_t
: jmp select_ours

; ---------------------------------------------------------------------------
; Sound effects (voice 3) with priorities
; ---------------------------------------------------------------------------
;               fire hit pop burst crash beam dive life pause select tick
sfx_prio_tbl: .byte 1, 2, 2, 3, 6, 3, 2, 5, 5, 4, 1
sfx_len_tbl:  .byte 8, 12, 18, 32, 76, 62, 26, 50, 20, 8, 3

; A = SFX_ID_*
sfx:
  tax
  lda sfx_t
  beq @play
  lda sfx_prio_tbl,x
  cmp sfx_prio
  bcs @play
  rts
@play:
  lda sfx_prio_tbl,x
  sta sfx_prio
  lda sfx_len_tbl,x
  sta sfx_t
  txa
  asl a
  tax
  jmp (sfx_jump,x)
sfx_jump:
  .addr @fire, @hit, @pop, @burst, @crash, @beam, @dive, @life, @pause, @select, @tick
@fire:
  PlaySound SFX_FIRE, #VOICE_SFX
  jmp select_ours
@hit:
  PlaySound SFX_HIT, #VOICE_SFX
  jmp select_ours
@pop:
  PlaySound SFX_POP, #VOICE_SFX
  jmp select_ours
@burst:
  PlaySound SFX_BURST, #VOICE_SFX
  jmp select_ours
@crash:
  PlaySound SFX_CRASH, #VOICE_SFX
  jmp select_ours
@beam:
  PlaySound SFX_BEAM, #VOICE_SFX
  jmp select_ours
@dive:
  PlaySound SFX_DIVE, #VOICE_SFX
  jmp select_ours
@life:
  PlaySound SFX_LIFE, #VOICE_SFX
  jmp select_ours
@pause:
  PlaySound SFX_PAUSE, #VOICE_SFX
  jmp select_ours
@select:
  PlaySound SFX_SELECT, #VOICE_SFX
  jmp select_ours
@tick:
  PlaySound SFX_TICK, #VOICE_SFX
  jmp select_ours

; ---------------------------------------------------------------------------
; Music
; ---------------------------------------------------------------------------

; A = MUS_*: plays it unless it is playing
play_music:
  cmp music
  bne play_music_force
  rts
play_music_force:
  pha
  jsr stop_music
  pla
  sta music
  asl a
  tax
  jmp (play_jump,x)
play_jump:
  .addr @none, @title, @start, @patrol, @bonus, @tally, @snared, @rescue, @over
@title:
  PlaySong SONG_TITLE
  jmp setup_indexes
@start:
  PlaySong SONG_START
  jmp setup_indexes
@patrol:
  PlaySong SONG_PATROL
  jmp setup_indexes
@bonus:
  PlaySong SONG_BONUS
  jmp setup_indexes
@tally:
  PlaySong SONG_TALLY
  jmp setup_indexes
@snared:
  PlaySong SONG_SNARED
  jmp setup_indexes
@rescue:
  PlaySong SONG_RESCUE
  jmp setup_indexes
@over:
  PlaySong SONG_GAMEOVER
@none:
  jmp setup_indexes

stop_music:
  StopSound #VOICE_SFX
  stz sfx_t
  lda music
  stz music
  asl a
  tax
  jmp (stop_jump,x)
stop_jump:
  .addr @none, @title, @start, @patrol, @bonus, @tally, @snared, @rescue, @over
@title:
  StopSong SONG_TITLE
  jmp setup_indexes
@start:
  StopSong SONG_START
  jmp setup_indexes
@patrol:
  StopSong SONG_PATROL
  jmp setup_indexes
@bonus:
  StopSong SONG_BONUS
  jmp setup_indexes
@tally:
  StopSong SONG_TALLY
  jmp setup_indexes
@snared:
  StopSong SONG_SNARED
  jmp setup_indexes
@rescue:
  StopSong SONG_RESCUE
  jmp setup_indexes
@over:
  StopSong SONG_GAMEOVER
@none:
  jmp setup_indexes

; A = MUS_* jingle, X/Y = its length in frames (lo/hi): plays it and has
; Patrol resume after it
jingle:
  stx mus_t
  sty mus_t+1
  jmp play_music_force

; each frame of play: Patrol comes back when a jingle ends
tick_music:
  lda mus_t
  ora mus_t+1
  beq @rts
  lda mus_t
  bne :+
  dec mus_t+1
: dec mus_t
  lda mus_t
  ora mus_t+1
  bne @rts
  lda #MUS_PATROL
  jmp play_music_force
@rts:
  rts

; ---------------------------------------------------------------------------
; Utilities
; ---------------------------------------------------------------------------

; 16-bit xorshift: A = next random byte. Keeps X and Y.
rand:
  lda seed+1
  lsr a
  lda seed
  ror a
  eor seed+1
  sta seed+1
  ror a
  eor seed
  sta seed
  eor seed+1
  sta seed+1
  lda seed
  eor frames
  rts

clear_bss:
  lda #<__BSS_RUN__
  sta ptr
  lda #>__BSS_RUN__
  sta ptr+1
  ldx #>__BSS_SIZE__
  ldy #0
  lda #0
@pages:
  cpx #0
  beq @tail
: sta (ptr),y
  iny
  bne :-
  inc ptr+1
  dex
  bra @pages
@tail:
  cpy #<__BSS_SIZE__
  beq @done
  sta (ptr),y
  iny
  bra @tail
@done:
  rts
