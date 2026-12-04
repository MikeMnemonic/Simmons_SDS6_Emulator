"""Make the SDS6 voices audible: each hit on sample/hold 0-7 plays a drum on a MIDI device.

The firmware triggers a voice by sampling its hit level into S/H line 0-7 (PanelIO.on_voice
reports the level when the sampling window ends; level 0 = no hit). This works with any
firmware - E44/F44 has no MIDI output at all. Notes go to channel 10 (the GM drum kit),
velocity = level / 2 (as the MIDIEXT build), note-on only.
"""

# SDS6 voice 1-8 -> General MIDI drum note (the MIDIEXT General MIDI map)
GM_NOTES = (36, 38, 37, 50, 47, 43, 42, 46)   # bass, snare, rim shot, hi / med / low tom,
                                              # closed hi-hat, hi-hat open


class VoiceOut:
    def __init__(self, midi_out, notes=GM_NOTES, channel=9):
        self.out = midi_out
        self.notes = notes
        self.status = 0x90 | channel
        self.listeners = []                   # callables(voice 1-8, velocity), e.g. a console log

    def __call__(self, line, level):
        if line >= 8 or not level:
            return
        velocity = max(1, min(127, level // 2))
        self.out.send([self.status, self.notes[line], velocity])
        for listener in self.listeners:
            listener(line + 1, velocity)
