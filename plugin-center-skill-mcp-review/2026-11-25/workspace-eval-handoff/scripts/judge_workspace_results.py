from pathlib import Path
import json,urllib.request,urllib.error,hashlib,time,sys,re
ROOT=Path('/Users/casperdai/.codex/visualizations/2026/11/25/01a2109f-7b3c-7a63-a7a1-df61bd579d54')
OUT=ROOT/'workspace-eval-v3'
JUDE=OUT/'judge-summaries.json'
URL='http://127.0.0.1:15721/v1/chat/completions'
MODEL='ttsw-codex-glm-5.3-flash-ioa'
SYSTEM='你是评测轨迹裁判。根据给定的 workspace Agent 真实执行回复和可见工具轨迹，用 1-2 句中文总结：1) 实际用了哪些工具或脚本；2) 用什么取数口径；3) 终态是否形成完整结论。只描述证据，不评价业务效果，不编造。不要输出标题或 Markdown。'
def read(p,default):
 try:return json.loads(Path(p).read_text())
 except Exception:return default
def write(p,d):Path(p).write_text(json.dumps(d,ensure_ascii=False,indent=2))
def parse_sse(raw):
 parts=[]
 for block in raw.replace('\r\n','\n').split('\n\n'):
  lines=[x[6:] for x in block.splitlines() if x.startswith('data: ')]
  if not lines:continue
  for line in lines:
   if line.strip()=='[DONE]':continue
   try:
    d=json.loads(line);v=d.get('choices',[{}])[0].get('delta',{}).get('content','')
    if v:parts.append(v)
   except Exception:pass
 return ''.join(parts).strip()
def judge(prompt):
 body=json.dumps({'model':MODEL,'messages':[{'role':'system','content':SYSTEM},{'role':'user','content':prompt}],'max_tokens':320,'temperature':0,'stream':True},ensure_ascii=False).encode()
 req=urllib.request.Request(URL,data=body,headers={'Content-Type':'application/json'},method='POST')
 with urllib.request.urlopen(req,timeout=90) as r:raw=r.read().decode(errors='replace')
 text=parse_sse(raw)
 if not text:
  try:
   d=json.loads(raw);text=d.get('choices',[{}])[0].get('message',{}).get('content','').strip()
  except Exception:text=''
 return re.sub(r'\s+',' ',text).strip()
cache=read(JUDE,{})
cases=json.loads((OUT/'cases.json').read_text())['cases']
for idx,c in enumerate(cases):
 f=OUT/(c['id']+'-result.json')
 if not f.is_file():continue
 d=json.loads(f.read_text())
 if not d.get('ok'):continue
 reply=str(d.get('reply') or '')[:2500]
 trace=str(d.get('traceText') or d.get('visibleText') or '')
 # keep only last tail and tool card lines to keep judge prompt short
 tool_lines=[x.strip() for x in trace.splitlines() if ('mcp__' in x or '工具调用' in x or 'exec_command' in x or 'Skill' in x) and len(x.strip())<300]
 tail='\n'.join(tool_lines[-40:])[:2500]
 input_text='评测目标：'+c['target']+'\n固定参数：UK / GarveeHome_UK / B0GDX7PZDH / 最近7个完整数据日 / 1000美元 / patio umbrella、garden parasol、outdoor umbrella / TOS/ROS/PP\n工具轨迹片段：\n'+tail+'\n\n最终回复：\n'+reply
 digest=hashlib.md5((c['id']+'\n'+input_text).encode()).hexdigest()
 key=c['id']
 if key in cache and cache[key].get('digest')==digest and cache[key].get('summary'):continue
 summary=''
 for attempt in range(3):
  try:
   summary=judge(input_text)
   if len(summary)>=20:break
  except Exception as e:
   summary='';print('judge_error',key,e,file=sys.stderr)
  time.sleep(1)
 if not summary:summary='LLM-as-Judge 暂未返回结果；已保留真实终态回复与展开工具轨迹。'
 cache[key]={'digest':digest,'summary':summary,'model':MODEL,'mode':'llm-as-judge-live'}
 write(JUDE,cache)
 print('judged',idx+1,key,len(summary))
write(JUDE,cache)
print('done',len(cache),'of',len(cases))
