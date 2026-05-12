# Editing Existing Presentations

A `.pptx` is a ZIP archive of XML files. To edit one programmatically without losing fidelity:

1. **Unzip** the `.pptx`
2. **Modify** slide XML files (one per slide, in `ppt/slides/`)
3. **Re-zip** as `.pptx`

## Quick Workflow

```bash
# Unzip
unzip -o template.pptx -d unpacked/

# Edit slide files in unpacked/ppt/slides/slide1.xml, slide2.xml, ...

# Re-zip — IMPORTANT: zip from inside the unpacked dir, with [Content_Types].xml first
cd unpacked
zip -r ../output.pptx "[Content_Types].xml"
zip -r ../output.pptx . -x "[Content_Types].xml"
cd ..
```

Or use Python with `python-pptx` for higher-level editing:

```bash
pip install python-pptx
```

```python
from pptx import Presentation
from pptx.util import Inches, Pt

prs = Presentation("template.pptx")

# Iterate slides and shapes
for slide in prs.slides:
    for shape in slide.shapes:
        if shape.has_text_frame:
            for para in shape.text_frame.paragraphs:
                for run in para.runs:
                    if run.text == "PLACEHOLDER":
                        run.text = "Replaced content"

prs.save("output.pptx")
```

## Template-Based Workflow (XML approach)

When using an existing presentation as a template:

1. **Analyze existing slides** — render to images (see SKILL.md QA section) to see layouts; extract text to see placeholders.

2. **Plan slide mapping** — for each section of source content, choose a template slide.

   ⚠️ **USE VARIED LAYOUTS** — monotonous decks are a common failure. Don't default to basic title + bullet slides. Actively seek:
   - Multi-column layouts (2-column, 3-column)
   - Image + text combinations
   - Full-bleed images with text overlay
   - Quote / callout slides
   - Section dividers
   - Stat / number callouts
   - Icon grids or icon + text rows

3. **Unpack** the `.pptx`.

4. **Build presentation structure**:
   - Delete unwanted slides (remove from `<p:sldIdLst>` in `ppt/presentation.xml`)
   - Duplicate slides you want to reuse
   - Reorder by rearranging `<p:sldId>` elements
   - **Complete all structural changes before editing content**

5. **Edit content** — update text in each `slide{N}.xml`.

6. **Clean** — remove orphaned slides, media, and rels not referenced anywhere.

7. **Pack** back into a `.pptx`.

---

## Slide Operations

Slide order lives in `ppt/presentation.xml` → `<p:sldIdLst>`.

- **Reorder** — rearrange `<p:sldId>` elements
- **Delete** — remove `<p:sldId>`, then clean up orphaned files
- **Add** — copy slide XML + update `[Content_Types].xml`, `ppt/_rels/presentation.xml.rels`, and `<p:sldIdLst>`. Don't manually copy slide files — relationship IDs and notes references are easy to miss.

---

## Editing Content

### Formatting Rules

- **Bold all headers, subheadings, and inline labels** — use `b="1"` on `<a:rPr>`. This includes:
  - Slide titles
  - Section headers within a slide
  - Inline labels at line start (e.g., `Status:`, `Description:`)
- **Never use unicode bullets (`•`)** — use proper list formatting with `<a:buChar>` or `<a:buAutoNum>`
- **Bullet consistency** — let bullets inherit from the layout. Only specify `<a:buChar>` or `<a:buNone>` when overriding.

---

## Common Pitfalls

### Template adaptation

When source content has fewer items than template:
- **Remove excess elements entirely** (images, shapes, text boxes), don't just clear text
- Check for orphaned visuals after clearing text
- Run visual QA to catch mismatched counts

When replacing text with different length content:
- **Shorter** — usually safe
- **Longer** — may overflow or wrap unexpectedly. Test with visual QA. Truncate or split content to fit template constraints.

**Template slots ≠ source items.** If template has 4 team members and source has 3, delete the 4th member's entire group (image + text boxes) — not just the text.

### Multi-item content

If source has multiple items (numbered lists, multiple sections), create separate `<a:p>` elements for each — **never concatenate into one string**.

❌ WRONG — all items in one paragraph:
```xml
<a:p>
  <a:r><a:rPr .../><a:t>Step 1: Do the first thing. Step 2: Do the second thing.</a:t></a:r>
</a:p>
```

✅ CORRECT — separate paragraphs with bold headers:
```xml
<a:p>
  <a:pPr algn="l"><a:lnSpc><a:spcPts val="3919"/></a:lnSpc></a:pPr>
  <a:r><a:rPr lang="en-US" sz="2799" b="1" .../><a:t>Step 1</a:t></a:r>
</a:p>
<a:p>
  <a:pPr algn="l"><a:lnSpc><a:spcPts val="3919"/></a:lnSpc></a:pPr>
  <a:r><a:rPr lang="en-US" sz="2799" .../><a:t>Do the first thing.</a:t></a:r>
</a:p>
<a:p>
  <a:pPr algn="l"><a:lnSpc><a:spcPts val="3919"/></a:lnSpc></a:pPr>
  <a:r><a:rPr lang="en-US" sz="2799" b="1" .../><a:t>Step 2</a:t></a:r>
</a:p>
```

Copy `<a:pPr>` from the original paragraph to preserve line spacing. Use `b="1"` on headers.

### Smart quotes

When adding text with quotes, use XML entities:

```xml
<a:t>the &#x201C;Agreement&#x201D;</a:t>
```

| Character | Name | Unicode | XML Entity |
|-----------|------|---------|------------|
| `“` | Left double quote | U+201C | `&#x201C;` |
| `”` | Right double quote | U+201D | `&#x201D;` |
| `‘` | Left single quote | U+2018 | `&#x2018;` |
| `’` | Right single quote | U+2019 | `&#x2019;` |

### Other

- **Whitespace** — use `xml:space="preserve"` on `<a:t>` with leading/trailing spaces
- **XML parsing** — use `defusedxml.minidom`, not `xml.etree.ElementTree` (corrupts namespaces)