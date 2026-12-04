"""General MIDI drum sounds from the Windows GM sound bank (gm.dls, DLS level 1).

gm.dls is the sample set the Microsoft GS Wavetable Synth plays (Roland GS). It is read from
the local Windows installation at run time - it is not part of this project or the exe.

drum_sounds(notes) renders each note of the GM Standard kit (drum instrument, program 0) the
way that synth plays a note-on without note-off: the region's wave at the key's pitch
(unity note + fine tune), the region attenuation, looped waves repeated under the EG1 decay
(dB-linear to silence over the decay time), one-shot waves played to the end.
"""
import math
import os
import struct

GM_DLS = os.path.join(os.environ.get('SystemRoot', r'C:\Windows'), 'System32', 'drivers', 'gm.dls')
RATE = 22050
EG_ATTACK, EG_DECAY, EG_SUSTAIN = 0x0206, 0x0207, 0x020A
MAX_SECONDS = 4.0
FLOOR_DB = -60.0                  # stop rendering a decaying loop at -60 dB


def _chunks(d, off, end):
    while off + 8 <= end:
        cid, size = d[off:off + 4], struct.unpack_from('<I', d, off + 4)[0]
        yield cid + (d[off + 8:off + 12] if cid in (b'LIST', b'RIFF') else b''), off + 8, size
        off += 8 + size + (size & 1)


def _sub(d, off, size):
    """Chunks inside a LIST body (after its 4-byte type)."""
    return {cid: (o, s) for cid, o, s in _chunks(d, off + 4, off + size)}


def _wsmp(d, off):
    cb, unity, fine, atten, _, nloops = struct.unpack_from('<IHhiII', d, off)
    loop = struct.unpack_from('<IIII', d, off + cb)[2:] if nloops else None
    return unity, fine, atten / 655360.0, loop          # attenuation in dB (relative gain units)


def _art(d, off, size):
    eg = {}
    for cid, o, _ in _chunks(d, off + 4, off + size):
        if cid != b'art1':
            continue
        cb, n = struct.unpack_from('<II', d, o)
        for i in range(n):
            src, _, dst, _, scale = struct.unpack_from('<HHHHi', d, o + cb + 12 * i)
            if src == 0 and dst in (EG_ATTACK, EG_DECAY, EG_SUSTAIN):
                eg[dst] = scale
    decay = eg.get(EG_DECAY)
    decay_s = 2 ** (decay / 65536 / 1200) if decay not in (None, -0x80000000) else None
    sustain = eg.get(EG_SUSTAIN, 1000 * 65536) / 65536 / 1000      # 0..1
    return decay_s, sustain


def drum_sounds(notes, path=GM_DLS, program=0):
    """-> list of float sample lists (-1..1, RATE Hz), one per note. Raises OSError if the bank
    or a note is missing."""
    with open(path, 'rb') as f:
        d = f.read()
    if d[:4] != b'RIFF' or d[8:12] != b'DLS ':
        raise OSError(f'{path} is not a DLS file')
    top = {cid: (o, s) for cid, o, s in _chunks(d, 12, len(d))}
    po = top[b'ptbl'][0]
    cb, ncues = struct.unpack_from('<II', d, po)
    cues = struct.unpack_from('<%dI' % ncues, d, po + cb)
    wvpl = top[b'LISTwvpl'][0] + 4

    regions = {}
    lo, ls = top[b'LISTlins']
    for cid, io, isz in _chunks(d, lo + 4, lo + ls):
        ins = _sub(d, io, isz)
        _, bank, prog = struct.unpack_from('<III', d, ins[b'insh'][0])
        if not bank & 0x80000000 or prog != program:
            continue
        ro, rs = ins[b'LISTlrgn']
        for _, co, cs in _chunks(d, ro + 4, ro + rs):
            r = _sub(d, co, cs)
            klo, khi = struct.unpack_from('<HH', d, r[b'rgnh'][0])
            for key in range(klo, khi + 1):
                regions[key] = r
        break

    out = []
    for key in notes:
        r = regions.get(key)
        if r is None:
            raise OSError(f'gm.dls: no drum region for note {key}')
        table = struct.unpack_from('<HHII', d, r[b'wlnk'][0])[3]
        wo = wvpl + cues[table]
        w = _sub(d, wo + 8, struct.unpack_from('<I', d, wo + 4)[0])
        tag, ch, rate, _, _, bits = struct.unpack_from('<HHIIHH', d, w[b'fmt '][0])
        if (tag, ch, bits) != (1, 1, 16):
            raise OSError(f'gm.dls: note {key}: unsupported wave format')
        do, ds = w[b'data']
        pcm = struct.unpack_from('<%dh' % (ds // 2), d, do)
        unity, fine, atten, loop = _wsmp(d, (r.get(b'wsmp') or w[b'wsmp'])[0])
        decay_s, sustain = _art(d, *r[b'LISTlart']) if b'LISTlart' in r else (None, 1.0)
        step = rate / RATE * 2 ** ((key - unity) / 12 + fine / 1200)
        gain = 10 ** (atten / 20) / 32768
        if loop and decay_s:                             # looped: decay to the sustain level
            length = min(MAX_SECONDS, decay_s * -FLOOR_DB / 96)
        elif loop:
            length = 1.0
        else:
            length = min(MAX_SECONDS, len(pcm) / rate / step)
        samples, pos = [], 0.0
        for i in range(int(length * RATE)):
            if loop and pos >= loop[0] + loop[1]:
                pos -= loop[1]
            ip = int(pos)
            if ip + 1 >= len(pcm):
                break
            s = pcm[ip] + (pcm[ip + 1] - pcm[ip]) * (pos - ip)
            if decay_s and (loop or sustain < 1):
                db = max(-96.0, -96.0 * (i / RATE) / decay_s)
                if sustain > 0:
                    db = max(db, 20 * math.log10(sustain))
                s *= 10 ** (db / 20)
            samples.append(s * gain)
            pos += step
        out.append(samples)
    return out
