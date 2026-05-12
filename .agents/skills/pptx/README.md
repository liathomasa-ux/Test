# PPTX Skill for Coding Agents

A skill bundle for generating, editing, and reading `.pptx` files — built around producing **designed, non-AI-looking** decks rather than plain title-and-bullets.

## What's in here

| File | What it does |
|------|--------------|
| `SKILL.md` | Entry point. Design principles, color palettes, layout variety, QA workflow, anti-AI-slop rules. Reference this from your agent's skill loader. |
| `pptxgenjs.md` | Complete API reference for `pptxgenjs` (Node) — text, shapes, images, icons, charts, masters, plus the gotchas that corrupt files. |
| `editing.md` | Editing existing `.pptx` files — XML structure, `python-pptx`, common pitfalls. |
| `reading.md` | Extracting text, generating thumbnails, inspecting raw XML. |
| `example_deck.js` | A 5-slide reference implementation showing layout variety, palette use, icons, and a chart. Run it to see the design principles in action. |

## How to wire it into your agent

The intended pattern (same as Anthropic's skills):

1. Drop this folder into your skill registry.
2. Have your agent read `SKILL.md` *before* writing any code or creating any file when the task involves a `.pptx`.
3. From `SKILL.md`, the agent decides which sub-guide to load (`pptxgenjs.md` for create-from-scratch, `editing.md` for templates, `reading.md` for extraction).
4. The QA loop in `SKILL.md` is **not optional** — the first render almost always has overflow or contrast issues. Convert to images, look, fix, stop.

## Dependencies

```bash
# Generation
npm install -g pptxgenjs react react-dom react-icons sharp

# Reading / editing
pip install python-pptx

# Visual QA (PDF + image conversion)
# macOS:        brew install --cask libreoffice && brew install poppler
# Debian/Ubuntu: apt-get install libreoffice poppler-utils
```

## Quick test

```bash
cd this-folder
node example_deck.js
soffice --headless --convert-to pdf example_deck.pptx
pdftoppm -jpeg -r 150 example_deck.pdf slide
ls slide-*.jpg   # inspect each one visually
```

## Design philosophy (the why)

Most LLM-generated decks fail in predictable ways: generic blue palette, identical layout on every slide, accent lines under every title, cream backgrounds, text-only content, overflowing text boxes. `SKILL.md` is largely a list of "don'ts" derived from those failure modes — keep them in front of the model and the output gets dramatically better.

The biggest lever is **layout variety**: forcing the model to plan slide-by-slide what *kind* of slide it's making (stat callout / two-column / icon rows / section divider / quote / chart-with-commentary) breaks the default behavior of repeating the same template ten times.