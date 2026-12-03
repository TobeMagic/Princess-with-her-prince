from pathlib import Path
import json,re,hashlib
ROOT=Path('/Users/casperdai/.codex/visualizations/2026/11/25/01a2109f-7b3c-7a63-a7a1-df61bd579d54')
OUT=ROOT/'workspace-eval-v3';OUT.mkdir(exist_ok=True)
files=json.loads(Path('/tmp/w-goal-bundle.json').read_text())['files']
latest={'contentVersion':'0.3.16','path':'bundles/ad8b41a324c836715c97eefa986c06cb180a0ba4fe93b01b31652df18d4eb868.json','sha256':'ad8b41a324c836715c97eefa986c06cb180a0ba4fe93b01b31652df18d4eb868'}
runtime={'enabled':True,'mainAgentEnabled':True,'workspaceEnabled':True,'source':'cloud','contentVersion':'0.3.14','pinnedContentVersion':'0.3.14','plugins':[{'name':'luckee-official','version':'0.3.14'},{'name':'luckee-workspace','version':'0.3.14'}]}
versions=[{'contentVersion':'0.3.16','current':True,'plugins':[{'name':'luckee-official','version':'0.3.15'},{'name':'luckee-workspace','version':'0.3.14'}]}]
skills=sorted({m.group(1) for x in files if (m:=re.match(r"^luckee-workspace/skills/([^/]+)/SKILL\.md$",x))})
mcp=json.loads(files['luckee-workspace/.mcp.json'])['mcpServers']
scenarios=json.loads(Path('/tmp/w-goal-scenarios.json').read_text())['data']['items']
templates=[x for x in scenarios if x.get('executionTarget')=='product-workspace']
base_input='当前商品工作区真实绑定 UK 站、店铺 GarveeHome_UK、Amazon ASIN B0GDX7PZDH；日期窗口使用最近 7 个完整数据日；预算按 1000 美元；关键词固定为 patio umbrella、garden parasol、outdoor umbrella；广告位固定为 TOS/ROS/PP。'
direct='所有输入已经明确，请直接按这些参数调用当前 workspace 插件包中的必要 Skill / MCP 工具完成，不要反问、不要要求上传、不要询问是否确认；如果数据不可得，明确写出边界并给出已有数据能支持的最终结论。请直接回复完整结果。'
cases=[]
for s in skills:
 text=files['luckee-workspace/skills/'+s+'/SKILL.md']
 m=re.search(r'^description:\s*(.+)$',text,re.M);desc=(m.group(1)[:160] if m else '').strip()
 prompt='请在当前商品工作区里实际使用 workspace 插件的 '+s+' 这个 skill 完成一次它能执行的最小真实任务：先按该 SKILL.md 打开并执行必要的步骤/脚本/工具调用；记录实际调用过的工具或脚本名称、执行结果、输出路径。'+base_input+direct
 cases.append({'id':'ws-skill-'+re.sub(r'[^a-z0-9]+','-',s.lower()).strip('-'),'group':'skill','name':s,'target':s,'skill':s,'description':desc,'prompt':prompt,'source':'workspace bundle skills/'+s+'/SKILL.md'})
for name,cfg in mcp.items():
 tool_hint={'display-files':'display_files','write-validated-json':'write_validated_json','lingxing':'list_lingxing_accounts','ads-strategy':'可用只读工具','tune-ads':'可用只读状态工具','luckee_activity':'可用只读工具','luckee-approvals':'可用只读工具','luckee_email':'可用只读工具','luckee_scheduled_tasks':'可用只读工具','luckee_tracking_items':'可用只读工具','skill_to_ui':'可用工具','amazon-product':'fetch_product','sellersprite-mcp':'product_node','sorftime-mcp':'product_detail','sif-mcp':'market_get_keyword_history'}.get(name,'可用工具')
 prompt='只为了验证 workspace MCP server '+name+' 的连接级可用性，请在当前商品工作区真实调用 '+name+' 服务中的 '+tool_hint+' 或它实际暴露的一个只读工具，并把工具名、参数口径、返回状态或结果摘要写入最终回复；目标服务必须出现在展开后的工具调用轨迹里。'+base_input+direct
 cases.append({'id':'ws-mcp-'+re.sub(r'[^a-z0-9]+','-',name.lower()).strip('-'),'group':'mcp','name':name,'target':name,'tool':name,'description':cfg.get('x-luckee-route')+' · '+cfg.get('url',''),'prompt':prompt,'source':'workspace bundle .mcp.json / '+name})
overrides={
'ad-comprehensive-diagnosis':'请基于当前商品工作区绑定的 UK 店铺 GarveeHome_UK 与 ASIN B0GDX7PZDH 的最近 7 个完整数据日广告活动数据，进行一次全面广告诊断：分析整体 ACOS 和 ROAS、找出表现最差的广告活动、检查自动/手动投放结构比例，并验证诊断结果的逻辑一致性。',
'ad-keyword-cleanup':'请基于当前商品工作区绑定的 UK 店铺 GarveeHome_UK 与 ASIN B0GDX7PZDH 最近 7 个完整数据日的关键词数据，找出高花费低转化或无转化的关键词、ACOS 严重超标的关键词、表现优异但预算受限的关键词，并给出是否否定的建议。',
'ad-position-analysis':'请基于当前商品工作区绑定的 UK 店铺 GarveeHome_UK 与 ASIN B0GDX7PZDH 最近 7 个完整数据日的 TOS/ROS/PP 广告位数据，对比不同位置的转化率和 CPA，说明 ACOS 偏高的主要位置，并建议如何调整竞价以优化效率。',
'keyword-str-analysis':'请使用当前商品工作区可见的 UK 店铺 GarveeHome_UK 与 ASIN B0GDX7PZDH 最近 7 个完整数据日 Search Term 数据，提取高转化低 ACOS 的机会词、识别不相关或纯烧钱的无效词，并按用户搜索意图对主要出单词进行分类。'}
for x in templates:
 cases.append({'id':'ws-template-'+re.sub(r'[^a-z0-9]+','-',x['id'].lower()).strip('-'),'group':'template','name':x.get('title'),'target':x.get('title'),'description':x.get('description'),'prompt':overrides[x['id']]+' '+base_input+direct,'source':'cloud home-scenarios / '+x['id'],'sourceId':x['id'],'originalPrompt':x.get('prompt')})
inventory={'generated_at':'2026-12-02T00:00:00Z','scope':'workspace plugin bundle only',
 'runtime':{'api_codex_plugins':runtime,'latest_pointer':latest,'versions_current':[x for x in versions if x.get('current')],'note':'runtime reports pinned 0.3.14 while versions current/latest pointer is 0.3.16; workspace plugin version is 0.3.14 in both, so workspace bundle content is the evaluation baseline.'},
 'plugin':json.loads(files['luckee-workspace/.codex-plugin/plugin.json']),
 'skills':[{'name':s,'source':'luckee-workspace/skills/'+s+'/SKILL.md'} for s in skills],
 'mcpServers':[{'name':n,'route':c.get('x-luckee-route'),'url':c.get('url'),'required':c.get('required'),'source':'luckee-workspace/.mcp.json'} for n,c in mcp.items()],
 'templates':[{'id':x['id'],'title':x.get('title'),'executionTarget':x.get('executionTarget'),'source':'cloud home-scenarios'} for x in templates],
 'counts':{'skills':len(skills),'mcpServers':len(mcp),'templates':len(templates),'totalCases':len(cases)}}
(Path('/tmp')/'w-goal-inventory.json').write_text(json.dumps(inventory,ensure_ascii=False,indent=2))
(OUT/'inventory.json').write_text(json.dumps(inventory,ensure_ascii=False,indent=2))
(OUT/'cases.json').write_text(json.dumps({'at':'2026-12-02T00:00:00Z','workspaceId':'amazon-ad-b0gdx7pzdh','total':len(cases),'cases':cases},ensure_ascii=False,indent=2))
print('cases',len(cases),'skills',len(skills),'mcp',len(mcp),'templates',len(templates))

