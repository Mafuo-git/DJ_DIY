#include "logic.h"

// ---- keys -------------------------------------------------------------
#define KEY_AGREE 2    // ms the contact must be stable before it is accepted
#define KEY_LOCKOUT 6  // ms of contact bounce ignored after a change

bool debounce_update(debounce_t *d, bool raw) {
    if (d->lockout) {
        d->lockout--;
        return false;
    }
    if (raw == d->state) {
        d->agree = 0;
        return false;
    }
    if (++d->agree < KEY_AGREE) return false;
    d->state = raw;
    d->agree = 0;
    d->lockout = KEY_LOCKOUT;
    return true;
}

// ---- encoders ---------------------------------------------------------
int quad_update(encoder_t *q, uint8_t ab) {
    // Clockwise on an EC11: A goes low first, then B.
    // index = previous AB << 2 | new AB. Impossible jumps count as 0.
    static const int8_t step[16] = {0, -1, 1, 0, 1, 0, 0, -1, -1, 0, 0, 1, 0, 1, -1, 0};
    q->acc += step[((q->prev & 3) << 2) | (ab & 3)];
    q->prev = ab & 3;
    if (q->prev != 3) return 0;
    int out = q->acc >= 2 ? 1 : q->acc <= -2 ? -1 : 0; // tolerate one missed edge
    q->acc = 0;
    return out;
}

// ---- knobs and faders -------------------------------------------------
#define END_ZONE 500         // 0.8 % at both ends, the track ends are never exact
#define ANALOG_STEP 12       // 14-bit counts: about 1365 distinct positions
#define DETENT_ZONE 130      // +-0.8 % around the click
#define PLAIN_ZONE 40        // +-0.25 % for faders without a click

static uint16_t analog_scale(int32_t v16, bool detent) {
    int32_t v = (v16 - END_ZONE) * 16383 / (65520 - 2 * END_ZONE);
    if (v < 0) v = 0;
    if (v > 16383) v = 16383;
    int32_t off = v - ANALOG_CENTER, zone = detent ? DETENT_ZONE : PLAIN_ZONE;
    if (off > -zone && off < zone) v = ANALOG_CENTER;
    return (uint16_t)v;
}

bool analog_update(analog_t *a, uint16_t raw16, bool detent, uint16_t *out) {
    int32_t target = (int32_t)raw16 << 8;
    if (!a->valid) {
        a->filt = target;
    } else {
        int32_t d = target - a->filt, mag = (d < 0 ? -d : d) >> 8;
        // still: heavy smoothing against noise, moving: follow at once
        a->filt += mag > 600 ? d : mag > 150 ? d / 2 : d / 8;
    }
    uint16_t v = analog_scale(a->filt >> 8, detent);
    int32_t diff = (int32_t)v - a->sent;
    if (diff < 0) diff = -diff;
    bool at_stop = (v == 0 || v == 16383 || v == ANALOG_CENTER) && diff != 0;
    if (a->valid && diff < ANALOG_STEP && !at_stop) return false;
    *out = v;
    return true;
}

void analog_commit(analog_t *a, uint16_t value) {
    a->sent = value;
    a->valid = true;
}

// ---- jog wheel --------------------------------------------------------
#define JOG_WAKE 3      // counts (0.26 degree): more than the sensor noise
#define JOG_IDLE_MS 50

static int angle_diff(uint16_t a, uint16_t b) {
    int d = (a - b) & 0xFFF;
    return d >= 2048 ? d - 4096 : d;
}

int jog_update(jog_t *j, uint16_t angle) {
    angle &= 0xFFF;
    if (!j->valid) {
        *j = (jog_t){.ref = angle, .anchor = angle, .idle_ms = JOG_IDLE_MS, .valid = true};
        return 0;
    }
    // A resting platter must not creep or jitter: it wakes up after JOG_WAKE counts
    // and then reports every count until it has rested for JOG_IDLE_MS.
    int moved = angle_diff(angle, j->anchor);
    if (moved >= JOG_WAKE || moved <= -JOG_WAKE) {
        j->anchor = angle;
        j->idle_ms = 0;
    } else if (j->idle_ms >= JOG_IDLE_MS) {
        return 0;
    } else {
        j->idle_ms++;
    }
    int d = angle_diff(angle, j->ref);
    j->ref = angle;
    return d;
}

int jog_take(int32_t *acc) {
    int v = *acc > 63 ? 63 : *acc < -63 ? -63 : (int)*acc;
    *acc -= v;
    return v;
}

// ---- touch ------------------------------------------------------------
#define TOUCH_WARMUP 500       // ms of baseline learning after power-up
#define TOUCH_MIN_DELTA (8 << 4)
#define TOUCH_RECAL_MS 60000   // a "touch" this long without movement is drift

bool touch_update(touch_t *t, uint16_t charge, bool moving) {
    int32_t x = (int32_t)charge << 4;
    if (t->warmup == 0) t->filt = t->base = x;
    t->filt += (x - t->filt) / 8;
    if (t->warmup < TOUCH_WARMUP) {
        t->warmup++;
        t->base += (t->filt - t->base) / 16;
        return false;
    }
    int32_t on = t->base / 4 > TOUCH_MIN_DELTA ? t->base / 4 : TOUCH_MIN_DELTA;
    int32_t delta = t->filt - t->base;
    t->touched = t->touched ? delta > on / 2 : delta > on;
    if (t->touched) {
        t->held_ms = moving ? 0 : t->held_ms + 1;
        if (t->held_ms > TOUCH_RECAL_MS) {
            t->base = t->filt;
            t->touched = false;
            t->held_ms = 0;
        }
    } else {
        t->held_ms = 0;
        if (delta < 0) t->base += delta / 16;
        else if (delta > 0) t->base += 1; // about 0.06 count per ms: slower than any finger
        if (t->base > t->filt && delta > 0) t->base = t->filt;
    }
    return t->touched;
}

// ---- LEDs -------------------------------------------------------------
uint32_t led_color(uint8_t code, uint8_t brightness, bool blink_on) {
    if ((code & 0x40) && !blink_on) return 0;
    static const uint8_t level[4] = {0, 40, 120, 255};
    uint32_t r = level[(code >> 4) & 3], g = level[(code >> 2) & 3], b = level[code & 3];
    r = r * brightness / 127;
    g = g * brightness / 127;
    b = b * brightness / 127;
    return r << 16 | g << 8 | b;
}

uint32_t led_limit(uint32_t *rgb, int count, uint32_t budget_ma) {
    // SK6812MINI-E: 12 mA per colour at full scale, about 1 mA per chip when dark
    uint32_t sum = 0;
    for (int i = 0; i < count; i++) sum += (rgb[i] >> 16 & 255) + (rgb[i] >> 8 & 255) + (rgb[i] & 255);
    uint32_t idle = (uint32_t)count, ma = sum * 12 / 255;
    if (ma + idle <= budget_ma) return ma + idle;
    uint32_t scale = (budget_ma - idle) * 256 / ma;
    sum = 0;
    for (int i = 0; i < count; i++) {
        uint32_t r = (rgb[i] >> 16 & 255) * scale >> 8, g = (rgb[i] >> 8 & 255) * scale >> 8, b = (rgb[i] & 255) * scale >> 8;
        rgb[i] = r << 16 | g << 8 | b;
        sum += r + g + b;
    }
    return sum * 12 / 255 + idle;
}
