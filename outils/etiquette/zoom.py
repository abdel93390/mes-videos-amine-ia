import sys, subprocess, numpy as np, cv2
src, n, x0, y0, w, h, out = sys.argv[1], int(sys.argv[2]), *map(int, sys.argv[3:7]), sys.argv[7]
p = subprocess.run(['ffmpeg','-v','error','-i',src,'-vf',f"select='eq(n\\,{n})'",'-vsync','0','-frames:v','1','-f','rawvideo','-pix_fmt','bgr24','-'],capture_output=True).stdout
f = np.frombuffer(p,np.uint8).reshape(640,360,3)[y0:y0+h, x0:x0+w]
z = max(2, min(6, 700//max(w,h)))
im = cv2.resize(f, None, fx=z, fy=z, interpolation=cv2.INTER_NEAREST)
st = 10
for yy in range((y0//st+1)*st, y0+h, st):
    c = (0,255,255) if yy%50==0 else (110,110,110); cv2.line(im,(0,(yy-y0)*z),(w*z,(yy-y0)*z),c,1)
    if yy%20==0: cv2.putText(im,str(yy),(2,(yy-y0)*z-2),0,0.4,(0,255,0),1)
for xx in range((x0//st+1)*st, x0+w, st):
    c = (0,255,255) if xx%50==0 else (110,110,110); cv2.line(im,((xx-x0)*z,0),((xx-x0)*z,h*z),c,1)
    if xx%20==0: cv2.putText(im,str(xx),((xx-x0)*z+2,12),0,0.4,(0,255,0),1)
cv2.putText(im,f'n={n}',(4,h*z-6),0,0.5,(0,0,255),1)
cv2.imwrite(out, im)
