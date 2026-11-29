.global __ACIA_BASE__

.global setup_acia
.global acia_write
.global acia_read

RDRF_MASK = %00001000   ; receiver data register full
TDRE_MASK = %00000010   ; transmit data register empty

; 6850 ACIA address defines
ACIAControl   = __ACIA_BASE__ + 0
ACIAStatus    = __ACIA_BASE__ + 0
ACIAData      = __ACIA_BASE__ + 1
ACIACommand   = __ACIA_BASE__ + 1

; ACIAControl Register
DIV16         = (1 << 0)
DIV64         = (1 << 1)
ACIA_RESET    = (DIV64 | DIV16)
DATA7E2       = (0 << 2)
DATA7O2       = (1 << 2)
DATA7E1       = (2 << 2)
DATA7O1       = (3 << 2)
DATA8N2       = (4 << 2)
DATA8N1       = (5 << 2)
DATA8E1       = (6 << 2)
DATA8O1       = (7 << 2)
RTSLowIntEn   = (0 << 5)
RTSLowIntDis  = (1 << 5)
RTSHighIntDis = (2 << 5)
RTSBreak      = (3 << 5)
RxIntEn       = (1 << 7)

; ACIAStatus Register
RDRF          = (1 << 0)        ; Receiver data register full
TDRE          = (1 << 1)        ; Transmit data register empty
nDCD          = (1 << 2)        ; Data Register Empty (active low)    
nCTS          = (1 << 3)        ; Clear to Send (active low)
FE            = (1 << 4)        ; Framing Error
OVRN          = (1 << 5)        ; Over Run
PE            = (1 << 6)        ; Parity Error
IRQ           = (1 << 7)        ; Interrupt Request
