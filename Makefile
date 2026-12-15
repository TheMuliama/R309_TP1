CC ?= gcc
CFLAGS ?= -std=c11 -Wall -Wextra -Wpedantic -g
.PHONY: all clean
all: client serveur
client: client.c common.h
	$(CC) $(CFLAGS) -o $@ client.c
serveur: serveur.c common.h
	$(CC) $(CFLAGS) -o $@ serveur.c
clean:
	rm -f client serveur
