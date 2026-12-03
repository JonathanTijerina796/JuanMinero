"""Regenera los cuadros HD del giro de la botella.

Paso 1 (recorte, macOS): compila y corre recortar.swift sobre cada foto de originales/
    swiftc -O recortar.swift -o recortar
    ./recortar originales/IMG_7238.jpeg recorte/01.png   (y así, en orden de giro)
Paso 2: python3 build.py <carpeta_recortes>
    - Normaliza cada botella (misma altura, base y centro).
    - Aplica la corrección de color del primer cuadro (lut.json) a TODOS los cuadros.
    - Escribe NN.webp (giro) y final.webp (último cuadro en máxima resolución).
"""
import sys, json, glob, os
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
REC = sys.argv[1]
GIRO_H = 1500      # alto de la botella en los cuadros del giro (px)
FINAL_H = 3400     # alto de la botella en el cuadro final (px)
ANCHO_REL = 320 / 740   # ancho del cuadro / alto de botella (mantiene FOTO en index.html)
PAD_REL = 12 / 740

def bbox(im):
    return im.getchannel('A').point(lambda v: 255 if v > 128 else 0).getbbox()

def normalizar(im, alto):
    b = bbox(im)
    s = alto / (b[3] - b[1])
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    b = bbox(im)
    cx = (b[0] + b[2]) / 2
    w = round(alto * ANCHO_REL); pad = round(alto * PAD_REL)
    return im.crop((round(cx - w / 2), b[3] - alto - pad, round(cx - w / 2) + w, b[3] + pad))

luts = json.load(open(os.path.join(AQUI, 'lut.json')))
def graduar(im):
    a = im.getchannel('A'); rgb = im.convert('RGB')
    out = Image.merge('RGB', [rgb.getchannel(c).point(luts[c]) for c in range(3)]).convert('RGBA')
    out.putalpha(a); return out

archivos = sorted(glob.glob(os.path.join(REC, '[0-9][0-9].png')))
for i, f in enumerate(archivos, 1):
    im = Image.open(f).convert('RGBA')
    graduar(normalizar(im, GIRO_H)).save(os.path.join(AQUI, f'{i:02d}.webp'), quality=90, alpha_quality=100, method=6)
    if i == len(archivos):
        graduar(normalizar(im, FINAL_H)).save(os.path.join(AQUI, 'final.webp'), quality=90, alpha_quality=100, method=6)
    print(i, os.path.basename(f))
print('cuadros:', len(archivos))
