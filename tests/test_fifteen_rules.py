"""Compile and exercise the actual portable rules of the original second game."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class FifteenRulesTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which('cc'), 'a native host C compiler is required')
    def test_solvable_shuffles_inverse_moves_and_invalid_boards(self):
        source = r'''
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "puzzle.h"
static uint32_t seed;
static uint32_t next(void) { seed ^= seed << 13; seed ^= seed >> 17; seed ^= seed << 5; return seed; }
static uint32_t constant(void) { return 0; }
int main(void) {
    uint32_t cells[16], old[16];
    for (uint32_t n = 1; n <= 2000; n++) {
        seed = n; fifteen_shuffle(cells, next);
        assert(fifteen_valid(cells) && fifteen_solvable(cells) && !fifteen_solved(cells));
        for (int direction = 0; direction < 4; direction++) {
            memcpy(old, cells, sizeof old);
            if (fifteen_move(cells, direction)) { assert(fifteen_solvable(cells)); assert(fifteen_move(cells, direction ^ 1)); }
            assert(!memcmp(old, cells, sizeof old));
        }
    }
    fifteen_shuffle(cells, constant); assert(fifteen_solvable(cells) && !fifteen_solved(cells));
    for (int i = 0; i < 16; i++) cells[i] = (i + 1) % 16;
    assert(fifteen_solved(cells)); assert(!fifteen_move(cells, 1)); assert(!fifteen_move(cells, 3));
    assert(fifteen_move(cells, 0)); assert(!fifteen_solved(cells)); assert(fifteen_move(cells, 1)); assert(fifteen_solved(cells));
    cells[0] = 2; cells[1] = 1; assert(!fifteen_solvable(cells));
    cells[0] = 1; assert(!fifteen_valid(cells)); assert(!fifteen_move(cells, 0));
    cells[0] = 16; assert(!fifteen_valid(cells)); assert(!fifteen_move(cells, -1));
    puts("2000 solvable shuffles and input invariants verified"); return 0;
}
'''
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary); unit = folder / 'rules.c'; unit.write_text(source, encoding='utf-8')
            executable = folder / 'rules.exe'
            result = subprocess.run(['cc', '-std=c11', '-Wall', '-Wextra', '-Werror', '-I', str(ROOT / 'android/native-games/fifteen'), str(unit), '-o', str(executable)], capture_output=True, text=True, encoding='utf-8', errors='replace')
            self.assertEqual(result.returncode, 0, result.stderr)
            result = subprocess.run([str(executable)], capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('2000 solvable shuffles', result.stdout)
