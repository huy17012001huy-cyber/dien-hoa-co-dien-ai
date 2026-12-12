import struct, zlib, numpy as np, sys, json
class N:
    __slots__=('name','props','kids')
    def __init__(s,n):s.name=n;s.props=[];s.kids=[]
def parse(path):
    d=open(path,'rb').read()
    assert d[:20]==b'Kaydara FBX Binary  ', d[:30]
    ver=struct.unpack_from('<I',d,23)[0]; big=ver>=7500
    def rn(o):
        if big: end,np_,pl=struct.unpack_from('<QQQ',d,o);o+=24
        else: end,np_,pl=struct.unpack_from('<III',d,o);o+=12
        nl=d[o];o+=1
        if end==0: return None,o
        n=N(d[o:o+nl].decode('latin1'));o+=nl
        for _ in range(np_):
            t=chr(d[o]);o+=1
            if t=='Y':v=struct.unpack_from('<h',d,o)[0];o+=2
            elif t=='C':v=d[o];o+=1
            elif t=='I':v=struct.unpack_from('<i',d,o)[0];o+=4
            elif t=='F':v=struct.unpack_from('<f',d,o)[0];o+=4
            elif t=='D':v=struct.unpack_from('<d',d,o)[0];o+=8
            elif t=='L':v=struct.unpack_from('<q',d,o)[0];o+=8
            elif t in 'fdlib':
                al,enc,cl=struct.unpack_from('<III',d,o);o+=12
                raw=d[o:o+cl];o+=cl
                if enc:raw=zlib.decompress(raw)
                v=np.frombuffer(raw,{'f':'<f4','d':'<f8','l':'<i8','i':'<i4','b':'u1'}[t])
            elif t=='S':
                l=struct.unpack_from('<I',d,o)[0];o+=4;v=d[o:o+l].decode('utf8','replace');o+=l
            elif t=='R':
                l=struct.unpack_from('<I',d,o)[0];o+=4;v=d[o:o+l];o+=l
            else: raise Exception('type '+t)
            n.props.append(v)
        while o<end:
            k,o=rn(o)
            if k is None:break
            n.kids.append(k)
        return n,end
    o=27;roots=[]
    while o<len(d)-120:
        n,o=rn(o)
        if n is None:break
        roots.append(n)
    return ver,roots
def find(n,name):return [k for k in n.kids if k.name==name]
if __name__=='__main__':
    for _s in (sys.stdout, sys.stderr):   # ✓, ✗, Vietnamese and paths on any console code page, piped or not
        getattr(_s, 'reconfigure', lambda **k: None)(encoding='utf-8', errors='replace')
    for p in sys.argv[1:]:
        ver,roots=parse(p);r={x.name:x for x in roots}
        print('==',p.split('/')[-1],'FBX',ver)
        ob=r['Objects']
        from collections import Counter
        print(Counter(k.name for k in ob.kids))
        gs=[k for k in ob.kids if k.name=='Geometry']
        nv=0;nt=0;mn=np.full(3,1e30);mx=np.full(3,-1e30)
        for g in gs:
            v=find(g,'Vertices')[0].props[0].reshape(-1,3);pi=find(g,'PolygonVertexIndex')[0].props[0]
            nv+=len(v);nt+=int((pi<0).sum());mn=np.minimum(mn,v.min(0));mx=np.maximum(mx,v.max(0))
        print('geoms',len(gs),'verts',nv,'polys',nt,'bbox min',mn,'max',mx)
        gs0=r.get('GlobalSettings')
        if gs0:
            for p70 in find(gs0,'Properties70'):
                for q in p70.kids:
                    if q.props and q.props[0] in('UpAxis','UnitScaleFactor','CoordAxis','FrontAxis'):print(q.props[0],q.props[4])
        ms=[k for k in ob.kids if k.name=='Model'][:12]
        for m in ms:print(' model',m.props[1],m.props[2])
