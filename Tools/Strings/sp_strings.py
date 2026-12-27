# 게임 글(대사·조사 글·목표·버튼 안내·화면 글자)을 엑셀 표로 뽑고, 고친 표를 다시 넣는다.
#   파이썬은 블렌더에 든 것을 쓴다 (따로 설치할 것 없음):
#     뽑기:  <블렌더 폴더>\5.2\python\bin\python.exe -X utf8 Tools/Strings/sp_strings.py export Docs/SurplusPerson/SP_Strings.xlsx
#     넣기:  … sp_strings.py apply <고친 파일.xlsx>        (--dry 를 붙이면 바꾸지 않고 무엇이 바뀔지만 보여 준다)
#   글이 있는 곳: 목업(SP_1-1_mockup.html)과 유니티(Demo 스크립트·방 만드는 스크립트·SP_House.json). 같은 글은 표에서 한 줄이고, 넣을 때 두 곳을 같이 바꾼다.
#   넣기는 "지금 글"과 똑같은 글을 찾아 "고칠 글"로 바꾼다. 못 찾은 줄(숫자가 끼어드는 글 등)은 목록으로 알려 주니 손으로 고친다.
#   유니티 씬에는 글이 구워져 있으므로, 넣은 뒤 유니티에서 메뉴 Surplus Person > Build Demo Rooms 로 다시 만들어야 게임에 보인다.
import re, sys, os, zipfile, html
from xml.etree import ElementTree as ET

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
MOCK = 'Docs/SurplusPerson/SP_1-1_mockup.html'
UNITY = ['Assets/_Project/Scripts/Demo/DemoGame.Front.cs', 'Assets/_Project/Scripts/Demo/DemoGame.cs', 'Assets/_Project/Scripts/Editor/SPDemoRoomsBuilder.cs']
EXTRA = ['Assets/_Project/Meshes/SP/Environment/SP_House.json']      # 넣을 때만 같이 바꾸는 파일 (목업에서 뽑아 만든 것)
HAN = re.compile('[가-힣]')
SQ = r"'((?:[^'\\\n]|\\.)*)'"; DQ = r'"((?:[^"\\\n]|\\.)*)"'
HEAD = ['번호', '구분', '장면', '화자', '지금 글', '고칠 글', '쓰이는 곳', '메모']
SCENE = {'mom': '거실 — 엄마와 대화 (밥 먹으렴)', 'momWait': '거실 — 엄마 (먹기 전 다시 말 걸면)', 'momAfter': '거실 — 엄마 (먹은 뒤 말 걸면)', 'feast': '다이닝룸 — 진수성찬을 봄', 'meal': '다이닝룸 — 앉아서 깨작깨작',
         'hiDad': '서재 — 아빠에게 아침 인사', 'hiMihee': '언니 방 — 아침 인사·과일 부탁', 'miheeWait': '언니 방 — 과일 기다리는 언니', 'cleared': '다이닝룸 — 치워진 식탁', 'fridge': '다이닝룸 — 냉장고에서 과일',
         'picN_fam': '거실 액자 — 평소 그림: 가족사진', 'picN_p1': '거실 액자 — 평소 그림: 설산과 호수', 'picN_p2': '거실 액자 — 평소 그림: 꽃 언덕 위 저택', 'picN_p3': '거실 액자 — 평소 그림: 바다와 등대',
         'picR_fam': '거실 액자 — 바뀐 그림: 허름한 가족사진', 'picR_p1': '거실 액자 — 바뀐 그림: 달동네', 'picR_p2': '거실 액자 — 바뀐 그림: 골목과 대문', 'picR_p3': '거실 액자 — 바뀐 그림: 단칸방',
         'picOdd': '거실 액자 — 바뀐 그림을 처음 봤을 때', 'picMom': '거실 — 바뀐 액자를 본 뒤 엄마에게 말 걸면', 'momPic': '거실 — 엄마 (액자를 물어본 뒤 다시 말 걸면)', 'flick': '2층 — 깜빡임 뒤',
         'fruitTalk': '언니 방 — 과일을 줌·비싼 과일', 'miheePick': '언니 방 — 옷장 재촉', 'wardEmpty': '언니 방 — 텅 빈 옷장', 'miheeAnnoyed': '언니 방 — 짜증', 'hall': '2층 복도 — 혼잣말 (액자를 본 경우)', 'hallNoPic': '2층 복도 — 혼잣말 (액자를 안 본 경우)',
         'dizzy': '소희 방 — 어지러움', 'strange': '소희 방 — 낯선 방', 'roomEye': '소희 방 — 창밖의 붉은 눈', 'callFam': '소희 방 — 가족을 부름', 'sisFirst': '2층 — 언니부터 (계단 막힘)',
         'wallMihee': '언니 방 — 벽을 보는 언니', 'wallMom': '거실 — 벽을 보는 엄마', 'wallDad': '서재 — 벽을 보는 아빠', 'livEye': '거실 — 창밖의 붉은 눈', 'wallsEnd': '거실 — 나가야 해',
         'greet': '거실 — 아침 인사', 'alone': '가족이 나간 뒤', 'quiet': '가족이 나간 뒤', 'bell': '초인종', 'pizza': '피자 도착', 'ate': '피자를 먹음', 'full': '다 먹고 나서',
         'beep': '소희 방 — 경고음', 'eye': '창밖의 눈', 'locked': '잠긴 현관', 'monster': '괴물 등장', 'bedroom': '텅 빈 내 방', 'brDoor': '텅 빈 내 방 — 문 앞에서 망설임', 'grid': '현관 밖 그리드', 'back': '문 안으로 돌아옴',
         'search': '혼자 남음 — 문 열어 보기', 'mihee': '미희와 다시 만남', 'loopA': '복도 문 A 너머', 'doorB': '복도 문 B', 'study': '서재', 'guest': '손님방', 'flesh': '살덩이 방',
         'lab': '연구소', 'parents': '연구소 — 엄마 아빠', 'holo': '홀로그램', 'redEye': '붉은 눈', 'dad': '서재 — 일하는 아빠 (인사 뒤·전에 말 걸면)', 'brick': '벽돌 복도', 'hotel': '흑백 호텔', 'hotelLocked': '흑백 호텔 — 잠긴 문',
         'hotelOpen': '흑백 호텔 — 문 열림', 'stairs': '어둠 속 계단', 'wake1': '인큐베이터에서 눈뜸', 'wake2': '인큐베이터에서 눈뜸'}
SPOT = {'clock': '소희 방 — 알람시계', 'window': '소희 방 — 창문', 'wardrobe': '소희 방 — 옷장', 'mirror': '소희 방 — 거울'}
read = lambda p: open(os.path.join(ROOT, p), encoding='utf-8').read()


def code(line):
    """줄 끝의 // 설명을 뗀다"""
    m = re.search(r'(^|[\s;,{})\]])//', line)
    return line[:m.start() + len(m.group(1))] if m else line


def collect():
    rows = {}; order = []

    def add(kind, scene, who, text, where, memo=''):
        if not text.strip() or not (HAN.search(text) or text in ('……',)): return
        k = (who, text)
        if k not in rows: rows[k] = dict(kind=kind, scene=scene, who=who, text=text, where=[], memo=memo); order.append(k)
        r = rows[k]
        if where not in r['where']: r['where'].append(where)
        if scene and scene not in r['scene'].split(' / ') and r['kind'] == kind: r['scene'] = (r['scene'] + ' / ' + scene) if r['scene'] else scene

    # ---- 목업 ----
    lines = read(MOCK).split('\n'); key = ''; block = 0; js = False; ssc = ''
    for raw in lines:
        if '<script' in raw: js = True
        l = code(raw) if js else raw
        if not js:                                                   # 화면에 늘 놓여 있는 글자 (제목 화면, 스마트폰, 끝 화면 …)
            if re.search(r'class="(title|kicker|en|start|ph|ph-app|ph-item|ph-btn|ph-done|endcard|gameover|prompt)"|id="(title|over|endcard|phOrder|phDone|prompt)"|<h1>|<p>', raw) and 'data-a=' not in raw and '<button type="button" data-' not in raw:
                for m in re.finditer(r'>([^<>]*[가-힣][^<>]*)<', raw):
                    add('버튼 안내' if m.group(1).startswith('[E]') else '화면 글자', '제목 화면' if re.search(r'<h1>|<p>|class="start"', raw) else '스마트폰' if 'ph-' in raw else '끝 화면' if 'endcard' in raw else '잡혔을 때' if 'gameover' in raw else '', '', m.group(1), '목업')
            continue
        if 'const LINES={' in l: block = 1
        if 'Object.assign(LINES,{' in l: block = 2
        m = re.match(r'\s*(\w+):\[', l)
        if block and m: key = m.group(1)
        if block and re.match(r'\s*}\)?;', l): block = 0; key = ''
        duo = block == 1 and key != 'dad' and key in ('loopA', 'doorB', 'study', 'flesh', 'mihee', 'lab', 'parents', 'holo', 'redEye')
        sc = SCENE.get(key, key) + (' (본편용: 미희와 함께)' if duo else '') if block else ''
        for m in re.finditer(r"Lw\('([^']*)'," + SQ + r"\)|Ln\(" + SQ + r"\)", l):
            add('대사' if m.group(1) else '지문', sc, m.group(1) or '', m.group(2) if m.group(1) else m.group(3), '목업')
        sid = re.search(r"\{id:'(\w+)'", l)
        if sid: ssc = SPOT.get(sid.group(1), '')
        elif not re.match(r'\s*secret:', l): ssc = ''
        for m in re.finditer(r"\{(?:who:'([^']*)',)?t:" + SQ, l):
            sc2 = ssc or ('처음 눈뜸 — 혼잣말' if m.group(1) else '잠긴 문' if ('door(' in l or '.lines=' in l) else '')
            add('대사' if m.group(1) else '조사 글', sc2, m.group(1) or '', m.group(2), '목업')
        for m in re.finditer(r"\bgoal\(" + SQ + r"\)", l): add('목표', '', '', m.group(1), '목업')
        for m in re.finditer(r"\bgoal\([^()']*\?" + SQ, l): add('목표', '', '', m.group(1), '목업', '숫자(0/3)가 뒤에 붙는 글 — 넣을 때 손으로 고침')
        for m in re.finditer(r":" + SQ + r"\);return true;}", l): add('목표', '', '', m.group(1), '목업')
        for m in re.finditer(r"\bendCard\(" + SQ + r"\)", l): add('화면 글자', '끝 화면', '', m.group(1), '목업')
        for m in re.finditer(SQ, l):
            if m.group(1).startswith('[E] ') and not m.group(1).endswith(' '): add('버튼 안내', '', '', m.group(1), '목업')

    # ---- 유니티 ----
    for path in UNITY:
        name = os.path.basename(path); builder = 'Builder' in name
        for raw in read(path).split('\n'):
            l = code(raw); arr = re.search(r'string\[\] L(\w+) = ', l)
            for m in re.finditer(DQ, l):
                s = m.group(1); pre = l[max(0, m.start() - 24):m.start()]
                if not HAN.search(s) and s != '소희|……': continue
                if re.search(r'(Tooltip|Header|Log|LogWarning|LogError|StartsWith|Contains|Find|MenuItem|DisplayDialog)\($', pre) or re.search(r'(name|label) = \$?$', pre): continue
                if builder and not s.startswith('[E] '): continue
                if arr or re.search(r'Lock\([^)]*$', pre) or (re.match(r'[^|<>{}\[\]]{0,6}\|', s) and not s.startswith('[')):
                    who, _, t = s.partition('|'); k = arr.group(1)[0].lower() + arr.group(1)[1:] if arr else ''; k = {'alone': 'search', 'quiet': 'alone'}.get(k, k)
                    add('대사' if who else ('지문' if arr else '조사 글'), SCENE.get(k, k) if arr else '잠긴 문', who, t, '유니티')
                elif 'SetGoal(' in pre or 'Room(' in l[:m.start()]: add('목표', '', '', s, '유니티', '{ } 안은 숫자 자리 — 그대로 두세요' if '{' in s else '')
                elif s.startswith('[E] '): add('버튼 안내', '', '', s, '유니티', '{ } 안은 이름 자리 — 그대로 두세요' if '{' in s else '')
                elif '.text = ' in pre: add('화면 글자', '스마트폰' if 'phone' in pre else '잡혔을 때' if 'over' in pre else '끝 화면' if 'endCard' in pre else '', '', s, '유니티', '\\n = 줄바꿈, < > 안은 글자 크기·색 — 그대로 두세요' if ('\\n' in s or '<' in s) else '')
                elif 'Toast(' in pre: add('화면 글자', '흑백 호텔 — 주웠을 때 알림', '', s, '유니티', '{ } 안은 이름·숫자 자리 — 그대로 두세요')
    kinds = ['대사', '지문', '조사 글', '목표', '버튼 안내', '화면 글자']
    out = [rows[k] for k in order]
    talk = [r for r in out if r['kind'] in ('대사', '지문') and r['scene']]; rest = [r for r in out if r not in talk]
    return talk + sorted(rest, key=lambda r: kinds.index(r['kind']))


# ---------------- 엑셀 (xlsx를 직접 쓰고 읽는다 — 다른 설치 없이) ----------------

def col(i):
    s = ''
    while True:
        s = chr(65 + i % 26) + s; i = i // 26 - 1
        if i < 0: return s


def sheet_xml(table, widths, edit_col=None):
    x = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">',
         '<sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews><cols>']
    x += ['<col min="%d" max="%d" width="%s" customWidth="1"/>' % (i + 1, i + 1, w) for i, w in enumerate(widths)]
    x.append('</cols><sheetData>')
    for r, row in enumerate(table):
        x.append('<row r="%d">' % (r + 1))
        for c, v in enumerate(row):
            st = 1 if r == 0 else 3 if c == edit_col else 2
            x.append('<c r="%s%d" s="%d" t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>' % (col(c), r + 1, st, html.escape(str(v), quote=False)))
        x.append('</row>')
    x.append('</sheetData>')
    if edit_col is not None: x.append('<autoFilter ref="A1:%s%d"/>' % (col(len(table[0]) - 1), len(table)))
    x.append('</worksheet>')
    return ''.join(x)


STYLES = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
          '<fonts count="2"><font><sz val="11"/><name val="맑은 고딕"/></font><font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="맑은 고딕"/></font></fonts>'
          '<fills count="4"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill>'
          '<fill><patternFill patternType="solid"><fgColor rgb="FF5A3A3A"/></patternFill></fill><fill><patternFill patternType="solid"><fgColor rgb="FFFFF6D9"/></patternFill></fill></fills>'
          '<borders count="2"><border/><border><left style="thin"><color rgb="FFCCCCCC"/></left><right style="thin"><color rgb="FFCCCCCC"/></right><top style="thin"><color rgb="FFCCCCCC"/></top><bottom style="thin"><color rgb="FFCCCCCC"/></bottom></border></borders>'
          '<cellStyleXfs count="1"><xf/></cellStyleXfs><cellXfs count="4"><xf/>'
          '<xf fontId="1" fillId="2" borderId="1" applyFont="1" applyFill="1" applyBorder="1"><alignment vertical="center"/></xf>'
          '<xf borderId="1" applyBorder="1"><alignment vertical="top" wrapText="1"/></xf>'
          '<xf fillId="3" borderId="1" applyFill="1" applyBorder="1"><alignment vertical="top" wrapText="1"/></xf></cellXfs></styleSheet>')


def write_xlsx(path, sheets):
    """sheets: [(이름, 표, 칸 너비, 고칠 칸 번호)]"""
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
                   + ''.join('<Override PartName="/xl/worksheets/sheet%d.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' % (i + 1) for i in range(len(sheets))) + '</Types>')
        z.writestr('_rels/.rels', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr('xl/workbook.xml', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>'
                   + ''.join('<sheet name="%s" sheetId="%d" r:id="rId%d"/>' % (s[0], i + 1, i + 1) for i, s in enumerate(sheets)) + '</sheets></workbook>')
        z.writestr('xl/_rels/workbook.xml.rels', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   + ''.join('<Relationship Id="rId%d" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet%d.xml"/>' % (i + 1, i + 1) for i in range(len(sheets)))
                   + '<Relationship Id="rId%d" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>' % (len(sheets) + 1))
        z.writestr('xl/styles.xml', STYLES)
        for i, (name, table, widths, edit) in enumerate(sheets): z.writestr('xl/worksheets/sheet%d.xml' % (i + 1), sheet_xml(table, widths, edit))


def read_xlsx(path):
    """첫 시트를 [[칸…]…]으로 (엑셀이 다시 저장한 파일도 읽는다)"""
    N = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
    text = lambda e: ''.join(t.text or '' for t in e.iter(N + 't') if not any(p.tag == N + 'rPh' and t in list(p) for p in e.iter(N + 'rPh')))
    with zipfile.ZipFile(path) as z:
        shared = [text(si) for si in ET.fromstring(z.read('xl/sharedStrings.xml'))] if 'xl/sharedStrings.xml' in z.namelist() else []
        wb = ET.fromstring(z.read('xl/workbook.xml')); rid = wb.find(N + 'sheets')[0].get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')
        rels = ET.fromstring(z.read('xl/_rels/workbook.xml.rels')); target = next(r.get('Target') for r in rels if r.get('Id') == rid)
        sh = ET.fromstring(z.read('xl/' + target.lstrip('/').replace('xl/', '', 1)))
    out = []
    for row in sh.iter(N + 'row'):
        cells = {}
        for c in row.iter(N + 'c'):
            ref = re.match(r'[A-Z]+', c.get('r')).group(0); i = 0
            for ch in ref: i = i * 26 + ord(ch) - 64
            v = c.find(N + 'v'); t = c.get('t')
            cells[i - 1] = shared[int(v.text)] if t == 's' and v is not None else text(c.find(N + 'is')) if t == 'inlineStr' and c.find(N + 'is') is not None else (v.text if v is not None else '')
        out.append([cells.get(i, '') for i in range(max(cells) + 1)] if cells else [])
    return out


def export(path):
    rows = collect(); table = [HEAD]
    for i, r in enumerate(rows): table.append(['S%03d' % (i + 1), r['kind'], r['scene'], r['who'], r['text'], '', '·'.join(r['where']), r['memo']])
    guide = [['이 표를 쓰는 법'],
             ['① "고칠 글"(노란 칸)에만 새 글을 적으세요. 안 바꿀 줄은 비워 두면 됩니다.'],
             ['② "번호"와 "지금 글"은 고치지 마세요 — 이 두 칸으로 어느 글인지 찾습니다. 줄을 지우거나 순서를 바꾸는 건 괜찮습니다.'],
             ['③ 화자(말하는 사람)를 바꾸고 싶으면 "화자" 칸을 고쳐도 됩니다. 새 대사를 넣고 싶으면 맨 아래에 줄을 더하고 번호는 비운 채 장면·화자·고칠 글을 적으세요 (넣을 자리는 메모 칸에).'],
             ['④ 글 안의 \\n(줄바꿈), < >(글자 크기·색), { }(숫자 자리), [E](누르는 키)는 그대로 두세요.'],
             ['⑤ 다 고치면 파일을 저장해서 Claude에게 보내 주세요 (채팅에 파일을 끌어다 놓거나 파일 위치를 알려 주면 됩니다). 목업과 유니티 양쪽에 같이 넣습니다.'],
             [''],
             ['구분: 대사 = 인물이 하는 말 / 지문 = 말하는 사람 없는 설명 글 / 조사 글 = 물건·문을 조사하면 나오는 글 / 목표 = 화면 왼쪽 위 할 일 / 버튼 안내 = [E] 안내 / 화면 글자 = 제목·스마트폰·끝 화면'],
             ['쓰이는 곳: 목업 = 브라우저 목업에만, 유니티 = 유니티 데모에만, 목업·유니티 = 양쪽 (같이 바뀜)'],
             ['"본편용: 미희와 함께" 라고 적힌 장면은 지금 데모에는 안 나오고 목업에 남겨 둔 대사입니다.']]
    write_xlsx(path, [('글', table, [7, 10, 26, 8, 62, 62, 12, 34], 5), ('쓰는 법', guide, [150], None)])
    print('EXPORT', path, len(rows), '줄')
    for k in ('대사', '지문', '조사 글', '목표', '버튼 안내', '화면 글자'): print(' ', k, sum(r['kind'] == k for r in rows))


def apply(path, dry):
    t = read_xlsx(path); head = t[0]; ix = {h: head.index(h) for h in HEAD if h in head}; cur = {('S%03d' % (i + 1)): r for i, r in enumerate(collect())}
    files = {p: read(p) for p in [MOCK] + UNITY + EXTRA if os.path.exists(os.path.join(ROOT, p))}; files0 = dict(files); todo = []
    for row in t[1:]:
        g = lambda h: (row[ix[h]] if h in ix and ix[h] < len(row) else '').replace('\r\n', '\n').replace('\r', '\n')
        old, new, who, sid = g('지금 글'), g('고칠 글').strip('\n'), g('화자'), g('번호')
        was = next((r for r in cur.values() if r['text'] == old), None)
        if not sid and new: todo.append('새 줄 (손으로 넣기): [%s] %s: %s — %s' % (g('장면'), who, new, g('메모'))); continue
        if was and who != was['who'] and not any(r['text'] == old and r['who'] == who for r in cur.values()): todo.append('화자 바꿈 (손으로): %s %s → %s: %s' % (sid, was['who'], who, old))
        if not new or new == old: continue
        n = 0
        for p in files:
            s = files[p]
            for q in ("'", '"', '`'):
                esc = new.replace('\\' + q, q).replace(q, '\\' + q).replace('\n', '\\n')
                for a, b in ((q + old + q, q + esc + q), ('|' + old + q, '|' + esc + q)): n += s.count(a); s = s.replace(a, b)
            if p == MOCK: a, b = '>' + old + '<', '>' + html.escape(new, quote=False).replace('\n', '<br>') + '<'; n += s.count(a); s = s.replace(a, b)
            files[p] = s
        print(('바꿈 %d곳' % n) if n else '못 찾음', sid, '|', old[:40], '→', new[:40])
        if not n: todo.append('못 찾음 (손으로): %s %s → %s' % (sid, old, new))
    changed = [p for p in files if files[p] != files0[p]]
    if not dry:
        for p in changed: open(os.path.join(ROOT, p), 'w', encoding='utf-8', newline='').write(files[p])
    print('APPLY', '(시험)' if dry else '', '바뀐 파일:', changed or '없음')
    for x in todo: print('  손볼 것 —', x)


if __name__ == '__main__':
    if len(sys.argv) >= 3 and sys.argv[1] == 'export': export(sys.argv[2])
    elif len(sys.argv) >= 3 and sys.argv[1] == 'apply': apply(sys.argv[2], '--dry' in sys.argv)
    else: print(__doc__ or '쓰는 법: sp_strings.py export <파일.xlsx> | apply <파일.xlsx> [--dry]')
