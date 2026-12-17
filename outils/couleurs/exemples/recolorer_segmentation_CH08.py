import sys, subprocess, numpy as np, cv2, mediapipe as mp
from mediapipe.tasks import python as mpp
from mediapipe.tasks.python import vision
src, dst = sys.argv[1], sys.argv[2]
TEST = [float(x) for x in sys.argv[3:]]  # instants à traiter seulement (essai)
W, H = 1080, 1920
LT, AT, BT = 188.0, 135.5, 142.0
seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
    base_options=mpp.BaseOptions(model_asset_path='seg.tflite'), output_category_mask=True))
CUTS = [0, 1.033, 1.667, 5.767, 6.833, 8.233, 10.0]
K = np.ones
def classes(img):
    sm = cv2.resize(img, (512, 512), interpolation=cv2.INTER_AREA)
    r = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(cv2.cvtColor(sm, cv2.COLOR_BGR2RGB))))
    c = np.array(r.category_mask.numpy_view()).reshape(512, 512)
    return cv2.resize(c, (W, H), interpolation=cv2.INTER_NEAREST)
def traiter(img, t, st):
    c = classes(img)
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    L, a, b = lab[..., 0], lab[..., 1] - 128, lab[..., 2] - 128
    ch = np.hypot(a, b); hue = np.degrees(np.arctan2(b, a))
    excl = cv2.dilate(np.isin(c, [1, 2, 3, 5]).astype(np.uint8), K((7, 7), np.uint8)) > 0
    if t < CUTS[1]:   # plan 0 : châle soulevé, la segmentation ne le voit pas -> couleur seule
        m0 = (hue > 6) & (hue < 40) & (ch > 13) & (L > 40)
        m0[:170] = False
    else:
        cloth = cv2.morphologyEx((c == 4).astype(np.uint8), cv2.MORPH_CLOSE, K((25, 25), np.uint8))
        near = cv2.dilate(cloth, K((61, 61), np.uint8)) > 0
        m0 = ((cloth > 0) & (ch > 10) & (L > 45)) | (near & np.isin(c, [0, 4]) & (hue > -45) & (hue < 42) & (ch > 9) & (L > 80) & (c != 4) & (cloth == 0) & False)
        m0 |= near & (c == 0) & (hue > -45) & (hue < 42) & (ch > 10) & (L > 80)
    m0 &= ~excl
    m = m0.astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, K((3, 3), np.uint8))
    mf = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 0.8)
    if m.sum() > 500:
        Lm = float(np.median(L[m > 0])); am = float(np.median(a[m > 0])); bm = float(np.median(b[m > 0]))
        if st.get('shot') == shot_of(t) and 'Lm' in st:
            Lm = 0.85 * st['Lm'] + 0.15 * Lm; am = 0.85 * st['am'] + 0.15 * am; bm = 0.85 * st['bm'] + 0.15 * bm
        st.update(Lm=Lm, am=am, bm=bm, shot=shot_of(t))
    elif 'Lm' in st: Lm, am, bm = st['Lm'], st['am'], st['bm']
    else: return img
    gain = float(np.clip(LT / max(Lm, 1), 0.92, 1.18))
    Ln = np.clip(L * gain, 0, 255)                      # luminance d'origine, détail intact (gain constant)
    an = np.clip((AT - 128) + (a - am) * 0.35 + 128, 0, 255)   # teinte nouvelle, léger détail de teinte gardé
    bn = np.clip((BT - 128) + (b - bm) * 0.35 + 128, 0, 255)
    new = cv2.cvtColor(np.dstack([Ln, an, bn]).astype(np.uint8), cv2.COLOR_LAB2BGR).astype(np.float32)
    return (img.astype(np.float32) * (1 - mf[..., None]) + new * mf[..., None]).round().astype(np.uint8)
def shot_of(t): return max(i for i, c in enumerate(CUTS) if t >= c - 1e-6)
rd = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', src, '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
if TEST:
    for t in TEST:
        b = subprocess.run(['ffmpeg','-v','error','-ss',str(t),'-i',src,'-frames:v','1','-f','rawvideo','-pix_fmt','bgr24','-'],capture_output=True).stdout
        img = np.frombuffer(b, np.uint8).reshape(H, W, 3).copy()
        cv2.imwrite(f'f/t5_{t}.png', traiter(img, t, {}))
    sys.exit()
wr = subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264','-qp','0','-preset','ultrafast','-pix_fmt','yuv444p',dst], stdin=subprocess.PIPE)
k = 0; st = {}
while True:
    b = rd.stdout.read(W*H*3)
    if len(b) < W*H*3: break
    t = k/30; k += 1
    if t >= 10.0: break
    img = np.frombuffer(b, np.uint8).reshape(H, W, 3).copy()
    wr.stdin.write((img if t < 1.0 else traiter(img, t, st)).tobytes())
wr.stdin.close(); wr.wait()
