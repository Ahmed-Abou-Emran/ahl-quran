#!/bin/sh
# Renders the app icons from icon.html with headless Chrome into this folder; pwa_build.py copies them to the site root.
cd "$(dirname "$0")";C="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
shot(){ "$C" --headless=new --hide-scrollbars --force-device-scale-factor=1 --virtual-time-budget=5000 --window-size=$1,$1 --screenshot="$PWD/$2" "file://$PWD/icon.html?s=$1$3" 2>/dev/null; }
shot 512 icon-512.png;shot 192 icon-192.png;shot 180 apple-touch-icon.png;shot 32 favicon-32.png '&small=1'
sips -g pixelWidth -g pixelHeight icon-512.png icon-192.png apple-touch-icon.png favicon-32.png | grep -c pixel
