import sys, subprocess, numpy as np, cv2, mediapipe as mp
from mediapipe.tasks import python as mpp
from mediapipe.tasks.python import vision
src, dst, cible = sys.argv[1], sys.argv[2], sys.argv[3]
W, H, FPS = 1080, 1920, 30
CIB = {'beige': (215, 132, 140), 'vert': (139, 126, 155), 'bordeaux': (94, 159, 147)}
seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
    base_options=mpp.BaseOptions(model_asset_path='seg.tflite'), output_category_mask=True))
CUTS = [0, 1.667, 6.7, 7.233, 8.967, 11.467, 99]
Lt, at, bt = CIB[cible]; Lt = 192; at = 134; bt = 149
rd = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', src, '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
wr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '30', '-i', '-',
                       '-c:v', 'libx264', '-qp', '0', '-preset', 'ultrafast', '-pix_fmt', 'yuv444p', dst], stdin=subprocess.PIPE)
k = 0; prev = None; prevshot = -1
while True:
    b = rd.stdout.read(W * H * 3)
    if len(b) < W * H * 3: break
    t = k / FPS; k += 1
    shot = max(i for i, c in enumerate(CUTS) if t >= c - 1e-6)
    if t >= CUTS[5]: wr.stdin.write(b); continue
    img = np.frombuffer(b, np.uint8).reshape(H, W, 3)
    sm = cv2.resize(img, (512, 512), interpolation=cv2.INTER_AREA)
    r = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(cv2.cvtColor(sm, cv2.COLOR_BGR2RGB))))
    c = cv2.resize(np.array(r.category_mask.numpy_view()), (W, H), interpolation=cv2.INTER_NEAREST)
    cloth = (c == 4).astype(np.uint8)
    nonc = np.isin(c, [1, 3]).astype(np.uint8)
    skin2 = (c == 2).astype(np.uint8)
    if shot == -1:   # châle soulevé : tout ce qui n'est ni visage, ni peau, ni cheveux
        cloth = np.ones_like(cloth)
    else:
        cloth = cv2.morphologyEx(cloth, cv2.MORPH_CLOSE, np.ones((41, 41), np.uint8))
    lab = cv2.cvtColor(cv2.GaussianBlur(img, (0, 0), 1.0), cv2.COLOR_BGR2LAB).astype(np.float32)
    labn = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    L, a, bb = lab[..., 0], lab[..., 1] - 128, lab[..., 2] - 128
    Ln_, an_, bn_ = labn[..., 0], labn[..., 1] - 128, labn[..., 2] - 128
    ch = np.hypot(a, bb); hue = np.degrees(np.arctan2(bb, a))
    skin2 = cv2.dilate(skin2, np.ones((9, 9), np.uint8)) & (hue > 34).astype(np.uint8)
    nonc = cv2.dilate(nonc, np.ones((9, 9), np.uint8)) | skin2
    cloth = cloth & (1 - nonc)
    cloth = cv2.dilate(cloth, np.ones((5, 5), np.uint8)) & (1 - nonc)
    clothbase = cloth.copy()
    chm = np.clip((ch - 7) / 3, 0, 1) * np.clip((62 - ch) / 4, 0, 1)
    hm = np.clip((hue + 35) / 4, 0, 1) * np.clip(((54 if shot == 0 else 58) - hue) / 4, 0, 1)
    ext = (cv2.dilate(clothbase, np.ones((81, 81), np.uint8)) > 0) & (nonc == 0) & (hue > -35) & (hue < 41) & (ch > 8) & (ch < 50)
    cloth = (cloth | ext.astype(np.uint8))
    m = cloth.astype(np.float32) * chm * hm * np.clip((L - 45) / 10, 0, 1)
    m8 = cv2.morphologyEx((m * 255).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    m8 = cv2.morphologyEx(m8, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    m = cv2.GaussianBlur(m8.astype(np.float32) / 255, (0, 0), 0.8)
    if prev is not None and prevshot == shot: m = 0.85 * m + 0.15 * prev
    prev, prevshot = m, shot
    L0 = 165.0
    # luminance ORIGINALE (détail gardé) + décalage doux de moyenne ; teinte/saturation de la cible
    Ls = cv2.GaussianBlur(Ln_, (0, 0), 25)   # moyenne locale lente
    Lnew = np.clip(Ln_ + (Lt - L0) * 0.85, 0, 255)
    s_ = np.clip(Ls / L0, 0.6, 1.15)
    an = np.clip((at - 128) * s_ + 128 + (an_ - 22) * 0.12, 0, 255); bnn = np.clip((bt - 128) * s_ + 128 + (bn_ - 14) * 0.12, 0, 255)
    new = np.dstack([Lnew, an, bnn]).astype(np.uint8)
    rgb = cv2.cvtColor(new, cv2.COLOR_LAB2BGR).astype(np.float32)
    out = img.astype(np.float32) * (1 - m[..., None]) + rgb * m[..., None]
    wr.stdin.write(out.round().astype(np.uint8).tobytes())
wr.stdin.close(); wr.wait()
