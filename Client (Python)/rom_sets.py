"""Find the SDS6 firmware next to the exe, and ask which one to run when there are several.

A set is either
  - a 4 KB pair  E<nn><suffix>.bin (U20, $E000) + F<nn><suffix>.bin (U21, $F000),
    e.g. E52.bin + F54.bin, E44.bin + F44.bin, E52_midi.bin + F54_midi.bin, or
  - one 8 KB image of $E000-$FFFF (e.g. E52F54.bin).
The F half (or the image) must hold a reset vector inside $E000-$FFFF, so other .bin files
(the battery RAM sds6_ram*.bin, data images) are not offered.
"""
import os
import re

PAIR = re.compile(r'^([EF])(\d+)(.*)\.bin$', re.IGNORECASE)
DESCRIPTIONS = {          # (E, F, suffix) or suffix -> what it is
    ('52', '54', ''): 'factory firmware, MIDI version',
    ('44', '44', ''): 'factory firmware, pre-MIDI (tap inputs, no MIDI)',
    '_midi': 'MIDIEXT build: note-on per hit, SysEx dump/load',
    '_cart': 'cartridge build',
    '_auto': 'AUTO build: MIDIEXT, 6850 found in the cartridge slot, the Rev2 expansion or none',
    '_tapq': 'TAPQ build: taps recorded to the nearest step, set not toggle',
}


def _vector_ok(data):
    vector = data[-4] | data[-3] << 8          # reset vector $FFFC/$FFFD (ROM ends at $FFFF)
    return 0xE000 <= vector <= 0xFFFF


def _read(path):
    try:
        with open(path, 'rb') as f:
            return f.read(0x2001)
    except OSError:
        return b''


def find_rom_sets(folder):
    """Return [(label, [path] or [e_path, f_path])], the MIDIEXT set first if there is one."""
    try:
        names = sorted(os.listdir(folder), key=str.lower)
    except OSError:
        return []
    halves = {'E': {}, 'F': {}}                 # side -> {suffix: [(number, name)]}
    images = []
    for name in names:
        if not name.lower().endswith('.bin') or name.lower().startswith('sds6_ram'):
            continue
        data = _read(os.path.join(folder, name))
        m = PAIR.match(name)
        if m and len(data) == 0x1000:
            side, number, suffix = m.group(1).upper(), m.group(2), m.group(3)
            if side == 'E' or _vector_ok(data):
                halves[side].setdefault(suffix.lower(), []).append((number, name))
        elif len(data) == 0x2000 and _vector_ok(data):
            images.append(name)

    sets = []
    for suffix, e_list in halves['E'].items():
        f_list = halves['F'].get(suffix, [])
        for e_num, e_name in e_list:
            for f_num, f_name in f_list:
                # halves of one firmware are numbered as the factory did: E44/F44, E52/F54
                # (E52 + F44 would be two different firmwares)
                if int(f_num) - int(e_num) in (0, 2):
                    what = DESCRIPTIONS.get((e_num, f_num, suffix)) or DESCRIPTIONS.get(suffix, '')
                    label = f'{e_name} + {f_name}' + (f'   ({what})' if what else '')
                    sets.append((label, [os.path.join(folder, e_name), os.path.join(folder, f_name)]))
    for name in images:
        sets.append((f'{name}   (8 KB image $E000-$FFFF)', [os.path.join(folder, name)]))
    sets.sort(key=lambda s: (not os.path.basename(s[1][0]).lower().endswith('_midi.bin'), s[0].lower()))
    return sets


def unpaired_halves(folder):
    """ROM halves found in the folder that are not part of any set (for the error message)."""
    used = {os.path.basename(p).lower() for _, paths in find_rom_sets(folder) for p in paths}
    try:
        names = sorted(os.listdir(folder), key=str.lower)
    except OSError:
        return []
    return [n for n in names if PAIR.match(n) and n.lower() not in used
            and os.path.getsize(os.path.join(folder, n)) == 0x1000]


def choose_rom_set(folder, title='SDS6 Emulator'):
    """The paths of the set to run, or None (nothing found, or the user cancelled).
    One set: no question. Several: a dialog lists them."""
    import tkinter as tk
    from tkinter import messagebox

    sets = find_rom_sets(folder)
    if len(sets) == 1:
        return sets[0][1]
    if not sets:
        root = tk.Tk()
        root.withdraw()
        loose = unpaired_halves(folder)
        found = (f'Found only halves that do not belong together: {", ".join(loose)}\n'
                 '(the pairs are E44 + F44 and E52 + F54, with the same suffix).\n\n') if loose else ''
        messagebox.showerror(
            title,
            f'No SDS6 firmware found in\n{folder}\n\n{found}'
            'Put the EPROM images next to the exe:\n'
            '  a pair, e.g. E52_midi.bin + F54_midi.bin (U20 $E000 + U21 $F000, 4 KB each),\n'
            '  or one 8 KB image of $E000-$FFFF.\n\n'
            'Or give them on the command line:  SDS6_Emulator.exe E52.bin F54.bin',
            parent=root)
        root.destroy()
        return None

    chosen = []
    root = tk.Tk()
    root.title(f'{title} - choose firmware')
    root.resizable(False, False)
    tk.Label(root, text='Several firmware sets were found next to the exe.\nWhich one should run?',
             justify='left', padx=12, pady=8).pack(anchor='w')
    listbox = tk.Listbox(root, width=max(len(label) for label, _ in sets) + 4, height=len(sets),
                         activestyle='dotbox', exportselection=False, font=('Consolas', 10))
    for label, _ in sets:
        listbox.insert('end', label)
    listbox.selection_set(0)
    listbox.activate(0)
    listbox.pack(padx=12, fill='x')

    def run(event=None):
        selection = listbox.curselection()
        if selection:
            chosen.append(sets[selection[0]][1])
            root.destroy()

    buttons = tk.Frame(root, pady=10)
    buttons.pack()
    tk.Button(buttons, text='Run', width=10, default='active', command=run).pack(side='left', padx=6)
    tk.Button(buttons, text='Cancel', width=10, command=root.destroy).pack(side='left', padx=6)
    listbox.bind('<Double-Button-1>', run)
    root.bind('<Return>', run)
    root.bind('<Escape>', lambda event: root.destroy())
    listbox.focus_set()
    root.mainloop()
    return chosen[0] if chosen else None
