#include "luna_audio.h"
#include "luna_hal.h"
#include <string.h>
#include <math.h>

#define LUNA_AUDIO_VOICES 4

typedef struct {
    volatile int active;
    float freq;
    float freq_slide;
    float phase;
    float vol;
    int samples_left;
    int total_samples;
    luna_wave_t wave;
} luna_voice_t;

static luna_voice_t g_voices[LUNA_AUDIO_VOICES];
static volatile int g_master_vol = 75;
static uint32_t g_noise_rng = 0xACE1u;

void luna_audio_init(void) {
    memset(g_voices, 0, sizeof(g_voices));
    g_master_vol = 75;
}

void luna_audio_set_volume(int vol_0_100) {
    if (vol_0_100 < 0) vol_0_100 = 0;
    if (vol_0_100 > 100) vol_0_100 = 100;
    g_master_vol = vol_0_100;
}

int luna_audio_get_volume(void) {
    return g_master_vol;
}

static void start_voice(float freq, float slide, int ms, luna_wave_t wave, float vol) {
    if (ms <= 0) return;
    int slot = 0;
    int min_left = 0x7FFFFFFF;
    for (int i = 0; i < LUNA_AUDIO_VOICES; i++) {
        if (!g_voices[i].active) { slot = i; break; }
        if (g_voices[i].samples_left < min_left) {
            min_left = g_voices[i].samples_left;
            slot = i;
        }
    }
    int total = (ms * LUNA_AUDIO_RATE) / 1000;
    if (total < 1) total = 1;
    g_voices[slot].active = 0;
    g_voices[slot].freq = freq;
    g_voices[slot].freq_slide = slide;
    g_voices[slot].phase = 0.0f;
    g_voices[slot].vol = (vol < 0.0f) ? 0.0f : (vol > 1.0f ? 1.0f : vol);
    g_voices[slot].total_samples = total;
    g_voices[slot].samples_left = total;
    g_voices[slot].wave = wave;
    g_voices[slot].active = 1;
}

void luna_audio_beep(float freq_hz, int duration_ms, luna_wave_t wave, float vol) {
    start_voice(freq_hz, 0.0f, duration_ms, wave, vol);
}

void luna_audio_sfx(const char *name) {
    if (!name) return;
    if (strcmp(name, "click") == 0) {
        start_voice(920.0f, -0.02f, 35, LUNA_WAVE_SQUARE, 0.35f);
    } else if (strcmp(name, "laser") == 0) {
        start_voice(1250.0f, -0.35f, 85, LUNA_WAVE_SAW, 0.35f);
    } else if (strcmp(name, "hit") == 0) {
        start_voice(260.0f, -0.08f, 110, LUNA_WAVE_NOISE, 0.55f);
    } else if (strcmp(name, "explosion") == 0) {
        start_voice(180.0f, -0.03f, 260, LUNA_WAVE_NOISE, 0.70f);
        start_voice(95.0f, -0.01f, 220, LUNA_WAVE_TRIANGLE, 0.50f);
    } else if (strcmp(name, "powerup") == 0) {
        start_voice(520.0f, 0.14f, 180, LUNA_WAVE_TRIANGLE, 0.45f);
    } else if (strcmp(name, "achievement") == 0) {
        start_voice(660.0f, 0.09f, 240, LUNA_WAVE_SQUARE, 0.35f);
        start_voice(990.0f, 0.05f, 280, LUNA_WAVE_TRIANGLE, 0.40f);
    } else if (strcmp(name, "dash") == 0) {
        start_voice(440.0f, 0.22f, 110, LUNA_WAVE_SAW, 0.35f);
    }
}

void luna_audio_mix(int16_t *out, size_t num_samples) {
    float master = (float)g_master_vol / 100.0f;
    for (size_t s = 0; s < num_samples; s++) {
        float mix = 0.0f;
        for (int i = 0; i < LUNA_AUDIO_VOICES; i++) {
            luna_voice_t *v = &g_voices[i];
            if (!v->active) continue;
            float env = (float)v->samples_left / (float)v->total_samples;
            float sample = 0.0f;
            if (v->wave == LUNA_WAVE_SQUARE) {
                sample = (v->phase < 0.5f) ? 1.0f : -1.0f;
            } else if (v->wave == LUNA_WAVE_TRIANGLE) {
                sample = (v->phase < 0.5f) ? (4.0f * v->phase - 1.0f) : (3.0f - 4.0f * v->phase);
            } else if (v->wave == LUNA_WAVE_SAW) {
                sample = 2.0f * v->phase - 1.0f;
            } else {
                g_noise_rng ^= g_noise_rng << 13;
                g_noise_rng ^= g_noise_rng >> 17;
                g_noise_rng ^= g_noise_rng << 5;
                sample = ((float)(g_noise_rng & 0xFFFFu) / 32768.0f) - 1.0f;
            }
            mix += sample * v->vol * env * 0.30f;
            v->freq += v->freq_slide;
            if (v->freq < 40.0f) v->freq = 40.0f;
            if (v->freq > 4000.0f) v->freq = 4000.0f;
            v->phase += v->freq / (float)LUNA_AUDIO_RATE;
            if (v->phase >= 1.0f) v->phase -= 1.0f;
            v->samples_left--;
            if (v->samples_left <= 0) v->active = 0;
        }
        mix *= master;
        if (mix > 0.98f) mix = 0.98f;
        if (mix < -0.98f) mix = -0.98f;
        out[s] = (int16_t)(mix * 32767.0f);
    }
}
