import sys
from PIL import Image, ImageFilter, ImageChops
G='/Users/jtijerina/Documents/JuanMinero/assets/giro/'
BOTTLE_H=570.0; BOTTOM=791.5; CX=439.5   # montaje placement (frame coords 876x1024)
OUT_H=740                                 # bottle height in HD frame px (≈ native)
PAD=12

def bbox(im):
    return im.getchannel('A').point(lambda v:255 if v>128 else 0).getbbox()

# 1) LUT: frame-1 colour correction (original 01.png -> montaje/001.jpg)
o=Image.open(G+'01.png').convert('RGBA'); mo=Image.open(G+'montaje/001.jpg').convert('RGB')
x,y,w=145,145,580; h=round(1024*w/783)
r=o.resize((w,h),Image.LANCZOS)
mask=r.getchannel('A').point(lambda v:255 if v>250 else 0).filter(ImageFilter.MinFilter(7))
src=r.convert('RGB'); dst=mo.crop((x,y,x+w,y+h))
luts=[]
for c in range(3):
    hs=src.getchannel(c).histogram(mask); hd=dst.getchannel(c).histogram(mask)
    cs=[];t=0
    for v in hs: t+=v; cs.append(t/sum(hs))
    cd=[];t=0
    for v in hd: t+=v; cd.append(t/sum(hd))
    lut=[];j=0
    for i in range(256):
        while j<255 and cd[j]<cs[i]: j+=1
        lut.append(j)
    # smooth + monotonic
    sm=[sum(lut[max(0,i-4):i+5])/len(lut[max(0,i-4):i+5]) for i in range(256)]
    for i in range(1,256): sm[i]=max(sm[i],sm[i-1])
    luts.append([round(v) for v in sm])
print('lut samples', [[l[i] for i in (0,32,64,128,192,255)] for l in luts])

def grade(im):
    rgb=im.convert('RGB'); a=im.getchannel('A')
    out=Image.merge('RGB',[rgb.getchannel(c).point(luts[c]) for c in range(3)]).convert('RGBA'); out.putalpha(a); return out

# 2) frames: normalise (bottle height, centre, base) and grade
boxes=[]
for i in range(1,35):
    im=Image.open(G+f'{i:02d}.png').convert('RGBA'); b=bbox(im)
    s=OUT_H/(b[3]-b[1])
    im=im.resize((round(im.width*s),round(im.height*s)),Image.LANCZOS)
    b=bbox(im); boxes.append(b)
    cx=(b[0]+b[2])/2
    half=160
    crop=im.crop((round(cx-half),b[3]-OUT_H-PAD,round(cx+half),b[3]+PAD))
    grade(crop).save(G+f'hd/{i:02d}.webp',quality=94,alpha_quality=100,method=6)
fw,fh=320,OUT_H+2*PAD
k=BOTTLE_H/OUT_H
print('frame size',fw,fh,'place x',CX-fw/2*k,'y',BOTTOM-(OUT_H+PAD)*k,'w',fw*k,'h',fh*k)

# 3) background: montaje/001 with the bottle removed (fill from surroundings)
bg=mo.copy()
m=Image.new('L',bg.size,0)
a=r.getchannel('A').point(lambda v:255 if v>8 else 0)
m.paste(a,(x,y)); m=m.filter(ImageFilter.MaxFilter(9))
inv=ImageChops.invert(m)
fill=bg.copy()
for rad in (60,30,15,6):
    num=Image.composite(bg,Image.new('RGB',bg.size,0),inv).filter(ImageFilter.GaussianBlur(rad))
    den=inv.filter(ImageFilter.GaussianBlur(rad))
    est=Image.merge('RGB',[ImageChops.multiply(num.getchannel(c),Image.new('L',bg.size,255)) for c in range(3)])
    # divide num by den
    px=num.load(); dp=den.load(); ep=fill.load()
    W,H=bg.size
    for yy in range(H):
        for xx in range(W):
            d=dp[xx,yy]
            if d>3 and (rad==60 or True):
                p=px[xx,yy]; ep[xx,yy]=tuple(min(255,int(v*255/d)) for v in p)
    break
bg2=Image.composite(fill,bg,m.filter(ImageFilter.GaussianBlur(3)))
bg2.save(G+'hd/fondo.jpg',quality=95,subsampling=0)
print('done')
