CC=gcc
TARGET=vuln_parser.exe

# Platform-specific compiler flags.
# The Linux-only linker flags (-z execstack, -no-pie) are ELF options that
# MinGW (Windows GCC) does not understand, so they are only applied on Linux.
# The buffer-overflow vulnerabilities remain exploitable under
# -fno-stack-protector on both platforms.
ifeq ($(OS),Windows_NT)
    CFLAGS=-O0 -g -fno-stack-protector
else
    UNAME_S := $(shell uname -s)
    ifeq ($(UNAME_S),Linux)
        CFLAGS=-O0 -g -fno-stack-protector -z execstack -no-pie
    else
        CFLAGS=-O0 -g -fno-stack-protector
    endif
endif

all: $(TARGET)

$(TARGET): vuln_parser.c
	$(CC) $(CFLAGS) -o $(TARGET) vuln_parser.c

clean:
ifeq ($(OS),Windows_NT)
	del /Q $(TARGET) 2>nul
else
	rm -f $(TARGET)
endif
