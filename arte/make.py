import numpy as np, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps, ImageChops
D='/tmp/claude-0/s/324161203878/scratchpad/art/'
W,H=1080,1350
random.seed(7); np.random.seed(7)
RED=(230,28,60); CREAM=(240,232,214)
anton=lambda s: ImageFont.truetype(D+'fonts/Anton-Regular.ttf',s)
mark=lambda s: ImageFont.truetype(D+'fonts/PermanentMarker-Regular.ttf',s)

photo=Image.open(D+'crop.png').convert('RGB')
cut=Image.open(D+'cut_birefnet-portrait.png').convert('RGBA')

# --- background: blown-up photo, duotone black->red, blurred
bg=photo.resize((int(923*1.6),int(1635*1.6))).crop((200,500,200+W,500+H))
g=ImageOps.grayscale(bg).filter(ImageFilter.GaussianBlur(6))
g=ImageOps.autocontrast(g,cutoff=2)
bg=ImageOps.colorize(g,(8,6,8),(120,14,30))
canvas=bg.convert('RGBA')

# vignette
v=Image.new('L',(W,H),0); vd=ImageDraw.Draw(v); vd.ellipse((-300,-200,W+300,H+250),fill=255)
v=v.filter(ImageFilter.GaussianBlur(180))
canvas=Image.composite(canvas,Image.new('RGBA',(W,H),(0,0,0,255)),v)

d=ImageDraw.Draw(canvas)
# --- giant title behind subject
def text_fit(txt,font,width):
    s=400
    while True:
        f=font(s); w=d.textlength(txt,font=f)
        if w<=width: return f
        s-=4
f=text_fit('NA PISTA',anton,W-60)
bb=d.textbbox((0,0),'NA PISTA',font=f)
tx=(W-(bb[2]-bb[0]))//2-bb[0]; ty=110-bb[1]
# outlined echo copies
for i,off in enumerate([260,130]):
    d.text((tx,ty+off),'NA PISTA',font=f,fill=None,stroke_width=2,stroke_fill=(240,232,214,90-i*20)) if False else None
layer=Image.new('RGBA',(W,H)); ld=ImageDraw.Draw(layer)
for off,a in [(300,70),(150,130)]:
    ld.text((tx,ty+off),'NA PISTA',font=f,fill=(0,0,0,0),stroke_width=3,stroke_fill=CREAM+(a,))
ld.text((tx,ty),'NA PISTA',font=f,fill=CREAM+(255,))
# chromatic split on title
r=layer.copy(); rr=Image.new('RGBA',(W,H))
red_tint=Image.new('RGBA',(W,H),RED+(255,)); red_tint.putalpha(layer.getchannel('A'))
canvas.alpha_composite(ImageChops.offset(red_tint,-8,4))
canvas.alpha_composite(layer)

# --- subject: scale and place bottom
sc=1.12
sub=cut.resize((int(cut.width*sc),int(cut.height*sc)),Image.LANCZOS)
bbox=sub.getbbox(); sub=sub.crop(bbox)
px=W-sub.width+40; py=H-sub.height+30
# contrast / grade subject
rgb=sub.convert('RGB'); a=sub.getchannel('A')
arr=np.asarray(rgb).astype(float)/255
arr=np.clip((arr-0.5)*1.15+0.5,0,1); arr[...,0]=np.clip(arr[...,0]*1.04,0,1); arr[...,2]*=0.95
rgb=Image.fromarray((arr*255).astype('uint8')); sub=rgb.convert('RGBA'); sub.putalpha(a)
# sticker outline + shadow
am=a.point(lambda x:255 if x>110 else 0)
outline=am.filter(ImageFilter.MaxFilter(23))
sh=Image.new('RGBA',sub.size,(0,0,0,0)); sh.putalpha(outline.filter(ImageFilter.GaussianBlur(25)).point(lambda x:int(x*0.8)))
canvas.alpha_composite(sh,(px+18,py+18))
ol=Image.new('RGBA',sub.size,CREAM+(255,)); ol.putalpha(outline)
canvas.alpha_composite(ol,(px,py))
sub.putalpha(ImageChops.multiply(a,am.filter(ImageFilter.MaxFilter(3))))
canvas.alpha_composite(sub,(px,py))

d=ImageDraw.Draw(canvas)
# --- marker scribbles
def rot_text(txt,font,fill,angle,pos,stroke=0,sf=None):
    t=Image.new('RGBA',(1400,400)); td=ImageDraw.Draw(t)
    td.text((20,20),txt,font=font,fill=fill,stroke_width=stroke,stroke_fill=sf)
    t=t.crop(t.getbbox()).rotate(angle,expand=True,resample=Image.BICUBIC)
    canvas.alpha_composite(t,pos)
rot_text('sem pressa,',mark(66),RED,-7,(36,760),3,(10,10,10))
rot_text('sem freio.',mark(66),RED,-7,(56,850),3,(10,10,10))
rot_text('x',mark(90),CREAM,-10,(905,520))

# arrow scribble pointing to subject
ad=ImageDraw.Draw(canvas)
pts=[(300,780),(340,820),(390,850),(440,860)]
pass #,fill=CREAM,width=6,joint='curve')


# --- small type details
sm=ImageFont.truetype('/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-ExtraBoldItalic.ttf',22)
d.text((40,36),'VOL.01 — 11.01.25',font=sm,fill=CREAM)
d.text((W-40,36),'Nº 0921 ///',font=sm,fill=CREAM,anchor='ra')
d.line([(40,74),(W-40,74)],fill=CREAM,width=2)
# red label box
d.rectangle((40,H-120,330,H-70),fill=RED)
d.text((52,H-114),'EDIÇÃO LIMITADA',font=ImageFont.truetype(D+'fonts/Anton-Regular.ttf',36),fill=(10,10,10))
d.text((40,H-160),'© TODOS OS DIREITOS DA RUA',font=ImageFont.truetype('/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-ExtraBoldItalic.ttf',16),fill=CREAM)
# barcode
bx=W-230; 
for i in range(60):
    w=random.choice([2,2,3,5]); 
    if random.random()<0.6: d.rectangle((bx,H-120,bx+w-1,H-70),fill=CREAM)
    bx+=w+1
    if bx>W-40: break
# stars
for (x,y,s) in [(120,470,26),(980,900,34),(860,240,18)]:
    d.text((x,y),'✦',font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s),fill=CREAM)

# --- tape strips
def tape(cx,cy,ang):
    t=Image.new('RGBA',(200,56),(225,215,190,200)); td=ImageDraw.Draw(t)
    for x in range(0,200,4): td.line([(x,0),(x,2+random.randint(0,4))],fill=(0,0,0,0))
    t=t.rotate(ang,expand=True,resample=Image.BICUBIC); canvas.alpha_composite(t,(cx-t.width//2,cy-t.height//2))


# --- grain + halftone-ish texture + slight scanline
arr=np.asarray(canvas.convert('RGB')).astype(float)
noise=np.random.normal(0,18,(H,W,1))
arr=np.clip(arr+noise,0,255)
arr[::3,:,:]*=0.94
out=Image.fromarray(arr.astype('uint8'))
# subtle overall chromatic aberration
r,g,b=out.split(); out=Image.merge('RGB',(ImageChops.offset(r,2,0),g,ImageChops.offset(b,-2,0)))
out.save(D+'arte_final.png'); print('ok')
