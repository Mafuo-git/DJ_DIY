// PC unit tests: gcc -Wall -Wextra -fsanitize=address,undefined -Isrc test/test_logic.c src/logic.c -o t && ./t
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "logic.h"

static int failures, checks;
#define CHECK(c) do { checks++; if (!(c)) { failures++; printf("FAIL %s:%d %s\n", __func__, __LINE__, #c); } } while (0)

static void test_debounce(void) {
    // 5 ms of contact bounce (Cherry MX worst case) on press and on release: exactly 2 events
    for (int seed = 0; seed < 500; seed++) {
        srand(seed);
        debounce_t d = {0};
        int ev = 0, first = -1;
        for (int t = 0; t < 200; t++) {
            bool raw = t >= 20 && t < 120;
            if ((t >= 20 && t < 25) || (t >= 120 && t < 125)) raw = rand() & 1;
            if (debounce_update(&d, raw)) { ev++; if (first < 0) first = t; }
        }
        CHECK(ev == 2 && !d.state);
        CHECK(first >= 20 && first <= 27);
    }
    debounce_t d = {0};
    CHECK(!debounce_update(&d, true)); // one glitch sample is ignored
    CHECK(!debounce_update(&d, false) && !d.state);
}

static void test_quad(void) {
    const uint8_t cw[4] = {1, 0, 2, 3};
    encoder_t q = {.prev = 3};
    int n = 0;
    for (int i = 0; i < 400; i++) n += quad_update(&q, cw[i & 3]);
    CHECK(abs(n) == 100);
    int dir = n > 0 ? 1 : -1, m = 0;
    for (int i = 0; i < 400; i++) m += quad_update(&q, cw[(6 - i) & 3]);
    CHECK(m * dir < -95);
    q = (encoder_t){.prev = 3}; // bounce on one edge must not create steps
    n = 0;
    for (int i = 0; i < 50; i++) { n += quad_update(&q, 1); n += quad_update(&q, 3); }
    CHECK(n == 0);
}

static int noise(int a) { return rand() % (2 * a + 1) - a; }
static uint16_t clamp16(int v) { return v < 0 ? 0 : v > 65520 ? 65520 : v; }

static void test_analog(void) {
    // resting control with +-3 LSB ADC noise (averaged over 16) stays silent
    for (int pos = 0; pos <= 65520; pos += 1365) {
        for (int det = 0; det < 2; det++) {
            analog_t a = {0};
            uint16_t out;
            int msgs = 0;
            for (int i = 0; i < 1500; i++) {
                int s = 0;
                for (int k = 0; k < 16; k++) s += noise(3);
                if (analog_update(&a, clamp16(pos + s), det, &out)) { analog_commit(&a, out); if (i > 100) msgs++; }
            }
            CHECK(msgs == 0);
        }
    }
    // full sweep: monotonic, reaches both ends and stops exactly on the centre
    analog_t a = {0};
    uint16_t out = 0, last = 0;
    bool centre = false;
    int n = 0;
    for (int v = 0; v <= 65520; v += 60) if (analog_update(&a, v, true, &out)) {
        CHECK(out >= last); last = out; centre |= out == ANALOG_CENTER; analog_commit(&a, out); n++;
    }
    for (int i = 0; i < 60; i++) if (analog_update(&a, 65520, true, &out)) analog_commit(&a, out);
    CHECK(a.sent == 16383 && centre && n > 500);
    for (int i = 0; i < 60; i++) if (analog_update(&a, 0, true, &out)) analog_commit(&a, out);
    CHECK(a.sent == 0);
    // a value that could not be sent is offered again
    a = (analog_t){0};
    CHECK(analog_update(&a, 30000, false, &out) && analog_update(&a, 30000, false, &out));
}

static void test_jog(void) {
    jog_t j = {0};
    int32_t total = 0;
    jog_update(&j, 4000);
    for (int i = 1; i <= 8192; i++) total += jog_update(&j, (4000 + i * 3) & 0xFFF);
    CHECK(total == 8192 * 3); // six turns through the wrap point, no tick lost
    for (int i = 8191; i >= 0; i--) total += jog_update(&j, (4000 + i * 3) & 0xFFF);
    CHECK(total == 0);
    j = (jog_t){0}; // resting, +-1 count noise for 10 s: no creep
    total = 0;
    int moves = 0;
    for (int i = 0; i < 10000; i++) { int d = jog_update(&j, 2000 + noise(1)); total += d; if (i > 1000) moves += d != 0; }
    CHECK(moves == 0 && abs((int)total) <= 2);
    int32_t acc = -200; // split into messages, nothing lost
    int sum = 0, n = 0;
    while (acc) { sum += jog_take(&acc); n++; }
    CHECK(sum == -200 && n == 4);
}

static void test_touch(void) {
    srand(1);
    touch_t t = {0};
    int on = 0;
    for (int i = 0; i < 3000; i++) on += touch_update(&t, 100 + noise(3), false);
    CHECK(on == 0);
    int latency = -1;
    for (int i = 0; i < 2000; i++) if (touch_update(&t, 180 + noise(3), true) && latency < 0) latency = i;
    CHECK(latency >= 0 && latency < 12 && t.touched);
    int rel = -1;
    for (int i = 0; i < 2000; i++) if (!touch_update(&t, 100 + noise(3), true) && rel < 0) rel = i;
    CHECK(rel >= 0 && rel < 25 && !t.touched);
    // slow drift (temperature, humidity): never a false touch
    on = 0;
    for (int i = 0; i < 600000; i++) on += touch_update(&t, 100 + i / 10000 + noise(2), false);
    CHECK(on == 0);
    // stuck without movement: released after one minute
    for (int i = 0; i < 70000; i++) touch_update(&t, 400, false);
    CHECK(!t.touched);
    // finger on the platter during power-up: works again after release
    t = (touch_t){0};
    for (int i = 0; i < 1000; i++) touch_update(&t, 200, false);
    for (int i = 0; i < 1000; i++) touch_update(&t, 100, false);
    on = 0;
    for (int i = 0; i < 100; i++) on += touch_update(&t, 200, true);
    CHECK(on > 50);
}

static void test_leds(void) {
    uint32_t rgb[39];
    for (int code = 0; code < 128; code++) for (int br = 0; br < 128; br += 7) {
        for (int i = 0; i < 39; i++) rgb[i] = led_color(code, br, true);
        uint32_t ma = led_limit(rgb, 39, 180), sum = 0;
        for (int i = 0; i < 39; i++) sum += (rgb[i] >> 16) + (rgb[i] >> 8 & 255) + (rgb[i] & 255);
        CHECK(ma <= 180 && sum * 12 / 255 + 39 <= 180);
    }
    CHECK(led_color(0x40 | 0x3F, 127, false) == 0 && led_color(0x40 | 0x3F, 127, true) == 0xFFFFFF);
    CHECK(led_color(0x30, 127, true) == 0xFF0000 && led_color(0x03, 127, true) == 0x0000FF);
}

int main(void) {
    test_debounce(); test_quad(); test_analog(); test_jog(); test_touch(); test_leds();
    printf("%d checks, %d failed\n", checks, failures);
    return failures != 0;
}
