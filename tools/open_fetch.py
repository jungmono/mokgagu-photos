"""해외 공개(CC0 등) 박물관 사진 받기(GitHub Actions용) — tools/open_todo.json 의 {key, urls} 마다 urls 를 차례로 받아
photos/open/<key>.jpg(긴 변 1600px)와 thumbs/open/<key>.jpg(520×400 안)로 저장. 못 받은 것은 tools/open_fail.json."""
import io, json, os, time
import requests
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
todo = json.load(open('tools/open_todo.json'))
os.makedirs('photos/open', exist_ok=True); os.makedirs('thumbs/open', exist_ok=True)
s = requests.Session(); s.headers.update({'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36', 'AIC-User-Agent': 'mokgagu-portal (non-commercial study site)', 'Accept': 'image/avif,image/webp,image/*,*/*;q=0.8'})
fail, got = {}, 0
for t in todo:
    k = t['key']
    if os.path.exists(f'photos/open/{k}.jpg'):
        continue
    ok = False
    for u in t['urls']:
        try:
            r = s.get(u, timeout=120)
            if r.status_code != 200:
                fail[k] = f'{r.status_code} {u}'; continue
            im = Image.open(io.BytesIO(r.content)); im.load(); im = im.convert('RGB')
            if min(im.size) < 150:
                fail[k] = 'too small'; continue
            b = im.copy(); b.thumbnail((1600, 1600)); b.save(f'photos/open/{k}.jpg', quality=85)
            th = im.copy(); th.thumbnail((520, 400)); th.save(f'thumbs/open/{k}.jpg', quality=80)
            ok = True; got += 1; fail.pop(k, None); break
        except Exception as e:  # noqa: BLE001
            fail[k] = f'error {type(e).__name__} {u}'
    time.sleep(0.5)
json.dump(fail, open('tools/open_fail.json', 'w'), ensure_ascii=False, indent=0)
print(f'받음 {got}, 실패 {len(fail)}')
for k, v in fail.items():
    print(' ', k, v)
