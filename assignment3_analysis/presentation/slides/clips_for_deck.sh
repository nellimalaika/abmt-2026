set -e
R=/home/hatim/projects/AgentBased/abmt-2026/assignment3_analysis/results/presentation
O=/mnt/c/Users/hatim/AppData/Local/Temp/claude/s/265772207606/scratchpad/deck/media
rm -f $O/*
for pair in "edl_wait_next_departure:wait" "edl_fleet_day:fleet"; do
  src=${pair%%:*}; dst=${pair##*:}
  # below the slide title: clip without its own title, scaled to 1706x866 at (66,210) on a 1920x1080 paper frame
  ffmpeg -loglevel error -y -i $R/$src.mp4 \
    -vf "scale=in_color_matrix=bt601:in_range=tv,format=rgb24,crop=1920:974:0:106,scale=1706:866:flags=lanczos,pad=1920:1080:66:210:color=0xEEECE1,scale=out_color_matrix=bt601:out_range=tv,format=yuv420p" \
    -colorspace smpte170m -color_primaries smpte170m -color_trc smpte170m \
    -c:v libx264 -crf 18 -movflags +faststart -an $O/${dst}_deck.mp4
  ffmpeg -loglevel error -y -i $O/${dst}_deck.mp4 -frames:v 1 -vf "scale=in_color_matrix=bt601:in_range=tv,format=rgb24" $O/${dst}_poster.png
done
~/projects/AgentBased/.venv/bin/python -c "
from PIL import Image
im = Image.open('$O/wait_poster.png').convert('RGB')
print('pad', im.getpixel((10,10)), 'clip paper', im.getpixel((80,300)), im.getpixel((1900,1000)))"
ls -la $O
