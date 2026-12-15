CC ?= gcc
CPPFLAGS ?= -D_POSIX_C_SOURCE=200809L
CFLAGS ?= -std=c11 -Wall -Wextra -Wpedantic -g
.PHONY: all clean test
all: client serveur
client: client.c common.h
	$(CC) $(CPPFLAGS) $(CFLAGS) $< -o $@
serveur: serveur.c common.h fichiers.h
	$(CC) $(CPPFLAGS) $(CFLAGS) $< -o $@
test: all
	python3 tests_tp2.py
clean:
	rm -f client serveur
