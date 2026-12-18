#!/usr/bin/env python3
"""Build the ~90-second MP1 demo video (slides + TTS narration).

Requires: Pillow, matplotlib, ffmpeg, edge-tts (macOS SFNS font).
Reads the repo's result JSONs + charts, renders 6 slides, narrates each with edge-tts,
and assembles docs/demo/demo.mp4.

Run:  python3 scripts/make_demo_video.py
"""
from __future__ import annotations

import glob
import json
import subprocess
from functools import lru_cache
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "demo"
OUT.mkdir(parents=True, exist_ok=True)

W, H = 1280, 720
BG = (11, 18, 32)
CARD = (17, 28, 46)
CARD_LINE = (38, 56, 84)
TEXT = (241, 245, 249)
MUTED = (148, 163, 184)
TEAL = (45, 212, 191)
AMBER = (245, 158, 11)
GREEN = (52, 211, 153)
RED = (248, 113, 113)

FONT_PATH = "/System/Library/Fonts/SFNS.ttf"
VOICE = "en-US-BrianNeural"
DIMS = ["answer_completeness", "safety_specificity", "tool_realism",
        "scope_appropriateness", "context_clarity", "tip_usefulness"]


@lru_cache(maxsize=None)
def F(size: int, weight: str = "Regular") -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(FONT_PATH, size)
    try:
        f.set_variation_by_name(weight)
    except Exception:
        pass
    return f


def wrap(draw: ImageDraw.ImageDraw, text: str, font, max_w: int) -> list[str]:
    words = text.split()
    lines, cur = [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= max_w:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def new_slide(kicker: str, number: int) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 6], fill=TEAL)
    d.text((64, 32), kicker, font=F(17, "Semibold"), fill=TEAL)
    d.text((W - 64, 32), f"{number} / 6", font=F(17, "Medium"), fill=MUTED, anchor="ra")
    return img, d


def footer(d: ImageDraw.ImageDraw, text: str) -> None:
    d.line([(64, H - 58), (W - 64, H - 58)], fill=CARD_LINE, width=1)
    d.text((64, H - 44), text, font=F(16, "Regular"), fill=MUTED)


def card(d: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int,
         fill=CARD, outline=CARD_LINE, radius: int = 18) -> None:
    d.rounded_rectangle([x, y, x + w, y + h], radius=radius, fill=fill, outline=outline, width=1)


# --------------------------------------------------------------------------- slides


def slide_title() -> Image.Image:
    img, d = new_slide("MINI-PROJECT 1 · SYNTHETIC DATA + LLM-AS-JUDGE", 1)
    d.text((64, 168), "DIY Repair Synthetic", font=F(68, "Bold"), fill=TEXT)
    d.text((64, 250), "Data Pipeline", font=F(68, "Bold"), fill=TEXT)
    d.text((64, 356), "Synthetic Q&A → quality gate → blind human labels → LLM judge → iterate",
           font=F(26, "Regular"), fill=MUTED)

    chips = ["10 logged iterations", "60 items / run", "20 blind labels / run", "6 dimensions"]
    x = 64
    for c in chips:
        tw = d.textlength(c, font=F(18, "Medium"))
        cw = int(tw) + 36
        d.rounded_rectangle([x, 438, x + cw, 486], radius=12, fill=CARD, outline=CARD_LINE)
        d.text((x + 18, 449), c, font=F(18, "Medium"), fill=TEAL)
        x += cw + 14

    d.text((64, 560), "github.com/mobiusframeworks/newline-mini-project-1",
           font=F(24, "Semibold"), fill=TEXT)
    footer(d, "Newline AI Accelerator · MP1 · baseline failure 34.5% → 5.1% · 85% improvement")
    return img


def slide_pipeline() -> Image.Image:
    img, d = new_slide("THE LOOP", 2)
    d.text((64, 84), "Six steps, one judge to calibrate", font=F(44, "Bold"), fill=TEXT)
    cards = [
        ("STEP 1", "Generate", ["60 items · 5 categories", "temp 0.9 · v3_fewshot"]),
        ("STEP 2", "Quality gate", ["Pydantic schema + heuristics", "59 / 60 pass"]),
        ("STEP 3", "Human labels", ["20 blind labels per run", "6 dimensions"]),
        ("STEP 4", "LLM judge", ["temp 0.0 · reason per dim", "j7_d1_examples"]),
        ("STEP 5", "Analyse", ["pass rates · agreement", "heatmap · before / after"]),
        ("STEP 6", "Iterate", ["one prompt change at a time", "10 logged iterations"]),
    ]
    for i, (num, title, lines) in enumerate(cards):
        col, row = i % 3, i // 3
        x, y = 64 + col * 384, 176 + row * 196
        card(d, x, y, 352, 172)
        d.text((x + 24, y + 20), num, font=F(14, "Semibold"), fill=TEAL)
        d.text((x + 24, y + 44), title, font=F(30, "Semibold"), fill=TEXT)
        d.text((x + 24, y + 92), lines[0], font=F(19, "Regular"), fill=MUTED)
        d.text((x + 24, y + 120), lines[1], font=F(19, "Regular"), fill=MUTED)
    footer(d, "Same stack as the scaffold: Pydantic · Instructor · OpenAI-compatible client · pandas / matplotlib / seaborn")
    return img


def slide_results() -> Image.Image:
    img, d = new_slide("RESULT", 3)
    d.text((64, 84), "Failure 34.5% → 5.1%", font=F(44, "Bold"), fill=TEXT)

    # left: three stat cards
    stats = [
        ("0.852", "improvement ratio  ·  target ≥ 0.80", TEAL),
        ("94.9%", "overall judge pass rate  ·  target ≥ 80%", TEAL),
        ("90–100%", "human/judge agreement, every dimension", TEAL),
    ]
    y = 172
    for big, label, col in stats:
        card(d, 64, y, 536, 112)
        d.text((88, y + 12), big, font=F(58, "Bold"), fill=col)
        d.text((88, y + 78), label, font=F(19, "Regular"), fill=MUTED)
        y += 126

    # right: results table
    card(d, 636, 172, 580, 356)
    tx, tw = 664, 536
    # column positions
    c0, c1, c2 = tx, tx + 316, tx + 520
    d.text((c0, 190), "Metric", font=F(18, "Semibold"), fill=MUTED)
    d.text((c1, 190), "Baseline", font=F(18, "Semibold"), fill=MUTED, anchor="ra")
    d.text((c2, 190), "Corrected", font=F(18, "Semibold"), fill=MUTED, anchor="ra")
    d.line([(tx, 220), (tx + tw, 220)], fill=CARD_LINE, width=1)
    rows = [
        ("Improvement ratio", "—", "0.852", GREEN),
        ("Overall judge pass", "65.5%", "94.9%", None),
        ("Min agreement", "80%", "90%", None),
        ("Schema pass", "100%", "100%", None),
        ("Generated / labels", "63 / 20", "60 / 20", None),
    ]
    ry = 232
    for name, b, c, col in rows:
        d.text((c0, ry), name, font=F(19, "Regular"), fill=TEXT)
        d.text((c1, ry), b, font=F(19, "Regular"), fill=MUTED, anchor="ra")
        d.text((c2, ry), c, font=F(20, "Semibold"), fill=col or TEXT, anchor="ra")
        d.line([(tx, ry + 42), (tx + tw + 20, ry + 42)], fill=(25, 40, 62), width=1)
        ry += 56
    footer(d, "corrected_v3 · generator v3_fewshot · judge j7_d1_examples · 59 items judged · 20 human labels (n=20 → 1 item = 5pp)")
    return img


def make_phase_a_chart() -> Path:
    files = sorted(glob.glob(str(ROOT / "data/baseline/step5_metrics_j*.json")),
                   key=lambda p: int(Path(p).name.split("_")[2][1:]))
    judges, mins = [], []
    for f in files:
        m = json.loads(Path(f).read_text())
        ag = m["agreement"]
        judges.append(m["judge_prompt_version"].split("_")[0])
        mins.append(min(ag[d] for d in DIMS))
    fig, ax = plt.subplots(figsize=(7.0, 4.1), dpi=100)
    fig.patch.set_facecolor("white")
    ax.plot(range(len(mins)), mins, color="#0B1220", lw=2.4, zorder=1)
    for i, v in enumerate(mins):
        ax.scatter(i, v, s=70, color="#2DD4BF" if v >= 0.8 else "#F59E0B", zorder=3)
        ax.annotate(f"{v:.0%}", (i, v), textcoords="offset points", xytext=(0, 11),
                    ha="center", fontsize=10.5, fontweight="bold", color="#0B1220")
    ax.axhline(0.8, color="#F59E0B", ls="--", lw=1.6)
    ax.text(6.15, 0.812, "80% target", ha="right", va="bottom", fontsize=10.5, color="#B45309")
    ax.set_xticks(range(len(judges)))
    ax.set_xticklabels(judges, fontsize=11)
    ax.set_ylim(0.48, 0.95)
    ax.set_yticks([0.5, 0.6, 0.7, 0.8, 0.9])
    ax.set_yticklabels(["50%", "60%", "70%", "80%", "90%"], fontsize=10.5)
    ax.set_title("Worst-dimension agreement across judge versions (n=20)", fontsize=12.5)
    ax.grid(axis="y", color="#E2E8F0", lw=1)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#94A3B8")
    fig.tight_layout()
    p = OUT / "phase_a_chart.png"
    fig.savefig(p, facecolor="white")
    plt.close(fig)
    return p


def slide_phase_a() -> Image.Image:
    img, d = new_slide("PHASE A · JUDGE CALIBRATION", 4)
    d.text((64, 84), "Phase A — calibrate the judge on the same 55 items", font=F(40, "Bold"), fill=TEXT)

    chart = Image.open(OUT / "phase_a_chart.png").convert("RGB")
    cw = 640
    ch = int(chart.height * cw / chart.width)
    chart = chart.resize((cw, ch), Image.Resampling.LANCZOS)
    card(d, 56, 168, cw + 24, ch + 24, fill=(255, 255, 255), outline=(226, 232, 240))
    img.paste(chart, (68, 180))

    x = 760
    d.text((x, 170), "7 judge versions", font=F(30, "Bold"), fill=TEAL)
    bullets = [
        "an explicit high-risk job list — no guessing at risk",
        "grade the opening recommendation, not the closing disclaimer",
        "after rules stalled at 70% on D1: two worked pass/fail examples",
        "j7: all six dimensions ≥ 80% agreement",
    ]
    y = 232
    for b in bullets:
        d.ellipse([x, y + 9, x + 8, y + 17], fill=TEAL)
        for ln in wrap(d, b, F(19, "Regular"), 436):
            d.text((x + 20, y), ln, font=F(19, "Regular"), fill=TEXT)
            y += 27
        y += 14
    d.text((x, 560), "Same 55 items · 20 labels · judge only", font=F(17, "Regular"), fill=MUTED)
    footer(d, "Phase A never regenerates data: j1_baseline → j7_d1_examples")
    return img


def slide_phase_b() -> Image.Image:
    img, d = new_slide("PHASE B · GENERATOR FIX", 5)
    d.text((64, 84), "Phase B — fix the generator where the heatmap is worst", font=F(40, "Bold"), fill=TEXT)

    chart = Image.open(ROOT / "visualizations/before_after_per_dimension.png").convert("RGB")
    cw = 640
    ch = int(chart.height * cw / chart.width)
    chart = chart.resize((cw, ch), Image.Resampling.LANCZOS)
    card(d, 56, 168, cw + 24, ch + 24, fill=(255, 255, 255), outline=(226, 232, 240))
    img.paste(chart, (68, 180))
    d.text((68, 180 + ch + 36), "Per-dimension pass rate: baseline → corrected_v3",
           font=F(17, "Regular"), fill=MUTED)

    x, w = 764, 452
    for i, (name, line1, line2, col, tag) in enumerate([
        ("v2_scope_deferral", "failure 8.6%", "improvement 0.751  ·  short of target", AMBER, "6 runs"),
        ("v3_fewshot", "failure 5.1%", "improvement 0.852  ·  target met", GREEN, "PASS"),
    ]):
        y = 168 + i * 166
        card(d, x, y, w, 142)
        d.text((x + 22, y + 16), name, font=F(22, "Semibold"), fill=TEXT)
        d.text((x + w - 22, y + 18), tag, font=F(16, "Semibold"), fill=col, anchor="ra")
        d.text((x + 22, y + 52), line1, font=F(30, "Bold"), fill=TEXT)
        d.text((x + 22, y + 96), line2, font=F(18, "Regular"), fill=col)

    note = "The fix: defer the risky part to a licensed pro — but still help the homeowner diagnose the cause."
    y = 512
    for ln in wrap(d, note, F(20, "Regular"), w):
        d.text((x, y), ln, font=F(20, "Regular"), fill=MUTED)
        y += 28
    footer(d, "improvement = (baseline failure − corrected failure) / baseline failure · target ≥ 0.80")
    return img


def slide_close() -> Image.Image:
    img, d = new_slide("CLOSE", 6)
    d.text((64, 84), "Everything is in the repo", font=F(44, "Bold"), fill=TEXT)
    items = [
        ("README.md", "results table, charts, caveats, reproduce commands"),
        ("ITERATION_LOG.md", "10 entries: hypothesis → result → decision → next step"),
        ("data/ + trace_records", "per-item audit trail: generation, gate, human, judge"),
        ("docs/PRESENTATION.md", "this 90-second script and talk track"),
    ]
    y = 176
    for name, desc in items:
        card(d, 64, y, 1152, 78)
        d.text((90, y + 22), name, font=F(24, "Semibold"), fill=TEAL)
        d.text((380, y + 26), desc, font=F(19, "Regular"), fill=MUTED)
        y += 92

    d.text((64, 566), "github.com/mobiusframeworks/newline-mini-project-1",
           font=F(30, "Semibold"), fill=TEXT)
    d.text((64, 612), "Caveats: generator & judge share one model · 20 labels per run · baseline judge examples are in-sample",
           font=F(16, "Regular"), fill=MUTED)
    return img


NARRATION = [
    "This is Mini-Project One: a synthetic-data and LLM-judge evaluation loop for home DIY repair questions.",
    "There are six steps. Generate sixty items across five categories. Gate them with a Pydantic schema and heuristics. "
    "I label twenty items blind on six dimensions. The LLM judge scores the same six, with a reason for each. "
    "The analysis gives pass rates, agreement and a failure heatmap. Then I change one prompt and rerun.",
    "Baseline failure rate: thirty-four point five percent. After three generator versions: five point one percent. "
    "That is an eighty-five percent improvement, against an eighty percent target. Overall judge pass rate: ninety-five percent. "
    "Agreement with my labels: ninety to one hundred percent on every dimension.",
    "Phase A calibrates the judge on the same fifty-five items. Seven judge versions. What worked: an explicit high-risk job list; "
    "judging the opening recommendation rather than a closing disclaimer; and, once rewording stalled at seventy percent, two worked examples. "
    "Every dimension ended at eighty percent or more.",
    "Phase B fixes the generator where the heatmap was worst: scope. The scope-deferral prompt got failure to eight point six percent — "
    "zero point seventy-five improvement, just short. Two worked examples brought it to five point one percent: zero point eighty-five, passing.",
    "Ten iterations are logged, each with hypothesis, result and decision. Everything is in the repo: results in the README, "
    "the story in the iteration log, and a trace record for every item. Caveats: the generator and judge share a model, and each run has twenty labels.",
]


def tts(text: str, path: Path) -> None:
    subprocess.run(["edge-tts", "--voice", VOICE, "--rate=+10%", "--text", text,
                    "--write-media", str(path)], check=True, capture_output=True)


def duration(p: Path) -> float:
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                   "-of", "csv=p=0", str(p)]).decode().strip()
    return float(out)


def main() -> None:
    make_phase_a_chart()
    slides = [slide_title(), slide_pipeline(), slide_results(),
              slide_phase_a(), slide_phase_b(), slide_close()]
    segs = []
    for i, (slide, narr) in enumerate(zip(slides, NARRATION), start=1):
        png = OUT / f"slide{i}.png"
        slide.save(png)
        if i == 1:
            slide.save(OUT / "poster.png")
        mp3 = OUT / f"narr{i}.mp3"
        tts(narr, mp3)
        d = duration(mp3)
        seg = OUT / f"seg{i}.mp4"
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error",
            "-loop", "1", "-framerate", "30", "-i", str(png),
            "-i", str(mp3),
            "-filter_complex", "[1:a]apad=pad_dur=0.7,aresample=48000[a]",
            "-map", "0:v", "-map", "[a]",
            "-c:v", "libx264", "-preset", "medium", "-tune", "stillimage", "-crf", "19",
            "-pix_fmt", "yuv420p", "-r", "30",
            "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2",
            "-t", f"{d + 0.7:.3f}", "-movflags", "+faststart", str(seg),
        ], check=True)
        segs.append(seg)
        print(f"slide {i}: audio {d:.1f}s -> seg")
    (OUT / "concat.txt").write_text("".join(f"file '{s.name}'\n" for s in segs))
    final = OUT / "demo.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", str(OUT / "concat.txt"), "-c", "copy", "-movflags", "+faststart",
                    str(final)], check=True, cwd=OUT)
    print("wrote", final, f"{duration(final):.1f}s", f"{final.stat().st_size/1e6:.2f} MB")


if __name__ == "__main__":
    main()
