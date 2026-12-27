"""Εικονίδιο της εφαρμογής από στιγμιότυπο του παιχνιδιού."""
from PIL import Image,ImageDraw,ImageFilter
import os,sys
H=os.path.dirname(os.path.abspath(__file__)); im=Image.open(H+'/../screenshots/8_prosopo_iroas.jpg').convert('RGB'); w,h=im.size
s=int(h*.90); x=int(w*.445-s/2); c=im.crop((x,0,x+s,s)).resize((824,824),Image.LANCZOS)
M=Image.new('L',(824*4,824*4),0); ImageDraw.Draw(M).rounded_rectangle((0,0,824*4-1,824*4-1),185*4,fill=255); M=M.resize((824,824),Image.LANCZOS)
o=Image.new('RGBA',(1024,1024),(0,0,0,0)); sh=Image.new('L',(1024,1024),0); sh.paste(M,(100,110)); sh=sh.filter(ImageFilter.GaussianBlur(14)).point(lambda v:int(v*.45)); o.putalpha(sh); t=Image.new('RGBA',(1024,1024)); t.paste(c,(100,100),M); Image.alpha_composite(o,t).save(sys.argv[1])
