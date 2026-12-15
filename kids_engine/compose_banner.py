from PIL import Image, ImageDraw, ImageFilter, ImageFont
W,H=2560,1440
FONT='/home/claude/shelfmade-dashboard/tools/fonts/FredokaOne-Regular.ttf'
scene = Image.open('banner_raw.png').convert('RGBA')
sky = Image.new('RGB',(1,H)); top=(56,170,235); hor=(196,236,255)
for y in range(H):
    t=min(1,y/620); sky.putpixel((0,y),tuple(round(top[i]+(hor[i]-top[i])*t**1.3) for i in range(3)))
sky = sky.resize((W,H)).convert('RGBA')
# clouds: draw alpha mask then fill white (no grey fringe)
m = Image.new('L',(W,H),0); d=ImageDraw.Draw(m)
for cx,cy,s in ((300,250,1.0),(1000,170,.8),(1750,250,1.1),(2350,160,.85),(2150,420,.5)):
    for dx,dy,r in ((0,0,70),(70,-25,85),(150,0,70),(75,25,70),(-55,15,50),(210,20,48)):
        d.ellipse((cx+dx*s-r*s,cy+dy*s-r*s,cx+dx*s+r*s,cy+dy*s+r*s),fill=235)
m = m.filter(ImageFilter.GaussianBlur(2))
img = Image.composite(Image.new('RGBA',(W,H),(255,255,255,255)), sky, m)
img = Image.alpha_composite(img, scene)
f1 = ImageFont.truetype(FONT,124); f2 = ImageFont.truetype(FONT,40)
cx, ty = 900, 650
sh = Image.new('RGBA',(W,H),(0,0,0,0)); ds=ImageDraw.Draw(sh)
ds.text((cx+8,ty+10),'Geary Town',font=f1,fill=(20,30,60,150),stroke_width=20,stroke_fill=(20,30,60,150),anchor='mm')
img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(10)))
lay = Image.new('RGBA',(W,H),(0,0,0,0)); dr=ImageDraw.Draw(lay)
dr.text((cx,ty),'Geary Town',font=f1,fill=(255,255,255),stroke_width=20,stroke_fill=(255,255,255),anchor='mm')
dr.text((cx,ty),'Geary Town',font=f1,fill=(30,42,74),stroke_width=11,stroke_fill=(30,42,74),anchor='mm')
dr.text((cx,ty),'Geary Town',font=f1,fill=(255,138,31),anchor='mm')
tag='Fun 3D stories for little learners'
tw=dr.textlength(tag,font=f2); y0=ty+90
dr.rounded_rectangle((cx-tw/2-38,y0,cx+tw/2+38,y0+66),radius=33,fill=(30,42,74),outline=(255,255,255),width=6)
dr.text((cx,y0+33),tag,font=f2,fill=(255,217,61),anchor='mm')
print('logo box', dr.textbbox((cx,ty),'Geary Town',font=f1,anchor='mm',stroke_width=20), 'tag', cx-tw/2-44, cx+tw/2+44, y0+80)
img = Image.alpha_composite(img, lay).convert('RGB')
img.save('GearyTown_banner_2560x1440.png')
img.crop((507,508,2053,931)).resize((1030,282)).save('pv_mobile.png')
img.crop((0,508,W,931)).resize((1600,264)).save('pv_desktop.png')
img.resize((1280,720)).save('pv_tv.png')
