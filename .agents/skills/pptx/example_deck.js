// example_deck.js
//
// Reference example: a 5-slide deck demonstrating layout variety,
// proper palette use, icons, and a chart. Run with:
//   node example_deck.js
//
// Prerequisites:
//   npm install pptxgenjs react react-dom react-icons sharp

const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const { FaRocket, FaShieldAlt, FaChartLine, FaUsers } = require("react-icons/fa");

// --- Palette (Ocean Gradient) ---
const PRIMARY = "065A82"; // deep blue
const SECONDARY = "1C7293"; // teal
const ACCENT = "21295C"; // midnight
const LIGHT = "FFFFFF";
const MUTED = "64748B";
const BG_LIGHT = "F8FAFC";

// --- Helpers ---
function renderIconSvg(IconComponent, color, size = 256) {
    return ReactDOMServer.renderToStaticMarkup(
        React.createElement(IconComponent, { color, size: String(size) })
    );
}
async function iconToBase64Png(IconComponent, color, size = 256) {
    const svg = renderIconSvg(IconComponent, color, size);
    const png = await sharp(Buffer.from(svg)).png().toBuffer();
    return "image/png;base64," + png.toString("base64");
}
const makeCardShadow = () => ({
    type: "outer", color: "000000", opacity: 0.12,
    blur: 8, offset: 2, angle: 90,
});

(async () => {
    const pres = new pptxgen();
    pres.layout = "LAYOUT_16x9"; // 10" × 5.625"
    pres.title = "Q4 Strategy Review";

    // ============================================================
    // Slide 1 — Title (dark, full bleed)
    // ============================================================
    const s1 = pres.addSlide();
    s1.background = { color: ACCENT };

    // Vertical accent bar
    s1.addShape(pres.shapes.RECTANGLE, {
        x: 0.6, y: 1.6, w: 0.08, h: 2.4,
        fill: { color: SECONDARY }, line: { color: SECONDARY },
    });

    s1.addText("Q4 Strategy Review", {
        x: 0.9, y: 1.5, w: 8, h: 1.2,
        fontFace: "Georgia", fontSize: 44, bold: true, color: LIGHT, margin: 0,
    });
    s1.addText("Building momentum into 2026", {
        x: 0.9, y: 2.7, w: 8, h: 0.6,
        fontFace: "Calibri", fontSize: 20, italic: true, color: SECONDARY, margin: 0,
    });
    s1.addText("Acme Corp · November 2025", {
        x: 0.9, y: 4.6, w: 8, h: 0.4,
        fontFace: "Calibri", fontSize: 12, color: "94A3B8", charSpacing: 3, margin: 0,
    });

    // ============================================================
    // Slide 2 — Stat callouts (3 large numbers)
    // ============================================================
    const s2 = pres.addSlide();
    s2.background = { color: LIGHT };

    s2.addText("By the Numbers", {
        x: 0.5, y: 0.4, w: 9, h: 0.6,
        fontFace: "Georgia", fontSize: 32, bold: true, color: ACCENT, margin: 0,
    });
    s2.addText("Q4 trailing performance vs last year", {
        x: 0.5, y: 1.05, w: 9, h: 0.4,
        fontFace: "Calibri", fontSize: 14, color: MUTED, italic: true, margin: 0,
    });

    const stats = [
        { value: "+24%", label: "Revenue growth" },
        { value: "97%", label: "Customer retention" },
        { value: "3.2x", label: "Pipeline coverage" },
    ];
    stats.forEach((stat, i) => {
        const x = 0.5 + i * 3.1;
        s2.addShape(pres.shapes.RECTANGLE, {
            x, y: 2.0, w: 2.9, h: 2.6,
            fill: { color: BG_LIGHT }, line: { color: BG_LIGHT },
            shadow: makeCardShadow(),
        });
        s2.addShape(pres.shapes.RECTANGLE, {
            x, y: 2.0, w: 2.9, h: 0.08,
            fill: { color: PRIMARY }, line: { color: PRIMARY },
        });
        s2.addText(stat.value, {
            x, y: 2.3, w: 2.9, h: 1.5,
            fontFace: "Georgia", fontSize: 60, bold: true, color: PRIMARY,
            align: "center", valign: "middle", margin: 0,
        });
        s2.addText(stat.label, {
            x, y: 3.8, w: 2.9, h: 0.5,
            fontFace: "Calibri", fontSize: 14, color: ACCENT,
            align: "center", margin: 0,
        });
    });

    // ============================================================
    // Slide 3 — Icon + text rows (4 priorities)
    // ============================================================
    const s3 = pres.addSlide();
    s3.background = { color: LIGHT };

    s3.addText("Strategic Priorities", {
        x: 0.5, y: 0.4, w: 9, h: 0.6,
        fontFace: "Georgia", fontSize: 32, bold: true, color: ACCENT, margin: 0,
    });

    const priorities = [
        { Icon: FaRocket, title: "Accelerate launches", desc: "Ship two new products by Q2 with cross-functional pods." },
        { Icon: FaShieldAlt, title: "Harden the platform", desc: "Reduce P0 incidents by 50% via reliability investments." },
        { Icon: FaChartLine, title: "Grow upmarket", desc: "Land 8 enterprise logos > $250k ARR by year-end." },
        { Icon: FaUsers, title: "Invest in the team", desc: "Hire 12 senior ICs and roll out new mentorship program." },
    ];
    for (let i = 0; i < priorities.length; i++) {
        const p = priorities[i];
        const y = 1.4 + i * 0.95;
        // Icon in colored circle
        s3.addShape(pres.shapes.OVAL, {
            x: 0.6, y, w: 0.7, h: 0.7,
            fill: { color: PRIMARY }, line: { color: PRIMARY },
        });
        const iconData = await iconToBase64Png(p.Icon, "#FFFFFF", 256);
        s3.addImage({ data: iconData, x: 0.78, y: y + 0.18, w: 0.34, h: 0.34 });

        s3.addText(p.title, {
            x: 1.55, y: y + 0.02, w: 7.8, h: 0.4,
            fontFace: "Calibri", fontSize: 18, bold: true, color: ACCENT, margin: 0,
        });
        s3.addText(p.desc, {
            x: 1.55, y: y + 0.4, w: 7.8, h: 0.4,
            fontFace: "Calibri", fontSize: 13, color: MUTED, margin: 0,
        });
    }

    // ============================================================
    // Slide 4 — Two-column: chart + commentary
    // ============================================================
    const s4 = pres.addSlide();
    s4.background = { color: LIGHT };

    s4.addText("Quarterly Revenue", {
        x: 0.5, y: 0.4, w: 9, h: 0.6,
        fontFace: "Georgia", fontSize: 32, bold: true, color: ACCENT, margin: 0,
    });

    // Left: chart
    s4.addChart(pres.charts.BAR, [{
        name: "Revenue ($M)",
        labels: ["Q1", "Q2", "Q3", "Q4"],
        values: [4.5, 5.2, 6.1, 7.4],
    }], {
        x: 0.5, y: 1.3, w: 5.5, h: 3.8, barDir: "col",
        chartColors: [PRIMARY],
        chartArea: { fill: { color: LIGHT }, roundedCorners: true },
        catAxisLabelColor: MUTED,
        valAxisLabelColor: MUTED,
        catAxisLabelFontSize: 11,
        valAxisLabelFontSize: 11,
        valGridLine: { color: "E2E8F0", size: 0.5 },
        catGridLine: { style: "none" },
        showValue: true, dataLabelPosition: "outEnd", dataLabelColor: ACCENT,
        showLegend: false,
    });

    // Right: commentary
    s4.addText("Key drivers", {
        x: 6.4, y: 1.3, w: 3.2, h: 0.4,
        fontFace: "Calibri", fontSize: 16, bold: true, color: ACCENT, margin: 0,
    });
    s4.addText([
        { text: "Enterprise tier expansion (+38% YoY)", options: { bullet: true, breakLine: true } },
        { text: "Lower churn driven by onboarding revamp", options: { bullet: true, breakLine: true } },
        { text: "EU launch contributed $1.1M in Q4", options: { bullet: true } },
    ], {
        x: 6.4, y: 1.8, w: 3.2, h: 3,
        fontFace: "Calibri", fontSize: 13, color: ACCENT, paraSpaceAfter: 8,
    });

    // ============================================================
    // Slide 5 — Closing (dark, single message)
    // ============================================================
    const s5 = pres.addSlide();
    s5.background = { color: ACCENT };

    s5.addText("Thank you", {
        x: 0.5, y: 2.0, w: 9, h: 1,
        fontFace: "Georgia", fontSize: 54, bold: true, color: LIGHT,
        align: "center", margin: 0,
    });
    s5.addText("Questions welcome.", {
        x: 0.5, y: 3.0, w: 9, h: 0.5,
        fontFace: "Calibri", fontSize: 18, italic: true, color: SECONDARY,
        align: "center", margin: 0,
    });

    await pres.writeFile({ fileName: "example_deck.pptx" });
    console.log("Wrote example_deck.pptx");
})();