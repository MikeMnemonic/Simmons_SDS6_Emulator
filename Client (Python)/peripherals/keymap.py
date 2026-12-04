"""SDS6 front panel key codes: (keyboard column, active-low row mask) as returned by the
factory GetKey routine ($FA00) and reported by the SDS6MON switch test (N 05).

All 20 function keys are resolved from the E52/F54 firmware handlers, the user manual
(Quick Programming List, power-up LED list) and the key LED bits each handler lights
(see keyboard.py). "fw" = derived that way; a real-unit check with SDS6MON N 05 is still
welcome but no entry is a guess any more.

Layout: each key column is one 2x2 block of the panel (left to right):
  $20 PROG PLAY / STORE SHOW     $21 CLEAR SEQ / PATTERN SONG    $22 START EXT.SH / STOP LOOP
  $23 THEN SET DYNAM / TEMPO TIMES                              $24 DUMP ENTER / LOAD ABORT

Columns $00-$1F are the 32 matrix step buttons; the row is the channel (bit 7 = channel 1).
"""

# Numeric keypad (KeyToDigit F925 + GetDigitOrEnter F900):
#   column $25 row bit n = digit n for n = 1..7
#   column $26: $7F = 9, $BF = 8, $DF = 0  (GetDigitOrEnter only accepts column-$26 rows with
#               bits 0-4 set; KeyToDigit returns 0 for $DF)
#   Row bit 0 ($FE) is NOT a digit: GetDigitOrEnter skips row $FE in every column (in v1 that
#   row in columns $20-$27 is the "tap" input - the physical keys are unknown).
DIGITS = {str(n): (0x25, 0xFF ^ (1 << n), 'fw') for n in range(1, 8)}
DIGITS['8'] = (0x26, 0xBF, 'fw')
DIGITS['9'] = (0x26, 0x7F, 'fw')
DIGITS['0'] = (0x26, 0xDF, 'fw')

# Function keys: columns $20-$24, rows $7F/$BF/$DF/$EF (20 keys)
FUNCTION_KEYS = {
    'PROG':            (0x20, 0x7F, 'fw'),   # main loop -> E800 program menu (edit / build)
    'PLAY':            (0x20, 0xDF, 'fw'),   # main loop -> F078 play menu (START / LOOP)
    'STORE':           (0x20, 0xBF, 'fw'),   # main loop -> F4E1 -> FA92 StorePattern (own red LED $20)
    'SHOW':            (0x20, 0xEF, 'fw'),   # main loop -> F3DD show menu (own red LED $02)
    'CLEAR':           (0x21, 0x7F, 'fw'),   # E064 clear menu: red + PATTERN/SEQ/SONG green ($95)
    'PATTERN':         (0x21, 0xBF, 'fw'),   # menus: pattern branch
    'SEQ':             (0x21, 0xDF, 'fw'),   # menus: sequence branch
    'SONG':            (0x21, 0xEF, 'fw'),   # menus: song branch
    'START':           (0x22, 0x7F, 'fw'),   # E6C5: restart pattern at step 0 ("Play Pattern NN Start")
    'STOP':            (0x22, 0xBF, 'fw'),   # EC20: stop when running
    'EXT\rSH.PATTERN': (0x22, 0xDF, 'fw'),   # sets the Ext. Short flag ($14)
    'LOOP':            (0x22, 0xEF, 'fw'),   # E583: clears play-once flag $26 ("Loop Start");
                                             #   in pattern edit E8F0: loop point = next step key
    'THEN':            (0x23, 0x7F, 'fw'),   # ED6D: repeat start = list position ($3E)
    'TEMPO':           (0x23, 0xBF, 'fw'),   # toggles Tempo x2 ($13) / enter tempo
    'SET\rDYNAM':      (0x23, 0xDF, 'fw'),   # dynamics entry, default value 6
    'TIMES':           (0x23, 0xEF, 'fw'),   # EFC6: repeat from THEN point N times
    'ENTER':           (0x24, 0x7F, 'fw'),   # E996 confirm; E52 idle: MIDI mode screen
    'LOAD':            (0x24, 0xBF, 'fw'),   # cartridge load (LoadFromCartridge)
    'DUMP':            (0x24, 0xDF, 'fw'),   # cartridge save (CartSave)
    'ABORT':           (0x24, 0xEF, 'fw'),   # FA83: abort, sends MIDI reset $FF
}


# Tap inputs (E44/F44 only): row $FE of key columns $20-$27, tap n = voice n. The firmware
# MainLoop FB25 plays the voice (and records it while running); the physical keys are unknown.
TAP = {n: (0x20 + n - 1, 0xFE, 'fw E44/F44') for n in range(1, 9)}


def matrix_key(column, channel):
    """Matrix step button: column 0-31, channel 1-8 (1 = top row = bit 7)."""
    return column, 0xFF ^ (0x80 >> (channel - 1))
