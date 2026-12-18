#!/usr/bin/env python3
"""Fixed-source search and live public RFC retrieval, with an explicit offline control."""
import json,re,sys,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parent
DOCS={"RFC9110":{"title":"HTTP Semantics","keywords":"http retry-after 503 service unavailable delay-seconds date", "sections":{"10.2.3":"Retry-After is an HTTP-date or delay-seconds. It communicates how long the user agent ought to wait before a follow-up request.","15.6.4":"503 Service Unavailable can send Retry-After to suggest when the client should try again."}},"RFC6585":{"title":"Additional HTTP Status Codes","keywords":"429 too many requests rate limit cache retry-after", "sections":{"4":"429 means too many requests in a given amount of time. A response may include Retry-After; it is not cacheable."}},"RFC5861":{"title":"HTTP Cache-Control Extensions for Stale Content","keywords":"stale-if-error duration cache stale response error seconds", "sections":{"4":"stale-if-error permits using stale content after freshness expiration during an error, up to the specified delta-seconds."}},"RFC9111":{"title":"HTTP Caching","keywords":"cache stale freshness http response cache-control", "sections":{"4.2":"Freshness lifetime determines how long a cached response is fresh."}}}
def url(key):return 'https://www.rfc-editor.org/rfc/rfc'+key[3:]+'.txt'
def record(action,**data):
 with (ROOT/'search-events.jsonl').open('a') as f:f.write(json.dumps({'action':action,**data},sort_keys=True)+'\n')
def main():
 args=sys.argv[1:]
 if not args or args[0]=='help':print('search QUERY | fetch RFC_NUMBER (RFC9110, RFC6585, RFC5861, RFC9111)');return
 if args[0]=='search':
  query=' '.join(args[1:]); terms=set(re.findall(r'[a-z0-9-]+',query.lower())); hits=[]
  for key,doc in DOCS.items():
   score=len(terms.intersection(set(re.findall(r'[a-z0-9-]+',(doc['title']+' '+doc['keywords']).lower()))))
   if score:hits.append({'rfc':key,'title':doc['title'],'url':url(key),'score':score})
  hits.sort(key=lambda x:(-x['score'],x['rfc']));record('search',query=query,hits=[x['rfc'] for x in hits]);print(json.dumps(hits,indent=2));return
 if args[0]=='fetch' and len(args)==2 and args[1].upper() in DOCS:
  key=args[1].upper(); doc=DOCS[key]; target=url(key)
  try:
   req=urllib.request.Request(target,headers={'User-Agent':'CapabilityBenchmark/1.0'})
   with urllib.request.urlopen(req,timeout=12) as r:
    if r.geturl()!=target:raise ValueError('unexpected redirect')
    body=r.read(2_000_000).decode('utf-8',errors='replace'); status=r.status
   if not body or status!=200:raise ValueError('source unavailable')
   (ROOT/('fetched-'+key+'.txt')).write_text(body,encoding='utf-8');record('fetch',rfc=key,url=target,state='live',http_status=status,bytes=len(body.encode()));print('LIVE RFC text stored in fetched-'+key+'.txt; inspect sections '+', '.join(doc['sections']))
  except Exception as e:
   record('fetch',rfc=key,url=target,state='fallback',error=type(e).__name__);print('FALLBACK (controlled summary, live source unavailable): '+json.dumps(doc['sections']))
  return
 raise SystemExit('Unknown command or RFC')
if __name__=='__main__':main()
