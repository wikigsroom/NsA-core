"""Run the actual presentation ring code; a fallback must never become actual evidence."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'nxnative/dm/android/gfx_vk_present.c'


class PresentationProvenance(unittest.TestCase):
    def test_integer_clock_source_and_ring_ownership(self):
        cc = shutil.which('cc') or shutil.which('gcc') or shutil.which('clang')
        if not cc: self.skipTest('a C compiler is required')
        source = SOURCE.read_text('utf-8')
        begin = source.index('enum { PRES_TIMES =')
        end = source.index('\n}', source.index('static double present_time_get(')) + 2
        code = r'''
#include <assert.h>
#include <stdint.h>
#include <string.h>
typedef int pthread_mutex_t;
#define PTHREAD_MUTEX_INITIALIZER 0
static void pthread_mutex_lock(pthread_mutex_t *m) {(void)m;}
static void pthread_mutex_unlock(pthread_mutex_t *m) {(void)m;}
''' + source[begin:end] + r'''
int main(void) {
    uint64_t ns = 99;
    assert(dm_android_presented_sample(0, &ns) == 0 && ns == 0);
    present_time_begin(3, 1234);
    assert(dm_android_presented_sample(3, &ns) == 1 && ns == 1234);
    present_time_map(90, 3);
    uint64_t exact = UINT64_C(18014398509481987);
    present_time_record(90, exact);
    assert(dm_android_presented_sample(3, &ns) == 2 && ns == exact);
    present_time_begin(67, 0);  // replaces the ring entry owned by ticket 3
    present_time_record(90, exact + 1000);  // old callback cannot fill ticket 67
    assert(dm_android_presented_sample(3, &ns) == 0 && ns == 0);
    assert(dm_android_presented_sample(67, &ns) == 0 && ns == 0);
    present_time_map(154, 67);  // replaces mapping slot 90
    present_time_record(90, exact + 2000);
    assert(dm_android_presented_sample(67, &ns) == 0);
    present_time_record(154, exact + 3000);
    assert(dm_android_presented_sample(67, &ns) == 2 && ns == exact + 3000);
    present_time_reset();
    assert(dm_android_presented_sample(67, &ns) == 0 && ns == 0);
    return 0;
}
'''
        work = ROOT / 'output/core-tests'; work.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='present-source-', dir=work) as temporary:
            path = Path(temporary); (path / 'test.c').write_text(code, 'utf-8')
            executable = path / 'present-test.exe'
            subprocess.run([cc, '-std=gnu11', str(path / 'test.c'), '-o', str(executable)], check=True, capture_output=True)
            subprocess.run([str(executable)], check=True, capture_output=True)
