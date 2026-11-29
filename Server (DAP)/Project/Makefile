E = c:\cc65\bin
W = $(MAKEDIR)
S = $W\Source
P = $W\Project
O = $P\obj
L = $P\listing

TARGET = $P\SDS6MON.bin

SOURCES = \
	$S\SDS6MON.s  \
	$S\acia.s     \
	$S\delay.s    \
	$S\via.s      \
	$S\memtest4.s \
	$S\display.s  \
	$S\switches.s \
	$S\fifo.s

OBJECTS = \
	$O\SDS6MON.o  \
	$O\acia.o     \
	$O\delay.o    \
	$O\via.o      \
	$O\memtest4.o \
	$O\display.o  \
	$O\switches.o \
	$O\fifo.o

.SUFFIXES: .s .o

!IF !EXIST($O)
!IF [cmd /c mkdir $O] == 0
!MESSAGE Created $O
!ENDIF
!ENDIF

!IF !EXIST($L)
!IF [cmd /c mkdir $L] == 0
!MESSAGE Created $L
!ENDIF
!ENDIF

clean:
    del /Q $(OBJECTS)
    if exist $(TARGET) del /Q $(TARGET)
    if exist $(L)\*.lst del /Q $(L)\*.lst
    if exist $(L)\*.map del /Q $(L)\*.map
    if exist $(L)\*.sym del /Q $(L)\*.sym
    if exist $(L)\*.dbg del /Q $(L)\*.dbg
    if exist $(P)\*.dbg del /Q $(P)\*.dbg

# Optional: remove obj/listing directories (use with care)
distclean:
    rmdir /S /Q $(O) >NUL 2>&1
    rmdir /S /Q $(L) >NUL 2>&1
    if exist $(TARGET) del /Q $(TARGET)

{$S}.s{$O}.o:
	$E\ca65 --cpu 65C02 -g -l $L\$(@B).lst -o $@ $<

$(TARGET): $(OBJECTS) $(SOURCES) $P\Makefile $P\$(@B).cfg
	$E\ld65 -o $(TARGET) -m $L\$(@B).map -Ln $L\$(@B).sym -C $P\$(@B).cfg --dbgfile $L\$(@B).dbg $(OBJECTS)
	copy "$L\$(@B).dbg" "$P\$(@B).dbg"
