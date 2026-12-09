"""Erzeugt die App-Symbole (reines Python, keine Zusatzpakete außer Pillow)."""
from PIL import Image, ImageDraw
def icon(n):
    k=4; s=n*k; im=Image.new('RGB',(s,s),(111,196,100)); d=ImageDraw.Draw(im)
    def E(cx,cy,rx,ry,f,o=None,w=0): d.ellipse([ (cx-rx)*s,(cy-ry)*s,(cx+rx)*s,(cy+ry)*s],fill=f,outline=o,width=w)
    E(.5,.8,.34,.07,(80,150,80))
    for sx in(-1,1): d.polygon([((.5+sx*.2)*s,.36*s),((.5+sx*.27)*s,.1*s),((.5+sx*.07)*s,.3*s)],fill=(255,150,60),outline=(150,60,20))
    E(.5,.62,.3,.24,(255,170,80),(150,60,20),int(.012*s)); E(.5,.45,.28,.26,(255,184,100),(150,60,20),int(.012*s))
    for sx in(-1,1):
        E(.5+sx*.11,.43,.04,.055,(40,30,50)); E(.5+sx*.11-.01,.41,.013,.013,(255,255,255)); E(.5+sx*.19,.54,.045,.04,(255,120,140))
    d.arc([.46*s,.5*s,.54*s,.58*s],20,160,fill=(110,40,40),width=int(.012*s))
    return im.resize((n,n),Image.LANCZOS)
for n,name in((192,'icon-192.png'),(512,'icon-512.png'),(180,'apple-touch-icon.png')): icon(n).save(name)
