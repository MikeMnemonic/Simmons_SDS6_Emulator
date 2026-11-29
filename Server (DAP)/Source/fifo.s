.include "inc/fifo.inc"

; 16 bytes deep FIFO buffer for storing data
.segment "ZEROPAGE"
FIFO_Buffer:    .res 16           ; FIFO buffer storage (16 bytes)
FIFO_Head:      .res 1            ; FIFO head index (0-15)
FIFO_Tail:      .res 1            ; FIFO tail index (0-15)
FIFO_Count:     .res 1            ; Number of bytes currently in FIFO

.segment "CODE"

; Initialize FIFO
FIFO_Init:
        LDA     #$00
        STA     FIFO_Head
        STA     FIFO_Tail
        STA     FIFO_Count
        RTS

; Add a byte to the FIFO
; Input: A = byte to add    
FIFO_Enqueue:
        LDX     FIFO_Head
        STA     FIFO_Buffer, X      ; Store byte at head index
        INX
        AND     #$0F                ; Wrap around if needed (0-15)
        STA     FIFO_Head           ; Update head index
        INC     FIFO_Count          ; Increment count
        RTS

; Remove a byte from the FIFO
; Output: A = byte removed  
FIFO_Dequeue:
        LDX     FIFO_Tail
        LDA     FIFO_Buffer, X      ; Load byte at tail index
        INX
        AND     #$0F                ; Wrap around if needed (0-15)
        STA     FIFO_Tail           ; Update tail index
        DEC     FIFO_Count          ; Decrement count
        RTS