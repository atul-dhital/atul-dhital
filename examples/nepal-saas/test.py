import json, time, uuid, concurrent.futures
from urllib.request import Request,urlopen
from urllib.error import HTTPError
def call(path,token='',body=None,port=5080):
    req=Request(f'http://127.0.0.1:{port}'+path,data=json.dumps(body).encode() if body is not None else None,
        headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'})
    try:
        with urlopen(req,timeout=10) as r: return r.status,r.read()
    except HTTPError as e: return e.code,e.read()
for _ in range(60):
    try:
        if call('/health')[0]==200 and call('/',port=3000)[0]==200: break
    except OSError: pass
    time.sleep(2)
else: raise RuntimeError('Startup failed')
def login(name): return json.loads(call('/api/demo/'+name,body={},port=3000)[1])['token']
a,b,v=map(login,['patan','banepa','viewer'])
data=dict(requestId=str(uuid.uuid4()),item='Tea',paisa=12500)
path='/orders/'+data['requestId']
assert call('/openapi/v1.json')[0]==200
assert call(path)[0]==401
assert call('/orders',v,data)[0]==403
assert call('/orders',a,dict(data,paisa=0))[0]==400
with concurrent.futures.ThreadPoolExecutor(6) as pool:
    codes=list(pool.map(lambda _:call('/orders',a,data)[0],range(6)))
assert sorted(codes)==[200]*5+[201],codes
assert call('/orders',a,dict(data,paisa=1))[0]==409
assert json.loads(call(path,v)[1])==data
assert call(path,b)[0]==404
assert call('/orders',b,dict(data,item='Coffee'))[0]==201
assert json.loads(call(path,b)[1])['item']=='Coffee'
assert json.loads(call('/api'+path,a,port=3000)[1])==data
print('Passed: UI, proxy, OpenAPI, authorization, validation, concurrent retries and tenant separation')
