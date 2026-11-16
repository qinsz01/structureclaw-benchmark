"""Decode printed PNG node positions/dimension chains from public optical facts.

Optical facts contain only a PNG hash, detected blue-dot pixels and OCR text
boxes. No SVG, generator view, private model, source numbering or expected
coordinate enters this decoder. OCR mistakes remain errors, never reference
fallbacks. Facts must be produced and sealed before private comparison.
"""
from decimal import Decimal
import hashlib
from pathlib import Path
import re
from .public_selection_v4 import NUM


def number(text):
    # Optical confusions in the fixed monospace digit carrier; no expected value.
    s=text.replace('Q','0').replace('O','0').replace('o','0').replace('@','0').replace('A','4').replace('S','5').replace('/7','7').replace('/','7').replace('−','-').replace('±','').strip()
    return float(s) if re.fullmatch(NUM,s) else None

def decode(record,png,horizontal_only=False):
    assert hashlib.sha256(Path(png).read_bytes()).hexdigest()==record['sha256'],'Raster optical facts do not match public PNG'
    points=record['nodes'];texts=record['brownTexts'];assert points,'No printed node dots'
    xs=sorted({p[0] for p in points});ys=sorted({p[1] for p in points},reverse=True)
    top=sorted([t for t in texts if t['box'][1]<150],key=lambda t:t['box'][0]);fixed=next((t['text'] for t in top if t['text'] in ['X','Y','Z']),None)
    if fixed is None:return {'sideView':True,'nodes':[]}
    # Planar dimension keys are printed in each view; a range denotes repeated
    # parallel views. Its largest value suffices for roof selection at that X/Y.
    value=next(((t.get('pixelTranscription') or t.get('numericText') or t['text']) for t in top if t['text']!=fixed and re.search(r'\d|[AQOS]',t['text'])),None);assert value,(png,'Missing fixed-axis value')
    parts=value.replace(' m','').replace('m','');parts=re.split(r'~|(?<=\d)[–—-]+(?=[\d/])',parts);fixedValues=[number(s) for s in parts];assert all(v is not None for v in fixedValues),(png,'Unparsed fixed coordinate',value)
    horizontal='Y' if fixed=='X' else 'X';vertical='Y' if fixed=='Z' else 'Z'
    def origin(axis):
        if axis=='Z':
            elevations=[]
            for t in texts:
                if t['box'][0]<max(xs)+60:continue
                vs=re.findall(NUM,t['text'])
                if vs:elevations.append((abs((t['box'][1]+t['box'][3])/2-ys[0]+18),float(vs[-1])))
            assert elevations,(png,'Missing public elevation origin');return min(elevations)[1]
        labels=[t for t in texts if t['text'].strip().upper() in [axis,axis*2] and t['box'][1]>max(p[1] for p in points)]
        assert labels,(png,'Missing axis origin',axis)
        label=max(labels,key=lambda t:t['box'][1]);candidates=[t for t in texts if t['box'][0]>label['box'][2] and abs(t['box'][1]-label['box'][1])<12]
        t=min(candidates,key=lambda t:t['box'][0]);s=(t.get('pixelTranscription') or t.get('numericText') or t['text']).replace('m','').strip();v=number(s)
        if v is None:v=number(t['text'].replace('m','').strip())
        assert v is not None,(png,'Unparsed axis origin',t);return v
    vertical_limit=min(xs+[t['box'][0] for t in texts if t['text'].strip()==horizontal and t['box'][1]>ys[0]])-40
    def chain(pixels,axis):
        start=origin(axis)
        prefix=[]
        for t in texts:
            x0,y0,x1,y1=t['box'];v=number(t.get('pixelTranscription') or t.get('numericText') or t['text'])
            if v is None or y1-y0<28:continue
            if axis==horizontal and y0>ys[0]+50 and (x0+x1)/2<pixels[0]:prefix.append((y0,v))
            if axis!=horizontal and x1<vertical_limit and (y0+y1)/2>pixels[0]:prefix.append((x0,v))
        if prefix:
            carrier=max(v[0] for v in prefix);start+=sum(v for b,v in prefix if abs(b-carrier)<5)
        result={pixels[0]:Decimal(str(start))}
        for a,b in zip(pixels,pixels[1:]):
            candidates=[]
            for t in texts:
                x0,y0,x1,y1=t['box'];v=number((t.get('pixelTranscription') or t.get('numericText') or t['text']))
                if v is None or t['box'][3]-t['box'][1]<28:continue
                if axis==horizontal:
                    if y0<=ys[0]+50 or not a<(x0+x1)/2<b:continue
                    distance=abs((x0+x1)/2-(a+b)/2)
                else:
                    if x1>=vertical_limit or not b<(y0+y1)/2<a:continue
                    distance=abs((y0+y1)/2-(a+b)/2)
                candidates.append((distance,v,t['box'][1] if axis==horizontal else t['box'][0]))
            assert candidates,(png,'Missing public dimension',axis,a,b)
            distance,value,baseline=min(candidates)
            if distance>=30:
                # A span may contain several printed dimension intervals even
                # when the view has no blue node at the intermediate ticks.
                baseline=(min if axis==horizontal else max)(c[2] for c in candidates);same=[c for c in candidates if abs(c[2]-baseline)<5]
                assert len(same)>1,(png,'Unaligned printed dimension',axis,a,b,distance)
                value=sum(c[1] for c in same)
            else:assert distance<30,(png,'Unaligned printed dimension',axis,a,b,distance)
            result[b]=result[a]+Decimal(str(value))
        return {p:float(v) for p,v in result.items()}
    hm=chain(xs,horizontal)
    if horizontal_only:return {'sideView':False,'nodes':[{'x':hm[x],'pixel':[x,y]} for x,y in points]}
    elevations=[]
    if vertical=='Z':
        for t in texts:
            if t['box'][0]<=max(xs)+60 or t['box'][3]-t['box'][1]<28:continue
            value=number(t.get('pixelTranscription') or t.get('numericText') or t['text'])
            if value is not None:elevations.append(value)
            else:
                matches=re.findall(NUM,t['text'])
                if matches:elevations.append(float(matches[-1]))
    if vertical=='Z' and len(set(elevations))==len(ys):vm=dict(zip(ys,sorted(set(elevations))))
    else:vm=chain(ys,vertical)
    return {'sideView':False,'nodes':[dict(zip('xyz',[({horizontal.lower():hm[x],vertical.lower():vm[y],fixed.lower():value})[k] for k in 'xyz'])) for value in fixedValues for x,y in points]}
