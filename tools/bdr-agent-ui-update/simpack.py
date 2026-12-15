"""Unpack / repack Andy's BDR Agent sim pages (demos/bdr-agent*/index.html).

The page is one HTML shell with inline <script> blocks. Four are JSON data:
  sim-snaps   {id: base64(gzip(html))}  captured app screens
  sim-images  [data-uri, ...]           images referenced by data-si
  sim-drafts  {account: base64(gzip(json))}
  sim-outlook base64(gzip(html))        the Outlook alert email
The rest are plain JS (the last big one is the sim runtime).
"""
import base64, gzip, json, re

SCRIPT_RE = re.compile(r'<script([^>]*)>(.*?)</script>', re.S)


def gz(s: str) -> str:
    return base64.b64encode(gzip.compress(s.encode('utf-8'), mtime=0)).decode('ascii')


def ungz(b: str) -> str:
    return gzip.decompress(base64.b64decode(b)).decode('utf-8')


class Page:
    def __init__(self, path):
        self.src = open(path, encoding='utf-8').read()
        self.blocks = []  # (attrs, body)
        for m in SCRIPT_RE.finditer(self.src):
            self.blocks.append([m.group(1), m.group(2)])
        self.shell = SCRIPT_RE.sub(lambda m: '<script%s>\x00</script>' % m.group(1), self.src)
        ids = {}
        for i, (a, b) in enumerate(self.blocks):
            m = re.search(r'id="([^"]+)"', a)
            ids[m.group(1) if m else 'js%d' % i] = i
        self.ids = ids
        self.snaps = {k: ungz(v) for k, v in json.loads(self._get('sim-snaps')).items()}
        self.drafts = {k: json.loads(ungz(v)) for k, v in json.loads(self._get('sim-drafts')).items()}
        self.outlook = ungz(json.loads(self._get('sim-outlook')))
        self.images = json.loads(self._get('sim-images'))
        # the runtime is the largest plain script
        plain = [k for k in ids if k.startswith('js')]
        self.runtime_key = max(plain, key=lambda k: len(self._get(k)))
        self.runtime = self._get(self.runtime_key)

    def _get(self, k):
        return self.blocks[self.ids[k]][1]

    def _set(self, k, v):
        self.blocks[self.ids[k]][1] = v

    def save(self, path):
        self._set('sim-snaps', json.dumps({k: gz(v) for k, v in self.snaps.items()}, separators=(',', ':')))
        self._set('sim-drafts', json.dumps({k: gz(json.dumps(v, ensure_ascii=False, separators=(',', ':'))) for k, v in self.drafts.items()}, separators=(',', ':')))
        self._set('sim-outlook', json.dumps(gz(self.outlook)))
        self._set('sim-images', json.dumps(self.images, separators=(',', ':')))
        self._set(self.runtime_key, self.runtime)
        parts = self.shell.split('\x00')
        assert len(parts) == len(self.blocks) + 1
        out = parts[0] + ''.join(b[1] + parts[i + 1] for i, b in enumerate(self.blocks))
        open(path, 'w', encoding='utf-8').write(out)
        return out


def sub1(s, old, new, label='', count=1):
    """Replace old with new, asserting it occurs exactly `count` times (0 = at least once, replace all)."""
    n = s.count(old)
    if count and n != count:
        raise AssertionError(f'{label}: expected {count} match(es), found {n}: {old[:120]!r}')
    if not count and n == 0:
        raise AssertionError(f'{label}: no match: {old[:120]!r}')
    return s.replace(old, new)


def rsub1(s, pat, new, label='', count=1, flags=re.S):
    r = re.compile(pat, flags)
    n = len(r.findall(s))
    if count and n != count:
        raise AssertionError(f'{label}: expected {count} regex match(es), found {n}: {pat[:120]!r}')
    if not count and n == 0:
        raise AssertionError(f'{label}: no regex match: {pat[:120]!r}')
    return r.sub(new, s)
