#!/bin/sh
# 목업의 집을 뽑아 <출력 폴더>/house_dump.html 로 받는다 (그 안의 <pre id="spdump"> = base64 JSON).
# 먼저 목업 서버(Tools/MockupServer/serve.ps1, 8765번)가 켜져 있어야 한다. 그다음 Tools/Blender/sp_house.py가 이 파일을 읽어 유니티용 FBX를 만든다.
# 사용: sh Tools/MockupExport/export_house.sh <출력 폴더>
OUT="${1:?출력 폴더를 적을 것}"; HERE="$(cd "$(dirname "$0")" && pwd -W 2>/dev/null || pwd)"
CHROME="/c/Program Files/Google/Chrome/Application/chrome.exe"
mkdir -p "$OUT"
"$CHROME" --headless=new --disable-gpu --use-angle=swiftshader --enable-unsafe-swiftshader --disable-web-security --allow-file-access-from-files \
  --user-data-dir="$OUT/chrome-profile" --window-size=960,720 --virtual-time-budget=20000 --dump-dom "file:///$HERE/export.html" > "$OUT/house_dump.html" 2>/dev/null
grep -o "SPDUMP_DONE[^<]*" "$OUT/house_dump.html" || echo "실패: 목업 서버가 켜져 있는지 확인"
ls -la "$OUT/house_dump.html"
