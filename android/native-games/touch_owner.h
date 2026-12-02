/* SPDX-License-Identifier: MIT */
#pragma once
/* A gesture cannot inherit a different pointer's origin (OPT-75). */
typedef struct { int id; } NsaTouchOwner;
enum { NSA_TOUCH_BEGIN, NSA_TOUCH_END, NSA_TOUCH_LIFT, NSA_TOUCH_CANCEL, NSA_TOUCH_OTHER };
static inline int nsa_touch_step(NsaTouchOwner *owner, int phase, int id) {
    if (phase == NSA_TOUCH_BEGIN) { owner->id = id; return 0; }
    if (phase == NSA_TOUCH_CANCEL || (phase == NSA_TOUCH_LIFT && owner->id == id)) { owner->id = -1; return 0; }
    if (phase == NSA_TOUCH_END) { int valid = owner->id >= 0 && owner->id == id; owner->id = -1; return valid; }
    return 0;
}
