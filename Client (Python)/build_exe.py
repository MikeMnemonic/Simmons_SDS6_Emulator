"""Build the single-file Windows distribution: dist/SDS6_Emulator.exe.

  .venv\Scripts\python build_exe.py            windowed exe (no console)
  .venv\Scripts\python build_exe.py --console  exe with a console (log output, --terminal)

The exe bundles Python, py65, websockets, Tk and the MIDIEXT ROMs (E52_midi.bin / F54_midi.bin,
the extended MIDI build: note-on per hit, SDS9 / General MIDI note maps, SysEx dump/load).
Double-click it to run that firmware; command line options work as for SDS6_Emulator.py.
Installs PyInstaller into the current environment if it is missing.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROMS = ('E52_midi.bin', 'F54_midi.bin')


def main():
    console = '--console' in sys.argv[1:]
    for rom in ROMS:
        path = os.path.join(HERE, rom)
        if not os.path.isfile(path) or os.path.getsize(path) != 0x1000:
            sys.exit(f'{rom} missing or not 4 KB - copy build/E52_mod.bin / F54_mod.bin from E52_F44')
    try:
        import PyInstaller  # noqa: F401
    except ImportError:
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', 'pyinstaller'])
    args = [
        sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--onefile',
        '--name', 'SDS6_Emulator',
        '--console' if console else '--windowed',
        '--distpath', os.path.join(HERE, 'dist'),
        '--workpath', os.path.join(HERE, 'build'),
        '--specpath', os.path.join(HERE, 'build'),
        '--hidden-import', 'websockets.sync.server',
        '--hidden-import', 'websockets.sync.client',
    ]
    for rom in ROMS:
        args += ['--add-data', f'{os.path.join(HERE, rom)}{os.pathsep}.']
    args.append(os.path.join(HERE, 'SDS6_Emulator.py'))
    subprocess.check_call(args, cwd=HERE)
    exe = os.path.join(HERE, 'dist', 'SDS6_Emulator.exe')
    print(f'\n{exe}  ({os.path.getsize(exe) / 1e6:.1f} MB)')


if __name__ == '__main__':
    main()
