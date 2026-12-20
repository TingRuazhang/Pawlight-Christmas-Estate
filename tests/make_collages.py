from PIL import Image,ImageOps,ImageDraw
from pathlib import Path
P=Path('assets/user')
pairs=[('user_01.png','user_02.png'),('user_03.png','user_04.png'),('user_05.png','user_06.png'),('user_07.png','user_08.png')]
def fill(im,size):
    return ImageOps.fit(im.convert('RGB'),size,Image.Resampling.LANCZOS,centering=(.5,.5))
for i,(a,b) in enumerate(pairs):
    out=Image.new('RGB',(1400,900),(28,22,22))
    out.paste(fill(Image.open(P/a),(690,860)),(20,20))
    out.paste(fill(Image.open(P/b),(690,860)),(690,20))
    d=ImageDraw.Draw(out)
    d.rectangle((8,8,1392,892),outline=(222,174,88),width=8)
    d.line((700,20,700,880),fill=(234,192,105),width=4)
    out.save(Path('assets')/f'photo{i}.jpg',quality=97,subsampling=0)
print('collages ready')

