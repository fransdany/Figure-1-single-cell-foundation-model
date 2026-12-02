#!/usr/bin/env python3
r"""
Draw Figure 1 of Dany & Budiarto, "Bigger is not yet better" (Briefings in Bioinformatics, Opinion Article).

Figure 1 is a schematic, not a data plot: (A) the current scaling-first way of evaluating single-cell
foundation models and (B) the proposed validation-first way. Every shape is drawn from matplotlib
primitives, so the figure can be regenerated and edited without any drawing software.

Requirements: Python >= 3.8, matplotlib >= 3.5 and pillow (the script checks for both before it starts).

Usage (any ONE of these):
    Jupyter, recommended:   %run "C:/BiB/make_figure1_fixed.py"
    Jupyter, other folder:  %run "C:/BiB/make_figure1_fixed.py" --outdir "C:/BiB/Figure 1 (v5)"
    Jupyter, pasted code:   paste this whole file into one cell and run it
    Anaconda Prompt:        conda activate docking
                            python C:\BiB\make_figure1_fixed.py

    Missing matplotlib or pillow: the script stops and prints the exact install command for the
    Python you are using. Add --install-missing to let it install them itself, for example
        %run "C:/BiB/make_figure1_fixed.py" --install-missing

    The script prints each step ("writing Figure1.svg ... ok") and finishes with a list of the files it
    wrote and their sizes. If those lines do not appear, the script did not finish: check for a
    "kernel died/restarting" message, or run it from Anaconda Prompt to see the full error.

Outputs:
    Figure1.svg   editable vector (text kept as text)
    Figure1.pdf   vector, fonts embedded
    Figure1.png   300 dpi preview
    Figure1.tiff  600 dpi, RGB, LZW-compressed (for journal upload)

To change wording, edit the PANEL_A / PANEL_B dictionaries below; '\n' marks a line break.
"""
import argparse
import importlib
import importlib.util
import io
import os
import re
import subprocess
import sys
from pathlib import Path

# ----------------------------------------------------------------------------------------------
# Package check (runs before matplotlib is imported)
# ----------------------------------------------------------------------------------------------
REQUIRED = {"matplotlib": "matplotlib>=3.5", "PIL": "pillow"}   # import name -> package to install
# Set to True (or run with --install-missing) to let the script install missing packages itself,
# into the same Python that is running it. Off by default so your environments are never changed silently.
AUTO_INSTALL = False


def ensure_packages(auto_install=False):
    missing = [pkg for mod, pkg in REQUIRED.items() if importlib.util.find_spec(mod) is None]
    if not missing:
        return
    in_conda = (Path(sys.prefix) / "conda-meta").is_dir()
    in_jupyter = "ipykernel" in sys.modules
    pkgs = " ".join(f'"{m}"' for m in missing)
    if in_conda:
        how = (f"%conda install -c conda-forge {pkgs}" if in_jupyter
               else f'conda install -p "{sys.prefix}" -c conda-forge {pkgs}')
    else:
        how = f"%pip install {pkgs}" if in_jupyter else f'"{sys.executable}" -m pip install {pkgs}'
    if not auto_install:
        raise ImportError(
            f"Missing package(s): {', '.join(missing)}\n"
            f"Python in use: {sys.executable}\n"
            f"Install them into this Python with:\n    {how}\n"
            f"then run the script again (or re-run with --install-missing to let the script do it).")
    print(f"Installing missing package(s) into {sys.executable}: {', '.join(missing)}", flush=True)
    subprocess.check_call([sys.executable, "-m", "pip", "install", *missing])
    importlib.invalidate_caches()


ensure_packages(AUTO_INSTALL or "--install-missing" in sys.argv)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import (Arc, Circle, Ellipse, FancyArrow, FancyArrowPatch, FancyBboxPatch,
                                Polygon, Rectangle, Wedge)
from PIL import Image

# ----------------------------------------------------------------------------------------------
# Text (edit here)
# ----------------------------------------------------------------------------------------------
PANEL_A = {
    "letter": "A",
    "title": "Current: scaling-first",
    "steps": [
        "Pretraining on\never-larger atlases",
        "Foundation model\nlearns by observation",
        "Evaluation on\nexisting data",
        "Virtual-cell\nclaims",
    ],
    "notes": [
        "Gains level off early:\nno clear data scaling law",
        "Atlas pretraining adds\nlittle over random\nembeddings",
        "Test data overlap\ntraining data;\nscores can mislead",
        "Often no better than\nsimple baselines",
    ],
    "bracket": "Evaluation cannot separate learning from artefact",
}
PANEL_B = {
    "letter": "B",
    "title": "Proposed: validation-first",
    "steps": [
        "Baselines\nand ablations",
        "Shared, calibrated\nbenchmarks",
        "Prospective\nlaboratory tests",
        "Evidence-based\nreadiness",
    ],
    "notes": [
        "Average, additive, linear,\nscVI, Harmony; untrained\nmodel; less pretraining data",
        "Hidden test sets,\noverlap checks, scores\nchecked with ± controls",
        "Experiments after the\nmodel is frozen; baseline\npicks tested side by side",
        "Beats the simplest\nmethod that could\ndo the job",
    ],
    "bracket": "Standards for journals, reviewers and developers",
}

# ----------------------------------------------------------------------------------------------
# Style
# ----------------------------------------------------------------------------------------------
GREEN = "#7DBA5C"        # positive / proposed elements
PURPLE = "#9B72D3"       # weaknesses (text and badge)
PURPLE_LIGHT = "#C7B3E6" # overlap segment
GREY_FILL = "#D6D6D8"    # icon fills
GREY_PAGE = "#ECECED"    # report page
GREY_LINE = "#B4B4B6"    # icon outlines and arrows
GREY_TEXT = "#6F6F73"    # panel titles
TEXT = "#2E2E33"         # step titles and notes
BRACKET = "#A9B59C"      # bracket colour

W, H = 7.0, 6.12          # figure size in inches (fits a 17-cm full-width column)
COL_X0, COL_W = 0.30, 1.68  # left edge of first column and column width (inches)
ICON_DX = 0.62            # icon centre offset from the column's left edge

FS_LETTER, FS_TITLE, FS_STEP, FS_NOTE, FS_BRACKET = 17, 11.5, 9.2, 7.8, 8.6
LW = 1.4


def pick_font():
    """Use Arial/Helvetica when installed; otherwise fall back to a metric-compatible sans."""
    available = {f.name for f in font_manager.fontManager.ttflist}
    for name in ["Arial", "Helvetica", "Liberation Sans", "Arimo", "DejaVu Sans"]:
        if name in available:
            return name
    return "sans-serif"


def col_left(i):
    return COL_X0 + i * COL_W


def icon_cx(i):
    return col_left(i) + ICON_DX


# ----------------------------------------------------------------------------------------------
# Icons (each drawn around a centre point; sizes in inches)
# ----------------------------------------------------------------------------------------------
def cylinder(ax, x0, yb, w, h):
    eh = 0.26 * w
    ax.add_patch(Rectangle((x0, yb), w, h, fc="white", ec="none", zorder=2))
    ax.add_patch(Ellipse((x0 + w / 2, yb), w, eh, fc="white", ec="none", zorder=2))
    ax.add_patch(Arc((x0 + w / 2, yb), w, eh, theta1=180, theta2=360, ec=GREY_LINE, lw=LW * 1.3, zorder=3))
    ax.plot([x0, x0], [yb, yb + h], color=GREY_LINE, lw=LW * 1.3, zorder=3, solid_capstyle="round")
    ax.plot([x0 + w, x0 + w], [yb, yb + h], color=GREY_LINE, lw=LW * 1.3, zorder=3, solid_capstyle="round")
    ax.add_patch(Ellipse((x0 + w / 2, yb + h), w, eh, fc="white", ec=GREY_LINE, lw=LW * 1.3, zorder=3))


def icon_atlases(ax, cx, cy):
    yb = cy - 0.30
    specs = [(cx - 0.62, 0.30, 0.20), (cx - 0.42, 0.42, 0.32), (cx - 0.16, 0.56, 0.48)]
    for x0, w, h in specs:
        cylinder(ax, x0, yb, w, h)
    ax.add_patch(FancyArrowPatch((cx - 0.52, cy + 0.12), (cx + 0.36, cy + 0.42),
                                 connectionstyle="arc3,rad=-0.22", arrowstyle="-|>",
                                 mutation_scale=13, lw=2.6, color=GREEN, zorder=4,
                                 capstyle="round"))


def icon_model(ax, cx, cy):
    bw, bh = 0.92, 0.11
    for k in range(4):
        y = cy + 0.30 - k * 0.155
        ax.add_patch(FancyBboxPatch((cx - bw / 2, y - bh / 2), bw, bh,
                                    boxstyle="round,pad=0,rounding_size=0.055",
                                    fc=GREY_FILL, ec="none", zorder=2))
    n, s, gap = 8, 0.075, 0.118
    x_start = cx - (n - 1) * gap / 2
    for k in range(n):
        color = GREEN if k in (2, 5) else GREY_FILL
        ax.add_patch(Rectangle((x_start + k * gap - s / 2, cy - 0.36 - s / 2), s, s,
                               fc=color, ec="none", zorder=2))
    ax.add_patch(FancyArrowPatch((cx, cy - 0.30), (cx, cy - 0.17), arrowstyle="-|>",
                                 mutation_scale=8, lw=1.2, color=GREY_LINE, zorder=3))


def icon_evaluation(ax, cx, cy, font):
    bh = 0.10
    # pretraining bar with an overlapping (purple) end
    ax.add_patch(FancyBboxPatch((cx - 0.55, cy + 0.13), 0.72, bh, boxstyle="round,pad=0,rounding_size=0.05",
                                fc=GREY_FILL, ec="none", zorder=2))
    ax.add_patch(FancyBboxPatch((cx - 0.06, cy + 0.13), 0.23, bh, boxstyle="round,pad=0,rounding_size=0.05",
                                fc=PURPLE_LIGHT, ec="none", zorder=3))
    # test bar with an overlapping (purple) start
    ax.add_patch(FancyBboxPatch((cx - 0.06, cy - 0.17), 0.72, bh, boxstyle="round,pad=0,rounding_size=0.05",
                                fc=GREY_FILL, ec="none", zorder=2))
    ax.add_patch(FancyBboxPatch((cx - 0.06, cy - 0.17), 0.23, bh, boxstyle="round,pad=0,rounding_size=0.05",
                                fc=PURPLE, ec="none", alpha=0.85, zorder=3))
    ax.text(cx - 0.55, cy + 0.33, "pretraining", fontsize=7.4, style="italic", color=GREY_TEXT,
            ha="left", va="center", family=font)
    ax.text(cx - 0.28, cy - 0.12, "test", fontsize=7.4, style="italic", color=GREY_TEXT,
            ha="right", va="center", family=font)
    # magnifier
    mx, my, r = cx + 0.07, cy + 0.02, 0.25
    ax.add_patch(Circle((mx, my), r, fc="none", ec=GREEN, lw=4.2, zorder=5))
    ax.plot([mx + r * 0.72, mx + 0.47], [my - r * 0.72, my - 0.46], color=GREEN, lw=6,
            solid_capstyle="round", zorder=5)


def icon_report(ax, cx, cy, badge):
    pw, ph = 0.60, 0.80
    x0, y0 = cx - pw / 2, cy - ph / 2
    ax.add_patch(FancyBboxPatch((x0, y0), pw, ph, boxstyle="round,pad=0,rounding_size=0.03",
                                fc=GREY_PAGE, ec="none", zorder=2))
    # small line chart
    xs = [x0 + 0.07, x0 + 0.16, x0 + 0.23, x0 + 0.33]
    ys = [y0 + 0.58, y0 + 0.67, y0 + 0.62, y0 + 0.74]
    ax.plot(xs, ys, color=GREY_LINE, lw=1.6, solid_joinstyle="round", zorder=3)
    for k in range(5):
        y = y0 + 0.74 - k * 0.055
        ax.plot([x0 + 0.42, x0 + 0.53], [y, y], color=GREY_FILL, lw=2.2, solid_capstyle="round", zorder=3)
    for k, frac in enumerate([0.86, 0.80, 0.86, 0.66, 0.74]):
        y = y0 + 0.36 - k * 0.065
        ax.plot([x0 + 0.07, x0 + 0.07 + frac * (pw - 0.14)], [y, y], color=GREY_FILL, lw=2.2,
                solid_capstyle="round", zorder=3)
    bx, by, br = x0 + pw - 0.02, y0 + 0.10, 0.155
    if badge == "question":
        ax.add_patch(Circle((bx, by), br, fc=PURPLE, ec="none", zorder=4))
        ax.text(bx, by - 0.005, "?", fontsize=15, fontweight="bold", color="white",
                ha="center", va="center", zorder=5)
    else:
        ax.add_patch(Circle((bx, by), br, fc=GREEN, ec="none", zorder=4))
        ax.plot([bx - 0.075, bx - 0.02, bx + 0.08], [by + 0.0, by - 0.055, by + 0.06], color="white",
                lw=3.2, solid_capstyle="round", solid_joinstyle="round", zorder=5)


def icon_balance(ax, cx, cy):
    s = 0.74
    ax.add_patch(FancyBboxPatch((cx - s / 2, cy - s / 2), s, s, boxstyle="round,pad=0,rounding_size=0.04",
                                fc=GREY_FILL, ec="none", zorder=2))
    ax.add_patch(FancyBboxPatch((cx - 0.30, cy - 0.32), 0.60, 0.05, boxstyle="round,pad=0,rounding_size=0.02",
                                fc="white", ec="none", zorder=3))
    ax.add_patch(Polygon([(cx - 0.035, cy - 0.21), (cx + 0.035, cy - 0.21), (cx, cy + 0.17)],
                         closed=True, fc=GREEN, ec="none", zorder=3))
    beam_y = cy + 0.17
    ax.plot([cx - 0.27, cx + 0.27], [beam_y, beam_y], color=GREEN, lw=3, solid_capstyle="round", zorder=4)
    for sx in (-1, 1):
        px = cx + sx * 0.27
        pan_y = cy - 0.03
        ax.plot([px, px - 0.09], [beam_y, pan_y], color=GREEN, lw=1.8, zorder=4)
        ax.plot([px, px + 0.09], [beam_y, pan_y], color=GREEN, lw=1.8, zorder=4)
        ax.add_patch(Wedge((px, pan_y), 0.11, 180, 360, fc=GREEN, ec="none", zorder=4))


def icon_benchmark(ax, cx, cy):
    base = cy - 0.20
    for k, (h, dx) in enumerate([(0.40, -0.25), (0.22, -0.04), (0.29, 0.17)]):
        ax.add_patch(Rectangle((cx + dx - 0.085, base), 0.17, h, fc=GREY_FILL, ec="none", zorder=2))
    for k, length in enumerate([0.84, 0.66, 0.52]):
        y = base - 0.09 - k * 0.075
        ax.plot([cx - 0.36, cx - 0.36 + length], [y, y], color=GREEN, lw=3, solid_capstyle="round", zorder=3)
    lx, ly = cx + 0.33, cy + 0.20        # padlock body centre
    ax.add_patch(Arc((lx, ly + 0.08), 0.12, 0.17, theta1=0, theta2=180, ec=GREEN, lw=3.2, zorder=4))
    ax.plot([lx - 0.06, lx - 0.06], [ly + 0.05, ly + 0.08], color=GREEN, lw=3.2, zorder=4)
    ax.plot([lx + 0.06, lx + 0.06], [ly + 0.05, ly + 0.08], color=GREEN, lw=3.2, zorder=4)
    ax.add_patch(FancyBboxPatch((lx - 0.095, ly - 0.085), 0.19, 0.15, boxstyle="round,pad=0,rounding_size=0.025",
                                fc=GREEN, ec="none", zorder=5))
    ax.add_patch(Circle((lx, ly - 0.01), 0.022, fc="white", ec="none", zorder=6))


def icon_flask(ax, cx, cy):
    top, neck_bot, bot = cy + 0.36, cy + 0.08, cy - 0.37
    nw, bw = 0.085, 0.31

    def half_width(y):
        if y >= neck_bot:
            return nw
        return nw + (bw - nw) * (neck_bot - y) / (neck_bot - bot)

    glass = [(cx - nw, top), (cx - nw, neck_bot), (cx - bw, bot), (cx + bw, bot), (cx + nw, neck_bot), (cx + nw, top)]
    ax.add_patch(Polygon(glass, closed=True, fc=GREY_FILL, ec=GREY_FILL, lw=3, joinstyle="round", zorder=2))
    lvl = cy - 0.13
    liquid = [(cx - half_width(lvl), lvl), (cx - bw, bot), (cx + bw, bot), (cx + half_width(lvl), lvl)]
    ax.add_patch(Polygon(liquid, closed=True, fc=GREEN, ec=GREEN, lw=3, joinstyle="round", zorder=3))
    ax.add_patch(FancyBboxPatch((cx - 0.13, top - 0.005), 0.26, 0.05, boxstyle="round,pad=0,rounding_size=0.02",
                                fc=GREY_LINE, ec="none", zorder=3))
    for (dx, dy, r) in [(-0.03, -0.05, 0.03), (0.04, 0.03, 0.022), (0.005, 0.12, 0.016)]:
        ax.add_patch(Circle((cx + dx, cy + dy), r, fc=GREEN, ec="none", zorder=4))


def hollow_arrow(ax, x, y, length=0.30):
    ax.add_patch(FancyArrow(x, y, length, 0, width=0.085, head_width=0.21, head_length=0.13,
                            length_includes_head=True, fc="white", ec=GREY_LINE, lw=1.3, zorder=2))


# ----------------------------------------------------------------------------------------------
# TIFF export
# ----------------------------------------------------------------------------------------------
# LZW compression is done by native libraries (libtiff inside Pillow, or imagecodecs for tifffile).
# In some Windows/conda set-ups these crash Python outright, which kills the Jupyter kernel with no
# error message. Each LZW attempt therefore runs in a separate Python process: if it crashes, only
# that process dies, and the next method is tried. The last resort, an uncompressed TIFF, uses no
# compression library at all. Every attempt reads its file back and checks it matches the image.
_TIFF_LZW_ATTEMPTS = [
    ("LZW", r"""
import sys
from PIL import Image, ImageChops
src = Image.open(sys.argv[1]).convert("RGB")
src.save(sys.argv[2], dpi=(600, 600), compression="tiff_lzw")
back = Image.open(sys.argv[2]).convert("RGB")
assert back.size == src.size and ImageChops.difference(src, back).getbbox() is None
"""),
    ("LZW via tifffile", r"""
import sys
import numpy as np, tifffile
from PIL import Image
a = np.asarray(Image.open(sys.argv[1]).convert("RGB"))
try:
    tifffile.imwrite(sys.argv[2], a, photometric="rgb", compression="lzw",
                     resolution=(600, 600), resolutionunit="INCH")
except TypeError:   # older tifffile versions
    tifffile.imwrite(sys.argv[2], a, photometric="rgb", compression="lzw", resolution=(600, 600, "INCH"))
assert np.array_equal(tifffile.imread(sys.argv[2]), a)
"""),
]


def save_tiff(png_path, tiff_path):
    """Write a 600-dpi RGB TIFF from a 600-dpi PNG; return a short description of the method used."""
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)   # no console window pop-up on Windows
    failures = []
    for name, code in _TIFF_LZW_ATTEMPTS:
        try:
            r = subprocess.run([sys.executable, "-c", code, str(png_path), str(tiff_path)],
                               capture_output=True, text=True, timeout=300, creationflags=flags)
        except subprocess.TimeoutExpired:
            failures.append(f"{name}: timed out")
            continue
        if r.returncode == 0 and tiff_path.is_file() and tiff_path.stat().st_size > 0:
            return name
        last = (r.stderr.strip().splitlines() or ["no error message (Python crashed)"])[-1]
        failures.append(f"{name}: exit code {r.returncode & 0xFFFFFFFF:#x}, {last}")
    # Last resort: uncompressed TIFF (Pillow's built-in writer, no compression library involved).
    Image.open(png_path).convert("RGB").save(tiff_path, dpi=(600, 600))
    size_mb = tiff_path.stat().st_size / 1024 ** 2
    print(f"\n    note: LZW compression is not working in this Python, so the TIFF is uncompressed "
          f"({size_mb:.0f} MB, same image).\n    details: " + " | ".join(failures) + "\n   ", end=" ")
    return "uncompressed"


# ----------------------------------------------------------------------------------------------
# Panel layout
# ----------------------------------------------------------------------------------------------
def panel_header(ax, y_top, panel, font, underline_len):
    ax.text(0.02, y_top, panel["letter"], fontsize=FS_LETTER, fontweight="bold", color="#111111",
            ha="left", va="top", family=font)
    ax.text(0.40, y_top - 0.03, panel["title"], fontsize=FS_TITLE, color=GREY_TEXT,
            ha="left", va="top", family=font)
    ax.plot([0.40, 0.40 + underline_len], [y_top - 0.26, y_top - 0.26], color=GREY_LINE, lw=1.2)


def step_row(ax, y_titles, y_icon, y_notes, panel, icons, note_color, font):
    for i in range(4):
        ax.text(col_left(i) + 0.05, y_titles, panel["steps"][i], fontsize=FS_STEP, color=TEXT,
                ha="left", va="top", linespacing=1.15, family=font)
        icons[i](i)
        ax.text(col_left(i) + 0.05, y_notes, panel["notes"][i], fontsize=FS_NOTE, color=note_color,
                ha="left", va="top", linespacing=1.2, family=font)
        if i < 3:
            hollow_arrow(ax, col_left(i) + COL_W - 0.30, y_icon)


def draw(font):
    fig = plt.figure(figsize=(W, H))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")

    # ---- Panel A ----
    yA = H - 0.05
    panel_header(ax, yA, PANEL_A, font, underline_len=1.62)
    yA_titles, yA_icon, yA_notes = yA - 0.50, yA - 1.38, yA - 1.98
    icons_A = [
        lambda i: icon_atlases(ax, icon_cx(i), yA_icon),
        lambda i: icon_model(ax, icon_cx(i), yA_icon),
        lambda i: icon_evaluation(ax, icon_cx(i), yA_icon, font),
        lambda i: icon_report(ax, icon_cx(i) - 0.05, yA_icon, "question"),
    ]
    step_row(ax, yA_titles, yA_icon, yA_notes, PANEL_A, icons_A, PURPLE, font)
    # bracket under steps 2-3
    x1, x2, yb = col_left(1), col_left(3) - 0.08, yA - 2.78
    ax.plot([x1, x1, x2, x2], [yb + 0.20, yb, yb, yb + 0.20], color=BRACKET, lw=2.2,
            solid_joinstyle="miter")
    ax.plot([x1, x2], [yb, yb], color=BRACKET, lw=4.5, solid_capstyle="butt")
    ax.text(x1 + 0.09, yb + 0.12, PANEL_A["bracket"], fontsize=FS_BRACKET, fontweight="bold",
            color=TEXT, ha="left", va="center", family=font)

    # ---- divider ----
    y_div = yA - 3.03
    ax.plot([0.05, W - 0.05], [y_div, y_div], color=GREY_LINE, lw=1.0)

    # ---- Panel B ----
    yB = y_div - 0.10
    panel_header(ax, yB, PANEL_B, font, underline_len=1.90)
    # bracket over steps 1-3 (the three standards)
    x1, x2, yt = col_left(0) - 0.05, col_left(3) - 0.08, yB - 0.55
    ax.plot([x1, x1, x2, x2], [yt - 0.22, yt, yt, yt - 0.22], color=BRACKET, lw=2.2,
            solid_joinstyle="miter")
    ax.plot([x1, x2], [yt, yt], color=BRACKET, lw=4.5, solid_capstyle="butt")
    ax.text(x1 + 0.10, yt - 0.14, PANEL_B["bracket"], fontsize=FS_BRACKET, fontweight="bold",
            color=TEXT, ha="left", va="center", family=font)
    yB_titles, yB_icon, yB_notes = yB - 0.92, yB - 1.80, yB - 2.40
    icons_B = [
        lambda i: icon_balance(ax, icon_cx(i), yB_icon),
        lambda i: icon_benchmark(ax, icon_cx(i), yB_icon),
        lambda i: icon_flask(ax, icon_cx(i), yB_icon),
        lambda i: icon_report(ax, icon_cx(i) - 0.05, yB_icon, "check"),
    ]
    step_row(ax, yB_titles, yB_icon, yB_notes, PANEL_B, icons_B, TEXT, font)
    return fig


# Where the four files go. Change this line if you want them somewhere else.
DEFAULT_OUTDIR = r"C:\BiB\Figure1_output"


def make_figure1(outdir=DEFAULT_OUTDIR, stem="Figure1", show=True):
    """Draw Figure 1, save SVG/PDF/PNG/TIFF into `outdir`, check every file, and return their paths."""
    outdir = str(outdir)
    if os.name != "nt" and re.match(r"^[A-Za-z]:[\\/]", outdir):
        # On Linux/macOS/WSL a path like C:\BiB\... is NOT the Windows C: drive; it would silently
        # create a folder literally named "C:\BiB\Figure1_output" in the current directory.
        raise ValueError(f"'{outdir}' is a Windows path, but this Python runs on {sys.platform}. "
                         f"Pass a path that exists on this system, e.g. --outdir ./Figure1_output")
    out = Path(outdir).expanduser().resolve()
    print(f"Python used : {sys.executable}", flush=True)
    print(f"Saving to   : {out}", flush=True)
    out.mkdir(parents=True, exist_ok=True)

    # If Python crashes (the Jupyter kernel dies without an error message), faulthandler writes the
    # line where it happened into this log file. The log is deleted again after a successful run.
    import faulthandler
    log_path = out / f"{stem}_crash_log.txt"
    log = open(log_path, "w")
    faulthandler.enable(file=log, all_threads=False)
    try:
        written = _draw_and_save(out, stem, show)
    finally:
        faulthandler.disable()
        log.close()
        if log_path.exists() and log_path.stat().st_size == 0:
            log_path.unlink()
    return written


def _draw_and_save(out, stem, show):
    import matplotlib as mpl
    print(f"matplotlib  : {mpl.__version__} ({Path(mpl.__file__).parent})", flush=True)
    plt.rcParams.update({"svg.fonttype": "none", "pdf.fonttype": 42, "ps.fonttype": 42})
    font = pick_font()
    plt.rcParams["font.family"] = font
    print(f"Font used   : {font}", flush=True)

    print("Drawing the figure ...", end=" ", flush=True)
    fig = draw(font)
    print("ok", flush=True)

    paths = {ext: out / f"{stem}.{ext}" for ext in ("svg", "pdf", "png", "tiff")}
    try:
        for ext in ("svg", "pdf", "png"):
            print(f"  writing {paths[ext].name} ...", end=" ", flush=True)
            fig.savefig(paths[ext], dpi=300 if ext == "png" else None)
            print("ok", flush=True)
        print(f"  writing {paths['tiff'].name} (600 dpi) ...", end=" ", flush=True)
        tmp_png = out / f"{stem}_600dpi_tmp.png"
        fig.savefig(tmp_png, dpi=600)
        try:
            tiff_method = save_tiff(tmp_png, paths["tiff"])
        finally:
            tmp_png.unlink(missing_ok=True)
        print(f"ok ({tiff_method})", flush=True)
    finally:
        plt.close(fig)

    # Check that every file really exists on disk and is not empty.
    missing = [str(p) for p in paths.values() if not p.is_file() or p.stat().st_size == 0]
    if missing:
        raise RuntimeError("These files were not written: " + ", ".join(missing))
    print("\nDone. Files on disk:")
    for p in paths.values():
        print(f"  {p}  ({p.stat().st_size / 1024:,.0f} KB)")

    # In Jupyter, also show the PNG under the cell so you can see the result straight away.
    if show and "ipykernel" in sys.modules:
        from IPython.display import Image as IPyImage, display
        display(IPyImage(filename=str(paths["png"]), width=700))
    return list(paths.values())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Draw Figure 1 (Dany & Budiarto, BIB Opinion Article).")
    parser.add_argument("--outdir", default=DEFAULT_OUTDIR, help="folder for the exported files")
    parser.add_argument("--stem", default="Figure1", help="file name without extension")
    parser.add_argument("--install-missing", action="store_true",
                        help="install matplotlib/pillow into this Python if they are missing")
    # parse_known_args ignores the extra "-f ...kernel.json" argument that Jupyter adds.
    args, _ = parser.parse_known_args()
    make_figure1(args.outdir, args.stem)
