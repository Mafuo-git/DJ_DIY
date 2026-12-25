#include <string.h>
#include "pico/unique_id.h"
#include "tusb.h"

// 0x1209:0x0001 is the pid.codes TEST id: fine for a personal build, not for
// boards that are given away or sold. Ask for a real id before distributing.
#define USB_VID 0x1209
#define USB_PID 0x0001
#define FW_BCD 0x0100

static const tusb_desc_device_t desc_device = {
    .bLength = sizeof(tusb_desc_device_t),
    .bDescriptorType = TUSB_DESC_DEVICE,
    .bcdUSB = 0x0200,
    .bMaxPacketSize0 = CFG_TUD_ENDPOINT0_SIZE,
    .idVendor = USB_VID,
    .idProduct = USB_PID,
    .bcdDevice = FW_BCD,
    .iManufacturer = 1,
    .iProduct = 2,
    .iSerialNumber = 3,
    .bNumConfigurations = 1,
};
const uint8_t *tud_descriptor_device_cb(void) { return (const uint8_t *)&desc_device; }

enum { ITF_MIDI, ITF_MIDI_STREAMING, ITF_COUNT };
#define CONFIG_LEN (TUD_CONFIG_DESC_LEN + TUD_MIDI_DESC_LEN)
static const uint8_t desc_config[] = {
    TUD_CONFIG_DESCRIPTOR(1, ITF_COUNT, 0, CONFIG_LEN, 0, 100),
    TUD_MIDI_DESCRIPTOR(ITF_MIDI, 0, 0x01, 0x81, 64),
};
const uint8_t *tud_descriptor_configuration_cb(uint8_t index) {
    (void)index;
    return desc_config;
}

const uint16_t *tud_descriptor_string_cb(uint8_t index, uint16_t langid) {
    (void)langid;
    static uint16_t out[33];
    static const char *const strings[] = {"", "DJ_DIY", "DJ_DIY Controller"};
    char serial[2 * PICO_UNIQUE_BOARD_ID_SIZE_BYTES + 1];
    const char *s;
    uint8_t n = 0;
    if (index == 0) {
        out[1] = 0x0409;
        n = 1;
    } else {
        if (index == 3) {
            pico_get_unique_board_id_string(serial, sizeof serial);
            s = serial;
        } else if (index < 3) {
            s = strings[index];
        } else {
            return NULL;
        }
        for (; s[n] && n < 32; n++) out[1 + n] = (uint8_t)s[n];
    }
    out[0] = (uint16_t)(TUSB_DESC_STRING << 8 | (2 * n + 2));
    return out;
}
