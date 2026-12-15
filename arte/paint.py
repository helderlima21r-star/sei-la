import numpy as np, cv2, random
from PIL import Image
D='/tmp/claude-0/s/324161203878/scratchpad/art/'
rng=np.random.default_rng(5); random.seed(5)
orig=np.asarray(Image.open('/root/.claude/uploads/fca23b09-ac77-54ef-b08f-d3d3b1db5d29/ec5be74d-image.png').convert('RGB'))
img=orig[345:2262,0:1179].copy()          # remove Instagram UI
# remove heart sticker
m=np.zeros(img.shape[:2],np.uint8); cv2.circle(m,(223,1973-345),70,255,-1); cv2.rectangle(m,(215,1655),(370,1735),255,-1)
img=cv2.inpaint(img,m,9,cv2.INPAINT_TELEA)
# upscale for brush resolution
sc=1.0
H,W=img.shape[:2]
# subject mask for finer detail
from rembg import remove, new_session
cut=np.asarray(remove(Image.fromarray(img),session=new_session('birefnet-portrait')))[...,3]
detail=cv2.GaussianBlur(cut.astype(np.float32)/255,(0,0),15)
face=np.zeros((H,W),np.float32); cv2.ellipse(face,(600,940),(200,230),0,0,360,1,-1)
face=cv2.GaussianBlur(face,(0,0),30)

# ---- oil grade: denoise, lift blacks warm, richer mids
src=cv2.bilateralFilter(img,9,40,9).astype(np.float32)
lum=src.mean(-1,keepdims=True)/255
src=src*0.85+np.array([30,24,22])            # lifted, warm shadows
src=src+(lum**1.5)*np.array([22,14,-6])       # warm highlights
s_l=src.mean(-1,keepdims=True); src=s_l+(src-s_l)*1.3
sh=np.clip(1-lum*2,0,1); src=src+sh*np.array([-8,0,18])
src=np.clip(src,0,255).astype(np.float32)

paint=cv2.GaussianBlur(src,(0,0),25).astype(np.float32); HM=np.zeros((H,W),np.float32)
def layer(R,thresh,maxlen,keep):
    ref=cv2.GaussianBlur(src,(0,0),R*0.5+0.5); L=ref.mean(-1)
    gx=cv2.GaussianBlur(cv2.Sobel(L,cv2.CV_32F,1,0,ksize=3),(0,0),R*0.6+1)
    gy=cv2.GaussianBlur(cv2.Sobel(L,cv2.CV_32F,0,1,ksize=3),(0,0),R*0.6+1)
    diff=np.linalg.norm(paint-ref,axis=-1); st=[]; step=max(1,int(R*0.9))
    for y in range(0,H,step):
        for x in range(0,W,step):
            a=diff[y:y+step,x:x+step]
            if a.mean()>thresh:
                iy,ix=np.unravel_index(np.argmax(a),a.shape); py,px=y+iy,x+ix
                if keep(py,px): st.append((py,px))
    random.shuffle(st)
    for sy,sx in st:
        col=ref[sy,sx]*rng.uniform(0.94,1.06)+rng.normal(0,4,3)
        pts=[(sx,sy)]; x,y=float(sx),float(sy); d0=(0.,0.)
        for k in range(maxlen):
            ix,iy=int(np.clip(x,0,W-1)),int(np.clip(y,0,H-1))
            if k>1 and np.linalg.norm(ref[iy,ix]-col)>np.linalg.norm(paint[iy,ix]-col)+10: break
            g1,g2=gx[iy,ix],gy[iy,ix]; mg=np.hypot(g1,g2)
            dx,dy=(d0 if mg<1e-3 and any(d0) else ((1.,.2) if mg<1e-3 else (-g2/mg,g1/mg)))
            if dx*d0[0]+dy*d0[1]<0: dx,dy=-dx,-dy
            if k: dx,dy=0.6*dx+0.4*d0[0],0.6*dy+0.4*d0[1]
            n=np.hypot(dx,dy)+1e-6; dx,dy=dx/n,dy/n
            x+=R*dx; y+=R*dy; pts.append((int(x),int(y))); d0=(dx,dy)
        P=np.array(pts,np.int32)
        cv2.polylines(paint,[P],False,col.tolist(),max(1,R),cv2.LINE_AA)
        cv2.polylines(HM,[P],False,float(rng.uniform(0.2,0.5)),max(1,R),cv2.LINE_AA)
        if R>=4:
            for b in range(max(2,R//3)):
                o=rng.integers(-R//2,R//2+1,2)
                cv2.polylines(HM,[P+o],False,float(rng.uniform(0.6,1.0)),1,cv2.LINE_AA)
                cv2.polylines(paint,[P+o],False,np.clip(col*rng.uniform(0.88,1.12),0,255).tolist(),1,cv2.LINE_AA)
    return len(st)
allk=lambda y,x:True
print(layer(24,16,12,allk))
print(layer(12,14,10,allk))
print(layer(6,12,8,allk))
print(layer(4,16,6,lambda y,x: detail[y,x]>0.2 or rng.random()<0.35))
print(layer(2,14,4,lambda y,x: face[y,x]>0.15 or (detail[y,x]>0.5 and rng.random()<0.5)))
p8=np.clip(paint,0,255).astype(np.uint8)
sm=cv2.xphoto.oilPainting(p8,4,1).astype(np.float32)
bl=(1-face*0.7)[...,None]*0.6
paint=paint*(1-bl)+sm*bl
# keep likeness in face a little
fc=(face*0.22)[...,None]; paint=paint*(1-fc)+src*fc
# impasto lighting + canvas
Hs=cv2.GaussianBlur(HM,(0,0),0.8)
emb=cv2.filter2D(Hs,-1,np.array([[-1,-1,0],[-1,0,1],[0,1,1]],np.float32))
paint*=(1+np.clip(emb,-1,1)[...,None]*0.07)
weave=np.sin(np.arange(W)*2*np.pi/5)[None,:]*np.sin(np.arange(H)*2*np.pi/5)[:,None]
tex=cv2.resize(rng.random((H//3,W//3)).astype(np.float32),(W,H))-0.5
paint*=(1+weave[...,None]*0.03+tex[...,None]*0.08)
yy,xx=np.mgrid[0:H,0:W]; v=np.exp(-(((xx/W-0.5)**2)/0.35+((yy/H-0.55)**2)/0.45))[...,None]
paint=paint*(0.75+0.25*v)*np.array([1.02,1.0,0.93])
out=Image.fromarray(np.clip(paint,0,255).astype(np.uint8))
out.save(D+'oleo_inteira.png')
# square crop for profile, centered on him
s=W; top=int(np.clip(940-s*0.5,0,H-s)); out.crop((0,top,W,top+s)).resize((1080,1080),Image.LANCZOS).save(D+'oleo_perfil.png')
print('done',out.size)
