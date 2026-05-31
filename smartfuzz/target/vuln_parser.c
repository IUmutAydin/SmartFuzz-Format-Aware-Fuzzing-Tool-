#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define BUF_SIZE 64

void vuln_copy(const char *input) {
    char buf[BUF_SIZE];
    strcpy(buf, input);
}

void vuln_parse_json(const char *input) {
    char name[32];
    char value[32];
    int i = 0, j = 0;
    int state = 0;

    if (input[0] != '{') return;

    i = 1;
    while (input[i] == ' ') i++;

    if (input[i] == '"') {
        i++;
        j = 0;
        while (input[i] != '"' && input[i] != '\0' && j < 64) {
            name[j++] = input[i++];
        }
        name[j] = '\0';
        if (input[i] == '"') i++;
    }

    while (input[i] == ' ' || input[i] == ':') i++;

    if (input[i] == '"') {
        i++;
        j = 0;
        while (input[i] != '"' && input[i] != '\0' && j < 64) {
            value[j++] = input[i++];
        }
        value[j] = '\0';
    } else {
        j = 0;
        while (input[i] != ',' && input[i] != '}' && input[i] != '\0' && j < 32) {
            value[j++] = input[i++];
        }
        value[j] = '\0';
    }
}

int main(int argc, char *argv[]) {
    char input[4096];

    if (argc > 1) {
        snprintf(input, sizeof(input), "%s", argv[1]);
    } else {
        if (fgets(input, sizeof(input), stdin) == NULL) {
            return 1;
        }
        size_t len = strlen(input);
        if (len > 0 && input[len - 1] == '\n')
            input[len - 1] = '\0';
    }

    vuln_copy(input);
    vuln_parse_json(input);

    return 0;
}
