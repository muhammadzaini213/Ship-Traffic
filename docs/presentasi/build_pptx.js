// Ship-Traffic presentation deck as an editable PPTX, dark-gold style (lecture module).
//   python docs/presentasi/build_deck.py            # writes deck_isi.json (slide content) and the HTML version
//   NODE_PATH=<node_modules folder with pptxgenjs> node docs/presentasi/build_pptx.js
// Output: docs/presentasi/Ship-Traffic-Presentation-EN.pptx. Change slide content only in build_deck.py.
// Bebas Neue and Poppins must be installed on the presenting computer; otherwise PowerPoint substitutes them.
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const HERE = __dirname;
const IMG = (n) => path.join(HERE, "img", n);
const OUT = path.join(HERE, "Ship-Traffic-Presentation-EN.pptx");
const DATA = JSON.parse(fs.readFileSync(path.join(HERE, "deck_isi.json"), "utf8"));

// palette and fonts (dark-gold-presentation style): gold is for lines only
const K = { bg: "2D2D2D", gold: "FED001", text: "FFFFFF", muted: "9A9A9A", line: "444444", mat: "FAFAFA" };
const DISPLAY = "Bebas Neue", BODY = "Poppins", LIGHT = "Poppins ExtraLight";
const IMGSIZE = { "aoi.jpg": [1600, 910], "quicklook.jpg": [1600, 1231], "otsu_cfar.jpg": [1600, 569],
                  "vh.jpg": [1217, 919], "failure.jpg": [1600, 558], "ml.jpg": [1600, 571], "peta.jpg": [1600, 1288],
                  "labeling.jpg": [1600, 1109] };

// stage geometry 1280 x 720 px = 13.333 x 7.5 in (96 px/in)
const px = (v) => v / 96;
const pt = (v) => v * 0.75;                     // font size px -> pt
const RULE_X = px(74), RULE_W = px(1132), BODY_X = px(86), BODY_W = px(1108), BODY_Y = px(142), BODY_H = px(462);

const plain = (t) => (t || "").replace(/<br\s*\/?>/g, "\n").replace(/&lt;/g, "<").replace(/&gt;/g, ">")
                               .replace(/&amp;/g, "&").replace(/<[^>]+>/g, "");
const upper = (t) => plain(t).toUpperCase();    // Bebas is always uppercase; written in capitals so a fallback font is too

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.title = "Masalembo Ship Traffic Detection";
pres.author = "Group 9B";
pres.theme = { headFontFace: DISPLAY, bodyFontFace: BODY };

const slideNumber = { x: px(1206) - 1.2, y: px(720 - 34 - 14), w: 1.2, h: 0.2, fontFace: BODY, fontSize: 10,
                      color: K.muted, align: "right" };
const rule = (y) => ({ rect: { x: RULE_X, y: px(y), w: RULE_W, h: px(3), fill: { color: K.gold }, line: { color: K.gold, width: 0 } } });
const diag = (y1, y2) => ({ line: { x: 0, y: px(y2), w: px(1280), h: px(y1 - y2), flipV: true,
                                     line: { color: K.gold, width: 2.25 } } });

pres.defineSlideMaster({ title: "DG_COVER", background: { color: K.bg }, slideNumber,
  objects: [diag(154, 10), diag(714, 572)] });
pres.defineSlideMaster({ title: "DG_FRAME", background: { color: K.bg }, slideNumber,
  objects: [rule(115), rule(626),
    { placeholder: { options: { name: "title", type: "title", x: RULE_X, y: px(4), w: RULE_W, h: px(111), fontFace: DISPLAY,
                                fontSize: pt(64), color: K.text, align: "center", valign: "middle", margin: 0 }, text: "" } }] });
pres.defineSlideMaster({ title: "DG_CLOSING", background: { color: K.bg }, slideNumber, objects: [rule(115), rule(626)] });

let sectionTitle = "Opening";
pres.addSection({ title: sectionTitle });
const T = { isTextBox: true, margin: 0 };

function frame(d) {
  const s = pres.addSlide({ masterName: "DG_FRAME", sectionTitle });
  s.addText(upper(d.head), { placeholder: "title" });
  if (d.notes) s.addNotes(d.notes);
  return s;
}

function addCover(d, first) {
  if (!first) { sectionTitle = plain(d.title); pres.addSection({ title: sectionTitle }); }
  const s = pres.addSlide({ masterName: "DG_COVER", sectionTitle });
  const titleH = px(68 * 1.1);
  const topicsH = d.topics.length ? px(30 + 28 * 1.5 * d.topics.length) : 0, byH = d.by ? px(26 + 26) : 0;
  let y = (7.5 - (titleH + topicsH + byH)) / 2;
  s.addText(upper(d.title), { ...T, x: px(140), y, w: px(1000), h: titleH, fontFace: DISPLAY, fontSize: pt(68),
                              color: K.text, align: "center", valign: "middle", objectName: "Title" });
  y += titleH;
  if (d.topics.length) {
    const w = 4.0;
    s.addText(d.topics.map((t, i) => ({ text: plain(t), options: { bullet: { code: "25CF", indent: 18 },
              breakLine: i < d.topics.length - 1 } })),
              { ...T, x: (13.333 - w) / 2, y: y + px(30), w, h: topicsH - px(30), fontFace: LIGHT, italic: true,
                fontSize: pt(28), color: K.text, lineSpacingMultiple: 1.25, valign: "top", objectName: "Topics" });
    y += topicsH;
  }
  if (d.by) s.addText(plain(d.by), { ...T, x: px(140), y: y + px(26), w: px(1000), h: px(26), fontFace: BODY,
                                     fontSize: pt(18), color: K.muted, align: "center", objectName: "Presenter" });
  if (d.notes) s.addNotes(d.notes);
}

function addContent(d) {
  const s = frame(d);
  let y = BODY_Y;
  if (d.sub) {
    s.addText(upper(d.sub), { ...T, x: BODY_X + px(18), y: y + px(18), w: BODY_W - px(18), h: px(54), fontFace: DISPLAY,
                              fontSize: pt(54), color: K.text, valign: "middle", objectName: "Subtitle" });
    y += px(18 + 54 + 34);
  }
  if (d.lead) {
    s.addText(plain(d.lead), { ...T, x: BODY_X, y, w: BODY_W, h: px(50), fontFace: BODY, fontSize: pt(27), color: K.text,
                               valign: "middle", objectName: "Lead" });
    y += px(50 + 28);
  }
  const lineH = px(26 * 1.85);
  s.addText(d.items.map((t, i) => ({ text: plain(t), options: { bullet: { code: "25CF", indent: 30 },
            breakLine: i < d.items.length - 1 } })),
            { ...T, x: BODY_X + px(34), y, w: BODY_W - px(34), h: lineH * d.items.length, fontFace: BODY, fontSize: pt(26),
              color: K.text, lineSpacingMultiple: 1.5, valign: "top", objectName: "Points" });
}

function addFigure(d) {
  const s = frame(d);
  const capH = px(48), pad = px(10);
  const [iw, ih] = IMGSIZE[d.img];
  const boxW = BODY_W, boxH = BODY_H - capH - px(10);
  const sc = Math.min((boxW - 2 * pad) / iw, (boxH - 2 * pad) / ih), w = iw * sc, h = ih * sc;
  const x = BODY_X + (boxW - w) / 2 - pad, y = BODY_Y + (boxH - h) / 2 - pad;
  s.addShape(pres.shapes.RECTANGLE, { x, y, w: w + 2 * pad, h: h + 2 * pad, fill: { color: K.mat },
                                      line: { color: K.mat, width: 0 }, objectName: "Image mat" });
  s.addImage({ path: IMG(d.img), x: x + pad, y: y + pad, w, h, altText: d.alt, objectName: "Image" });
  s.addText(plain(d.cap), { ...T, x: BODY_X, y: BODY_Y + BODY_H - capH, w: BODY_W, h: capH, fontFace: BODY,
                            fontSize: pt(16), color: K.muted, align: "center", valign: "top", objectName: "Caption" });
}

function addTable(d) {
  const s = frame(d);
  const none = { type: "none" };
  const head = d.header.map((h) => ({ text: upper(h), options: { fontFace: DISPLAY, fontSize: pt(28), color: K.text,
                                     border: [none, none, { type: "solid", pt: 1.5, color: K.gold }, none] } }));
  const body = d.rows.map((r) => r.map((c) => ({ text: plain(c), options: { fontFace: BODY, fontSize: pt(20), color: K.text,
                                     border: [none, none, { type: "solid", pt: 0.75, color: K.line }, none] } })));
  const n = d.header.length;
  const colW = n === 3 ? [2.2, 2.6, BODY_W - 4.8]
                       : [2.9, 1.5, 0.95, 1.5, 0.95, 1.2, 1.2, BODY_W - 10.2];
  s.addTable([head, ...body], { x: BODY_X, y: BODY_Y + px(12), w: BODY_W, colW, rowH: px(56), valign: "middle",
                                margin: [0, px(16), 0, px(16)], objectName: "Table" });
}

function addStatement(d) {
  const s = frame(d);
  s.addText(upper(d.line), { ...T, x: BODY_X, y: BODY_Y, w: BODY_W, h: BODY_H, fontFace: DISPLAY, fontSize: pt(54),
                             color: K.text, align: "center", valign: "middle", lineSpacingMultiple: 1.0,
                             objectName: "Statement" });
}

function addEnd(d) {
  if (sectionTitle !== "Closing") { sectionTitle = "Closing"; pres.addSection({ title: sectionTitle }); }
  const s = pres.addSlide({ masterName: "DG_CLOSING", sectionTitle });
  s.addText(upper(d.text), { ...T, x: BODY_X, y: px(118), w: BODY_W, h: px(508), fontFace: DISPLAY, fontSize: pt(72),
                             color: K.text, align: "center", valign: "middle", objectName: "Closing text" });
}

DATA.forEach((d, i) => ({ cover: (x) => addCover(x, i === 0), content: addContent, figure: addFigure, table: addTable,
                          statement: addStatement, end: addEnd })[d.kind](d));

(async () => {
  await pres.writeFile({ fileName: OUT });
  if (process.env.APPLY_THEME) {
    const { applyTheme } = require(process.env.APPLY_THEME);
    await applyTheme(OUT, { name: "Dark Gold Module", headFontFace: DISPLAY, bodyFontFace: BODY, colors: {
      dk1: K.bg, lt1: K.text, dk2: "1E1E1E", lt2: K.muted, accent1: K.gold, accent2: "8A8A8A", accent3: K.line,
      accent4: "181818", accent5: "7ED957", accent6: "FF6B6B", hlink: K.gold, folHlink: K.muted } });
  }
  console.log("wrote", OUT, DATA.length, "slides");
})();
