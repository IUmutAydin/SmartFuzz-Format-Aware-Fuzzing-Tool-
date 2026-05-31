CC=gcc
CFLAGS=-O0 -g -fno-stack-protector -z execstack -no-pie
TARGET=vuln_parser.exe

all: $(TARGET)

$(TARGET): vuln_parser.c
	$(CC) $(CFLAGS) -o $(TARGET) vuln_parser.c

clean:
	del /Q $(TARGET) 2>nul || rm -f $(TARGET)
