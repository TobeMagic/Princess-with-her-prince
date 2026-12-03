from pathlib import Path
import json,re,datetime
ROOT=Path('/Users/casperdai/.codex/visualizations/2026/11/25/01a2109f-7b3c-7a63-a7a1-df61bd579d54')
OUT=ROOT/'workspace-eval-v3'
probe=json.loads(Path('/tmp/ws_mcp_tools_schema.json').read_text())['tools']
# tool catalog for local/forwarded workspace servers from source constants / daemon catalog
source_tools={
'display-files':['display_files'],
'write-validated-json':['write_validated_json'],
'lingxing':['list_lingxing_accounts'],
'ads-strategy':['start_keyword_library','get_keyword_library_status','get_keyword_library_result','start_ads_strategy','get_ads_strategy_status','get_ads_strategy_result'],
'tune-ads':['start_tune_ads','get_tune_ads_status','send_tune_ads_message','wait_tune_ads','get_tune_ads_result','stop_tune_ads'],
'luckee_activity':['get_latest_activity','get_activity_observation','get_activity_series','list_activity_changes'],
'luckee-approvals':['sync_bundle_approvals'],
'luckee_email':['create_email'],
'luckee_scheduled_tasks':['list_scheduled_tasks','create_scheduled_task'],
'luckee_tracking_items':['list_tracking_items','get_tracking_item','create_tracking_item','update_tracking_state','append_timeline_entry'],
'skill_to_ui':probe.get('skill_to_ui',[]),
'amazon-product':probe.get('amazon-product',[]),
'sellersprite-mcp':probe.get('sellersprite-mcp',[]),
'sorftime-mcp':probe.get('sorftime-mcp',[]),
'sif-mcp':probe.get('sif-mcp',[]),
}
# Lingxing tool names from local source constants
ling=Path('/Users/casperdai/.codex/worktrees/skillhub-current-goal/luckee2.0/apps/backend/src/lingxing-mcp/mcp-extra.ts').read_text()
names=sorted(set(re.findall(r'"([a-z][a-z0-9_]+)"',ling)))
source_tools['lingxing']=['list_lingxing_accounts']+[x for x in names if x not in ['list_lingxing_accounts']]
# include all names from backend source toolCatalog constants where relevant
server_source={
'display-files':'workspace bundle local-file-tools.mjs / displayFilesTool',
'write-validated-json':'workspace bundle local-file-tools.mjs / writeJsonTool',
'lingxing':'workspace bundle lingxing-proxy.mjs + backend LINGXING_SNAPSHOT_TOOL_SUFFIXES',
'ads-strategy':'backend ads-strategy-mcp/mcp-server.ts / tools/list',
'tune-ads':'backend tune-ads-mcp/mcp-server.ts / tools/list',
'luckee_activity':'backend activity-mcp/mcp-server.ts / toolCatalog',
'luckee-approvals':'backend approvals/mcp-extra.ts / APPROVALS_MCP_TOOLS',
'luckee_email':'backend email-delivery/mcp-extra.ts / EMAIL_MCP_TOOLS',
'luckee_scheduled_tasks':'backend scheduled-tasks/mcp-extra.ts / SCHEDULED_TASKS_MCP_TOOLS',
'luckee_tracking_items':'backend tracking-items/mcp-extra.ts / TRACKING_ITEMS_MCP_TOOLS',
'skill_to_ui':'runtime tools/list / motse skill_to_ui MCP',
'amazon-product':'runtime tools/list / motse amazon-product MCP',
'sellersprite-mcp':'runtime tools/list / gateway sellersprite',
'sorftime-mcp':'runtime tools/list / gateway sorftime',
'sif-mcp':'runtime tools/list / gateway sif',
}
# Build catalog
items=[]
for server,tools in source_tools.items():
 for tool in tools:
  items.append({'server':server,'tool':tool,'target':server+' · '+tool,'source':server_source[server]})
# Trace hits from all current result files; use simple substring checks.
trace_hits=set()
texts=[]
for f in OUT.glob('*-result.json'):
 d=json.loads(f.read_text())
 texts.append('\n'.join(str(d.get(k) or '') for k in ['traceText','reply','visibleText']))
for item in items:
 needle=item['tool']
 for text in texts:
  if needle in text:
   trace_hits.add(item['server']+'::'+needle)
   break
for item in items:item['traceHit']=(item['server']+'::'+item['tool']) in trace_hits
inv={'generated_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'workspace MCP server named-tool inventory','servers':[{'name':s,'toolCount':len(source_tools[s]),'tools':source_tools[s],'source':server_source[s]} for s in source_tools],'totalTools':len(items),'items':items,'traceHits':sum(1 for x in items if x['traceHit']),'runtimeToolsListSource':'MCP initialize + tools/list against live 6466 workspace routes','note':'Runtime tools/list covers HTTP/gateway servers; local/forwarded server tools are attributed from workspace plugin bundle and backend toolCatalog constants.'}
(OUT/'tool-inventory.json').write_text(json.dumps(inv,ensure_ascii=False,indent=2))
print('servers',len(source_tools),'tools',len(items),'traceHits',inv['traceHits'])
for s,t in source_tools.items():print(s,len(t))
