#pragma once
#include <stddef.h>
#include <string.h>
#include <ctype.h>

/* Filter complete bounded records, including a private token split across pipe
   reads. Overflow discards the whole record, never an unexamined prefix. */
typedef void (*nsa_log_write_fn)(void *, const char *, size_t);
typedef struct { char record[4096]; size_t length; int overflow; } NsaLogFilter;
static int nsa_log_contains(const char *s, size_t n, const char *word) {
    size_t m = strlen(word);
    for (size_t i = 0; i + m <= n; i++) {
        size_t k = 0;
        while (k < m && tolower((unsigned char)s[i + k]) == (unsigned char)word[k]) k++;
        if (k == m) return 1;
    }
    return 0;
}
static int nsa_log_private(const char *s, size_t n) {
    static const char *sensitive[] = {"bearer ", "authorization", "access_token", "refresh_token", "password", "prod.keys", "title.keys", "secret", "token=", "https://", "http://"};
    for (size_t i = 0; i < sizeof sensitive / sizeof *sensitive; i++) if (nsa_log_contains(s, n, sensitive[i])) return 1;
    for (size_t i = 0; i < n; i++) {
        if (s[i] == '/' && (i == 0 || isspace((unsigned char)s[i - 1]) || strchr("=\"'(:", s[i - 1]))) return 1;
        if (i + 2 < n && isalpha((unsigned char)s[i]) && s[i + 1] == ':' && (s[i + 2] == '\\' || s[i + 2] == '/')) return 1;
        if (s[i] == '\\' && i + 1 < n && s[i + 1] == '\\') return 1;
    }
    return 0;
}
static void nsa_log_filter_end(NsaLogFilter *filter, nsa_log_write_fn write, void *user) {
    static const char redacted[] = "[private log details removed]\n";
    if (filter->overflow || nsa_log_private(filter->record, filter->length)) write(user, redacted, sizeof redacted - 1);
    else if (filter->length) { write(user, filter->record, filter->length); write(user, "\n", 1); }
    filter->length = 0; filter->overflow = 0;
}
static void nsa_log_filter_feed(NsaLogFilter *filter, const char *bytes, size_t size, nsa_log_write_fn write, void *user) {
    for (size_t i = 0; i < size; i++) {
        if (bytes[i] == '\n') { nsa_log_filter_end(filter, write, user); continue; }
        if (filter->length < sizeof filter->record) filter->record[filter->length++] = bytes[i];
        else filter->overflow = 1;
    }
}
