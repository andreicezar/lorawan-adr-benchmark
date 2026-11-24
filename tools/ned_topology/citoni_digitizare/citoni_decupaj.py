# decupaj marit dintr-o imagine (x0 y0 x1 y1 factor)
import sys
import fitz
src, out, x0, y0, x1, y1, f = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:8])
pix = fitz.Pixmap(src)
doc = fitz.open()
page = doc.new_page(width=pix.width, height=pix.height)
page.insert_image(page.rect, pixmap=pix)
clip = fitz.Rect(x0, y0, x1, y1)
p = page.get_pixmap(matrix=fitz.Matrix(f, f), clip=clip)
p.save(out)
print(p.width, p.height)
