#!/usr/bin/env bash
# Render new store artwork from the original, unretouched demo screenshot.
# Requires ImageMagick and DejaVu Sans. The screenshot itself is never changed.
set -euo pipefail
cd "$(dirname "$0")/../email_notification_builder/static/description"
regular="DejaVu-Sans"
bold="DejaVu-Sans-Bold"
magick -size 1200x630 xc:'#38293e' \
    -fill '#534155' -draw "polygon 568,0 1200,0 1200,630 460,630" \
    -fill '#e3f2eb' -draw "roundrectangle 52,143 185,184 9,9" \
    -fill '#f5edf3' -draw "roundrectangle 510,68 1150,548 12,12" \
    \( icon.png -resize 52x52 \) -geometry +52+48 -composite \
    \( editor.png -resize 624x464 \) -geometry +518+76 -composite \
    -font "$bold" -pointsize 21 -fill '#f7edf5' -annotate +119+81 'Email Notification Builder' \
    -font "$bold" -pointsize 20 -fill '#17684f' -annotate +64+171 'Odoo 20' \
    -font "$bold" -pointsize 46 -fill white -annotate +52+260 'Design system' -annotate +52+320 'emails visually.' \
    -font "$regular" -pointsize 23 -fill '#eadde8' -annotate +52+395 'Native editor. Safe drafts.' \
      -annotate +52+431 'Record previews.' -annotate +52+467 'Controlled publishing.' \
    -font "$regular" -pointsize 18 -fill '#e4d6e2' -annotate +52+575 'By m7mdbook' \
    -font "$regular" -pointsize 15 -fill '#e9dfe8' -gravity southeast -annotate +50+43 'Odoo 19 interface shown | Sample sales data' \
    -gravity northwest -depth 8 -strip -define png:color-type=2 cover.png
