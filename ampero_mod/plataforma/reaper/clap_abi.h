/* The part of the CLAP 1.x binary interface (github.com/free-audio/clap, MIT) this plugin uses, written out by hand. */
#include <stdbool.h>
#include <stdint.h>
typedef struct { uint32_t major, minor, revision; } clap_version;
typedef struct { clap_version v; const char *id, *name, *vendor, *url, *manual_url, *support_url, *version, *description; const char *const *features; } clap_desc;
typedef struct { uint32_t size, time; uint16_t space, type; uint32_t flags; } clap_event;
typedef struct { clap_event h; uint32_t param_id; void *cookie; int32_t note_id; int16_t port, channel, key; double value; } clap_event_param;
typedef struct { clap_event h; uint32_t flags; int64_t beats, seconds; double tempo, tempo_inc; } clap_transport;    /* longer in the host */
typedef struct clap_in { void *ctx; uint32_t (*size)(const struct clap_in *); const clap_event *(*get)(const struct clap_in *, uint32_t); } clap_in;
typedef struct { float **data32; double **data64; uint32_t channels, latency; uint64_t constant; } clap_audio;
typedef struct { int64_t steady; uint32_t frames; const clap_transport *transport; const clap_audio *in; clap_audio *out; uint32_t nin, nout; const clap_in *ein; const void *eout; } clap_proc;
typedef struct clap_plugin {
    const clap_desc *desc; void *data;
    bool (*init)(const struct clap_plugin *); void (*destroy)(const struct clap_plugin *);
    bool (*activate)(const struct clap_plugin *, double, uint32_t, uint32_t); void (*deactivate)(const struct clap_plugin *);
    bool (*start)(const struct clap_plugin *); void (*stop)(const struct clap_plugin *); void (*reset)(const struct clap_plugin *);
    int32_t (*process)(const struct clap_plugin *, const clap_proc *);
    const void *(*extension)(const struct clap_plugin *, const char *); void (*main_thread)(const struct clap_plugin *);
} clap_plugin;
typedef struct clap_factory {
    uint32_t (*count)(const struct clap_factory *); const clap_desc *(*desc)(const struct clap_factory *, uint32_t);
    const clap_plugin *(*create)(const struct clap_factory *, const void *host, const char *id);
} clap_factory;
typedef struct { clap_version v; bool (*init)(const char *); void (*deinit)(void); const void *(*factory)(const char *); } clap_entry_t;
typedef struct { uint32_t id, flags; void *cookie; char name[256], module[1024]; double min, max, def; } clap_param_info;
typedef struct {
    uint32_t (*count)(const clap_plugin *); bool (*info)(const clap_plugin *, uint32_t, clap_param_info *); bool (*get)(const clap_plugin *, uint32_t, double *);
    bool (*to_text)(const clap_plugin *, uint32_t, double, char *, uint32_t); bool (*from_text)(const clap_plugin *, uint32_t, const char *, double *);
    void (*flush)(const clap_plugin *, const clap_in *, const void *);
} clap_params;
typedef struct { uint32_t id; char name[256]; uint32_t flags, channels; const char *type; uint32_t pair; } clap_port_info;
typedef struct { uint32_t (*count)(const clap_plugin *, bool); bool (*get)(const clap_plugin *, uint32_t, bool, clap_port_info *); } clap_ports;
typedef struct { uint32_t (*get)(const clap_plugin *); } clap_u32;      /* latency and tail */
typedef struct clap_stream { void *ctx; int64_t (*io)(const struct clap_stream *, void *, uint64_t); } clap_stream;
typedef struct { bool (*save)(const clap_plugin *, const clap_stream *); bool (*load)(const clap_plugin *, const clap_stream *); } clap_state;
enum { EV_PARAM = 5, HAS_TEMPO = 1, P_STEPPED = 1, P_BYPASS = 1 << 4, P_AUTO = 1 << 5, P_ENUM = 1 << 16 };
typedef struct { const char *api; void *win32; } clap_window;
typedef struct {
    bool (*supported)(const clap_plugin *, const char *, bool); bool (*preferred)(const clap_plugin *, const char **, bool *);
    bool (*create)(const clap_plugin *, const char *, bool); void (*destroy)(const clap_plugin *); bool (*scale)(const clap_plugin *, double);
    bool (*size)(const clap_plugin *, uint32_t *, uint32_t *); bool (*can_resize)(const clap_plugin *); bool (*hints)(const clap_plugin *, void *);
    bool (*adjust)(const clap_plugin *, uint32_t *, uint32_t *); bool (*set_size)(const clap_plugin *, uint32_t, uint32_t); bool (*set_parent)(const clap_plugin *, const clap_window *);
    bool (*set_transient)(const clap_plugin *, const clap_window *); void (*title)(const clap_plugin *, const char *); bool (*show)(const clap_plugin *); bool (*hide)(const clap_plugin *);
} clap_gui;
