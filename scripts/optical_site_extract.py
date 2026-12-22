"""Extract disjoint ACS tiles from the same hash-checked archive, no model fitting."""
import optical_acs as acs
from optical_acs import np, D, maximum_filter, minimum_filter, Path

if __name__ == '__main__':
    acs.SELECTION = slice(3,210,7)
    tiles = range(210)[acs.SELECTION]
    assert set(tiles).isdisjoint(set(range(0,210,21))|set(range(1,210,7)))
    dest = Path('data/acs/site_transfer')
    dest.mkdir(exist_ok=True)
    for field,kind,j,images,cr,bad in acs.load():
        parts = []
        for tile,im,label,exclude in zip(tiles,images,cr,bad,strict=True):
            sky = np.nanmedian(im)
            ok = np.isfinite(im) & ~exclude & (im<70000.)
            peaks = (im==maximum_filter(im,3)) & (im>sky+5*np.sqrt(abs(sky)+25))
            y,x = np.where(peaks & minimum_filter(ok,5,mode='constant',cval=0))
            parts.append(np.column_stack([np.full(len(x),tile),y,x,label[y,x],im[y,x]]
                         + [im[y+dy,x+dx] for dy,dx in D]))
        data = np.vstack(parts)
        np.save(dest/f'{field}_{j}.npy',data)
        print(field,j,len(data),flush=True)
