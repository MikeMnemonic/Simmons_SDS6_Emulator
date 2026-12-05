"""Build the single-file Windows distribution: dist/SDS6_Emulator.exe.

  .venv\Scripts\python build_exe.py            windowed exe (no console)
  .venv\Scripts\python build_exe.py --console  exe with a console (log output, --terminal)

The exe bundles Python, py65, websockets and Tk, but no firmware: it runs the ROMs placed next to
it (e.g. E52_midi.bin + F54_midi.bin) and asks which set when there are several (rom_sets.py).
Command line options work as for SDS6_Emulator.py.
Installs PyInstaller into the current environment if it is missing.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    console = '--console' in sys.argv[1:]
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
        os.path.join(HERE, 'SDS6_Emulator.py'),
    ]
    subprocess.check_call(args, cwd=HERE)
    exe = os.path.join(HERE, 'dist', 'SDS6_Emulator.exe')

    from PyInstaller.archive.readers import CArchiveReader   # make sure no firmware got in
    roms = [name for name in CArchiveReader(exe).toc if name.lower().endswith('.bin')]
    if roms:
        sys.exit(f'{exe} contains .bin files: {roms}')
    print(f'\n{exe}  ({os.path.getsize(exe) / 1e6:.1f} MB, no firmware inside)')
    print('Put the ROMs next to it, e.g. E52_midi.bin + F54_midi.bin.')


if __name__ == '__main__':
    main()
