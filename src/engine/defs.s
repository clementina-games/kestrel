; ---------------------------------------------------------------------------
; Constants
; ---------------------------------------------------------------------------
; Coordinates: craft positions are "stored" bytes, field pixel + 16 for x
; and + 32 for y, so a craft just off the field still fits a byte. The
; field is screen pixels 0-223 x 0-199.
SX          = 16                      ; stored x of field x 0
SY          = 32                      ; stored y of field y 0
FIELD_W     = 224
PLAYER_Y    = 176                     ; field y of the Kestrel's top
PY_S        = PLAYER_Y + SY           ; ... stored (208)
PX_MAX      = FIELD_W - 16            ; highest single ship x (208)
PX_MAX2     = FIELD_W - 32            ; highest twin ship x (192)
BOTTOM_S    = 236                     ; stored y below which divers wrap
SNARE_Y_S   = 112 + SY                ; where a warden stops to cast

OVNT        = MIA_VIDEO_OVERLAY_NT_OFFSET
OVAT        = MIA_VIDEO_OVERLAY_ATTR_OFFSET
OAM         = MIA_VIDEO_OAM_OFFSET
PAL_RAM     = $000100
IDX_T       = $00                     ; our descriptors: tiles (window A)
IDX_C       = $01                     ; attributes (window B)
IDX_S       = $02                     ; OAM stream (window A)
IDX_P       = $03                     ; palette RAM (window A)

SP_FLIPX    = $20                     ; sprite attribute bits
SP_FLIPY    = $40
SPR_MAX     = 255                     ; OAM records the renderer scans

; enemies: 40 records (normal stages: record = slot = row * 10 + col)
NE          = 50                      ; records: slot = row * 10 + col (40 used)
NCRAFT      = 40
ES_NONE     = 0
ES_PATH     = 1                       ; flying a program
ES_HOME     = 2                       ; flying to its slot
ES_FORM     = 3                       ; in the formation
ES_SNARE    = 4                       ; warden casting the beam
EM_ENTER    = 0
EM_DIVE     = 1
EM_SORTIE   = 2
OPT_TURN    = 0                       ; timed ops
OPT_AIM     = 1
OPT_WRAP    = 2
OPT_COAST   = 3
K_SHARD     = 0
K_SPINDLE   = 1
K_WARDEN    = 2

; the player
P_ALIVE     = 0
P_DEAD      = 1                       ; crash playing
P_GONE      = 2                       ; waiting to respawn
P_SNARED    = 3                       ; being pulled up
P_OFF       = 4                       ; between stages / game over

; the snared ship
CAP_NONE    = 0
CAP_PULL    = 1
CAP_HELD    = 2
CAP_FREE    = 3
CAP_FLEE    = 4

; shots
NMIS        = 4
NBUL        = 8
MIS_SPEED   = 6
BUL_SPEED   = 3

; effects
NFX         = 8
FX_NONE     = 0
FX_POP      = 1
FX_CRASH    = 2
FX_POINTS   = 3

; stage phases
PH_INTRO    = 0
PH_PLAY     = 1
PH_CLEAR    = 2
PH_RESULT   = 3
PH_OVER     = 4

VOICE_SFX   = 3
SIGNATURE   = $0280                   ; 'K','S', mode for checks/automation
MODE_TITLE  = 1
MODE_PLAY   = 2
MODE_OVER   = 4

; music
MUS_NONE    = 0
MUS_TITLE   = 1
MUS_START   = 2
MUS_PATROL  = 3
MUS_BONUS   = 4
MUS_TALLY   = 5
MUS_SNARED  = 6
MUS_RESCUE  = 7
MUS_OVER    = 8

; sound effects
SFX_ID_FIRE   = 0
SFX_ID_HIT    = 1
SFX_ID_POP    = 2
SFX_ID_BURST  = 3
SFX_ID_CRASH  = 4
SFX_ID_BEAM   = 5
SFX_ID_DIVE   = 6
SFX_ID_LIFE   = 7
SFX_ID_PAUSE  = 8
SFX_ID_SELECT = 9
SFX_ID_TICK   = 10

; HUD (overlay columns / rows)
HUD_COL     = 29
MSG_ROW     = 15
