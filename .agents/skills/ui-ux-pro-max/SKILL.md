---
name: ui-ux-pro-max
description: Activate when building UI/UX — landing pages, dashboards, web apps, or any visual interface. Generates data-driven design systems (colors, typography, styles, patterns) from a 240KB curated database. Use BEFORE writing any frontend code. Also activate during BUILD when writing HTML/CSS/JS/React/Vue/Svelte components that need strong visual identity and creative direction — this skill covers both design system generation (STRATEGY/SPEC) and anti-AI-slop code execution (BUILD).
---

# UI/UX Pro Max Skill

> **Design decisions should come from data, not vibes.** This skill searches a curated database of 50+ styles, 97 color palettes, 57 font pairings, and 99 UX guidelines to generate a complete design system BEFORE any code is written.

## When to Activate

- Building a landing page, dashboard, or web app
- User asks for UI/UX design decisions (colors, fonts, layout)
- Starting any frontend implementation
- Reviewing or improving an existing UI

## Stream Coding Integration

```
🎯 STRATEGY: "What should this look like?"
   └─ /ui-ux-pro-max → generates design system
   └─ Output: design constraints for the spec

📋 SPEC: Design system = implementation spec sections
   └─ Colors, fonts, spacing, anti-patterns → spec tables
   └─ Pre-delivery checklist → test cases

⚡ BUILD: Code follows the design spec
   └─ Stitch MCP → generates visual scaffolding from the design system
   └─ Agent translates Stitch HTML → target framework (Svelte, React, etc.)
   └─ No guessing. Every visual choice traces to the design system.
```

## Usage

### 1. Generate a Design System (ALWAYS START HERE)

```bash
python3 .agents/skills/ui-ux-pro-max/scripts/search.py "<product_type> <industry> <keywords>" --design-system -p "Project Name"
```

**Example:**
```bash
python3 .agents/skills/ui-ux-pro-max/scripts/search.py "SaaS dashboard fintech professional" --design-system -p "FinTrack Pro"
```

Output includes: pattern, style, colors, typography, key effects, anti-patterns, and pre-delivery checklist.

### 2. Persist the Design System (for multi-session projects)

```bash
# Save as MASTER.md (global source of truth)
python3 .agents/skills/ui-ux-pro-max/scripts/search.py "<query>" --design-system --persist -p "Project Name"

# With page-specific override
python3 .agents/skills/ui-ux-pro-max/scripts/search.py "<query>" --design-system --persist -p "Project Name" --page "dashboard"
```

Creates `design-system/MASTER.md` and optional `design-system/pages/<page>.md` overrides.

### 3. Domain-Specific Searches (supplement the design system)

```bash
python3 .agents/skills/ui-ux-pro-max/scripts/search.py "<keyword>" --domain <domain> [-n <max_results>]
```

| Need | Domain | Example |
|------|--------|---------|
| More style options | `style` | `"glassmorphism dark"` |
| Chart recommendations | `chart` | `"real-time dashboard"` |
| UX best practices | `ux` | `"animation accessibility"` |
| Font pairings | `typography` | `"elegant luxury"` |
| Individual Google Fonts | `google-fonts` | `"monospace coding"` |
| Landing structure | `landing` | `"hero social-proof"` |
| Color palettes | `color` | `"fintech crypto"` |
| Product patterns | `product` | `"SaaS B2B"` |
| Icon sets | `icons` | `"minimal outline"` |

### 4. Stack-Specific Guidelines

```bash
python3 .agents/skills/ui-ux-pro-max/scripts/search.py "<keyword>" --stack <stack>
```

Available stacks: `react`, `nextjs`, `vue`, `svelte`, `astro`, `swiftui`, `react-native`, `flutter`, `nuxtjs`, `nuxt-ui`, `html-tailwind`, `shadcn`, `jetpack-compose`, `threejs`, `angular`, `laravel`

### 5. JSON Output (for programmatic use)

```bash
python3 .agents/skills/ui-ux-pro-max/scripts/search.py "<query>" --domain style --json
```

### 6. Score the Design Direction — DFII Gate

> Before generating visuals, score the design direction. A beautiful design that can't be maintained is worse than a plain one that can.

**DFII (Design Feasibility & Impact Index)** — evaluate on 5 dimensions (1–5 each):

| Dimension | Question |
|-----------|----------|
| **Aesthetic Impact** | How visually distinctive and memorable is this direction? |
| **Context Fit** | Does this aesthetic suit the product, audience, and purpose? |
| **Implementation Feasibility** | Can this be built cleanly with the target framework? |
| **Performance Safety** | Will it remain fast and accessible? |
| **Consistency Risk** | Can this be maintained across all screens/components? |

```
DFII = (Impact + Fit + Feasibility + Performance) − Consistency Risk
Range: -1 → +15
```

| DFII | Meaning | Action |
|------|---------|--------|
| **12–15** | Excellent | Execute fully |
| **8–11** | Strong | Proceed with discipline |
| **4–7** | Risky | Simplify effects or reduce scope |
| **≤ 3** | Weak | Rethink the design direction before generating |

**⛔ Do not proceed to Stitch generation or code with DFII < 8.** Revise MASTER.md constraints first.

### 7. Creative Execution Guidelines (BUILD phase)

> Applies whether you're generating code directly or after Stitch. These are the execution rules that separate memorable UI from AI-slop.

**Before coding, define a clear creative direction:**
- **Purpose**: What problem does this interface solve? Who uses it?
- **Tone**: Pick an extreme and commit — brutally minimal, chaos maximalism, retro-futurist, organic/natural, luxury/refined, editorial/magazine, brutalist/raw, art deco/geometric... Intentionality beats intensity.
- **Differentiation**: What is the one thing someone will remember?

**Execution guidelines:**

- **Typography**: Avoid generic typefaces (Arial, Inter, Roboto, system fonts). Choose distinctive, unexpected fonts. Pair a strong display font with a refined body font.
- **Color & Theme**: Commit to a coherent palette via CSS variables. One dominant color + sharp accents > timid balanced palettes.
- **Motion**: A well-orchestrated page load with staggered reveals (animation-delay) delivers more delight than scattered micro-interactions. Prefer CSS-only solutions for HTML. Motion library for React when available. Scroll-triggering and hover states that surprise.
- **Spatial Composition**: Unexpected layouts. Asymmetry. Overlap. Diagonal flow. Elements that break the grid. Generous negative space OR controlled density.
- **Backgrounds & Atmosphere**: No flat backgrounds by default. Gradient meshes, noise textures, geometric patterns, layered transparencies, dramatic shadows, grain overlays.

**Anti-patterns — never do these:**
- Overused font families: Inter, Roboto, Arial, Space Grotesk, system fonts
- Cliché color schemes: purple gradients on white backgrounds
- Predictable layouts and cookie-cutter component patterns
- Systematic symmetry, interchangeable card grids, generic hero sections
- Converging toward the same visual choices across generations — every design must be distinct

**⚠️ Complexity proportional to ambition:** a maximalist design requires elaborate code with animations. A minimalist design requires restraint, precision, and careful attention to spacing and typography. Elegance comes from the correct execution of the chosen vision.

### 8. Generate Visual Scaffolding with Stitch (OPTIONAL — requires Stitch MCP)

> **Prerequisite:** The Stitch MCP server must be configured and enabled. 
> This step uses Google Stitch to generate high-fidelity screen mockups from the design system, producing HTML/CSS scaffolding that the agent then translates into the target framework.

**When to use:** During ⚡ BUILD, after the design system exists in `MASTER.md`, before writing any frontend component code.

#### Step-by-step:

1. **Create a Stitch project** (once per project):
   ```
   Tool: mcp_StitchMCP_create_project
   Input: { "title": "<Project Name>" }
   → Save the projectId for subsequent calls.
   ```

2. **Generate each screen** by feeding the MASTER.md constraints into the prompt:
   ```
   Tool: mcp_StitchMCP_generate_screen_from_text
   Input: {
     "projectId": "<projectId>",
     "deviceType": "DESKTOP",
     "prompt": "<Compose a detailed prompt that includes:
       - The page layout from the spec
       - Key colors from MASTER.md (Primary, Accent, Background, Surface)
       - Font family from MASTER.md
       - Icon style from MASTER.md
       - Specific content/data for each section>"
   }
   → Returns: screenshot URL + HTML code URL + screenId
   ```

3. **Review the screenshot** — verify visual quality matches the design spec.

4. **Iterate if needed** — edit the screen:
   ```
   Tool: mcp_StitchMCP_edit_screens
   Input: {
     "projectId": "<projectId>",
     "selectedScreenIds": ["<screenId>"],
     "prompt": "<Describe what to change>"
   }
   ```

5. **Extract HTML** — retrieve the generated code:
   ```
   Tool: mcp_StitchMCP_get_screen
   Input: {
     "projectId": "<projectId>",
     "screenId": "<screenId>"
   }
   → Use the htmlCode downloadUrl to fetch the HTML/CSS scaffold.
   ```

6. **Translate to target framework** — the agent converts the raw HTML into the project's framework:
   - Replace Material Icons → Lucide (or whichever icon set MASTER.md specifies)
   - Convert HTML structure → framework components (Svelte 5, React, etc.)
   - Move inline styles → CSS variables from MASTER.md
   - Wire up reactive state, props, data binding
   - Apply framework-specific patterns from the stack CSV

#### Prompt Engineering for Stitch

When composing the `prompt` for `generate_screen_from_text`, always inject these from MASTER.md:

```
"A [page type] for '[Project Name]'. [Style description from MASTER.md].

Design constraints:
- Primary: [--color-primary hex]
- Accent: [--color-accent hex]
- Background: [--color-bg hex]
- Surface: [--color-surface hex]
- Font: [font family from MASTER.md]
- Icons: [icon set] outline style
- Border radius: [--radius-lg value] for cards

Layout:
[Detailed layout description from the page spec]"
```

#### What Stitch handles vs what the agent handles

| Stitch generates | Agent enforces |
|-----------------|----------------|
| Visual hierarchy and spatial layout | Exact hex colors from MASTER.md |
| Typography sizing and weight | Correct icon library (Lucide, not Material) |
| Card/component proportions | Framework-specific syntax (Svelte 5 runes, React hooks) |
| Responsive structure | CSS variable system from MASTER.md |
| Color harmony and tonal layering | Anti-patterns from MASTER.md |
| Content placement | Pre-delivery checklist compliance |

## Pre-Delivery Checklist

Before delivering any UI code, verify:

| # | Check | Rule |
|---|-------|------|
| 1 | **No emoji icons** | Use SVG (Heroicons, Lucide, Simple Icons) |
| 2 | **cursor-pointer** | On ALL clickable/hoverable elements |
| 3 | **Smooth transitions** | 150-300ms, ease-out for enter, ease-in for exit |
| 4 | **Contrast** | Light mode text ≥ 4.5:1 ratio |
| 5 | **Focus states** | Visible for keyboard navigation |
| 6 | **Reduced motion** | `prefers-reduced-motion` respected |
| 7 | **Responsive** | Tested at 375px, 768px, 1024px, 1440px |
| 8 | **No layout shift** | Hover states don't move elements |

## Design Quality Gate

> Before delivering, the design must pass a **quality** check — not just technical compliance.

| # | Check | Fail Criteria |
|---|-------|---------------|
| 1 | **Clear visual point of view** | Looks interchangeable with any generic SaaS UI |
| 2 | **Intentional typography & spacing** | Default browser/framework styles with no customization |
| 3 | **Color supports the product** | Random accent colors without a system, or cliché purple-gradient-on-white |
| 4 | **Motion is meaningful** | Animation exists only because it was easy to add, or scattered micro-interactions with no hierarchy |
| 5 | **Not "generic AI UI"** | Symmetrical card grids, interchangeable hero sections, placeholder-feeling typography |

### Design Anti-Patterns (never default to)

| ❌ Don't | ✅ Do Instead | Why |
|----------|---------------|-----|
| Interchangeable SaaS hero sections | Pick a direction (editorial, industrial, brutalist, etc.) and commit | Safe-average is worse than a strong, coherent aesthetic |
| Generic card piles with no hierarchy | Use asymmetry, overlap, or strong whitespace to establish visual focus | Equal-weight grids dilute attention |
| Random accent colors without a system | Define a palette with one dominant field and selective accents | Evenly weighted rainbow palettes create visual noise |
| Flat empty backgrounds | Use atmosphere: gradients, meshes, textures, subtle noise, layered transparency | Flat backgrounds rarely serve a product-facing page |
| Mixing design directions casually | Choose one aesthetic and execute it cleanly | Inconsistency reads as unfinished |

## Database Contents

| Data File | Records | Coverage |
|-----------|---------|----------|
| `styles.csv` | 85 UI styles | Glassmorphism, brutalism, neumorphism, AI Prompt Keywords, Light/Dark mode |
| `colors.csv` | 161 palettes | Semantic tokens (Primary, On Primary, Accent, Muted, Destructive, Ring) |
| `typography.csv` | 74 font pairings | Google Fonts with mood/use-case |
| `google-fonts.csv` | 1924 fonts | Full Google Fonts database with metadata, popularity, variable axes |
| `products.csv` | 162 product types | SaaS, e-commerce, portfolio, 80+ industry verticals |
| `landing.csv` | 35 patterns | Hero, CTA, social-proof patterns |
| `ux-guidelines.csv` | 99 guidelines | Animation, a11y, z-index, loading |
| `charts.csv` | 26 chart types | With When to Use/NOT, A11y Grade, Fallback |
| `ui-reasoning.csv` | 162 rules | Industry-specific design reasoning |
| `design.csv` | 1775 entries | Comprehensive design intelligence database |
| `stacks/*.csv` | 16 stacks | Framework-specific best practices |

---

**Remember**: A design system is a spec. If you skip generating one, you're vibe-coding the visuals. Stitch makes the visuals premium — but only if it's guided by the spec.

