#!/usr/bin/env python3
"""Compare reviewed GGUF LoRA payloads, excluding non-semantic metadata."""
import argparse,pathlib,struct,hashlib,json,math
def inspect(p):
 b=p.read_bytes()
 with p.open('rb') as f:
  def unpack(fmt):return struct.unpack('<'+fmt,f.read(struct.calcsize('<'+fmt)))[0]
  def string():return f.read(unpack('Q')).decode('utf-8')
  def value(t):
   fm={0:'B',1:'b',2:'H',3:'h',4:'I',5:'i',6:'f',7:'?',10:'Q',11:'q',12:'d'}
   if t in fm:return unpack(fm[t])
   if t==8:return string()
   if t==9:
    tp=unpack('I');n=unpack('Q');return [value(tp) for i in range(n)]
   raise RuntimeError('Unknown GGUF metadata type')
  assert f.read(4)==b'GGUF' and unpack('I')==3
  nt=unpack('Q');nk=unpack('Q');meta={}
  for i in range(nk):
   k=string();meta[k]=value(unpack('I'))
  tensors=[]
  for i in range(nt):
   n=string();d=unpack('I');shape=[unpack('Q') for _ in range(d)];typ=unpack('I');off=unpack('Q')
   tensors.append((n,shape,typ,off))
  align=meta.get('general.alignment',32);base=(f.tell()+align-1)//align*align
  payload=[]
  for name,shape,typ,off in tensors:
   sizes={0:4,1:2,30:2}
   if typ not in sizes:raise RuntimeError('Unsupported tensor type in LoRA')
   sz=math.prod(shape)*sizes[typ]
   assert base+off+sz<=len(b)
   payload.append({'name':name,'shape':shape,'ggml_type':typ,'bytes':sz,'sha256':hashlib.sha256(b[base+off:base+off+sz]).hexdigest()})
  payload.sort(key=lambda v:v['name'])
  selection={k:v for k,v in meta.items() if k=='general.architecture' or k=='general.type' or k.startswith('adapter.') or k.startswith('lora.')}
  return {'name':p.name,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'tensor_count':nt,'tensor_payload_manifest_sha256':hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(',',':')).encode()).hexdigest(),'semantic_metadata':selection,'tensor_manifest':payload}
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('first',type=pathlib.Path)
parser.add_argument('second',type=pathlib.Path)
parser.add_argument('--output',type=pathlib.Path,required=True)
args=parser.parse_args()
a,b=[inspect(p) for p in (args.first,args.second)]
same=a['tensor_manifest']==b['tensor_manifest']
meta=a['semantic_metadata']==b['semantic_metadata']
out={'same_tensors':same,'same_semantic_metadata':meta,'identical_math_payload':same and meta,'artifacts':[a,b]}
args.output.write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({'same_tensors':same,'same_semantic_metadata':meta,'files':[{k:v for k,v in x.items() if k!='tensor_manifest'} for x in (a,b)]}))

