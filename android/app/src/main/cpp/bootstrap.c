/* Bootstrap owns NativeActivity callbacks and replays early Surface/InputQueue state. */
#include <android/native_activity.h>
#include <android/log.h>
#include <dlfcn.h>
#include <jni.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <vulkan/vulkan.h>
#include "../../../../../docs/engineering/contracts/runtime-api-v1.h"
#include "../../../../../nxnative/dm/android/log_privacy.h"
#include "playback_state.h"

static ANativeActivity *activity;
static struct ANativeActivityCallbacks runtime_callbacks;
static ANativeWindow *window;
static AInputQueue *queue;
static int focused, installed;
static ARect content_rect;
static int has_content_rect, safe_insets[6];
static void publish_content_rect(ANativeActivity *a);
static NsaPlaybackState playback = {.effective = 1};
static _Atomic int cancelled;
static _Atomic int runtime_started;
static pthread_mutex_t event_lock = PTHREAD_MUTEX_INITIALIZER;
static JavaVM *vm;
static jobject receiver;
static jmethodID event_method;
static NsaRuntimeContextV1 context;
static NsaRuntimeHostV1 host;
static int32_t (*runtime_request)(const char *, uint32_t, NsaRuntimeCommandV1);
static int32_t (*prepared_start)(const NsaRuntimeContextV1 *);
static int32_t (*prepared_request)(const char *, uint32_t, NsaRuntimeCommandV1);
static int32_t (*prepared_settings)(const char *, uint32_t, const char *, size_t);
static const char *(*prepared_settings_snapshot)(const char *, uint32_t);
static const char *(*prepared_cache_snapshot)(const char *, uint32_t);
static _Atomic int context_ready, module_ready;
static const char *expected_core, *expected_profile, *expected_chain, *expected_modules, *prepared_library;
static char *owned[32];
static unsigned owned_count;

static char *field(const char *name) {
    JNIEnv *env = activity->env;
    jclass cls = (*env)->GetObjectClass(env, activity->clazz);
    jmethodID get = (*env)->GetMethodID(env, cls, "getRuntimeField", "(Ljava/lang/String;)Ljava/lang/String;");
    jstring key = (*env)->NewStringUTF(env, name);
    jstring value = get ? (*env)->CallObjectMethod(env, activity->clazz, get, key) : NULL;
    const char *raw = value ? (*env)->GetStringUTFChars(env, value, NULL) : NULL;
    char *copy = strdup(raw ? raw : "");
    if (raw) (*env)->ReleaseStringUTFChars(env, value, raw);
    if (value) (*env)->DeleteLocalRef(env, value);
    (*env)->DeleteLocalRef(env, key); (*env)->DeleteLocalRef(env, cls);
    if (owned_count < 32) owned[owned_count++] = copy;
    return copy;
}
static int32_t emit(void *user, const char *json, size_t size) {
    (void)user;
    if (!json || !size || size > 16384 || !receiver) return -1;
    JNIEnv *env = NULL; int attached = 0;
    if ((*vm)->GetEnv(vm, (void **)&env, JNI_VERSION_1_6) == JNI_EDETACHED) {
        if ((*vm)->AttachCurrentThread(vm, &env, NULL)) return -1;
        attached = 1;
    }
    pthread_mutex_lock(&event_lock);
    char copy[16385]; memcpy(copy, json, size); copy[size] = 0;
    jstring text = (*env)->NewStringUTF(env, copy);
    if (text) { (*env)->CallVoidMethod(env, receiver, event_method, text); (*env)->DeleteLocalRef(env, text); }
    int failed = (*env)->ExceptionCheck(env);
    if (failed) (*env)->ExceptionClear(env);
    pthread_mutex_unlock(&event_lock);
    if (attached) (*vm)->DetachCurrentThread(vm);
    return failed ? -1 : 0;
}
static int32_t is_cancelled(void *user) { (void)user; return atomic_load(&cancelled); }
static void filtered_android_log(void *user, const char *bytes, size_t count) {
    int32_t level = *(int32_t *)user;
    __android_log_print(level >= 3 ? ANDROID_LOG_ERROR : ANDROID_LOG_INFO, "NsARuntime", "%.*s", (int)count, bytes);
}
static void log_message(void *user, int32_t level, const char *text) {
    (void)user; NsaLogFilter filter = {0};
    if (!text) return;
    size_t size = strnlen(text, 4097);
    if (size > 4096) filter.overflow = 1;
    else nsa_log_filter_feed(&filter, text, size, filtered_android_log, &level);
    nsa_log_filter_end(&filter, filtered_android_log, &level);
}
static void sync_playback(int resumed, int authorized, int force) {
    int result = nsa_playback_transition(&playback, resumed, authorized, force);
    if (result < 0 || !installed) return;
    if (runtime_request) runtime_request(context.session_id, context.generation, result ? NSA_RUNTIME_RESUME : NSA_RUNTIME_PAUSE);
    if (result && runtime_callbacks.onResume) runtime_callbacks.onResume(activity);
    if (!result && runtime_callbacks.onPause) runtime_callbacks.onPause(activity);
}
static int32_t callbacks(void *user, const struct ANativeActivityCallbacks *table) {
    (void)user;
    if (!table || installed++) return NSA_RUNTIME_ALREADY_STARTED;
    runtime_callbacks = *table;
    if (window && table->onNativeWindowCreated) table->onNativeWindowCreated(activity, window);
    publish_content_rect(activity);
    if (queue && table->onInputQueueCreated) table->onInputQueueCreated(activity, queue);
    sync_playback(-1, -1, 1);
    if (table->onWindowFocusChanged) table->onWindowFocusChanged(activity, focused);
    return NSA_RUNTIME_OK;
}
static void created_window(ANativeActivity *a, ANativeWindow *w) { window = w; if (installed && runtime_callbacks.onNativeWindowCreated) runtime_callbacks.onNativeWindowCreated(a, w); publish_content_rect(a); }
static void destroyed_window(ANativeActivity *a, ANativeWindow *w) { if (installed && runtime_callbacks.onNativeWindowDestroyed) runtime_callbacks.onNativeWindowDestroyed(a, w); window = NULL; }
static void resized_window(ANativeActivity *a, ANativeWindow *w) { if (installed && runtime_callbacks.onNativeWindowResized) runtime_callbacks.onNativeWindowResized(a, w); publish_content_rect(a); }
static void redraw_window(ANativeActivity *a, ANativeWindow *w) { if (installed && runtime_callbacks.onNativeWindowRedrawNeeded) runtime_callbacks.onNativeWindowRedrawNeeded(a, w); }
static void created_queue(ANativeActivity *a, AInputQueue *q) { queue = q; if (installed && runtime_callbacks.onInputQueueCreated) runtime_callbacks.onInputQueueCreated(a, q); }
static void destroyed_queue(ANativeActivity *a, AInputQueue *q) { if (installed && runtime_callbacks.onInputQueueDestroyed) runtime_callbacks.onInputQueueDestroyed(a, q); queue = NULL; }
static void resume(ANativeActivity *a) { (void)a; sync_playback(1, -1, 0); }
static void pause_game(ANativeActivity *a) { (void)a; sync_playback(0, 0, 0); }
static void focus(ANativeActivity *a, int value) { focused = value; if (installed && runtime_callbacks.onWindowFocusChanged) runtime_callbacks.onWindowFocusChanged(a, value); }
static void configuration(ANativeActivity *a) { if (installed && runtime_callbacks.onConfigurationChanged) runtime_callbacks.onConfigurationChanged(a); }
static void memory(ANativeActivity *a) { if (installed && runtime_callbacks.onLowMemory) runtime_callbacks.onLowMemory(a); }
static void publish_content_rect(ANativeActivity *a) {
    if (!window || !installed || !runtime_callbacks.onContentRectChanged) return;
    int w = ANativeWindow_getWidth(window), h = ANativeWindow_getHeight(window);
    if (w <= 0 || h <= 0) return;
    ARect rect = has_content_rect ? content_rect : (ARect){0, 0, w, h};
    if (safe_insets[4] > 0 && safe_insets[5] > 0) {
        int left = (int)((int64_t)safe_insets[0] * w / safe_insets[4]);
        int top = (int)((int64_t)safe_insets[1] * h / safe_insets[5]);
        int right = w - (int)((int64_t)safe_insets[2] * w / safe_insets[4]);
        int bottom = h - (int)((int64_t)safe_insets[3] * h / safe_insets[5]);
        if (left > rect.left) rect.left = left; if (top > rect.top) rect.top = top;
        if (right < rect.right) rect.right = right; if (bottom < rect.bottom) rect.bottom = bottom;
    }
    if (rect.left >= 0 && rect.top >= 0 && rect.right <= w && rect.bottom <= h && rect.right > rect.left && rect.bottom > rect.top)
        runtime_callbacks.onContentRectChanged(a, &rect);
}
static void changed_content(ANativeActivity *a, const ARect *rect) { content_rect = *rect; has_content_rect = 1; publish_content_rect(a); }
JNIEXPORT void JNICALL Java_org_nsa_hall_runtime_GameActivity_nativeSafeInsets(JNIEnv *env, jobject object, jint l, jint t, jint r, jint b, jint w, jint h) {
    (void)env; (void)object;
    safe_insets[0] = l; safe_insets[1] = t; safe_insets[2] = r; safe_insets[3] = b; safe_insets[4] = w; safe_insets[5] = h;
    publish_content_rect(activity);
}
static void destroy(ANativeActivity *a) { atomic_store(&cancelled, 1); atomic_store(&runtime_started, 0); if (installed && runtime_callbacks.onDestroy) runtime_callbacks.onDestroy(a); installed = 0; runtime_request = NULL; /* Process lifetime owns module and JNI globals. */ }

JNIEXPORT jint JNICALL Java_org_nsa_hall_runtime_GameActivity_nativeRequest(JNIEnv *env, jobject object, jint command) {
    (void)env; (void)object;
    if (command == NSA_RUNTIME_CANCEL_LAUNCH) atomic_store(&cancelled, 1);
    if (command == NSA_RUNTIME_PAUSE || command == NSA_RUNTIME_RESUME) {
        sync_playback(-1, command == NSA_RUNTIME_RESUME, 0);
        return NSA_RUNTIME_OK;
    }
    return runtime_request ? runtime_request(context.session_id, context.generation, command) : NSA_RUNTIME_NOT_STARTED;
}
JNIEXPORT void JNICALL Java_org_nsa_hall_runtime_GameActivity_nativeDestroy(JNIEnv *env, jobject object) { (void)env; (void)object; atomic_store(&cancelled, 1); }

/* Query the system driver without loading a game slot or creating a GPU device. */
JNIEXPORT jstring JNICALL Java_org_nsa_hall_data_DeviceCapabilities_nativeProbe(JNIEnv *env, jobject object) {
    (void)object;
    char result[4096] = "{}";
    void *library = dlopen("libvulkan.so", RTLD_NOW | RTLD_LOCAL);
    if (!library) return (*env)->NewStringUTF(env, result);
    PFN_vkGetInstanceProcAddr get = (PFN_vkGetInstanceProcAddr)dlsym(library, "vkGetInstanceProcAddr");
    PFN_vkCreateInstance create = get ? (PFN_vkCreateInstance)get(VK_NULL_HANDLE, "vkCreateInstance") : NULL;
    VkApplicationInfo app = {.sType = VK_STRUCTURE_TYPE_APPLICATION_INFO, .pApplicationName = "NsA capability probe", .apiVersion = VK_API_VERSION_1_0};
    VkInstanceCreateInfo settings = {.sType = VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO, .pApplicationInfo = &app};
    VkInstance instance = VK_NULL_HANDLE;
    if (create && create(&settings, NULL, &instance) == VK_SUCCESS) {
        PFN_vkEnumeratePhysicalDevices enumerate = (PFN_vkEnumeratePhysicalDevices)get(instance, "vkEnumeratePhysicalDevices");
        PFN_vkGetPhysicalDeviceProperties properties = (PFN_vkGetPhysicalDeviceProperties)get(instance, "vkGetPhysicalDeviceProperties");
        PFN_vkGetPhysicalDeviceFeatures features = (PFN_vkGetPhysicalDeviceFeatures)get(instance, "vkGetPhysicalDeviceFeatures");
        PFN_vkDestroyInstance destroy_instance = (PFN_vkDestroyInstance)get(instance, "vkDestroyInstance");
        uint32_t count = 1; VkPhysicalDevice gpu = VK_NULL_HANDLE;
        VkResult status = enumerate ? enumerate(instance, &count, &gpu) : VK_ERROR_INITIALIZATION_FAILED;
        if ((status == VK_SUCCESS || status == VK_INCOMPLETE) && count && properties && features) {
            VkPhysicalDeviceProperties p; VkPhysicalDeviceFeatures f;
            properties(gpu, &p); features(gpu, &f);
            char name[sizeof p.deviceName * 6 + 1], *cursor = name;
            for (unsigned i = 0; i < sizeof p.deviceName && p.deviceName[i]; i++) {
                unsigned char c = (unsigned char)p.deviceName[i];
                if (c < 32 || c >= 127 || c == '"' || c == '\\') { snprintf(cursor, 7, "\\u%04x", c); cursor += 6; }
                else *cursor++ = (char)c;
            }
            *cursor = 0;
            char uuid[VK_UUID_SIZE * 2 + 1];
            for (unsigned i = 0; i < VK_UUID_SIZE; i++) snprintf(uuid + i * 2, 3, "%02x", p.pipelineCacheUUID[i]);
            char available[512] = ""; size_t used = 0;
#define CAPABILITY_FEATURE(key) do { if (f.key) used += (size_t)snprintf(available + used, sizeof available - used, "%s\"%s\"", used ? "," : "", #key); } while (0)
            CAPABILITY_FEATURE(shaderInt64); CAPABILITY_FEATURE(shaderFloat64); CAPABILITY_FEATURE(geometryShader);
            CAPABILITY_FEATURE(imageCubeArray); CAPABILITY_FEATURE(multiViewport); CAPABILITY_FEATURE(shaderCullDistance);
            CAPABILITY_FEATURE(shaderClipDistance); CAPABILITY_FEATURE(textureCompressionASTC_LDR); CAPABILITY_FEATURE(samplerAnisotropy);
#undef CAPABILITY_FEATURE
            snprintf(result, sizeof result, "{\"gpu_family\":\"%s\",\"vulkan_api\":\"%u.%u.%u\",\"driver_marker\":\"%x:%x:%u:%s\",\"features\":[%s]}", name,
                VK_VERSION_MAJOR(p.apiVersion), VK_VERSION_MINOR(p.apiVersion), VK_VERSION_PATCH(p.apiVersion),
                p.vendorID, p.deviceID, p.driverVersion, uuid, available);
        }
        if (destroy_instance) destroy_instance(instance, NULL);
    }
    dlclose(library);
    return (*env)->NewStringUTF(env, result);
}

__attribute__((visibility("default"))) void ANativeActivity_onCreate(ANativeActivity *a, void *saved, size_t size) {
    (void)saved; (void)size;
    activity = a; vm = a->vm;
    JNIEnv *env = a->env;
    receiver = (*env)->NewGlobalRef(env, a->clazz);
    jclass cls = (*env)->GetObjectClass(env, a->clazz);
    event_method = (*env)->GetMethodID(env, cls, "onRuntimeEvent", "(Ljava/lang/String;)V");
    (*env)->DeleteLocalRef(env, cls);
    a->callbacks->onNativeWindowCreated = created_window; a->callbacks->onNativeWindowDestroyed = destroyed_window;
    a->callbacks->onNativeWindowResized = resized_window; a->callbacks->onNativeWindowRedrawNeeded = redraw_window;
    a->callbacks->onInputQueueCreated = created_queue; a->callbacks->onInputQueueDestroyed = destroyed_queue;
    a->callbacks->onResume = resume; a->callbacks->onPause = pause_game; a->callbacks->onWindowFocusChanged = focus;
    a->callbacks->onConfigurationChanged = configuration; a->callbacks->onLowMemory = memory; a->callbacks->onDestroy = destroy;
    a->callbacks->onContentRectChanged = changed_content;
    host = (NsaRuntimeHostV1){sizeof host, 1, NULL, emit, is_cancelled, callbacks, log_message};
    context = (NsaRuntimeContextV1){.struct_size = sizeof context, .runtime_api_version = 1, .activity = a, .host = &host};
    context.session_id = field("session_id"); context.generation = (uint32_t)strtoul(field("generation"), NULL, 10);
    context.game_id = field("game_id"); context.release_id = field("release_id"); context.local_player_id = field("local_player_id");
    context.runtime_slot_id = field("runtime_slot_id"); context.manifest_sha256 = field("manifest_sha256");
    context.package_root = field("package_root"); context.romfs_root = field("romfs_root"); context.shader_root = field("shader_root"); context.save_root = field("save_root");
    context.settings_root = field("settings_root"); context.cache_root = field("cache_root"); context.temp_root = field("temp_root"); context.log_root = field("log_root"); context.settings_json = field("settings_json");
    prepared_library = field("library_path");
    expected_core = field("core_revision"); expected_profile = field("profile_digest"); expected_chain = field("shader_chain_id"); expected_modules = field("module_build_ids");
    atomic_store(&context_ready, 1);
}
JNIEXPORT jint JNICALL Java_org_nsa_hall_runtime_GameActivity_nativePrepareModule(JNIEnv *env, jobject object) {
    (void)env; (void)object;
    if (!atomic_load(&context_ready) || atomic_load(&cancelled)) return -1;
    void *module = dlopen(prepared_library, RTLD_NOW | RTLD_LOCAL);
    int32_t (*get_info)(NsaRuntimeInfoV1 *) = module ? dlsym(module, "nsa_runtime_get_info_v1") : NULL;
    prepared_start = module ? dlsym(module, "nsa_runtime_start_v1") : NULL;
    prepared_request = module ? dlsym(module, "nsa_runtime_request_v1") : NULL;
    prepared_settings = module ? dlsym(module, "nsa_runtime_apply_settings_v1") : NULL;
    prepared_settings_snapshot = module ? dlsym(module, "nsa_runtime_settings_snapshot_v1") : NULL;
    prepared_cache_snapshot = module ? dlsym(module, "nsa_runtime_cache_snapshot_v1") : NULL;
    NsaRuntimeInfoV1 info = {.struct_size = sizeof info};
    int valid = get_info && prepared_start && prepared_request && get_info(&info) == 0 && info.runtime_api_version == 1 && info.runtime_slot_id && !strcmp(info.runtime_slot_id, context.runtime_slot_id);
    if (valid) valid = info.core_revision && info.profile_sha256 && info.shader_chain_id && info.module_build_ids_json && !strcmp(info.core_revision, expected_core) && !strcmp(info.profile_sha256, expected_profile) && !strcmp(info.shader_chain_id, expected_chain) && !strcmp(info.module_build_ids_json, expected_modules);
    atomic_store(&module_ready, valid && !atomic_load(&cancelled));
    return valid ? 0 : -1;
}
JNIEXPORT jint JNICALL Java_org_nsa_hall_runtime_GameActivity_nativeStartPrepared(JNIEnv *env, jobject object) {
    (void)env; (void)object;
    if (!atomic_load(&module_ready) || atomic_load(&cancelled)) return -1;
    runtime_request = prepared_request;
    int valid = prepared_start(&context) == 0;
    atomic_store(&runtime_started, valid);
    if (!valid) {
        char error[1024]; snprintf(error, sizeof error, "{\"event_schema\":1,\"session_id\":\"%s\",\"generation\":%u,\"seq\":1,\"event_type\":\"fatal_error\",\"monotonic_elapsed_ms\":\"0\",\"error_code\":\"MODULE_MISMATCH\"}", context.session_id, context.generation);
        emit(NULL, error, strlen(error)); ANativeActivity_finish(activity);
    }
    return valid ? 0 : -1;
}

JNIEXPORT jint JNICALL Java_org_nsa_hall_runtime_GameActivity_nativeApplySettings(JNIEnv *env, jobject object, jstring value) {
    (void)object;
    if (!atomic_load(&runtime_started) || !prepared_settings || !value || (*env)->GetStringUTFLength(env, value) > 2048) return -1;
    const char *json = (*env)->GetStringUTFChars(env, value, NULL); if (!json) return -1;
    int result = prepared_settings(context.session_id, context.generation, json, strlen(json));
    (*env)->ReleaseStringUTFChars(env, value, json); return result;
}
JNIEXPORT jstring JNICALL Java_org_nsa_hall_runtime_GameActivity_nativeSettingsSnapshot(JNIEnv *env, jobject object) {
    (void)object; const char *value = atomic_load(&runtime_started) && prepared_settings_snapshot ? prepared_settings_snapshot(context.session_id, context.generation) : NULL;
    return (*env)->NewStringUTF(env, value && strnlen(value, 2049) <= 2048 ? value : "{}");
}
JNIEXPORT jstring JNICALL Java_org_nsa_hall_runtime_GameActivity_nativeCacheSnapshot(JNIEnv *env, jobject object) {
    (void)object; const char *value = atomic_load(&runtime_started) && prepared_cache_snapshot ? prepared_cache_snapshot(context.session_id, context.generation) : NULL;
    return (*env)->NewStringUTF(env, value && strnlen(value, 2049) <= 2048 ? value : "{\"state\":\"pending\",\"bytes\":\"0\"}");
}
