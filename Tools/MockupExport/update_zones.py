# 목업에서 구역(범위)·카메라만 고쳤을 때: 집을 다시 굽지 않고(20분) 유니티용 집 정보(SP_House.json)의 구역 목록만 갈아 끼운다.
#   모양·물건·조사 자리·문이 바뀌었으면 이걸 쓰지 말고 sp_house.py로 통째로 다시 뽑을 것.
# 사용: sh Tools/MockupExport/export_house.sh <폴더> → <블렌더 폴더>\5.2\python\bin\python.exe -X utf8 Tools/MockupExport/update_zones.py <폴더>/house_dump.html
#   그 뒤 유니티에서 Surplus Person > Build Demo Rooms (구역은 씬에 구워져 있음)
import sys, os, re, json, base64, html
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
raw = open(sys.argv[1], encoding='utf-8', errors='ignore').read()
D = json.loads(base64.b64decode(html.unescape(re.search(r'<pre id="spdump">([^<]+)</pre>', raw).group(1))).decode('utf-8'))
p = os.path.join(ROOT, 'Assets', '_Project', 'Meshes', 'SP', 'Environment', 'SP_House.json')
s = open(p, encoding='utf-8', newline='').read()
H = json.loads(s)
old = {z['name']: z for z in H['zones']}
for z in D['zones']:
    o = old.pop(z['name'], None)
    if o is None: print('새 구역:', z['name'], z['x0'], z['z0'], z['x1'], z['z1'])
    elif o != z: print('바뀐 구역:', z['name'])
for n in old: print('없어진 구역:', n)
H['zones'] = D['zones']
# 원래 파일의 꼴(들여쓰기·줄바꿈)을 그대로 따른다
m = re.match(r'\{(\r?\n)( +)"', s)
out = json.dumps(H, ensure_ascii=False, indent=len(m.group(2)) if m else None, separators=None if m else (',', ':'))
if m and m.group(1) == '\r\n': out = out.replace('\n', '\r\n')
if s.endswith('\n') and not out.endswith('\n'): out += '\r\n' if s.endswith('\r\n') else '\n'
open(p, 'w', encoding='utf-8', newline='').write(out)
print('구역', len(H['zones']), '개 →', os.path.relpath(p, ROOT))
