# User guide

![Controls](images/control_map.png)

## Install in Mixxx (2.5 or newer)

1. In Mixxx: *Options > Preferences > Controllers > Open user mapping folder*.
2. Copy `DJ_DIY.midi.xml` and `DJ_DIY-scripts.js` from [mixxx-mapping](../mixxx-mapping) into it. Restart Mixxx with the table plugged in.
3. *Preferences > Controllers > DJ_DIY Controller*: choose the mapping **DJ_DIY**, tick *Enabled*, apply. The keys light up.
4. *Preferences > Sound Hardware*: 48000 Hz, **Main** = DSPi channels 1-2, **Headphones** = DSPi channels 3-4. Start with a 20 ms buffer, lower it later if there are no clicks. (With the fallback of the build guide: Main = channel 1, Headphones = channel 2.)

At start, Mixxx reads the position of every knob and fader, so the screen matches the table.

## Your first mix in 10 steps

1. Volume A and B down, crossfader in the middle, all knobs on their centre click.
2. Turn **BROWSE** to choose a track, press **LOAD A**.
3. Press **PLAY** on deck A and push **VOLUME A** up. The room hears it.
4. Choose a second track, press **LOAD B**.
5. Press **PHONES B**: only your headphones hear deck B. **CUE MIX** to the left = only the prepared deck, to the right = what the room hears.
6. Press **PLAY** on deck B, then **SYNC**: same tempo, beats aligned.
7. Beats drift? Push the **rim** of jog wheel B gently forward or back.
8. Turn **LOW** down on deck B. Two bass lines together sound muddy.
9. Push **VOLUME B** up. When it feels right, bring LOW up on B while you bring it down on A.
10. Pull **VOLUME A** down. You have mixed two tracks.

## Decks

| Control | Action | With SHIFT |
|---|---|---|
| PLAY | play / pause | play backwards while held, then continue where the track would have been |
| CUE | set or return to the cue point, hold to listen | back to the start of the track |
| SYNC | match tempo and beat once | stay locked in sync. Press again to release |
| MODE | next pad mode. Hold and press pad 1 to 4 to choose directly | previous mode |
| LOOP knob, push | start or stop a loop | go back into the last loop |
| LOOP knob, turn | loop length x2 or / 2 | jump forward or back by the beat jump size |
| Jog, top | hold and scratch the track, like vinyl | search quickly through the track |
| Jog, rim | nudge the speed for a moment | search quickly through the track |
| TEMPO | speed. Towards you = faster | |
| FX | amount of effect on this deck. Fully left = none | |

### Pad modes

| MODE colour | Pads 1 to 8 |
|---|---|
| Green: hot cues | jump to a marked point. Empty pad = mark here. SHIFT + pad = erase |
| Orange: loop roll | short loop while held: 1/8, 1/4, 1/2, 1, 2, 4, 8, 16 beats. The track keeps running underneath |
| Blue: beat jump | 1-4: back 1, 4, 8, 16 beats. 5-8: forward 1, 4, 8, 16 beats |
| Pink: tools | 1 key lock, 2 quantize, 3 slip, 4 align beat grid here, 5 key down, 6 key up, 7 original key, 8 tempo range 8 / 16 / 50 % |

PLAY blinks red when the track is about to end.

## Mixer

| Control | Action | With SHIFT (either deck) |
|---|---|---|
| BROWSE, turn / push | move in the library / open | 10 lines at a time |
| LIB | next library panel | previous panel |
| LOAD A, LOAD B | load the selected track. Ignored while that deck plays | load even if it plays |
| FX1, FX2 (A and B) | effect on or off | next effect |
| S1 to S4 | play a sample. Empty = load the selected track | stop. Press again to unload |
| PHONES A, B | hear this deck in the headphones | |
| GAIN, HIGH, MID, LOW | level and tone. Click = neutral | |
| FILTER | left = keep the bass, right = keep the treble, click = off | |
| MASTER, CUE MIX | output level, headphone mix | |
| PHONES | headphone volume, not controlled by the PC | |

Effects 1 and 2 of unit 1 work on deck A, unit 2 on deck B. Choose the effects in Mixxx (*show effects*), or with SHIFT + FX.

## Good to know

- **The tempo fader does nothing after SYNC?** Normal. SYNC moved the on-screen tempo. Move the fader until it meets the screen value, then it takes over. This avoids a jump in the music. GAIN works the same way.
- **Protect your ears.** Start with PHONES low, take breaks.
- **Settings** (*Preferences > Controllers > DJ_DIY*): touch on/off, nudge strength, tempo direction, encoder direction, brightness, deck protection.

## Before you play in public

1. Laptop on mains power, sleep off, Windows updates paused, Wi-Fi off if you do not need it.
2. Table directly on the laptop, not through another hub.
3. Tracks analysed in Mixxx beforehand.
4. Play 2 hours at home with this exact set-up. In *Preferences > Sound Hardware* the *buffer underflow count* must stay at 0. If it grows, use a larger buffer.
5. Keep a spare USB cable and a phone with a playlist.

If the USB cable comes out: plug it back. The table recovers by itself, Mixxx may need *Preferences > Sound Hardware > Query Devices*, then *Apply*, and the controller enabled again.
