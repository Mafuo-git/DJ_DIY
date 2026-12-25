// Pin map of the main board, control Pico (A1). Must match hardware/pcb/generator/design.py.
#pragma once

#define PIN_SR_CLK 2
#define PIN_SR_LOAD 3
#define PIN_JOG_A_SDA 4 // i2c0
#define PIN_JOG_A_SCL 5
#define PIN_JOG_B_SDA 6 // i2c1
#define PIN_JOG_B_SCL 7
#define PIN_SR_DATA_BASE 8 // GP8 deck A, GP9 deck B, GP10 mixer
#define PIN_LED_BASE 11    // GP11 deck A, GP12 deck B, GP13 mixer (GP22 = expansion)
#define PIN_TOUCH_A 14
#define PIN_TOUCH_B 15
#define PIN_MUX_S0 16 // S0..S2 = GP16..GP18
#define PIN_ADC_BASE 26

#define NUM_BOARDS 3 // key boards: deck A, deck B, mixer
#define NUM_KEYS 13  // keys (and LEDs) per key board
#define NUM_DECKS 2
#define NUM_MUX 3
#define MUX_CHANNELS 8

// Set to 1 when potentiometers are wired to AUX1..AUX5 of the expansion header.
// Leave at 0 otherwise: a floating input would send random values.
#ifndef AUX_ENABLED
#define AUX_ENABLED 0
#endif

// The LEDs share a 500 mA USB port with everything else.
#define LED_BUDGET_MA 180
