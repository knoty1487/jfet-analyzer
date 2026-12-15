from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import textwrap

root = Path(r'C:\Users\B6814946\Desktop\jfet-analyzer')
out = root / 'screenshots'
out.mkdir(exist_ok=True)

def font(size=18):
    for name in ['consola.ttf', 'C:/Windows/Fonts/consola.ttf', 'DejaVuSansMono.ttf', 'arial.ttf']:
        try:
            return ImageFont.truetype(name, size)
        except Exception:
            pass
    return ImageFont.load_default()

def render_text(title, text, filename, width=1400, fontsize=16, wrap=140):
    f = font(fontsize)
    lines = []
    for line in text.replace('\t', '    ').splitlines():
        if len(line) > wrap:
            wrapped = textwrap.wrap(line, width=wrap, replace_whitespace=False, drop_whitespace=False)
            lines.extend(wrapped or [''])
        else:
            lines.append(line)
    if not lines:
        lines = ['(empty)']
    line_h = fontsize + 6
    pad = 30
    title_h = 50
    h = title_h + pad * 2 + line_h * (len(lines) + 1)
    h = max(h, 400)
    img = Image.new('RGB', (width, h), 'white')
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, width, title_h], fill='#1f4e79')
    d.text((20, 12), title, fill='white', font=font(22))
    y = title_h + 15
    for line in lines:
        d.text((20, y), line, fill='#111111', font=f)
        y += line_h
    img.save(out / filename)
    print('saved', filename, img.size)

render_text('Deliverable: docs/ideas.md (Before AI + AI Review)', (root/'docs/ideas.md').read_text(encoding='utf-8'), '01_ideas.png', wrap=130)
render_text('Deliverable: docs/design.md (Requirements + Contract + Diagram + Approval)', (root/'docs/design.md').read_text(encoding='utf-8'), '02_design.png', width=1500, wrap=150, fontsize=15)
render_text('Deliverable: src/jfet_model.py (Transfer / Shockley model)', (root/'src/jfet_model.py').read_text(encoding='utf-8'), '03_jfet_model.png', width=1500, wrap=150, fontsize=14)
render_text('Deliverable: src/self_bias.py (Self-bias Q-point solver)', (root/'src/self_bias.py').read_text(encoding='utf-8'), '04_self_bias.png', width=1500, wrap=150, fontsize=14)
render_text('Deliverable: main.py (CLI + demo + plot)', (root/'main.py').read_text(encoding='utf-8'), '05_main.png', width=1500, wrap=150, fontsize=14)
render_text('Deliverable: Terminal run - Transfer (J1-J3 checks)', (root/'screenshots/verify_transfer.txt').read_text(encoding='utf-8', errors='ignore'), '06_run_transfer.png', wrap=120)
render_text('Deliverable: Terminal run - Self-bias J4 (valid saturation)', (root/'screenshots/verify_selfbias_j4.txt').read_text(encoding='utf-8', errors='ignore'), '07_run_selfbias_j4.png', wrap=120)
render_text('Deliverable: Terminal run - Self-bias J5 (warning / not saturation)', (root/'screenshots/verify_selfbias_j5.txt').read_text(encoding='utf-8', errors='ignore'), '08_run_selfbias_j5.png', wrap=120)
render_text('Deliverable: docs/validation.md (Manual calc + test cases)', (root/'docs/validation.md').read_text(encoding='utf-8'), '09_validation.png', width=1600, wrap=160, fontsize=14)
render_text('Deliverable: README.md', (root/'README.md').read_text(encoding='utf-8'), '10_readme.png', width=1500, wrap=140, fontsize=14)
