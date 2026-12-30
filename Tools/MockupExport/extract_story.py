# 목업에서 뽑은 파일(house_dump.html)에서 이야기 글과 액자 그림을 유니티용으로 꺼낸다.
#   → Assets/_Project/Scripts/Demo/DemoGame.Lines.cs   목업의 LINES 전부 (이름|대사). 깨진 글자 비율(gb)은 줄 맨 앞에 ~0.8~ 처럼 적는다
#   → Assets/_Project/Textures/SP/House/T_SP_Pic_<이름>.png   거실 액자 그림 (평소: famRich·land1~3 / 바뀐 뒤: famPoor·real1~3)
# 사용: <블렌더 폴더>\5.2\python\bin\python.exe -X utf8 Tools/MockupExport/extract_story.py <house_dump.html>
import sys, os, re, json, base64, html
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
raw = open(sys.argv[1], encoding='utf-8', errors='ignore').read()
D = json.loads(base64.b64decode(html.unescape(re.search(r'<pre id="spdump">([^<]+)</pre>', raw).group(1))).decode('utf-8'))
tex = os.path.join(ROOT, 'Assets', '_Project', 'Textures', 'SP', 'House'); os.makedirs(tex, exist_ok=True)
for k, url in D.get('pics', {}).items():
    p = os.path.join(tex, 'T_SP_Pic_%s.png' % k); data = base64.b64decode(url.split(',', 1)[1])
    if not os.path.exists(p) or open(p, 'rb').read() != data: open(p, 'wb').write(data)
BS, DQ = chr(92), chr(34)


def esc(t): return t.replace(BS, BS + BS).replace(DQ, BS + DQ).replace('\n', BS + 'n')


out = ['// 자동 생성 파일 — 손으로 고치지 말 것. 목업(SP_1-1_mockup.html)의 LINES를 Tools/MockupExport/extract_story.py가 옮긴 것.',
       '// 글을 고치려면 목업을 고치고 다시 뽑는다: sh Tools/MockupExport/export_house.sh <폴더> → extract_story.py <폴더>/house_dump.html',
       'namespace Liminal.Demo', '{', '    /// <summary>목업의 대사·지문 (이름|글). 줄 맨 앞의 ~0.8~ = 깨진 글자의 비율 (깨진 엄마의 말).</summary>', '    public static class Lines', '    {']
for key, ls in D['lines'].items():
    if not isinstance(ls, list): continue
    items = ', '.join('%s%s|%s%s%s' % (DQ, esc(l.get('who') or ''), ('~%g~' % l['gb']) if l.get('gb') else '', esc(l['t']), DQ) for l in ls if isinstance(l, dict) and 't' in l)
    out.append('        public static readonly string[] %s = { %s };' % (re.sub(r'\W', '_', key), items))
out += ['    }', '}', '']
p = os.path.join(ROOT, 'Assets', '_Project', 'Scripts', 'Demo', 'DemoGame.Lines.cs')
open(p, 'w', encoding='utf-8', newline='\n').write('\n'.join(out))
print('LINES', len(D['lines']), 'PICS', list(D.get('pics', {}).keys()), 'rigs', list(D['rigs'].keys()))
