/* Original MIT-licensed sliding-puzzle rules. No Android dependencies. */
#ifndef NSA_FIFTEEN_PUZZLE_H
#define NSA_FIFTEEN_PUZZLE_H
#include <stdint.h>

static int fifteen_valid(const uint32_t cells[16]) {
    uint32_t seen = 0;
    for (int i = 0; i < 16; i++) { if (cells[i] > 15 || (seen & (1u << cells[i]))) return 0; seen |= 1u << cells[i]; }
    return seen == 65535;
}
static int fifteen_solved(const uint32_t cells[16]) {
    for (int i = 0; i < 15; i++) if (cells[i] != (uint32_t)i + 1) return 0;
    return !cells[15];
}
static int fifteen_solvable(const uint32_t cells[16]) {
    if (!fifteen_valid(cells)) return 0;
    int inversions = 0, blank = 0;
    for (int i = 0; i < 16; i++) { if (!cells[i]) blank = i; else for (int j = i + 1; j < 16; j++) if (cells[j] && cells[i] > cells[j]) inversions++; }
    return (inversions + 4 - blank / 4) % 2 == 1;
}
/* Direction moves the empty cell: left, right, up, down. */
static int fifteen_move(uint32_t cells[16], int direction) {
    if (direction < 0 || direction > 3 || !fifteen_valid(cells)) return 0;
    int blank = 0; while (blank < 16 && cells[blank]) blank++;
    int target = blank + (direction == 0 ? -1 : direction == 1 ? 1 : direction == 2 ? -4 : 4);
    if (target < 0 || target >= 16 || ((direction < 2) && target / 4 != blank / 4)) return 0;
    cells[blank] = cells[target]; cells[target] = 0; return 1;
}
static void fifteen_shuffle(uint32_t cells[16], uint32_t (*next)(void)) {
    for (int i = 0; i < 16; i++) cells[i] = (i + 1) % 16;
    int previous = -1;
    for (int i = 0; i < 256; i++) {
        int blank = 0, choices[4], count = 0; while (cells[blank]) blank++;
        for (int direction = 0; direction < 4; direction++) {
            if (previous >= 0 && direction == (previous ^ 1)) continue;
            if ((direction == 0 && blank % 4 == 0) || (direction == 1 && blank % 4 == 3) || (direction == 2 && blank < 4) || (direction == 3 && blank >= 12)) continue;
            choices[count++] = direction;
        }
        previous = choices[next() % (uint32_t)count]; fifteen_move(cells, previous);
    }
    if (fifteen_solved(cells)) fifteen_move(cells, 0);
}
#endif
