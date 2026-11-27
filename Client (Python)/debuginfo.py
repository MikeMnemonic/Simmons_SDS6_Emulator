"""cc65 debug info (.dbg from ld65 --dbgfile, sources assembled with ca65 -g).

Maps source lines to addresses (for source line breakpoints) and addresses back to
source lines (for the stack trace). Source files are matched by file name only, so a
remote debug client may keep its copy of the source in a different directory.
"""
import os
import re

_FIELD = re.compile(r'(\w+)=("(?:[^"\\]|\\.)*"|[^,]*)')


def _fields(text):
    return {k: v[1:-1] if v.startswith('"') else v for k, v in _FIELD.findall(text)}


def _key(path):
    return os.path.basename(path.replace('\\', '/')).lower()


class DebugInfo:
    def __init__(self, text):
        files, segs, spans, lines = {}, {}, {}, []
        for raw in text.splitlines():
            kind, _, rest = raw.partition('\t')
            f = _fields(rest)
            if kind == 'file':
                files[f['id']] = f['name']
            elif kind == 'seg':
                segs[f['id']] = int(f['start'], 0)
            elif kind == 'span':
                spans[f['id']] = (f['seg'], int(f['start'], 0), int(f['size'], 0))
            elif kind == 'line' and 'span' in f and f.get('type', '0') in ('0', '1'):
                lines.append((f['file'], int(f['line']), f['span'].split('+')))
        self.files = {fid: name for fid, name in files.items()}
        self.line_addr = {}          # (file key, line) -> address of the first byte
        self.addr_line = {}          # address -> (file path, line)  (instruction starts)
        for fid, line, span_ids in lines:
            addrs = []
            for sid in span_ids:
                seg, start, size = spans[sid]
                if size:
                    addrs.append(segs[seg] + start)
            if not addrs:
                continue
            addr = min(addrs)
            key = (_key(files[fid]), line)
            if key not in self.line_addr or addr < self.line_addr[key]:
                self.line_addr[key] = addr
            self.addr_line.setdefault(addr, (files[fid], line))
        self._lines_by_file = {}
        for (fkey, line) in self.line_addr:
            self._lines_by_file.setdefault(fkey, []).append(line)
        for v in self._lines_by_file.values():
            v.sort()

    @classmethod
    def load(cls, path):
        with open(path, encoding='utf-8', errors='replace') as f:
            return cls(f.read())

    def resolve(self, source_path, line, search=50):
        """Source line -> (actual line, address). A line without code moves to the next
        line that has code (within `search` lines), as debuggers usually do. None if none."""
        lines = self._lines_by_file.get(_key(source_path), [])
        for ln in lines:
            if line <= ln <= line + search:
                return ln, self.line_addr[(_key(source_path), ln)]
        return None

    def source_of(self, address):
        """Address -> (source path, line) when an instruction starts there, else None."""
        return self.addr_line.get(address)
