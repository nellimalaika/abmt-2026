#!/bin/bash
# Build the deck, add morph, validate.
set -e
D=/mnt/c/Users/hatim/AppData/Local/Temp/claude/s/561309636075/scratchpad/deck
SK="/mnt/c/Users/hatim/AppData/Local/Claude-Data/claude_pzs8sxrjxfjjc/local-agent-mode-sessions/skills-plugin/b48cf1c9-d17c-4002-b447-195a3736692c/af58b076-a80d-45f3-b3ee-62a742a37a56/skills/pptx/scripts"
PY=$HOME/.cache/deckvenv/bin/python
cd "$D"
node build.js "$D/deck_raw.pptx"
$PY add_morph.py deck_raw.pptx ABMT_Gruppe1_Praesentation.pptx 1500 1
$PY "$SK/office/validate.py" ABMT_Gruppe1_Praesentation.pptx 2>&1 | tail -15
$PY - <<'EOF'
# morph check: every slide but the first has the morph transition; every shape has a "!!" name;
# staged objects lie fully outside the slide
import zipfile, re
z = zipfile.ZipFile("ABMT_Gruppe1_Praesentation.pptx")
slides = sorted((n for n in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)), key=lambda n: int(re.findall(r"\d+", n)[0]))
EMU = 914400
bad = 0
for n in slides:
    t = z.read(n).decode("utf8")
    morph = "p159:morph" in t
    names = re.findall(r'<p:cNvPr id="\d+" name="([^"]*)"', t)
    unnamed = [x for x in names if not x.startswith("!!")]
    dup = len(names) - len(set(names))
    offs = re.findall(r'<a:off x="(-?\d+)" y="(-?\d+)"/><a:ext cx="(\d+)" cy="(\d+)"/>', t)
    partial = [(int(x) / EMU, int(w) / EMU) for x, y, w, h in offs if not (int(x) / EMU >= 13.333 - 1e-3 or (int(x) + int(w)) / EMU <= 1e-3 or (int(x) >= 0 and (int(x) + int(w)) / EMU <= 13.334))]
    if unnamed or dup or partial:
        bad += 1
    print(n.split("/")[-1], "morph" if morph else "-", "objects", len(names), "unnamed", len(unnamed), "duplicate names", dup, "partly off-slide", partial[:3])
print("slides with issues:", bad)
EOF
