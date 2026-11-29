; ---------------------------------------------------------------------------
; Zero page
; ---------------------------------------------------------------------------
.segment "ZEROPAGE"
ptr:        .res 2
tmp:        .res 4
seed:       .res 2
pad:        .res 1
pad_new:    .res 1
pad_prev:   .res 1
ticks:      .res 1
frames:     .res 1
text_attr:  .res 1
pp:         .res 2                    ; program pointer of the craft running
ei:         .res 1                    ; craft index
mir:        .res 1
; sprite emitter
s_x:        .res 1                    ; stored coordinates
s_y:        .res 1
s_t:        .res 1
s_a:        .res 1
s_f:        .res 1
x0:         .res 1
x1:         .res 1
y0:         .res 1
y1:         .res 1
xh0:        .res 1
xh1:        .res 1
yh0:        .res 1
yh1:        .res 1
spr_n:      .res 1
cnt:        .res 1
cx:         .res 1                    ; scratch coordinates
cy:         .res 1
pts_lo:     .res 1
pts_mid:    .res 1

; ---------------------------------------------------------------------------
; Variables (cleared at start)
; ---------------------------------------------------------------------------
.segment "BSS"
e_state:    .res NE
e_kind:     .res NE
e_x:        .res NE
e_xl:       .res NE
e_y:        .res NE
e_yl:       .res NE
e_dir:      .res NE
e_turn:     .res NE
e_op:       .res NE
e_cnt:      .res NE
e_pl:       .res NE
e_ph:       .res NE
e_mode:     .res NE
e_mir:      .res NE
e_hp:       .res NE
e_lead:     .res NE                   ; escort: its warden, else $FF
e_face:     .res NE                   ; heading 0-15 for drawing
e_age:      .res NE
e_slot:     .res NE

; shots
m_on:       .res NMIS
m_x:        .res NMIS
m_y:        .res NMIS
b_on:       .res NBUL
b_x:        .res NBUL
b_xl:       .res NBUL
b_y:        .res NBUL
b_vx:       .res NBUL
b_vxh:      .res NBUL

; effects
fx_kind:    .res NFX
fx_x:       .res NFX
fx_y:       .res NFX
fx_t:       .res NFX
fx_aux:     .res NFX

; the player
p_state:    .res 1
p_x:        .res 1                    ; field x of the (left) ship
p_twin:     .res 1
p_t:        .res 1
lives:      .res 1                    ; ships in reserve
score:      .res 3                    ; BCD, low first
top:        .res 3
life_flags: .res 1
hud_dirty:  .res 1
lives_shown: .res 1

; the snared ship
cap_state:  .res 1
cap_x:      .res 1
cap_y:      .res 1
cap_w:      .res 1                    ; its warden
cap_face:   .res 1

; the beam
beam_w:     .res 1                    ; warden casting, $FF none
beam_rows:  .res 1
beam_ph:    .res 1
beam_t:     .res 1
beam_tx:    .res 1
beam_got:   .res 1

; the stage
stage:      .res 1                    ; 1-255
sortie:     .res 1                    ; this stage is a bonus sortie
diff:       .res 1                    ; 0-15
phase:      .res 1
ph_t:       .res 2
st_t:       .res 2                    ; frames since the arrivals began
arr_i:      .res 1
arr_done:   .res 1
alive_n:    .res 1                    ; craft not yet destroyed or gone
divers:     .res 1
busy:       .res 1
att_t:      .res 1
sway:       .res 1                    ; signed formation offset
sway_d:     .res 1
spread:     .res 1
spread_d:   .res 1
breathing:  .res 1
hits:       .res 1                    ; sortie hits
scroll_y:   .res 2
game_end:   .res 1
star_ph:    .res 1
paused:     .res 1
music:      .res 1
mus_t:      .res 2                    ; frames until Patrol resumes
sfx_prio:   .res 1
sfx_t:      .res 1
spr_prev:   .res 1
blink:      .res 1
msg_t:      .res 1                    ; frames until the field message clears
