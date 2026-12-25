// DJ_DIY control firmware: scans every control at 1 kHz and talks USB MIDI.
// Everything is non-blocking and allocated at build time: no RTOS, no heap, no interrupts of our own.
#include <string.h>
#include "board.h"
#include "dj_diy.pio.h"
#include "hardware/adc.h"
#include "hardware/clocks.h"
#include "hardware/dma.h"
#include "hardware/i2c.h"
#include "hardware/pio.h"
#include "hardware/watchdog.h"
#include "logic.h"
#include "pico/stdlib.h"
#include "protocol.h"
#include "tusb.h"

// ---------------------------------------------------------------- MIDI out
// Returns false when the USB buffer is full; callers then retry on a later tick,
// so a stalled PC delays messages but never loses the final state.
static bool midi_send(uint8_t status, uint8_t ch, uint8_t d1, uint8_t d2) {
    uint8_t packet[4] = {status >> 4, status | ch, d1, d2};
    return tud_midi_packet_write(packet);
}
static bool midi_send14(uint8_t ch, uint8_t cc, uint16_t v) {
    return midi_send(0xB0, ch, cc, v >> 7) && midi_send(0xB0, ch, cc + CC_LSB_OFFSET, v & 0x7F);
}

// ---------------------------------------------------------------- keys and encoders
static debounce_t keys[NUM_BOARDS][NUM_KEYS + 1]; // 13 keys + encoder push
static bool key_reported[NUM_BOARDS][NUM_KEYS + 1];
static encoder_t encoders[NUM_BOARDS];
static int encoder_acc[NUM_BOARDS];

static void shift_registers_init(void) {
    gpio_init(PIN_SR_CLK);
    gpio_init(PIN_SR_LOAD);
    gpio_put(PIN_SR_CLK, 0);
    gpio_put(PIN_SR_LOAD, 1);
    gpio_set_dir(PIN_SR_CLK, GPIO_OUT);
    gpio_set_dir(PIN_SR_LOAD, GPIO_OUT);
    for (int b = 0; b < NUM_BOARDS; b++) gpio_init(PIN_SR_DATA_BASE + b);
}

static void shift_registers_read(uint16_t word[NUM_BOARDS]) {
    gpio_put(PIN_SR_LOAD, 0);
    busy_wait_us_32(1);
    gpio_put(PIN_SR_LOAD, 1);
    busy_wait_us_32(1);
    memset(word, 0, sizeof(uint16_t) * NUM_BOARDS);
    for (int i = 0; i < 16; i++) { // bit 15 first
        uint32_t in = gpio_get_all() >> PIN_SR_DATA_BASE;
        for (int b = 0; b < NUM_BOARDS; b++) word[b] = word[b] << 1 | (in >> b & 1);
        gpio_put(PIN_SR_CLK, 1);
        busy_wait_us_32(1);
        gpio_put(PIN_SR_CLK, 0);
        busy_wait_us_32(1);
    }
}

static void keys_task(void) {
    uint16_t word[NUM_BOARDS];
    shift_registers_read(word);
    for (int b = 0; b < NUM_BOARDS; b++) {
        // An unplugged board reads as all zeros (pull-down on the data line). All 13 keys
        // pressed together is not a real gesture, so treat it as "nothing pressed".
        if (word[b] == 0) word[b] = 0xFFFF;
        for (int k = 0; k <= NUM_KEYS; k++) {
            bool raw = !(word[b] >> (k < NUM_KEYS ? k : 15) & 1);
            debounce_update(&keys[b][k], raw);
            if (keys[b][k].state != key_reported[b][k] &&
                midi_send(keys[b][k].state ? 0x90 : 0x80, b, k + 1, keys[b][k].state ? 127 : 0))
                key_reported[b][k] = keys[b][k].state;
        }
        encoder_acc[b] += quad_update(&encoders[b], (word[b] >> 13 & 1) << 1 | (word[b] >> 14 & 1));
        if (encoder_acc[b]) {
            int v = encoder_acc[b] > 63 ? 63 : encoder_acc[b] < -63 ? -63 : encoder_acc[b];
            if (midi_send(0xB0, b, CC_ENCODER, 64 + v)) encoder_acc[b] -= v;
        }
    }
}

// ---------------------------------------------------------------- knobs and faders
typedef struct {
    uint8_t ch, cc;
    bool detent, enabled;
} analog_map_t;
// Same order as ANALOG in hardware/pcb/generator/design.py
static const analog_map_t analog_map[NUM_MUX][MUX_CHANNELS] = {
    {{0, CC_GAIN, true, true}, {0, CC_HIGH, true, true}, {0, CC_MID, true, true}, {0, CC_LOW, true, true},
     {0, CC_FILTER, true, true}, {0, CC_VOLUME, false, true}, {0, CC_TEMPO, false, true}, {0, CC_FX, true, true}},
    {{1, CC_GAIN, true, true}, {1, CC_HIGH, true, true}, {1, CC_MID, true, true}, {1, CC_LOW, true, true},
     {1, CC_FILTER, true, true}, {1, CC_VOLUME, false, true}, {1, CC_TEMPO, false, true}, {1, CC_FX, true, true}},
    {{CH_MIXER, CC_MASTER, true, true}, {CH_MIXER, CC_HPMIX, true, true}, {CH_MIXER, CC_XFADER, false, true},
     {CH_MIXER, CC_AUX1, false, AUX_ENABLED}, {CH_MIXER, CC_AUX1 + 1, false, AUX_ENABLED},
     {CH_MIXER, CC_AUX1 + 2, false, AUX_ENABLED}, {CH_MIXER, CC_AUX1 + 3, false, AUX_ENABLED},
     {CH_MIXER, CC_AUX1 + 4, false, AUX_ENABLED}},
};
static analog_t analog[NUM_MUX][MUX_CHANNELS];

static void analog_init_hw(void) {
    adc_init();
    for (int m = 0; m < NUM_MUX; m++) adc_gpio_init(PIN_ADC_BASE + m);
    for (int s = 0; s < 3; s++) {
        gpio_init(PIN_MUX_S0 + s);
        gpio_set_dir(PIN_MUX_S0 + s, GPIO_OUT);
    }
}

// One multiplexer address per call: 3 inputs x 16 conversions = 96 us
static void analog_task(void) {
    static uint8_t addr;
    for (int m = 0; m < NUM_MUX; m++) {
        if (!analog_map[m][addr].enabled) continue;
        adc_select_input(m);
        (void)adc_read(); // settle the sample capacitor after switching
        uint32_t sum = 0;
        for (int i = 0; i < 16; i++) sum += adc_read();
        uint16_t v;
        analog_t *a = &analog[m][addr];
        if (analog_update(a, (uint16_t)sum, analog_map[m][addr].detent, &v) &&
            midi_send14(analog_map[m][addr].ch, analog_map[m][addr].cc, v))
            analog_commit(a, v);
    }
    addr = (addr + 1) % MUX_CHANNELS;
    // select the next channel now: it settles during the rest of the tick
    gpio_put_masked(7u << PIN_MUX_S0, (uint32_t)addr << PIN_MUX_S0);
}

// ---------------------------------------------------------------- jog wheels
#define AS5600_ADDR 0x36
#define AS5600_REG_CONF 0x07
#define AS5600_REG_RAW_ANGLE 0x0C
static i2c_inst_t *const jog_bus[NUM_DECKS] = {i2c0, i2c1};
static const uint8_t jog_sda[NUM_DECKS] = {PIN_JOG_A_SDA, PIN_JOG_B_SDA};
static jog_t jog[NUM_DECKS];
static int32_t jog_acc[NUM_DECKS];
static bool jog_ok[NUM_DECKS], jog_moving[NUM_DECKS];
static uint16_t jog_retry[NUM_DECKS];

static void jog_connect(int d) {
    i2c_init(jog_bus[d], 400 * 1000);
    gpio_set_function(jog_sda[d], GPIO_FUNC_I2C);
    gpio_set_function(jog_sda[d] + 1, GPIO_FUNC_I2C);
    // CONF (volatile, nothing is burned): 8x slow filter, fast filter from 6 LSB
    const uint8_t conf[3] = {AS5600_REG_CONF, 0x05, 0x00};
    jog_ok[d] = i2c_write_timeout_us(jog_bus[d], AS5600_ADDR, conf, 3, false, 400) == 3;
    jog[d].valid = false;
    jog_retry[d] = 0;
}

// Queue "read 2 bytes at RAW ANGLE" in the I2C FIFO; the hardware does it in the background.
static void jog_request(int d) {
    i2c_hw_t *hw = i2c_get_hw(jog_bus[d]);
    hw->data_cmd = AS5600_REG_RAW_ANGLE;
    hw->data_cmd = I2C_IC_DATA_CMD_RESTART_BITS | I2C_IC_DATA_CMD_CMD_BITS;
    hw->data_cmd = I2C_IC_DATA_CMD_STOP_BITS | I2C_IC_DATA_CMD_CMD_BITS;
}

static void jog_task(int d, uint32_t tick) {
    jog_moving[d] = false;
    if (!jog_ok[d]) {
        // sensor missing: look for it again every 2 s, the two decks one second apart
        if (++jog_retry[d] >= 2000) jog_connect(d);
        if (jog_ok[d]) jog_request(d);
        return;
    }
    i2c_hw_t *hw = i2c_get_hw(jog_bus[d]);
    if (i2c_get_read_available(jog_bus[d]) >= 2) {
        uint16_t hi = hw->data_cmd & 0xFF, lo = hw->data_cmd & 0xFF;
        int delta = jog_update(&jog[d], hi << 8 | lo);
        jog_moving[d] = delta != 0;
        jog_acc[d] += delta;
        jog_retry[d] = 0;
        jog_request(d);
    } else if (++jog_retry[d] > 20) {
        jog_ok[d] = false; // 20 ms without an answer
        jog_retry[d] = d ? 1000 : 0;
    }
    if ((tick & 1) == (uint32_t)d && jog_acc[d]) { // at most 500 messages per second and deck
        int32_t left = jog_acc[d];
        int v = jog_take(&left);
        if (midi_send(0xB0, d, CC_JOG, 64 + v)) jog_acc[d] = left;
    }
}

// ---------------------------------------------------------------- jog touch
#define TOUCH_PIO pio1
static touch_t touch[NUM_DECKS];
static bool touch_reported[NUM_DECKS];

static void touch_init_hw(void) {
    uint offset = pio_add_program(TOUCH_PIO, &touch_program);
    for (int d = 0; d < NUM_DECKS; d++) {
        uint pin = d ? PIN_TOUCH_B : PIN_TOUCH_A;
        pio_gpio_init(TOUCH_PIO, pin);
        gpio_disable_pulls(pin);
        pio_sm_config c = touch_program_get_default_config(offset);
        sm_config_set_set_pins(&c, pin, 1);
        sm_config_set_jmp_pin(&c, pin);
        sm_config_set_clkdiv(&c, clock_get_hz(clk_sys) / 8e6f); // one count = 0.25 us
        pio_sm_init(TOUCH_PIO, d, offset, &c);
        pio_sm_set_pins_with_mask(TOUCH_PIO, d, 0, 1u << pin);
        pio_sm_set_enabled(TOUCH_PIO, d, true);
    }
}

static void touch_task(int d) {
    static uint16_t last[NUM_DECKS];
    uint32_t sum = 0, n = 0;
    while (!pio_sm_is_rx_fifo_empty(TOUCH_PIO, d)) {
        uint32_t v = pio_sm_get(TOUCH_PIO, d);
        sum += v > 4000 ? 4000 : v;
        n++;
    }
    if (n) last[d] = sum / n;
    bool on = touch_update(&touch[d], last[d], jog_moving[d]);
    if (on != touch_reported[d] && midi_send(on ? 0x90 : 0x80, d, NOTE_JOG_TOUCH, on ? 127 : 0)) touch_reported[d] = on;
}

// ---------------------------------------------------------------- LEDs
#define LED_PIO pio0
static uint8_t led_code[NUM_BOARDS][NUM_KEYS]; // as sent by the host, index = key - 1
static uint8_t led_brightness = 64;
static bool led_dirty = true;
static int led_dma[NUM_BOARDS];
// position on the data chain -> key number, same as LED_ORDER in design.py
static const uint8_t led_chain[NUM_KEYS] = {1, 2, 3, 7, 6, 5, 4, 8, 9, 10, 11, 13, 12};

static void led_init_hw(void) {
    uint offset = pio_add_program(LED_PIO, &ws2812_program);
    for (int b = 0; b < NUM_BOARDS; b++) {
        uint pin = PIN_LED_BASE + b;
        pio_gpio_init(LED_PIO, pin);
        pio_sm_set_consecutive_pindirs(LED_PIO, b, pin, 1, true);
        pio_sm_config c = ws2812_program_get_default_config(offset);
        sm_config_set_sideset_pins(&c, pin);
        sm_config_set_out_shift(&c, false, true, 24);
        sm_config_set_fifo_join(&c, PIO_FIFO_JOIN_TX);
        sm_config_set_clkdiv(&c, clock_get_hz(clk_sys) / 8e6f);
        pio_sm_init(LED_PIO, b, offset, &c);
        pio_sm_set_enabled(LED_PIO, b, true);
        led_dma[b] = dma_claim_unused_channel(true);
        dma_channel_config dc = dma_channel_get_default_config(led_dma[b]);
        channel_config_set_dreq(&dc, pio_get_dreq(LED_PIO, b, true));
        dma_channel_configure(led_dma[b], &dc, &LED_PIO->txf[b], NULL, NUM_KEYS, false);
    }
}

// Every 16 ms. A frame takes 0.4 ms, so the DMA is always idle here.
static void led_task(uint32_t tick) {
    static uint32_t frame[NUM_BOARDS][NUM_KEYS];
    static bool blink;
    bool now = (tick / 250) & 1;
    if (now != blink) {
        blink = now;
        led_dirty = true;
    }
    if (!led_dirty) return;
    led_dirty = false;
    uint32_t *all = &frame[0][0];
    for (int b = 0; b < NUM_BOARDS; b++)
        for (int i = 0; i < NUM_KEYS; i++) frame[b][i] = led_color(led_code[b][led_chain[i] - 1], led_brightness, blink);
    led_limit(all, NUM_BOARDS * NUM_KEYS, LED_BUDGET_MA);
    for (int i = 0; i < NUM_BOARDS * NUM_KEYS; i++) { // RGB -> GRB, left aligned
        uint32_t c = all[i];
        all[i] = (c & 0x00FF00) << 16 | (c & 0xFF0000) | (c & 0x0000FF) << 8;
    }
    for (int b = 0; b < NUM_BOARDS; b++) dma_channel_set_read_addr(led_dma[b], frame[b], true);
}

// ---------------------------------------------------------------- MIDI in
static bool status_pending;

static void send_everything_again(void) {
    for (int m = 0; m < NUM_MUX; m++)
        for (int c = 0; c < MUX_CHANNELS; c++) analog[m][c].valid = false;
    memset(key_reported, 0, sizeof key_reported);
    memset(touch_reported, 0, sizeof touch_reported);
    status_pending = true;
}

static void midi_in_task(void) {
    uint8_t p[4];
    while (tud_midi_available() && tud_midi_packet_read(p)) {
        uint8_t type = p[1] & 0xF0, ch = p[1] & 0x0F;
        if ((type == 0x90 || type == 0x80) && ch < NUM_BOARDS && p[2] >= 1 && p[2] <= NUM_KEYS) {
            uint8_t code = type == 0x90 ? p[3] & 0x7F : 0;
            if (led_code[ch][p[2] - 1] != code) {
                led_code[ch][p[2] - 1] = code;
                led_dirty = true;
            }
        } else if (type == 0xB0 && ch == CH_MIXER && p[2] == CC_SYNC) {
            send_everything_again();
        } else if (type == 0xB0 && ch == CH_MIXER && p[2] == CC_BRIGHTNESS) {
            led_brightness = p[3] & 0x7F;
            led_dirty = true;
        }
    }
    static uint8_t reported;
    uint8_t status = jog_ok[0] | jog_ok[1] << 1;
    if ((status_pending || status != reported) && midi_send(0xB0, CH_MIXER, CC_STATUS, status)) {
        status_pending = false;
        reported = status;
    }
}

// USB cable in or out: start from a clean state
void tud_mount_cb(void) { send_everything_again(); }
void tud_umount_cb(void) {
    memset(led_code, 0, sizeof led_code);
    led_dirty = true;
}
void tud_suspend_cb(bool remote_wakeup) {
    (void)remote_wakeup;
    tud_umount_cb();
}

// ---------------------------------------------------------------- main
int main(void) {
    gpio_init(PICO_DEFAULT_LED_PIN);
    gpio_set_dir(PICO_DEFAULT_LED_PIN, GPIO_OUT);
    shift_registers_init();
    analog_init_hw();
    led_init_hw();
    touch_init_hw();
    for (int d = 0; d < NUM_DECKS; d++) {
        jog_connect(d);
        if (jog_ok[d]) jog_request(d);
    }
    if (!jog_ok[1]) jog_retry[1] = 1000; // never look for both sensors in the same tick
    tusb_init();
    watchdog_enable(1000, true);

    uint32_t tick = 0;
    absolute_time_t next = get_absolute_time();
    while (true) {
        tud_task();
        midi_in_task();
        if (!time_reached(next)) continue;
        next = delayed_by_us(next, 1000);
        if (absolute_time_diff_us(next, get_absolute_time()) > 5000) next = get_absolute_time(); // never try to catch up
        watchdog_update();
        tick++;
        bool online = tud_mounted();
        gpio_put(PICO_DEFAULT_LED_PIN, online || (tick & 512));
        for (int d = 0; d < NUM_DECKS; d++) {
            jog_task(d, tick);
            touch_task(d);
        }
        keys_task();
        analog_task();
        if ((tick & 15) == 0) led_task(tick);
    }
}
