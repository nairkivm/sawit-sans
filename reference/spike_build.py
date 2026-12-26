"""Prototipe mekanisme bakom-sans. Contoh, bukan kode produksi.

Pakai: python3 spike_build.py JUMLAH_FRASA KELUARAN.ttf [Inter-Regular.otf]
Frasa di atas empat pertama dibuat acak, hanya untuk mengukur ukuran font.
Belum ada: kerning, cadangan monokrom, WOFF2.
"""
import sys,random,itertools,os
from fontTools.ttLib import TTFont,newTable
from fontTools import subset
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.colorLib.builder import buildCOLR,buildCPAL
N=int(sys.argv[1]);out=sys.argv[2]
SRC=sys.argv[3] if len(sys.argv)>3 else '/usr/share/fonts/opentype/inter/Inter-Regular.otf'
f=TTFont(SRC)
o=subset.Options();o.layout_features=['kern'];o.name_IDs=['*'];o.notdef_outline=True;o.glyph_names=True
s=subset.Subsetter(o);s.populate(unicodes=list(range(32,127))+[0xA0,0x2013,0x2014,0x2018,0x2019,0x201C,0x201D,0x2026]);s.subset(f)
gs=f.getGlyphSet();cm=f.getBestCmap();order=f.getGlyphOrder();g={}
for n in order:
    p=TTGlyphPen(None);gs[n].draw(Cu2QuPen(p,1.5,reverse_direction=True));g[n]=p.glyph()
hm=dict(f['hmtx'].metrics);upm=f['head'].unitsPerEm
base=[cm[c] for c in sorted(cm)]
let={c:[cm[ord(c)],cm[ord(c.upper())]] for c in 'abcdefghijklmnopqrstuvwxyz'}
body=[n for l in let.values() for n in l]+[cm[32],cm[44],cm[45]]+[cm[c] for c in range(48,58)]
body=list(dict.fromkeys(body))
layers={}
def wave(w):
    p=TTGlyphPen(None);y=-int(upm*.13);a=int(upm*.03);t=int(upm*.035);k=max(2,2*round(w/(upm*.16)));k=k if k%2==0 else k+1
    pts=[(round(w*i/k), y+(a if i%2 else -a)) for i in range(k+1)]
    p.moveTo(pts[0]);[p.lineTo(q) for q in pts[1:]];[p.lineTo((x,yy+t)) for x,yy in reversed(pts)];p.closePath();return p.glyph()
waves={}
for n in body:
    w=hm[n][0]
    if w not in waves:
        waves[w]=f'wave{w}';g[waves[w]]=wave(w);hm[waves[w]]=(w,0)
    for suf in('.gov','.flag'):
        p=TTGlyphPen({x:None for x in g})
        if n!='space':p.addComponent(n,(1,0,0,1,0,0))
        g[n+suf]=p.glyph();hm[n+suf]=hm[n]
    layers[n+'.flag']=([(n,0xFFFF)] if n!='space' else [])+[(waves[w],0)]
neworder=list(g)
for t in('CFF ','VORG','GSUB'):
    if t in f:del f[t]
f.setGlyphOrder(neworder)
f['glyf']=gl=newTable('glyf');gl.glyphOrder=neworder;gl.glyphs=g;f['loca']=newTable('loca')
for n in neworder: g[n].recalcBounds(gl)
f['hmtx'].metrics={n:(hm[n][0],getattr(g[n],'xMin',0) or 0) for n in neworder}
f['maxp'].tableVersion=0x00010000
for k in 'maxZones maxTwilightPoints maxStorage maxFunctionDefs maxInstructionDefs maxStackElements maxSizeOfInstructions maxComponentElements maxPoints maxContours maxCompositePoints maxCompositeContours maxComponentDepth'.split():setattr(f['maxp'],k,1 if k=='maxZones' else 0)
f['post'].formatType=3.0;f.sfntVersion='\0\1\0\0'
f['COLR']=buildCOLR(layers,version=0);f['CPAL']=buildCPAL([[(0.9,.1,.1,1)]])
clear=['cuma pencitraan','janji palsu','omong doang','pajak naik terus']
general=['tidak becus','lambat','gagal total']
trig=['pemerintah','menteri','dpr']
excl=['tidak lambat']
random.seed(1);syl=[a+b for a in 'bcdghjklmnprst' for b in 'aiueo']
while len(clear)<N: clear.append(' '.join(''.join(random.choices(syl,k=random.randint(2,4))) for _ in range(random.randint(2,3))))
C=lambda c:'@S' if c==' ' else '@L_'+c
fea=['languagesystem DFLT dflt;languagesystem latn dflt;']
for c,l in let.items():fea.append(f'@L_{c}=[{" ".join(l+[x+".gov" for x in l])}];')
fea.append('@S=[space space.gov];')
al=[x for l in let.values() for x in l]
fea.append('@LET=[%s];'%' '.join(al+[x+'.gov' for x in al]))
fea+=['@B=[%s];'%' '.join(body),'@G=[%s];'%' '.join(x+'.gov' for x in body),'@BG=[@B @G];','@F=[%s];'%' '.join([x+'.flag' for x in body]*2)]
fea.append('lookup TOGOV {sub @B by @G;} TOGOV;lookup FLAG {sub @BG by @F;} FLAG;')
fea.append('lookup TRIG {ignore sub @LET @LET\';')
for t in trig:fea.append('sub '+' '.join(C(c)+"'" for c in t)+' lookup TOGOV;')
fea.append("} TRIG;lookup PROP {sub @G @B' lookup TOGOV;} PROP;")
fea.append("lookup PHR {ignore sub @LET @LET';")
m=lambda p,x='':' '.join(C(c)+"'"+x for c in p)
allp=[(p,'e') for p in excl]+[(p,'c') for p in clear]+[(p,'g') for p in general]
for p,k in sorted(allp,key=lambda x:-len(x[0])):
    if k=='e':fea.append(f'ignore sub {m(p)};');continue
    fea.append(f'ignore sub {m(p)} @LET;')
    fea.append(f'sub {"@G " if k=="g" else ""}{m(p," lookup FLAG")};')
fea.append('} PHR;lookup CLEAN {sub @G by @B;} CLEAN;feature calt {lookup TRIG;lookup PROP;lookup PHR;lookup CLEAN;} calt;')
open('calt.fea','w').write('\n'.join(fea))
addOpenTypeFeaturesFromString(f,'\n'.join(fea),tables=['GSUB'])
f.save(out)
f=TTFont(out);print(N,out,os.path.getsize(out)//1024,'KB; GSUB',len(f.getTableData('GSUB'))//1024,'KB; glyphs',len(f.getGlyphOrder()),'fmt',{getattr(s,'Format',0) or s.__class__.__name__ for l in f['GSUB'].table.LookupList.Lookup for s in l.SubTable})
import zlib;print(' zlib approx',len(zlib.compress(open(out,'rb').read(),9))//1024,'KB')
