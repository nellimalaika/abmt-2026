# Slides for the presentation of 15 December 2026

- `Neuchatel_DRT_presented.pptx`: **the deck we presented and uploaded on 15 December** (26 slides, the last
  8 hidden as backup, speaker notes with sources). Only the editor name in the file properties was set to
  "Group 1"; everything else is unchanged. The files below are earlier drafts.
- `ABMT_Gruppe1_Praesentation.pptx`: Nelli's version of 14 December (cost slide removed). Corrections still
  open: `../../docs/uebergabe_chatgpt.md`, section 8.
- `build.js`: generator of the first version (pptxgenjs 3.12, Node 18). Every object is named `!!…` and the
  neighbouring slides' objects are staged one slide width to the side, so PowerPoint's Morph transition pans
  between slides. Nelli's edits are not in it.
- `geo_data.py`: writes `geo.json` (canton outline, stop coordinates of both shuttles, line 342's stops) from
  the boundary shapefile, the transit schedule and our stop files. No person data.
- `add_morph.py`: adds the Morph transition (1.5 s) to every slide but the first.
- `make.sh`: build, add Morph, validate. Paths point to the scratch folder where the deck was built; adjust
  before use.

Morph shows only in PowerPoint's slide show; the title and closing slides use the font EB Garamond.
- `ABMT_Gruppe1_Praesentation_clips.pptx` (not in the repository, not presented): Hatim's deck of
  14 December (22:38) plus the wait and fleet clips, a literature slide and a hook line on slide 2; built by
  `clips_for_deck.sh`, `add_clips_to_deck.py` and `add_clips_finish.ps1`, whose paths point to a scratch
  folder. Details: `../../docs/presentation_recap.md`, section 5.
