"""Read verified compressed ranges in order. Store peak tables, never unpack paths."""
from optical_kwon_fetch import folder, N, json, hashlib, Path
from optical_site import D, np, save
from scipy.ndimage import maximum_filter, minimum_filter
from collections import defaultdict
import io, gzip, re, tarfile, sys

prefix = '--prefix' in sys.argv

bands = ('f435w', 'f814w')
selected = set(range(3, 210, 7))
dest = folder / 'peaks'


class Chunks(io.RawIOBase):
    def __init__(self):
        super().__init__()
        name = 'prefix' if prefix else 'manifest'
        rows = json.loads(Path(f'phase4_final/optical_kwon_{name}.json').read_text())
        self.rows = iter(rows)
        self.offset = 0
        self.stream = io.BytesIO()

    def readable(self):
        return True

    def readinto(self, b):
        k = self.stream.readinto(b)
        if k:
            return k
        row = next(self.rows, None)
        if row is None:
            assert self.offset == N
            return 0
        self.stream.close()
        raw = (folder / row['file']).read_bytes()
        assert self.offset == row['first'] and hashlib.sha256(raw).hexdigest() == row['sha256']
        self.offset += len(raw)
        assert self.offset == row['last'] + 1
        self.stream = io.BytesIO(raw)
        return self.stream.readinto(b)


def peaks(buf, tile):
    a = np.load(io.BytesIO(buf), allow_pickle=False)
    assert a.shape == (3, 256, 256)
    im, label, exclude = a
    assert ((label == 0) | (label == 1)).all()
    sky = np.nanmedian(im)
    ok = np.isfinite(im) & (exclude == 0) & (im < 70000.)
    peak = (im == maximum_filter(im, 3)) & (im > sky + 5*np.sqrt(abs(sky)+25))
    y, x = np.where(peak & minimum_filter(ok, 5, mode='constant', cval=0))
    return np.column_stack([np.full(len(x), tile), y, x, label[y,x], im[y,x]]
                           + [im[y+dy,x+dx] for dy,dx in D])


def run():
    dest.mkdir(exist_ok=True)
    seen, take = defaultdict(set), defaultdict(dict)
    with io.BufferedReader(Chunks(), 2**20) as stream, gzip.GzipFile(fileobj=stream) as gz:
        with tarfile.open(mode='r|', fileobj=gz, bufsize=2**20) as archive:
            for entry in archive:
                path = entry.name.split('/')
                if prefix and path[:4] == ['npy_test','f814w','10092','1']:
                    break
                if not entry.isfile() or len(path) < 2 or path[1] not in bands:
                    continue
                if path[-1] == 'sky.npy' or path[-1].startswith('.'):
                    continue
                m = re.fullmatch(r'npy_test/(f435w|f814w)/(\d+)/([\w-]+)/(\d+)_(\d+)\.npy', entry.name)
                if m is None:
                    raise ValueError(entry.name)
                key = '_'.join(m.groups()[:4])
                tile = int(m[5])
                if key not in seen:
                    print(key, flush=True)
                assert tile not in seen[key]
                seen[key].add(tile)
                if tile in selected:
                    assert entry.size <= 3*256*256*8 + 4096
                    take[key][tile] = peaks(archive.extractfile(entry).read(), tile)
        # Force the gzip reader to check the trailer and consume the final range.
        if not prefix:
            while gz.read(2**20):
                pass
            assert stream.raw.offset == N
        else:
            assert path[:4] == ['npy_test','f814w','10092','1']
            assert stream.raw.offset==19*2**26
            print('archive tile IDs',set((len(t),min(t),max(t)) for t in seen.values()),flush=True)
            for t in seen.values():
                assert len(t)==210 and selected<=t, sorted(t)
    rows = []
    assert set(k.split('_')[0] for k in seen) == set(bands)
    for key in sorted(seen):
        cut = take[key]
        data = np.vstack([cut[i] for i in sorted(cut)]) if cut else np.empty((0,29))
        np.save(dest / (key+'.npy'), data)
        rows.append(dict(frame=key, available=len(seen[key]), first=min(seen[key]), last=max(seen[key]), used=len(cut),
                         missing=' '.join(map(str, sorted(selected - set(cut)))),
                         peaks=len(data), marked=int(data[:,3].sum())))
    save('kwon_samples', rows)
    print(len(rows), sum(t['used'] for t in rows), sum(t['peaks'] for t in rows))


if __name__ == '__main__':
    run()
