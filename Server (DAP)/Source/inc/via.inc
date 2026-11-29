.global __VIA_BASE__

.global setup_via

;***************************************
; 65c22 VIA Constants
;***************************************

VIA_IER_CLEAR   = %00000000
VIA_IER_SET     = %10000000
VIA_IER_TIMER1  = %01000000
VIA_IER_TIMER2  = %00100000
VIA_IER_CB1     = %00010000
VIA_IER_CB2     = %00001000
VIA_IER_SR      = %00000100
VIA_IER_CA1     = %00000010
VIA_IER_CA2     = %00000001

; shift register control (shift in or out on CB2)
SR_DISABLE  = %00000000   ; shift register disabled
SR_IN_T2    = %00000100   ; shift in under control of T2
SR_IN_CLK   = %00001000   ; shift in under control of system clock
SR_IN_EXT   = %00001100   ; shift in under control of external clock (CB1)
SR_OUT_FREE = %00010000   ; shift out, free running
SR_OUT_T2   = %00010100   ; shift out under control of T2
SR_OUT_CLK  = %00011000   ; shift out under control of system clock
SR_OUT_EXT  = %00011100   ; shift out under control of external clock (CB1)

;-------------------------------------------------------------------------
; 65c22 VIA Registers
;-------------------------------------------------------------------------

VIA_PORTB = __VIA_BASE__ + 0   ; Output Register "B" Input Register "B"
VIA_PORTA = __VIA_BASE__ + 1   ; Output Register "A" Input Register "A"
VIA_DDRB  = __VIA_BASE__ + 2   ; Data Direction Register "B" 
VIA_DDRA  = __VIA_BASE__ + 3   ; Data Direction Register "A"
VIA_T1CL  = __VIA_BASE__ + 4   ; T1 Low-Order Latches T1 Low-Order Counter 
VIA_T1CH  = __VIA_BASE__ + 5   ; T1 High-Order Counter 
VIA_T1LL  = __VIA_BASE__ + 6   ; T1 Low-Order Latches 
VIA_T1LH  = __VIA_BASE__ + 7   ; T1 High-Order Latches  
VIA_T2CL  = __VIA_BASE__ + 8   ; T2 Low-Order Latches T2 Low-Order Counter 
VIA_T2CH  = __VIA_BASE__ + 9   ; T2 High-Order Counter         
VIA_SR    = __VIA_BASE__ + $a  ; Shift Register
VIA_ACR   = __VIA_BASE__ + $b  ; auxilary control register: bit 0 PA - high, enable latching; low, disable latching
VIA_PCR   = __VIA_BASE__ + $c  ; peripheral control register
VIA_IFR   = __VIA_BASE__ + $d  ; interrupt flags register
VIA_IER   = __VIA_BASE__ + $e  ; interrupt enable register
VIA_CTL   = __VIA_BASE__ + $f  ; control register (read only)
