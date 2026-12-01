#pragma once
/* Android lifecycle alone never grants permission to resume game execution. */
typedef struct { int resumed, authorized, effective; } NsaPlaybackState;
static inline int nsa_playback_transition(NsaPlaybackState *state, int resumed, int authorized, int force) {
    if (resumed >= 0) state->resumed = resumed;
    if (authorized >= 0) state->authorized = authorized;
    int next = !(state->resumed && state->authorized);
    int changed = force || next != state->effective;
    state->effective = next;
    return changed ? (next ? 0 : 1) : -1;
}
/* Android key repeats keep their original physical down time across focus. */
static inline int nsa_key_after_reset(long long event_time, long long down_time, int repeat, long long cutoff) {
    return event_time >= cutoff && (repeat <= 0 || down_time >= cutoff);
}
