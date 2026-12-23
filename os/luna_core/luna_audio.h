#ifndef LUNA_AUDIO_H
#define LUNA_AUDIO_H

#include <stdint.h>
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    LUNA_WAVE_SQUARE   = 0,
    LUNA_WAVE_TRIANGLE = 1,
    LUNA_WAVE_SAW      = 2,
    LUNA_WAVE_NOISE    = 3
} luna_wave_t;

void luna_audio_init(void);
void luna_audio_set_volume(int vol_0_100);
int  luna_audio_get_volume(void);

void luna_audio_beep(float freq_hz, int duration_ms, luna_wave_t wave, float vol);
void luna_audio_sfx(const char *name);

/* Mix mono 16-bit signed PCM samples at LUNA_AUDIO_RATE (22050 Hz) */
void luna_audio_mix(int16_t *out, size_t num_samples);

#ifdef __cplusplus
}
#endif

#endif /* LUNA_AUDIO_H */
