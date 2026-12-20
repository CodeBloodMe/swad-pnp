from optical_m45 import *
config=OUT/'optical_m45_orientation.json'
checks=json.loads(config.read_text())
ref=np.minimum.reduce([read(i) for i in IDS[:6]])
keep=ref>=10000
keep[:16]=keep[-16:]=False
keep[:,:16]=keep[:,-16:]=False
for info in checks:
    a=np.load(P/(info['name'].replace('/','_').replace('.fits','.npy')))
    assert np.all(a<=limit(a))
    white=a==limit(a)
    info.update(stable_top=int(white[keep&(ref==limit(ref))].sum()),top_sensor=int(white.sum()))
    print(info['name'],info['stable_top'],info['top_sensor'])
config.write_text(json.dumps(checks,indent=2))
