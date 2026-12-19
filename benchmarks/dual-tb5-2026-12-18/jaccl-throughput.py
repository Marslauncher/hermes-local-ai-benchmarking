#!/usr/bin/env python3
"""Pinned two-rank JACCL test. Only data buffers are synthetic."""
import argparse,json,time,statistics,os,importlib.metadata
import mlx.core as mx

p=argparse.ArgumentParser();p.add_argument('--configuration',required=True);p.add_argument('--repeats',type=int,default=3);a=p.parse_args()
assert importlib.metadata.version('mlx')=='0.33.0' and importlib.metadata.version('mlx-metal')=='0.33.0'
g=mx.distributed.init(backend='jaccl',strict=True);rank=g.rank()
if g.size()!=2: raise RuntimeError('Expected exactly two JACCL ranks')
opts={'group':g,'stream':mx.cpu}
one=mx.array(1)
def barrier():
 if mx.distributed.all_sum(one,**opts).item()!=2: raise RuntimeError('barrier payload mismatch')
def exchange(buf,sender):
 return mx.distributed.send(buf,1-sender,**opts) if rank==sender else mx.distributed.recv_like(buf,sender,**opts)
def eval_exchange(buf,sender):
 result=exchange(buf,sender);mx.eval(result);return result
def checked(buf,sender,marker):
 value=eval_exchange(buf,sender)
 if rank!=sender and not (value==marker).all().item():raise RuntimeError('RDMA payload check failed')
barrier();print('JACCL_READY',rank,a.configuration,flush=True)
small=mx.full((4096,),119,dtype=mx.uint8,stream=mx.cpu);mx.eval(small)
results=[]
for repeat in range(1,a.repeats+1):
 for _ in range(4):eval_exchange(small,0);eval_exchange(small,1)
 barrier();start=time.perf_counter()
 for _ in range(40):eval_exchange(small,0);eval_exchange(small,1)
 barrier();rtt=1e6*(time.perf_counter()-start)/40
 row={'repeat':repeat,'round_trip_4KiB_us':round(rtt,3),'sizes':{}}
 # 8MiB at 24 messages reproduces the prior single-cable lane exactly.
 for size,iterations in ((512*1024,128),(1024**2,128),(8*1024**2,24),(16*1024**2,12)):
  marker=(119+repeat+size//1024)%256;buf=mx.full((size,),marker,dtype=mx.uint8,stream=mx.cpu);mx.eval(buf)
  sample={'message_bytes':size,'messages_per_direction':iterations}
  for sender,label in ((0,'Mac_A_to_Mac_B'),(1,'Mac_B_to_Mac_A')):
   checked(buf,sender,marker);barrier();start=time.perf_counter()
   for _ in range(iterations): result=eval_exchange(buf,sender)
   barrier();elapsed=time.perf_counter()-start
   if rank!=sender and not (result==marker).all().item():raise RuntimeError('Final RDMA payload check failed')
   barrier();sample[label]={'elapsed_s':round(elapsed,8),'decimal_GB_s':round(size*iterations/elapsed/1e9,4)}
  row['sizes'][str(size)]=sample
 results.append(row);print('JACCL_REPEAT',json.dumps(row,separators=(',',':')),flush=True)
print('JACCL_RESULT',json.dumps({'configuration':a.configuration,'rank':rank,'backend':'strict jaccl','group_size':g.size(),'mlx':'0.33.0','records':results,'payload_checks':'passed'},separators=(',',':')),flush=True)
