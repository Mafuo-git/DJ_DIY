// Pure logic, no hardware access: compiled for the RP2040 and for the PC unit tests.
#pragma once
#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

// ---- keys -------------------------------------------------------------
typedef struct {
    bool state;
    uint8_t agree;   // consecutive samples that differ from state
    uint8_t lockout; // samples to ignore after a change
} debounce_t;
// Call once per millisecond. Returns true when state changed.
bool debounce_update(debounce_t *d, bool raw);

// ---- encoders ---------------------------------------------------------
typedef struct {
    uint8_t prev;
    int8_t acc;
} encoder_t;
// ab = (A << 1) | B, idle (detent) level is 3. Returns -1, 0 or +1 per detent.
int quad_update(encoder_t *q, uint8_t ab);

// ---- knobs and faders -------------------------------------------------
typedef struct {
    int32_t filt;  // 16-bit scale, 8 fractional bits
    uint16_t sent; // last reported 14-bit value
    bool valid;
} analog_t;
#define ANALOG_CENTER 8192
// raw16 = sum of 16 ADC samples (0..65520). detent = widen the centre notch.
// Returns true when *out holds a new 14-bit value worth sending.
bool analog_update(analog_t *a, uint16_t raw16, bool detent, uint16_t *out);
void analog_commit(analog_t *a, uint16_t value);

// ---- jog wheel --------------------------------------------------------
typedef struct {
    uint16_t ref;     // last reported angle
    uint16_t anchor;  // angle at the last real movement
    uint16_t idle_ms; // time since that movement
    bool valid;
} jog_t;
// angle = 12-bit AS5600 angle. Returns signed ticks (4096 per turn) since last call.
int jog_update(jog_t *j, uint16_t angle);
// Take at most +-63 ticks out of the accumulator for one MIDI message.
int jog_take(int32_t *acc);

// ---- touch ------------------------------------------------------------
typedef struct {
    int32_t filt; // 4 fractional bits
    int32_t base; // 4 fractional bits
    uint16_t warmup;
    uint32_t held_ms;
    bool touched;
} touch_t;
// charge = charge time counts, once per millisecond; moving = platter turned this ms.
bool touch_update(touch_t *t, uint16_t charge, bool moving);

// ---- LEDs -------------------------------------------------------------
// Colour byte sent by the host: bits 5..0 = RRGGBB (2 bits each), bit 6 = blink.
uint32_t led_color(uint8_t code, uint8_t brightness, bool blink_on); // 0x00RRGGBB
// Scale all pixels so that the estimated current stays under budget_ma. Returns the estimate in mA.
uint32_t led_limit(uint32_t *rgb, int count, uint32_t budget_ma);

#ifdef __cplusplus
}
#endif
