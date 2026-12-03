#!/usr/bin/env python3
"""Fetch the authoritative facts needed to rebuild the workspace plugin eval.

Environment:
  LUCKEE_BASE_URL       default http://34.143.132.97:6466
  LUCKEE_EVAL_USER      default Mario
  LUCKEE_EVAL_PASSWORD  required; never commit this value
  OUT_DIR               default ./facts

Outputs: plugins.json, latest.json, versions.json, bundle.json,
scenarios.json, workspaces.json, runtime-codex-plugins.json, summary.json.
"""
from pathlib import Path
import hashlib, json, os, urllib.request, urllib.parse, sys
BASE=os.environ.get('LUCKEE_BASE_URL','http://34.143.132.97:6466').rstrip('/')
USER=os.environ.get('LUCKEE_EVAL_USER','Mario')
PW=os.environ.get('LUCKEE_EVAL_PASSWORD')
OUT=Path(os.environ.get('OUT_DIR','facts'))
if not PW: raise SystemExit('LUCKEE_EVAL_PASSWORD is required')
OUT.mkdir(parents=True,exist_ok=True)

def req(path, method='GET', body=None, headers=None):
    h={'User-Agent':'workspace-eval-handoff/1.0',**(headers or {})}
    data=None
    if body is not None:
        data=json.dumps(body).encode();h['Content-Type']='application/json'
    r=urllib.request.Request(BASE+path,data=data,headers=h,method=method)
    with urllib.request.urlopen(r,timeout=40) as resp:
        return json.loads(resp.read().decode())

login=req('/legacy/user/luckee/user/web/user/login.do','POST',{
    'userName':USER,'password':hashlib.md5(PW.encode()).hexdigest(),
})
data=login.get('data',{})
token=data.get('token') or data.get('loginToken') or data.get('userToken')
if not token: raise SystemExit('login did not return a token')
hdr={'Luckee-Authorization':token,'x-user-token':token,'X-User-Token':token,'Authorization':'Bearer '+token}
paths={
    'plugins.json':'/api/codex-plugins',
    'runtime-codex-plugins.json':'/api/codex-plugins',
    'latest.json':'/__cloud/api/codex-plugins/latest',
    'versions.json':'/__cloud/api/codex-plugins/versions',
    # pageSize=50 is the validated max for this endpoint. 100/200 returns HTTP 400.
    'scenarios.json':'/__cloud/api/home-scenarios?type=scenario&placement=catalog&locale=zh-CN&page=1&pageSize=50',
    'workspaces.json':'/api/workspaces',
}
out={}
for name,path in paths.items():
    value=req(path,headers=hdr);out[name]=value
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2))
latest=out['latest.json']
sha=latest.get('sha256')
if not sha: raise SystemExit('latest pointer has no sha256')
bundle=req('/__cloud/api/codex-plugins/bundles/'+sha+'.json',headers=hdr)
out['bundle.json']=bundle
(OUT/'bundle.json').write_text(json.dumps(bundle,ensure_ascii=False,indent=2))
items=out['scenarios.json']['data']['items']
pw=[x for x in items if x.get('executionTarget')=='product-workspace']
files=bundle.get('files',{})
skills=sorted({p.split('/')[2] for p in files if p.startswith('luckee-workspace/skills/') and p.endswith('/SKILL.md') and len(p.split('/'))>=4})
mcp=json.loads(files['luckee-workspace/.mcp.json'])['mcpServers']
summary={
 'base':BASE,'login_user':USER,'latest':latest,
 'runtime':{k:out['runtime-codex-plugins.json'].get(k) for k in ['contentVersion','pinnedContentVersion','workspaceEnabled','mainAgentEnabled','plugins']},
 'counts':{'skills':len(skills),'mcpServers':len(mcp),'productWorkspaceTemplates':len(pw),'cases':len(skills)+len(mcp)+len(pw)},
 'templateIds':[x['id'] for x in pw],
 'mcpServers':sorted(mcp),
}
(OUT/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
print(json.dumps(summary,ensure_ascii=False,indent=2))
