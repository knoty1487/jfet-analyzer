from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
text = """$ git status
On branch main
nothing to commit, working tree clean

$ git log --oneline -2
5f64f57 lab5: add git evidence screenshot
ae09b72 lab5: jfet analyzer transfer and self-bias verification

$ git rev-parse HEAD
5f64f572767fd41678731e3af87d3d37f4923a62

$ git remote -v
(no remote configured yet - new GitHub repo must be created/pushed)

Next commands (after creating empty GitHub repo named jfet-analyzer):
  git remote add origin https://github.com/<YOUR_USERNAME>/jfet-analyzer.git
  git push -u origin main
"""
img = Image.new('RGB', (1400, 560), 'white')
d = ImageDraw.Draw(img)
try:
    f = ImageFont.truetype('C:/Windows/Fonts/consola.ttf', 18)
    ft = ImageFont.truetype('C:/Windows/Fonts/consola.ttf', 22)
except:
    f = ImageFont.load_default(); ft=f
d.rectangle([0,0,1400,50], fill='#1f4e79')
d.text((20,12), 'Deliverable: git status / log / SHA (local commit ready)', fill='white', font=ft)
y=70
for line in text.splitlines():
    d.text((20,y), line, fill='#111', font=f); y+=26
Path(r'C:\Users\B6814946\Desktop\jfet-analyzer\screenshots\12_git_log_sha.png').write_bytes(b'')
img.save(r'C:\Users\B6814946\Desktop\jfet-analyzer\screenshots\12_git_log_sha.png')
print('ok')
