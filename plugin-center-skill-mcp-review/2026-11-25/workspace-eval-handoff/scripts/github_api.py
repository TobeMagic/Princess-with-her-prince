import subprocess,sys,json,urllib.request,urllib.error
raw=subprocess.run(['git','credential','fill'],input='protocol=https\nhost=github.com\n\n',text=True,capture_output=True,check=True).stdout
token=''
for line in raw.splitlines():
 if line.startswith('password='):token=line.split('=',1)[1]
if not token:raise SystemExit('missing credential')
url='https://api.github.com'+sys.argv[1]
req=urllib.request.Request(url,headers={'Accept':'application/vnd.github+json','Authorization':'Bearer '+token,'X-GitHub-Api-Version':'2022-11-28','User-Agent':'workspace-eval-report'})
try:
 with urllib.request.urlopen(req,timeout=30) as resp:print(resp.read().decode())
except urllib.error.HTTPError as e:print(json.dumps({'error_status':e.code,'body':e.read().decode()[:1000]}))
