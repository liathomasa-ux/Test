# Reading & Extracting Content

## Quick Text Extraction (Python)

Install once: `pip install python-pptx`

```python
# extract_text.py
import sys
from pptx import Presentation

prs = Presentation(sys.argv[1])
for i, slide in enumerate(prs.slides, 1):
    print(f"## Slide {i}")
    for shape in slide.shapes:
        if shape.has_text_frame:
            for para in shape.text_frame.paragraphs:
                text = "".join(run.text for run in para.runs)
                if text.strip():
                    print(text)
        if shape.has_table:
            for row in shape.table.rows:
                cells = [cell.text.strip() for cell in row.cells]
                print(" | ".join(cells))
    # Speaker notes
    if slide.has_notes_slide:
        notes = slide.notes_slide.notes_text_frame.text
        if notes.strip():
            print(f"\n**Notes:** {notes}")
    print()
```

Usage: `python extract_text.py presentation.pptx`

---

## Visual Overview

Convert all slides to a thumbnail grid for quick template analysis:

```bash
soffice --headless --convert-to pdf input.pptx
pdftoppm -jpeg -r 100 input.pdf slide
# Now slide-1.jpg, slide-2.jpg, etc. exist — combine them with ImageMagick:
montage slide-*.jpg -tile 3x -geometry +5+5 thumbnails.jpg
```

---

## Inspecting Raw XML

When `python-pptx` doesn't expose what you need:

```bash
unzip -o input.pptx -d unpacked/
ls unpacked/ppt/slides/    # slide1.xml, slide2.xml, ...
xmllint --format unpacked/ppt/slides/slide1.xml | less
```

Key files:
- `ppt/presentation.xml` — slide order (`<p:sldIdLst>`), dimensions, defaults
- `ppt/slides/slideN.xml` — slide N content
- `ppt/slideLayouts/` — layout templates
- `ppt/slideMasters/` — master templates
- `ppt/theme/` — colors, fonts
- `ppt/media/` — images
- `[Content_Types].xml` — MIME types for every part
- `_rels/` and `ppt/_rels/` — relationships between parts