ca65 --cpu 6502 -g -l ./Project/SDS6MON.lst  -v -o ./Project/SDS6MON.o   ./Source/SDS6MON.s 
ca65 --cpu 6502 -g -l ./Project/delay.lst    -v -o ./Project/delay.o     ./Source/delay.s
ca65 --cpu 6502 -g -l ./Project/acia.lst     -v -o ./Project/acia.o      ./Source/acia.s
ca65 --cpu 6502 -g -l ./Project/via.lst      -v -o ./Project/via.o       ./Source/via.s
ca65 --cpu 6502 -g -l ./Project/memtest4.lst -v -o ./Project/memtest4.o  ./Source/memtest4.s
ca65 --cpu 6502 -g -l ./Project/display.lst  -v -o ./Project/display.o   ./Source/display.s
ca65 --cpu 6502 -g -l ./Project/switches.lst -v -o ./Project/switches.o  ./Source/switches.s
ca65 --cpu 6502 -g -l ./Project/fifo.lst     -v -o ./Project/fifo.o      ./Source/fifo.s