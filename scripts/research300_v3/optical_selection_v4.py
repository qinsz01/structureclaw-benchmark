"""Read public PNG pixels and visible text; no private hints or regenerated SVG."""
from pathlib import Path
import os,subprocess,csv,io,re,json,hashlib,tempfile
from PIL import Image,ImageDraw
import numpy as np
from scipy.ndimage import label,find_objects,binary_erosion,binary_opening
env={**os.environ,'OMP_THREAD_LIMIT':'1'}
TESSERACT=os.environ.get('TESSERACT','tesseract')
def regions(path):
 a=np.array(Image.open(path).convert('RGB'));v=a.astype(int);mask=(v[:,:,0]-v[:,:,1]>12)&(v[:,:,1]-v[:,:,2]>12)
 lines=binary_opening(mask,structure=np.ones((1,24)))|binary_opening(mask,structure=np.ones((24,1)))
 clean=mask&~lines
 labs,n=label(clean);boxes=[];punct=[]
 for b in find_objects(labs):
  if b is None:continue
  y,x=b;w,h=x.stop-x.start,y.stop-y.start;area=int(clean[b].sum())
  box=(x.start,y.start,x.stop,y.stop)
  if h>=12 and w>=2 and w<80 and h<60 and area>=50:boxes.append(box)
  elif h<=10 and w<=22 and area>=4:punct.append(box)
 rows=[]
 for b in sorted(boxes,key=lambda b:(b[3],b[0])):
  found=next((r for r in rows if abs(max(z[3] for z in r)-b[3])<=4),None)
  if found is None:rows.append([b])
  else:found.append(b)
 for b in punct:
  possible=[r for r in rows if min(z[1] for z in r)<=b[3] and b[1]<=max(z[3] for z in r)+2 and min(min(abs(b[0]-z[2]),abs(z[0]-b[2])) for z in r)<18]
  if possible:min(possible,key=lambda r:min(min(abs(b[0]-z[2]),abs(z[0]-b[2])) for z in r)).append(b)
 result=[]
 with tempfile.TemporaryDirectory() as tmp:
  for row in rows:
   groups=[]
   for b in sorted(row):
    if groups and b[0]-groups[-1][-1][2]<13:groups[-1].append(b)
    else:groups.append([b])
   for group in groups:
    x0=min(b[0] for b in group)-6;y0=min(b[1] for b in group)-6;x1=max(b[2] for b in group)+6;y1=max(b[3] for b in group)+6
    crop=np.where(mask[max(y0,0):y1,max(x0,0):x1],0,255).astype('uint8');im=Image.fromarray(crop);im=im.resize((im.width*3,im.height*3));p=Path(tmp)/'crop.png';im.save(p)
    s=subprocess.check_output([TESSERACT,str(p),'stdout','-l','eng','--psm','7'],env=env,stderr=subprocess.DEVNULL).decode().strip()
    result.append({'box':[x0,y0,x1,y1],'text':s})
 blue=np.all(a==[7,89,133],axis=2);dots=binary_erosion(blue,structure=np.ones((3,3)));labs,n=label(dots)
 nodes=[]
 for s in find_objects(labs):
  if s and s[1].stop-s[1].start>=4 and s[0].stop-s[0].start>=4:nodes.append([(s[1].start+s[1].stop-1)/2,(s[0].start+s[0].stop-1)/2])
 return {'path':str(path),'sha256':hashlib.sha256(Path(path).read_bytes()).hexdigest(),'size':[a.shape[1],a.shape[0]],'brownTexts':result,'nodes':nodes}

def merge_pieces(r,path):
 groups=[[t] for t in r['brownTexts']];changed=True
 while changed:
  changed=False
  for i,a in enumerate(groups):
   ab=[min(t['box'][0] for t in a),min(t['box'][1] for t in a),max(t['box'][2] for t in a),max(t['box'][3] for t in a)]
   for j in range(i+1,len(groups)):
    b=groups[j];bb=[min(t['box'][0] for t in b),min(t['box'][1] for t in b),max(t['box'][2] for t in b),max(t['box'][3] for t in b)]
    if min(ab[2],bb[2])-max(ab[0],bb[0])>=0 and abs(ab[3]-bb[3])<=5 and abs(ab[1]-bb[1])<=5:
     groups[i]=a+b;groups.pop(j);changed=True;break
   if changed:break
 png=Path(path);a=np.array(Image.open(png).convert('RGB')).astype(int);mask=(a[:,:,0]-a[:,:,1]>12)&(a[:,:,1]-a[:,:,2]>12);texts=[]
 with tempfile.TemporaryDirectory() as temp:
  for g in groups:
   if len(g)==1:texts+=g;continue
   x0=min(t['box'][0] for t in g);y0=min(t['box'][1] for t in g);x1=max(t['box'][2] for t in g);y1=max(t['box'][3] for t in g)
   im=Image.fromarray(np.where(mask[max(y0,0):y1,max(x0,0):x1],0,255).astype('uint8'));im=im.resize((im.width*3,im.height*3));crop=Path(temp)/'p.png';im.save(crop)
   s=subprocess.check_output([TESSERACT,str(crop),'stdout','-l','eng','--psm','7'],env=env,stderr=subprocess.DEVNULL).decode().strip();texts.append({'box':[x0,y0,x1,y1],'text':s,'mergedOpticalPieces':[t['text'] for t in g]})
 r['brownTexts']=texts
 return r

def refine_digits(record,path):
 """Resolve 5/9 OCR confusions by visible glyph pixels, never expected values."""
 import itertools
 from PIL import ImageFont
 font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf',28)
 a=np.array(Image.open(path).convert('RGB')).astype(int);mask=(a[:,:,0]-a[:,:,1]>12)&(a[:,:,1]-a[:,:,2]>12)
 def trim(a):
  ys,xs=np.where(a)
  return a[ys.min():ys.max()+1,xs.min():xs.max()+1] if len(xs) else a
 def template(word):
  im=Image.new('RGB',(600,70),'white');ImageDraw.Draw(im).text((10,40),word,font=font,fill='#805020',anchor='ls');a=np.array(im).astype(int)
  return trim((a[:,:,0]-a[:,:,1]>12)&(a[:,:,1]-a[:,:,2]>12))
 def score(a,b):
  h=max(a.shape[0],b.shape[0])+6;w=max(a.shape[1],b.shape[1])+6;aa=np.zeros((h,w),bool);aa[3:3+a.shape[0],3:3+a.shape[1]]=a;best=10**9
  for dx in range(-2,3):
   for dy in range(-2,3):
    bb=np.zeros((h,w),bool);bb[3+dy:3+dy+b.shape[0],3+dx:3+dx+b.shape[1]]=b;best=min(best,int(np.count_nonzero(aa!=bb)))
  return best
 for t in record['brownTexts']:
  word=t['text'].replace('Q','0').replace('O','0').replace('@','0');positions=[i for i,c in enumerate(word) if c in '59']
  if not 1<=len(positions)<=6 or not re.fullmatch(r'[+\-]?[0-9]+(?:\.[0-9]+)?',word) or t['box'][0]>1650:continue
  x0,y0,x1,y1=t['box'];actual=trim(mask[max(0,y0):y1,max(0,x0):x1]);trials=[]
  for chars in itertools.product('59',repeat=len(positions)):
   candidate=list(word)
   for i,c in zip(positions,chars):candidate[i]=c
   candidate=''.join(candidate);trials.append((score(actual,template(candidate)),candidate))
  trials.sort();best=trials[0]
  if best[0]<=.2*int(actual.sum())+5 and trials[1][0]-best[0]>=10:
   t['pixelTranscription']=best[1];t['glyphScores']=[list(v) for v in trials[:2]]
 return record

if __name__=='__main__':
 import argparse
 from concurrent.futures import ThreadPoolExecutor,as_completed
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--edition',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
 a=p.parse_args();edition=a.edition.resolve();output=a.output.resolve()
 if output.is_relative_to(edition):raise ValueError('Optical evidence must be outside the edition')
 output.mkdir(parents=True,exist_ok=False)
 manifest=json.loads((edition/'manifest.json').read_bytes())
 files=[png for c in manifest['cases'] for png in sorted((edition/c['turns'][0]['public']).rglob('drawing-*.png'))]
 def run(png):
  r=refine_digits(merge_pieces(regions(png),png),png);name='--'.join(png.relative_to(edition).parts)+'.json';(output/name).write_text(json.dumps(r,ensure_ascii=False)+'\n')
  return {'path':png.relative_to(edition).as_posix(),'facts':name,'sha256':r['sha256']}
 with ThreadPoolExecutor(max_workers=4) as pool:rows=[f.result() for f in as_completed([pool.submit(run,png) for png in files])]
 (output/'manifest.json').write_text(json.dumps({'publicOnly':True,'privateFilesRead':0,'tesseractVersion':subprocess.check_output([TESSERACT,'--version'],env=env,text=True).splitlines()[0],'files':rows},ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({'pngFiles':len(rows),'publicOnly':True}))
