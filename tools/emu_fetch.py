"""e뮤지엄 사진 받기(GitHub Actions용) — tools/emu_open_todo.json 의 relicId 마다 상세 쪽을 열고
그 쪽의 /IMG/ 원본을 Referer와 같은 쿠키로 받아 photos/emuseum/<id>.jpg(긴 변 1200px)와 thumbs/emu/<id>.jpg(520×400 안)로 저장.
이미 있는 것은 건너뜀. 막히면(500) 쉬었다가 쿠키를 새로 받음. 시간 한도(분)를 넘기면 멈추고 다음 실행 때 이어 함.
대상은 공공누리 표시가 있는 유물만(목록을 만들 때 거름). 사용: python tools/emu_fetch.py [분]"""
import hashlib, io, json, os, re, sys, time
import requests
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
B = 'https://www.emuseum.go.kr'
END = time.time() + 60 * float(sys.argv[1] if len(sys.argv) > 1 else 300)
todo = json.load(open('tools/emu_open_todo.json'))
os.makedirs('photos/emuseum', exist_ok=True)
os.makedirs('thumbs/emu', exist_ok=True)
FAIL = 'tools/emu_open_fail.json'
fail = json.load(open(FAIL)) if os.path.exists(FAIL) else {}
seen_md5 = {}


def sess():
    s = requests.Session()
    s.headers['User-Agent'] = 'Mozilla/5.0'
    for u in ('/status', '/headerSearch?detailFlag=false&facet5Lv1=PS09003'):
        try:
            s.get(B + u, timeout=30)
        except Exception:
            pass
    return s


def fetch(s, pid):
    ref = f'{B}/detail?relicId={pid}'
    h = s.get(ref, timeout=60).text
    urls = list(dict.fromkeys(re.findall(r'src="(/IMG/[^"]+)" alt="[^"]*?0번째 이미지"', h)))
    if not urls:
        return 'noimg'
    best, md5 = None, None
    for u in urls:
        r = s.get(B + u, headers={'Referer': ref}, timeout=120)
        if r.status_code != 200 or not r.headers.get('content-type', '').startswith('image'):
            continue
        try:
            im = Image.open(io.BytesIO(r.content))
            im.load()
        except Exception:
            continue
        if min(im.size) < 150:  # 「이미지가 없습니다」 자리표시(90px)
            continue
        if not best or im.size[0] * im.size[1] > best.size[0] * best.size[1]:
            best, md5 = im, hashlib.md5(r.content).hexdigest()
    if not best:
        return 'blocked'
    seen_md5.setdefault(md5, []).append(pid)
    im = best.convert('RGB')
    big = im.copy(); big.thumbnail((1200, 1200)); big.save(f'photos/emuseum/{pid}.jpg', quality=82)
    th = im.copy(); th.thumbnail((520, 400)); th.save(f'thumbs/emu/{pid}.jpg', quality=80)
    return 'ok'


s = sess()
got = streak = tried = blocked = 0
for pid in todo:
    if time.time() > END:
        break
    if os.path.exists(f'photos/emuseum/{pid}.jpg') or fail.get(pid) in ('noimg', 'placeholder'):
        continue
    tried += 1
    if got == 0 and tried >= 40 and blocked >= 30:
        print('처음 40점이 모두 막힘 — 이 컴퓨터에서는 못 받음', flush=True)
        break
    try:
        r = fetch(s, pid)
    except Exception:  # noqa: BLE001
        r = 'error'
    if r == 'ok':
        got += 1; streak = 0; fail.pop(pid, None)
        if got % 100 == 0:
            print('받음', got, flush=True)
    else:
        fail[pid] = r
        if r in ('blocked', 'error'):
            streak += 1; blocked += 1
            if streak >= 3:
                print('막힘 — 60초 쉼', flush=True)
                time.sleep(60); s = sess(); streak = 0
    time.sleep(1.0)
# 같은 사진이 세 유물 이상에 나오면(기관 로고 등) 지움
for md5, pids in seen_md5.items():
    if len(pids) >= 3:
        for p in pids:
            for f in (f'photos/emuseum/{p}.jpg', f'thumbs/emu/{p}.jpg'):
                if os.path.exists(f):
                    os.remove(f)
            fail[p] = 'placeholder'
json.dump(fail, open(FAIL, 'w'), ensure_ascii=False, indent=0)
left = sum(1 for p in todo if not os.path.exists(f'photos/emuseum/{p}.jpg') and fail.get(p) not in ('noimg', 'placeholder'))
print(f'이번에 {got}장, 남은 것 {left}, 원문에도 사진 없음 {sum(1 for v in fail.values() if v == "noimg")}', flush=True)
with open(os.environ.get('GITHUB_OUTPUT', os.devnull), 'a') as o:
    o.write(f'more={"yes" if left and got else "no"}\n')
