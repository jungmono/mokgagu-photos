"""여러 러너가 받은 몫(out/shard*.json)을 합친다: 실패 기록 합치기, 같은 사진이 세 유물 이상이면(기관 로고 등) 지우고 placeholder로, 남은 수 계산."""
import glob, json, os
todo = json.load(open('tools/emu_open_todo.json'))
FAIL = 'tools/emu_open_fail.json'
fail = json.load(open(FAIL)) if os.path.exists(FAIL) else {}
md5, got = {}, 0
for f in glob.glob('out/shard*.json'):
    d = json.load(open(f)); got += d['got']
    fail.update(d['fail'])
    for k, v in d['md5'].items():
        md5.setdefault(k, []).extend(v)
for p in list(fail):
    if os.path.exists(f'photos/emuseum/{p}.jpg') and fail[p] in ('blocked', 'error'):
        fail.pop(p)
for k, pids in md5.items():
    if len(pids) >= 3:
        for p in pids:
            for f in (f'photos/emuseum/{p}.jpg', f'thumbs/emu/{p}.jpg'):
                if os.path.exists(f):
                    os.remove(f)
            fail[p] = 'placeholder'
json.dump(fail, open(FAIL, 'w'), ensure_ascii=False, indent=0)
left = sum(1 for p in todo if not os.path.exists(f'photos/emuseum/{p}.jpg') and fail.get(p) not in ('noimg', 'placeholder'))
print(f'이번에 {got}장, 남은 것 {left}, 원문에도 사진 없음 {sum(1 for v in fail.values() if v == "noimg")}, 자리표시 {sum(1 for v in fail.values() if v == "placeholder")}')
with open(os.environ.get('GITHUB_OUTPUT', os.devnull), 'a') as o:
    o.write(f'more={"yes" if left and got else "no"}\n')
