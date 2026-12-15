import numpy as np, cv2
from PIL import Image
D='/tmp/claude-0/s/324161203878/scratchpad/art/'
rng=np.random.default_rng(21)
base=np.asarray(Image.open(D+'oleo_perfil.png').convert('RGB')).astype(np.float32)
S=base.shape[0]
def fbm(h,w,octaves=6,base_=4,seed=0):
    r=np.random.default_rng(seed); out=np.zeros((h,w),np.float32); amp=1; tot=0
    for o in range(octaves):
        n=base_*2**o; out+=amp*cv2.resize(r.random((n,n)).astype(np.float32),(w,h),interpolation=cv2.INTER_CUBIC); tot+=amp; amp*=.5
    return out/tot
yy,xx=np.mgrid[0:S,0:S]/S
n=fbm(S,S,7,4,5)
w=fbm(S,S,4,3,8)
# distance to edge, weighted: stronger at bottom and corners, light at top
de=np.minimum.reduce([xx,1-xx,yy*1.6,(1-yy)*0.8])
corner=np.exp(-((np.minimum(xx,1-xx))**2+(np.minimum(yy,1-yy))**2)/0.06)
edgef=np.clip(1-de/0.22,0,1)**1.6+corner*0.35
dens=np.clip(edgef*1.1+(n-0.5)*1.1+(w-0.5)*0.4-0.35,0,1)
A=np.clip(dens*1.5,0,0.82)
A=cv2.GaussianBlur(A,(0,0),4)
# shading: light from upper right
sh=cv2.warpAffine(dens.astype(np.float32),np.float32([[1,0,-8],[0,1,10]]),(S,S),borderMode=cv2.BORDER_REPLICATE)
lit=np.clip(0.65+(dens-sh)*4+(n-0.5)*0.5,0,1)[...,None]
hi=np.array([255,249,238],np.float32); md=np.array([240,220,200],np.float32); lo=np.array([175,165,190],np.float32)
layer=np.where(lit>0.5,md+(hi-md)*(lit-0.5)*2,lo+(md-lo)*lit*2)
out=base*(1-A[...,None])+layer*A[...,None]
# paint-ify the clouds (brushy) and keep the photo painting as is
o8=np.clip(out,0,255).astype(np.uint8)
oil=cv2.xphoto.oilPainting(o8,6,1).astype(np.float32)
m=np.clip(cv2.GaussianBlur(A,(0,0),8)*1.3,0,1)[...,None]
out=out*(1-m)+oil*m
# canvas texture over everything
weave=np.sin(np.arange(S)*2*np.pi/5)[None,:]*np.sin(np.arange(S)*2*np.pi/5)[:,None]
out*=(1+weave[...,None]*0.025+(fbm(S,S,4,128,9)[...,None]-0.5)*0.06)
Image.fromarray(np.clip(out,0,255).astype(np.uint8)).save(D+'perfil_nuvens_borda.png'); print('ok')
