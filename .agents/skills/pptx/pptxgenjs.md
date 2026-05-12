# PptxGenJS Guide

Generate `.pptx` from scratch with Node.js. Use this when no template is provided.

## Setup & Basic Structure

```javascript
const pptxgen = require("pptxgenjs");

let pres = new pptxgen();
pres.layout = 'LAYOUT_16x9';  // or 'LAYOUT_16x10', 'LAYOUT_4x3', 'LAYOUT_WIDE'
pres.author = 'Your Name';
pres.title = 'Presentation Title';

let slide = pres.addSlide();
slide.addText("Hello World!", { x: 0.5, y: 0.5, fontSize: 36, color: "363636" });

await pres.writeFile({ fileName: "Presentation.pptx" });
```

## Layout Dimensions (inches)

- `LAYOUT_16x9`: 10" × 5.625" (default — use this unless told otherwise)
- `LAYOUT_16x10`: 10" × 6.25"
- `LAYOUT_4x3`: 10" × 7.5"
- `LAYOUT_WIDE`: 13.3" × 7.5"

---

## Text & Formatting

```javascript
// Basic text
slide.addText("Simple Text", {
  x: 1, y: 1, w: 8, h: 2, fontSize: 24, fontFace: "Arial",
  color: "363636", bold: true, align: "center", valign: "middle"
});

// Character spacing — use charSpacing, not letterSpacing (silently ignored)
slide.addText("SPACED TEXT", { x: 1, y: 1, w: 8, h: 1, charSpacing: 6 });

// Rich text arrays
slide.addText([
  { text: "Bold ", options: { bold: true } },
  { text: "Italic ", options: { italic: true } }
], { x: 1, y: 3, w: 8, h: 1 });

// Multi-line text — requires breakLine: true
slide.addText([
  { text: "Line 1", options: { breakLine: true } },
  { text: "Line 2", options: { breakLine: true } },
  { text: "Line 3" }   // Last item: no breakLine
], { x: 0.5, y: 0.5, w: 8, h: 2 });

// Text box margin (internal padding)
slide.addText("Title", {
  x: 0.5, y: 0.3, w: 9, h: 0.6,
  margin: 0   // Set 0 when aligning text with shapes / icons / lines
});
```

**Tip:** Text boxes have internal margin by default. Set `margin: 0` when text must align precisely with shapes, lines, or icons at the same x-position.

---

## Lists & Bullets

```javascript
// ✅ CORRECT: Multiple bullets
slide.addText([
  { text: "First item", options: { bullet: true, breakLine: true } },
  { text: "Second item", options: { bullet: true, breakLine: true } },
  { text: "Third item", options: { bullet: true } }
], { x: 0.5, y: 0.5, w: 8, h: 3 });

// ❌ WRONG: Never use unicode bullets
slide.addText("• First item", { ... });   // Creates double bullets

// Sub-items
{ text: "Sub-item", options: { bullet: true, indentLevel: 1 } }

// Numbered lists
{ text: "First", options: { bullet: { type: "number" }, breakLine: true } }
```

---

## Shapes

```javascript
slide.addShape(pres.shapes.RECTANGLE, {
  x: 0.5, y: 0.8, w: 1.5, h: 3.0,
  fill: { color: "FF0000" }, line: { color: "000000", width: 2 }
});

slide.addShape(pres.shapes.OVAL, { x: 4, y: 1, w: 2, h: 2, fill: { color: "0000FF" } });

slide.addShape(pres.shapes.LINE, {
  x: 1, y: 3, w: 5, h: 0, line: { color: "FF0000", width: 3, dashType: "dash" }
});

// With transparency
slide.addShape(pres.shapes.RECTANGLE, {
  x: 1, y: 1, w: 3, h: 2,
  fill: { color: "0088CC", transparency: 50 }
});

// Rounded rectangle — rectRadius only works with ROUNDED_RECTANGLE
// ⚠️ Don't pair with rectangular accent overlays — they won't cover rounded corners
slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
  x: 1, y: 1, w: 3, h: 2,
  fill: { color: "FFFFFF" }, rectRadius: 0.1
});

// With shadow
slide.addShape(pres.shapes.RECTANGLE, {
  x: 1, y: 1, w: 3, h: 2,
  fill: { color: "FFFFFF" },
  shadow: { type: "outer", color: "000000", blur: 6, offset: 2, angle: 135, opacity: 0.15 }
});
```

### Shadow options

| Property | Type | Range | Notes |
|----------|------|-------|-------|
| `type` | string | `"outer"`, `"inner"` | |
| `color` | string | 6-char hex (e.g. `"000000"`) | No `#`, no 8-char hex |
| `blur` | number | 0-100 pt | |
| `offset` | number | 0-200 pt | **Must be non-negative** — negatives corrupt the file |
| `angle` | number | 0-359° | Direction shadow falls (135 = bottom-right, 270 = upward) |
| `opacity` | number | 0.0-1.0 | Use this for transparency, never encode in color string |

To cast a shadow upward (e.g. footer bar), use `angle: 270` with positive offset — never negative offset.

**Note:** Gradient fills aren't natively supported. Use a gradient image as background instead.

---

## Images

### Sources

```javascript
// From file path
slide.addImage({ path: "images/photo.jpg", x: 1, y: 1, w: 5, h: 3 });

// From URL
slide.addImage({ path: "https://example.com/image.jpg", x: 1, y: 1, w: 5, h: 3 });

// From base64 (faster, no file I/O)
slide.addImage({ data: "image/png;base64,iVBORw0KGgo...", x: 1, y: 1, w: 5, h: 3 });
```

### Options

```javascript
slide.addImage({
  path: "image.png",
  x: 1, y: 1, w: 5, h: 3,
  rotate: 45,              // 0-359
  rounding: true,          // Circular crop
  transparency: 50,        // 0-100
  flipH: true, flipV: false,
  altText: "Description",
  hyperlink: { url: "https://example.com" }
});
```

### Sizing modes

```javascript
{ sizing: { type: 'contain', w: 4, h: 3 } }         // Fit inside, preserve ratio
{ sizing: { type: 'cover',   w: 4, h: 3 } }         // Fill area, preserve ratio (may crop)
{ sizing: { type: 'crop', x: 0.5, y: 0.5, w: 2, h: 2 } }   // Cut a portion
```

### Calculate dimensions while preserving ratio

```javascript
const origW = 1978, origH = 923, maxH = 3.0;
const w = maxH * (origW / origH);
const x = (10 - w) / 2;   // center horizontally on 10"-wide slide
slide.addImage({ path: "image.png", x, y: 1.2, w, h: maxH });
```

### Supported formats

PNG, JPG, GIF (animated GIFs in M365), SVG (modern PowerPoint).

---

## Icons (via react-icons → PNG)

Render react-icons SVG, rasterize to PNG with sharp, embed as base64.

### Setup

```javascript
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const { FaCheckCircle, FaChartLine } = require("react-icons/fa");

function renderIconSvg(IconComponent, color = "#000000", size = 256) {
  return ReactDOMServer.renderToStaticMarkup(
    React.createElement(IconComponent, { color, size: String(size) })
  );
}

async function iconToBase64Png(IconComponent, color, size = 256) {
  const svg = renderIconSvg(IconComponent, color, size);
  const pngBuffer = await sharp(Buffer.from(svg)).png().toBuffer();
  return "image/png;base64," + pngBuffer.toString("base64");
}
```

### Use it

```javascript
const iconData = await iconToBase64Png(FaCheckCircle, "#4472C4", 256);
slide.addImage({ data: iconData, x: 1, y: 1, w: 0.5, h: 0.5 });
```

**Use rasterization size 256+ for crisp icons.** The size param controls rendering resolution, not display size on the slide (which is set by `w` and `h`).

### Icon libraries

```bash
npm install -g react-icons react react-dom sharp
```

- `react-icons/fa` — Font Awesome
- `react-icons/md` — Material Design
- `react-icons/hi` — Heroicons
- `react-icons/bi` — Bootstrap Icons

---

## Slide Backgrounds

```javascript
slide.background = { color: "F1F1F1" };
slide.background = { color: "FF3399", transparency: 50 };
slide.background = { path: "https://example.com/bg.jpg" };
slide.background = { data: "image/png;base64,iVBORw0KGgo..." };
```

---

## Tables

```javascript
slide.addTable([
  ["Header 1", "Header 2"],
  ["Cell 1", "Cell 2"]
], {
  x: 1, y: 1, w: 8, h: 2,
  border: { pt: 1, color: "999999" }, fill: { color: "F1F1F1" }
});

// Advanced — merged cells, styled headers
let tableData = [
  [{ text: "Header", options: { fill: { color: "6699CC" }, color: "FFFFFF", bold: true } }, "Cell"],
  [{ text: "Merged", options: { colspan: 2 } }]
];
slide.addTable(tableData, { x: 1, y: 3.5, w: 8, colW: [4, 4] });
```

---

## Charts

**Keep charts native and editable. Choose your approach by what PowerPoint can represent, not by what's quickest:**

1. **Library-native** (bar, column, line, pie, area, scatter, bubble, radar, doughnut, combo) → use `addChart()`. Combo charts: pass an array of `{type, data, options}`. **Never render these to image.**
2. **PowerPoint-native but not exposed by the library** (trendlines, error bars) → stay native. Compute the extra series yourself (e.g., regression as a second `LINE`/`SCATTER` series), or post-process OOXML XML. **Don't fall back to a matplotlib PNG** — user loses editability.
3. **Genuinely no native PowerPoint representation** (Sankey, network/graph, chord, complex stat plots) → only here is rendering to image and inserting via `addImage()` appropriate.

```javascript
// Bar
slide.addChart(pres.charts.BAR, [{
  name: "Sales", labels: ["Q1","Q2","Q3","Q4"], values: [4500, 5500, 6200, 7100]
}], {
  x: 0.5, y: 0.6, w: 6, h: 3, barDir: 'col',
  showTitle: true, title: 'Quarterly Sales'
});

// Line
slide.addChart(pres.charts.LINE, [{
  name: "Temp", labels: ["Jan","Feb","Mar"], values: [32, 35, 42]
}], { x: 0.5, y: 4, w: 6, h: 3, lineSize: 3, lineSmooth: true });

// Pie
slide.addChart(pres.charts.PIE, [{
  name: "Share", labels: ["A","B","Other"], values: [35, 45, 20]
}], { x: 7, y: 1, w: 5, h: 4, showPercent: true });

// Scatter with computed trend line (tier-2: stay native, regression as second series)
const xs=[8,12,18,22,25,31], ys=[102,145,198,241,267,312];
const n=xs.length, sx=xs.reduce((a,b)=>a+b), sy=ys.reduce((a,b)=>a+b);
const sxy=xs.reduce((a,x,i)=>a+x*ys[i],0), sxx=xs.reduce((a,x)=>a+x*x,0);
const m=(n*sxy-sx*sy)/(n*sxx-sx*sx), b=(sy-m*sx)/n;
slide.addChart(pres.charts.SCATTER, [
  { name: "X",     values: xs },
  { name: "Data",  values: ys },
  { name: "Trend", values: xs.map(x => m*x + b) }
], { x: 0.5, y: 1, w: 9, h: 4 });
```

### Better-looking charts

Defaults look dated. Apply these for modern, clean charts:

```javascript
slide.addChart(pres.charts.BAR, chartData, {
  x: 0.5, y: 1, w: 9, h: 4, barDir: "col",

  // Match presentation palette
  chartColors: ["0D9488", "14B8A6", "5EEAD4"],

  chartArea: { fill: { color: "FFFFFF" }, roundedCorners: true },

  catAxisLabelColor: "64748B",
  valAxisLabelColor: "64748B",

  // Subtle grid only on value axis
  valGridLine: { color: "E2E8F0", size: 0.5 },
  catGridLine: { style: "none" },

  showValue: true,
  dataLabelPosition: "outEnd",
  dataLabelColor: "1E293B",

  showLegend: false,    // Hide for single-series
});
```

Key styling options:
- `chartColors: [...]` — hex colors for series/segments
- `chartArea: { fill, border, roundedCorners }` — chart background
- `catGridLine` / `valGridLine: { color, style, size }` — `style: "none"` to hide
- `lineSmooth: true` — curved lines
- `legendPos`: `"b"`, `"t"`, `"l"`, `"r"`, `"tr"`

---

## Slide Masters

```javascript
pres.defineSlideMaster({
  title: 'TITLE_SLIDE', background: { color: '283A5E' },
  objects: [{
    placeholder: { options: { name: 'title', type: 'title', x: 1, y: 2, w: 8, h: 2 } }
  }]
});

let titleSlide = pres.addSlide({ masterName: "TITLE_SLIDE" });
titleSlide.addText("My Title", { placeholder: "title" });
```

---

## Common Pitfalls

⚠️ These cause file corruption, visual bugs, or broken output. Avoid them.

1. **NEVER use `#` with hex colors** — corrupts the file.
   ```javascript
   color: "FF0000"      // ✅
   color: "#FF0000"     // ❌
   ```

2. **NEVER encode opacity in hex strings** — 8-char colors like `"00000020"` corrupt. Use `opacity` property.
   ```javascript
   shadow: { ..., color: "00000020" }                       // ❌ CORRUPTS
   shadow: { ..., color: "000000", opacity: 0.12 }          // ✅
   ```

3. **Use `bullet: true`** — never unicode `•` (creates double bullets).

4. **Use `breakLine: true`** between text array items, otherwise they run together.

5. **Avoid `lineSpacing` with bullets** — causes excessive gaps. Use `paraSpaceAfter`.

6. **Each presentation needs a fresh instance** — don't reuse `pptxgen()` objects.

7. **NEVER reuse option objects across calls** — pptxgenjs mutates them in-place (e.g., converting shadow values to EMU). Sharing one object between calls corrupts the second shape.
   ```javascript
   const shadow = { type: "outer", blur: 6, offset: 2, color: "000000", opacity: 0.15 };
   slide.addShape(...{ shadow, ... });   // ❌ second call gets already-converted values
   slide.addShape(...{ shadow, ... });

   const makeShadow = () => ({ type: "outer", blur: 6, offset: 2, color: "000000", opacity: 0.15 });
   slide.addShape(...{ shadow: makeShadow(), ... });   // ✅ fresh object each time
   slide.addShape(...{ shadow: makeShadow(), ... });
   ```

8. **Don't use `ROUNDED_RECTANGLE` with accent borders** — rectangular overlay bars don't cover rounded corners.
   ```javascript
   // ❌ Accent bar leaves rounded corners showing through
   slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 1, y: 1, w: 3, h: 1.5, fill: { color: "FFFFFF" } });
   slide.addShape(pres.shapes.RECTANGLE,         { x: 1, y: 1, w: 0.08, h: 1.5, fill: { color: "0891B2" } });

   // ✅ Use RECTANGLE for clean alignment
   slide.addShape(pres.shapes.RECTANGLE, { x: 1, y: 1, w: 3, h: 1.5, fill: { color: "FFFFFF" } });
   slide.addShape(pres.shapes.RECTANGLE, { x: 1, y: 1, w: 0.08, h: 1.5, fill: { color: "0891B2" } });
   ```

---

## Quick Reference

- **Shapes**: `RECTANGLE`, `OVAL`, `LINE`, `ROUNDED_RECTANGLE`
- **Charts**: `BAR`, `COLUMN`, `LINE`, `AREA`, `PIE`, `DOUGHNUT`, `SCATTER`, `BUBBLE`, `RADAR`, combo (array of `{type, data, options}`)
- **Layouts**: `LAYOUT_16x9` (10"×5.625"), `LAYOUT_16x10`, `LAYOUT_4x3`, `LAYOUT_WIDE`
- **Alignment**: `"left"`, `"center"`, `"right"`
- **Chart data labels**: `"outEnd"`, `"inEnd"`, `"center"`