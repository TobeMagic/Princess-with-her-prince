from pathlib import Path
from PIL import Image
import io,base64,json,re
ROOT=Path('/Users/casperdai/.codex/visualizations/2026/11/25/01a2109f-7b3c-7a63-a7a1-df61bd579d54')
OUT=ROOT/'workspace-eval-v3'
BASE='https://tobemagic.github.io/Princess-with-her-prince/plugin-center-skill-mcp-review/2026/11/25/workspace-eval-v3/'
cache=OUT/'screenshot-data-uris.json'
uris=json.loads(cache.read_text()) if cache.exists() else {}
# Generate compact JPEG previews as data URIs. Keep full evidence as local/remote PNG link for audit.
changed=False
for p in sorted(OUT.glob('*-thread-full.png')):
 if p.name in uris and uris[p.name].startswith('data:image/jpeg;base64,'):continue
 with Image.open(p) as im:
  im=im.convert('RGB')
  w,h=im.size
  maxw=900
  if w>maxw:
   h=round(h*maxw/w);w=maxw;im=im.resize((w,h),Image.Resampling.LANCZOS)
  buf=io.BytesIO();im.save(buf,format='JPEG',quality=68,optimize=True,progressive=True)
 uris[p.name]='data:image/jpeg;base64,'+base64.b64encode(buf.getvalue()).decode('ascii')
 changed=True
cache.write_text(json.dumps(uris))
# Patch local results.html: replace all remote PNG URLs in img src and data-shot with embedded data URI.
p=OUT/'results.html';s=p.read_text()
for name,uri in uris.items():
 remote=BASE+name
 s=s.replace('src="'+remote+'"','src="'+uri+'"')
 s=s.replace('data-shot="'+remote+'"','data-shot="'+uri+'"')
p.write_text(s)
# report-data note
dp=OUT/'report-data.json';d=json.loads(dp.read_text())
d['screenshotDelivery']={'mode':'inline-data-uri-preview','source':'local PNG long screenshots compressed to JPEG previews embedded in HTML','reason':'GitHub Pages returned 404 for PNG asset URLs despite blobs existing in repository','externalPngRetained':True}
dp.write_text(json.dumps(d,ensure_ascii=False,indent=2))
print('uris',len(uris),'changed',changed,'html_bytes',len(s),'remote_left',s.count(BASE))
