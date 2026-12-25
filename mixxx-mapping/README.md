# Mixxx mapping

Copy `DJ_DIY.midi.xml` and `DJ_DIY-scripts.js` to the Mixxx user mapping folder. Installation and use: [user guide](../docs/user-guide.md).

Test after a change: `node test/test_mapping.js`.

All bindings are in the script, so they do not appear in the Mixxx mapping table. To change what a key does, edit `bindKeys()`, `onPad()` or `initMixer()`.
