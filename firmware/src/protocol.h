// MIDI protocol between the controller and Mixxx. Documented in docs/midi-protocol.md.
#pragma once

// MIDI channels (0-based): deck A = 0, deck B = 1, mixer = 2
#define CH_MIXER 2

// Notes: key k of a key board is note k (1..13). Same numbers are used for LED feedback.
#define NOTE_ENCODER 14
#define NOTE_JOG_TOUCH 0x20

// 14-bit controls: MSB on CC n, LSB on CC n + 0x20
#define CC_TEMPO 1
#define CC_VOLUME 2
#define CC_GAIN 3
#define CC_HIGH 4
#define CC_MID 5
#define CC_LOW 6
#define CC_FILTER 7
#define CC_FX 8
#define CC_XFADER 1 // mixer channel
#define CC_MASTER 2
#define CC_HPMIX 3
#define CC_AUX1 4
#define CC_LSB_OFFSET 0x20

// Relative controls: 64 + signed steps
#define CC_ENCODER 0x40
#define CC_JOG 0x41

// Service messages on the mixer channel
#define CC_BRIGHTNESS 0x7D // host to device
#define CC_STATUS 0x7E     // device to host, bit 0 = jog A sensor ok, bit 1 = jog B sensor ok
#define CC_SYNC 0x7F       // host to device: send every position again
