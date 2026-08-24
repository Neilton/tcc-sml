from pathlib import Path
import fitz
from PIL import Image, ImageOps, ImageDraw

root = Path(r"//wsl.localhost/Ubuntu-24.04/home/neilton/dev/tcc-sml/teste-sml/artifacts/docx-qa/revision-2026-08-16")
pdf_path = root / "TCC_Neilton_MBA_USP_2026-revisao.pdf"
doc = fitz.open(pdf_path)
pages = []
for idx, page in enumerate(doc, 1):
    pix = page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5), alpha=False)
    out = root / f"page-{idx:03d}.png"
    pix.save(out)
    pages.append(out)

thumbs = []
for idx, path in enumerate(pages, 1):
    img = Image.open(path).convert("RGB")
    img.thumbnail((300, 420))
    canvas = Image.new("RGB", (320, 455), "white")
    canvas.paste(img, ((320-img.width)//2, 20))
    ImageDraw.Draw(canvas).text((10, 435), f"p. {idx}", fill="black")
    thumbs.append(canvas)
for start in range(0, len(thumbs), 12):
    group = thumbs[start:start+12]
    sheet = Image.new("RGB", (1280, 1365), "#dddddd")
    for pos, thumb in enumerate(group):
        x = (pos % 4) * 320
        y = (pos // 4) * 455
        sheet.paste(thumb, (x, y))
    sheet.save(root / f"contact-{start+1:03d}-{start+len(group):03d}.png")
print("PAGES", len(pages), "CONTACTS", (len(thumbs)+11)//12)
