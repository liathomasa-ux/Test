---
name: pptx
description: "Use this skill any time a .pptx file is involved in any way — as input, output, or both. This includes: creating slide decks, pitch decks, or presentations; reading, parsing, or extracting text from any .pptx file; editing, modifying, or updating existing presentations; combining or splitting slide files; working with templates, layouts, speaker notes, or comments. Trigger whenever the user mentions \"deck,\" \"slides,\" \"presentation,\" or references a .pptx filename, regardless of what they plan to do with the content afterward. If a .pptx file needs to be opened, created, or touched, use this skill."
---

# PPTX Skill

Build polished, designed `.pptx` decks programmatically — not boring AI-looking slop.

## Quick Reference

| Task | Guide |
|------|-------|
| Create from scratch (recommended) | Read [pptxgenjs.md](pptxgenjs.md) |
| Read / extract text | `python -m pptx_text input.pptx` (see [reading.md](reading.md)) |
| Edit existing template | Read [editing.md](editing.md) |

---

## Workflow (creating from scratch)

1. **Plan the deck** — list slides, pick a layout style for each (avoid repeating). See [design.md](design.md).
2. **Pick a color palette** that matches the topic — not generic blue.
3. **Generate** with pptxgenjs ([pptxgenjs.md](pptxgenjs.md)).
4. **Run visual QA** — convert to images, inspect, fix overflow / overlap / contrast issues.
5. **Stop after one fix-and-verify cycle** unless a real user-visible defect remains.

---

## Design Principles (READ BEFORE CODING)

**Don't create boring slides.** Plain bullets on a white background won't impress anyone.

### Before Starting

- **Pick a bold, content-informed color palette.** If swapping your colors into a different presentation would still "work," your choice isn't specific enough.
- **Dominance over equality.** One color dominates (60-70% visual weight), with 1-2 supporting tones and one sharp accent. Never give all colors equal weight.
- **Dark/light contrast.** Dark backgrounds for title + conclusion slides, light for content ("sandwich" structure). Or commit to dark throughout for a premium feel.
- **Commit to a visual motif.** Pick ONE distinctive element and repeat it — rounded image frames, icons in colored circles, thick single-side borders. Carry it across every slide.

### Color Palettes (inspiration — match topic, don't default to blue)

| Theme | Primary | Secondary | Accent |
|-------|---------|-----------|--------|
| **Midnight Executive** | `1E2761` (navy) | `CADCFC` (ice blue) | `FFFFFF` (white) |
| **Forest & Moss** | `2C5F2D` (forest) | `97BC62` (moss) | `F5F5F5` (cream) |
| **Coral Energy** | `F96167` (coral) | `F9E795` (gold) | `2F3C7E` (navy) |
| **Warm Terracotta** | `B85042` (terracotta) | `E7E8D1` (sand) | `A7BEAE` (sage) |
| **Ocean Gradient** | `065A82` (deep blue) | `1C7293` (teal) | `21295C` (midnight) |
| **Charcoal Minimal** | `36454F` (charcoal) | `F2F2F2` (off-white) | `212121` (black) |
| **Teal Trust** | `028090` (teal) | `00A896` (seafoam) | `02C39A` (mint) |
| **Berry & Cream** | `6D2E46` (berry) | `A26769` (dusty rose) | `ECE2D0` (cream) |
| **Sage Calm** | `84B59F` (sage) | `69A297` (eucalyptus) | `50808E` (slate) |
| **Cherry Bold** | `990011` (cherry) | `FCF6F5` (off-white) | `2F3C7E` (navy) |

### Layout Variety — Every Slide Needs a Visual Element

Text-only slides are forgettable. Vary layouts across the deck:

- **Two-column** — text left, illustration / chart / image right
- **Icon + text rows** — icon in colored circle, bold header, description below
- **2x2 or 2x3 grid** — image on one side, grid of content blocks on other
- **Half-bleed image** — full left or right side, content overlay
- **Large stat callouts** — big numbers 60-72pt with small labels below
- **Comparison columns** — before/after, pros/cons, side-by-side
- **Timeline / process flow** — numbered steps, arrows
- **Section dividers** — full bleed color, big quote or single number

### Typography

Pick a header font with personality, pair with a clean body font.

| Header | Body |
|--------|------|
| Georgia | Calibri |
| Arial Black | Arial |
| Cambria | Calibri |
| Trebuchet MS | Calibri |
| Impact | Arial |
| Palatino | Garamond |

| Element | Size |
|---------|------|
| Slide title | 36-44pt bold |
| Section header | 20-24pt bold |
| Body text | 14-16pt |
| Captions | 10-12pt muted |

### Spacing

- 0.5" minimum margins from slide edges
- 0.3-0.5" between content blocks
- Leave breathing room — don't fill every inch

### Avoid (Common AI-Slop Mistakes)

- **Don't repeat the same layout** — vary columns, cards, callouts across slides
- **Don't center body text** — left-align paragraphs and lists; center only titles
- **Don't skimp on size contrast** — titles need 36pt+ to stand out from 14-16pt body
- **Don't default to blue** — pick colors that reflect the topic
- **Don't style one slide and leave the rest plain** — commit fully or keep simple throughout
- **Don't create text-only slides** — add images, icons, charts, or shapes
- **Don't forget text box padding** — when aligning text edges with shapes, set `margin: 0`
- **Don't use low-contrast elements** — light text on light backgrounds, dark on dark
- **NEVER use accent lines under titles** — hallmark of AI slides; use whitespace instead
- **Don't add decorative full-width colored bars/rectangles** — header bars, side ribbons, colored stripes read as AI slop unless requested
- **Don't default to cream/beige backgrounds** — when no background specified, use white (`FFFFFF`); avoid `F5F5DC`, `FAF0E6`, `FAEBD7`, `FFF8E1`
- **Don't ship text that overflows its shape** — reduce font, split slides, or enlarge container

---

## QA (Required)

Your first render usually has real issues — overlaps, overflow, misalignment. Find and fix those, then stop. Don't chase perfect coordinate nudges.

### Visual QA via image conversion

Convert slides to images and inspect them:

```bash
soffice --headless --convert-to pdf output.pptx
rm -f slide-*.jpg
pdftoppm -jpeg -r 150 output.pdf slide
ls -1 "$PWD"/slide-*.jpg
```

Then load each image and look for:

- Overlapping elements (text through shapes, lines through words)
- Text overflow / cut off at edges or shape boundaries
- Decorative lines positioned for single-line title but title wrapped to two lines
- Source citations / footers colliding with content above
- Elements too close (< 0.3" gaps) or cards nearly touching
- Uneven gaps (cramped in one place, large empty area elsewhere)
- Insufficient margin from slide edges (< 0.5")
- Columns or repeated elements not aligned consistently
- Low-contrast text (e.g., light gray on cream background)
- Low-contrast icons (dark icons on dark background without contrasting circle)
- Text boxes too narrow causing excessive wrapping
- Leftover placeholder content (lorem ipsum, "xxx", "[insert here]")

**After fixing, regenerate the PDF before re-running pdftoppm** — otherwise you're inspecting stale images.

---

## Dependencies

Install once:

```bash
npm install -g pptxgenjs react react-dom react-icons sharp
# system: LibreOffice (soffice) + Poppler (pdftoppm) for PDF/image conversion
# macOS: brew install --cask libreoffice && brew install poppler
# Debian/Ubuntu: apt-get install libreoffice poppler-utils
```

For reading PPTX content: `pip install python-pptx`.