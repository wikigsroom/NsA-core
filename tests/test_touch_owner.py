"""Exercise the shared production gesture owner with real pointer event sequences."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

class TouchOwnerTest(unittest.TestCase):
    def test_owner_lift_cancellation_and_reordered_pointers(self):
        cc = shutil.which('cc') or shutil.which('clang') or shutil.which('gcc')
        if not cc: self.skipTest('a native host C compiler is required')
        source = r'''
#include <assert.h>
#include "touch_owner.h"
int main(void) {
    NsaTouchOwner p = {-1};
    nsa_touch_step(&p, NSA_TOUCH_BEGIN, 7);
    nsa_touch_step(&p, NSA_TOUCH_OTHER, 19);
    nsa_touch_step(&p, NSA_TOUCH_LIFT, 7);
    assert(!nsa_touch_step(&p, NSA_TOUCH_END, 19));
    nsa_touch_step(&p, NSA_TOUCH_BEGIN, 7);
    nsa_touch_step(&p, NSA_TOUCH_LIFT, 19);
    assert(nsa_touch_step(&p, NSA_TOUCH_END, 7));
    assert(!nsa_touch_step(&p, NSA_TOUCH_END, 7));
    nsa_touch_step(&p, NSA_TOUCH_BEGIN, 7);
    nsa_touch_step(&p, NSA_TOUCH_CANCEL, -1);
    assert(!nsa_touch_step(&p, NSA_TOUCH_END, 7));
    nsa_touch_step(&p, NSA_TOUCH_BEGIN, 19);
    assert(nsa_touch_step(&p, NSA_TOUCH_END, 19));
}
'''
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder); (path/'touch.c').write_text(source,encoding='utf-8')
            binary=path/('touch.exe' if __import__('os').name=='nt' else 'touch')
            subprocess.run([cc,'-std=c11','-I'+str(ROOT/'android/native-games'),str(path/'touch.c'),'-o',str(binary)],check=True,capture_output=True)
            subprocess.run([str(binary)],check=True,capture_output=True)

if __name__=='__main__': unittest.main()
