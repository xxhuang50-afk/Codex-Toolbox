// Small Finder entry for the self-contained Apple Silicon portable archive.
// The interpreter and packages are immutable, alongside the controller sources.
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

extern int _NSGetExecutablePath(char *, uint32_t *);

int main(int argc, char **argv) {
    char path[4096], resolved[4096], runtime[8192], entry[8192];
    uint32_t capacity = sizeof(path);
    if (_NSGetExecutablePath(path, &capacity) || !realpath(path, resolved)) return 1;
    char *slash = strrchr(resolved, '/');
    if (!slash) return 1;
    *slash = 0;
    if (snprintf(runtime, sizeof(runtime), "%s/../Resources/python/bin/python3.12", resolved) >= (int)sizeof(runtime)) return 1;
    if (snprintf(entry, sizeof(entry), "%s/../Resources/launch.py", resolved) >= (int)sizeof(entry)) return 1;
    char **args = calloc((size_t)argc + 5, sizeof(*args));
    if (!args) return 1;
    args[0] = runtime;
    args[1] = "-I";
    args[2] = "-B";
    args[3] = entry;
    for (int i = 1; i < argc; i++) args[i + 3] = argv[i];
    execv(runtime, args);
    perror("PeakLab: unable to start bundled Python");
    free(args);
    return 1;
}
