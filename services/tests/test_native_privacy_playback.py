"""Execute the actual shared C headers as a native Windows DLL, without a VM."""
import ctypes
import os
from pathlib import Path
import subprocess
import pytest

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'tools/player/toolchains/android-ndk-r27c/toolchains/llvm/prebuilt/windows-x86_64/bin'


@pytest.fixture(scope='module')
def native_boundaries(tmp_path_factory):
    if os.name != 'nt' or not (BIN / 'clang.exe').exists(): pytest.skip('Native Windows NDK host compiler is not available on this runner')
    work = tmp_path_factory.mktemp('native-boundaries')
    # The test exports pure C functions and uses no Windows/CRT library. Tiny
    # declarations avoid requiring a separate Visual Studio installation.
    (work / 'string.h').write_text('/* Test declarations are defined before this header. */\n')
    (work / 'ctype.h').write_text('/* Test declarations are defined before this header. */\n')
    source = r'''
#include <stddef.h>
void *memset(void *p, int c, size_t n) { unsigned char *q=p; while(n--) *q++=(unsigned char)c; return p; }
static size_t strlen(const char *s) { size_t n=0; while(s[n]) n++; return n; }
static int tolower(int c) { return c>='A'&&c<='Z'?c+32:c; }
static int isspace(int c) { return c==' '||c=='\t'||c=='\r'||c=='\n'; }
static int isalpha(int c) { c=tolower(c); return c>='a'&&c<='z'; }
static char *strchr(const char *s, int c) { while(*s) {if(*s==c) return (char *)s; s++;} return c==0?(char *)s:0; }
#include "LOG_HEADER"
#include "PLAY_HEADER"
static NsaLogFilter filter;
static char output[10000]; static size_t used;
static void sink(void *unused,const char *p,size_t n) { (void)unused; while(n--&&used<sizeof(output)-1) output[used++]=*p++; output[used]=0; }
__declspec(dllexport) const char *filtered(int scenario) {
 memset(&filter,0,sizeof filter); memset(output,0,sizeof output); used=0;
 if(scenario==0) nsa_log_filter_feed(&filter,"[dm] first frame accepted\n",26,sink,0);
 if(scenario==1) { nsa_log_filter_feed(&filter,"Authoriz",8,sink,0); nsa_log_filter_feed(&filter,"ation: Bearer abc\n",18,sink,0); }
 if(scenario==2) { for(int i=0;i<5000;i++) nsa_log_filter_feed(&filter,"a",1,sink,0); nsa_log_filter_feed(&filter,"\n",1,sink,0); }
 if(scenario==3) nsa_log_filter_feed(&filter,"failed /data/user/0/private/file\n",31,sink,0);
 if(scenario==4) nsa_log_filter_feed(&filter,"C:\\Users\\private\\save.dat\n",26,sink,0);
 nsa_log_filter_end(&filter,sink,0); return output;
}
__declspec(dllexport) int playback_sequence(void) {
 NsaPlaybackState s={0,0,1};
 if(nsa_playback_transition(&s,1,-1,0)!=-1 || !s.effective) return 1;
 if(nsa_playback_transition(&s,-1,1,0)!=1 || s.effective) return 2;
 if(nsa_playback_transition(&s,0,0,0)!=0 || !s.effective) return 3;
 if(nsa_playback_transition(&s,-1,1,0)!=-1 || !s.effective) return 4;
 if(nsa_playback_transition(&s,1,0,0)!=-1 || !s.effective) return 5;
 if(nsa_playback_transition(&s,-1,1,0)!=1 || s.effective) return 6;
 return 0;
}
__declspec(dllexport) int key_reset_boundary(void) {
 if(nsa_key_after_reset(110,50,1,100)) return 1;
 if(!nsa_key_after_reset(110,110,0,100)) return 2;
 if(!nsa_key_after_reset(120,110,1,100)) return 3;
 if(nsa_key_after_reset(120,110,1,115)) return 4;
 if(nsa_key_after_reset(90,90,0,100)) return 5;
 return 0;
}
'''.replace('LOG_HEADER', (ROOT / 'nxnative/dm/android/log_privacy.h').as_posix()).replace('PLAY_HEADER', (ROOT / 'android/app/src/main/cpp/playback_state.h').as_posix())
    (work / 'unit.c').write_text(source, encoding='utf-8')
    compile_result = subprocess.run([str(BIN / 'clang.exe'), '--target=x86_64-pc-windows-msvc', '-O0', '-fno-builtin', '-c', str(work / 'unit.c'), '-I' + str(work), '-o', str(work / 'unit.obj')], capture_output=True, text=True)
    assert compile_result.returncode == 0, compile_result.stderr
    linker = BIN / 'ld.lld.exe'
    linked = subprocess.run([str(linker), '-flavor', 'link', '/dll', '/noentry', '/out:' + str(work / 'unit.dll'), str(work / 'unit.obj')], capture_output=True, text=True)
    assert linked.returncode == 0, linked.stderr
    library = ctypes.CDLL(str(work / 'unit.dll'))
    library.filtered.argtypes = [ctypes.c_int]; library.filtered.restype = ctypes.c_char_p
    library.playback_sequence.restype = ctypes.c_int
    return library


def test_bootstrap_needs_fresh_java_authorization(native_boundaries):
    assert native_boundaries.playback_sequence() == 0


def test_old_physical_key_repeats_are_rejected_after_pause(native_boundaries):
    assert native_boundaries.key_reset_boundary() == 0


def test_actual_log_filter_keeps_nonprivate_records(native_boundaries):
    assert native_boundaries.filtered(0) == b'[dm] first frame accepted\n'


@pytest.mark.parametrize('scenario', [1, 2, 3, 4])
def test_actual_log_filter_redacts_split_tokens_overflow_and_absolute_paths(native_boundaries, scenario):
    assert native_boundaries.filtered(scenario) == b'[private log details removed]\n'
