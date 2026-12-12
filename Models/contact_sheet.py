"""Render every droid in every team palette and lay the results out as contact sheets.

Run with ordinary Python (needs Pillow); it drives Blender for the renders:
  python contact_sheet.py [--fresh] [--samples 24] [--percent 50] [--stage neutral]

Writes to Models/contact_sheets/:
  Contact Sheet - Full Palettes.png   each droid fully re-skinned (--team) in all three palettes
  Contact Sheet - Hacked.png          each droid's own armour, lit in each team's glow (--hacked-by):
                                      how a hacked droid looks in the game
  cells/                              the individual renders (reused unless --fresh)

Every cell uses the same stage (neutral by default) so the comparison is the droid's own
colours, not the lighting.
"""
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "contact_sheets")
CELLS = os.path.join(OUT, "cells")

TEAMS = [("night_relay", "Night Relay", (40, 205, 255)),
         ("feral", "Feral Circuit", (90, 235, 70)),
         ("redline", "Redline Legion", (255, 60, 60))]
TEAM_NAME = {k: n for k, n, _ in TEAMS}

# (label, script relative to Models/, home team)
MODELS = [
    ("Stalker",   "stalker/stalker.py",               "night_relay"),
    ("Dragonfly", "dragonfly/dragonfly.py",           "night_relay"),
    ("Centipede", "centipede/centipede.py",           "night_relay"),
    ("Mantis",    "mantis/mantis.py",                 "night_relay"),
    ("Viper",     "viper/viper.py",                   "feral"),
    ("Raptor",    "raptor/raptor.py",                 "feral"),
    ("Trihorn",   "trihorn/trihorn.py",               "feral"),
    ("Stegosaur", "stegosaur/stegosaur.py",           "feral"),
    ("Enforcer",  "enforcer/enforcer.py",             "redline"),
    ("Bastion",   "bastion/bastion.py",               "redline"),
    ("Reaper",    "reaper/reaper.py",                 "redline"),
    ("Cyclops",   "cyclops/cyclops.py",               "redline"),
]

CELL_W, CELL_H = 480, 344
LABEL_W, HEAD_H, TITLE_H, PAD = 230, 56, 92, 10


def option(name, default):
    return sys.argv[sys.argv.index(name)+1] if name in sys.argv else default


def render(script, flags, path, samples, percent, stage, fresh):
    if os.path.exists(path) and not fresh:
        return
    cmd = [BLENDER, "-b", "-P", os.path.join(HERE, script), "--", *flags, "--stage", stage,
           "--render", path, "--samples", str(samples), "--percent", str(percent)]
    print("render", os.path.basename(path), flush=True)
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode or not os.path.exists(path):
        print(result.stdout[-2000:], result.stderr[-2000:])
        raise SystemExit("Render failed: " + " ".join(cmd))


def font(size, bold=False):
    return ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", size)


def fit(path):
    """Scale a render into a cell, keeping its aspect (the Dragonfly renders wider)."""
    img = Image.open(path).convert("RGB")
    scale = min(CELL_W/img.width, CELL_H/img.height)
    img = img.resize((round(img.width*scale), round(img.height*scale)), Image.LANCZOS)
    cell = Image.new("RGB", (CELL_W, CELL_H), (8, 8, 10))
    cell.paste(img, ((CELL_W-img.width)//2, (CELL_H-img.height)//2))
    return cell


def sheet(title, subtitle, columns, cell_path, home_marker):
    """columns: [(header, colour)], cell_path(model_row, column_index) -> png path."""
    w = LABEL_W + len(columns)*(CELL_W+PAD) + PAD
    h = TITLE_H + HEAD_H + len(MODELS)*(CELL_H+PAD) + PAD
    out = Image.new("RGB", (w, h), (18, 18, 22))
    d = ImageDraw.Draw(out)
    d.text((PAD*2, 14), title, font=font(34, True), fill=(235, 235, 240))
    d.text((PAD*2, 58), subtitle, font=font(18), fill=(160, 160, 170))
    for c, (header, colour) in enumerate(columns):
        x = LABEL_W + c*(CELL_W+PAD)
        d.text((x + CELL_W//2, TITLE_H + HEAD_H//2), header, font=font(24, True), fill=colour, anchor="mm")
    for r, model in enumerate(MODELS):
        label, _, home = model
        y = TITLE_H + HEAD_H + r*(CELL_H+PAD)
        d.text((PAD*2, y + CELL_H//2 - 18), label, font=font(28, True), fill=(235, 235, 240), anchor="lm")
        d.text((PAD*2, y + CELL_H//2 + 18), TEAM_NAME[home], font=font(18), fill=(150, 150, 160), anchor="lm")
        for c in range(len(columns)):
            x = LABEL_W + c*(CELL_W+PAD)
            out.paste(fit(cell_path(model, c)), (x, y))
            if home_marker(model, c):
                d.rectangle([x-3, y-3, x+CELL_W+2, y+CELL_H+2], outline=(200, 200, 210), width=2)
    return out


def main():
    fresh = "--fresh" in sys.argv
    samples, percent = option("--samples", 24), option("--percent", 50)
    stage = option("--stage", "neutral")
    os.makedirs(CELLS, exist_ok=True)

    def cell(label, mode, team):
        return os.path.join(CELLS, "%s - %s %s - %s stage.png" % (label, mode, team, stage))

    # Full palette per team; the home-team cell doubles as the "unhacked" cell of the hacked sheet.
    for label, script, home in MODELS:
        for team, _, _ in TEAMS:
            render(script, ["--team", team], cell(label, "team", team), samples, percent, stage, fresh)
        for team, _, _ in TEAMS:
            if team != home:
                render(script, ["--team", home, "--hacked-by", team], cell(label, "hacked-by", team),
                       samples, percent, stage, fresh)

    cols = [(name, colour) for _, name, colour in TEAMS]
    full = sheet("LaserBattle: every droid in every team palette",
                 "Full re-skin (--team). Outlined cell = the droid's home team. Stage: %s." % stage,
                 cols, lambda m, c: cell(m[0], "team", TEAMS[c][0]),
                 lambda m, c: TEAMS[c][0] == m[2])
    full.save(os.path.join(OUT, "Contact Sheet - Full Palettes.png"))

    hacked = sheet("LaserBattle: hacked droids",
                   "Home armour, glowing in the hacking team's colours (--hacked-by). "
                   "Outlined cell = not hacked. Stage: %s." % stage,
                   [("Lit as " + name, colour) for _, name, colour in TEAMS],
                   lambda m, c: cell(m[0], "team", m[2]) if TEAMS[c][0] == m[2]
                   else cell(m[0], "hacked-by", TEAMS[c][0]),
                   lambda m, c: TEAMS[c][0] == m[2])
    hacked.save(os.path.join(OUT, "Contact Sheet - Hacked.png"))
    print("Saved contact sheets to", OUT)


if __name__ == "__main__":
    main()
