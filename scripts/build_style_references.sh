#!/bin/sh
# Compose full-size, transparent reference sheets with ImageMagick 7.
set -eu
cd "$(dirname "$0")/../skills/xg-tech-diagrams/assets"
mkdir -p style-references
tmp=$(mktemp -d "${TMPDIR:-/tmp}/style-references.XXXXXX")
trap 'rm -rf "$tmp"' EXIT
# 1536 × 1024 per sample. Preserve the artwork's own paper and alpha.
magick -background none \
  \( samples/BK17.png samples/BK18.png -bordercolor none -border 32 +append \) \
  \( samples/BK19.png samples/BK20.png -bordercolor none -border 32 +append \) \
  \( samples/BK21.png samples/BK22.png -bordercolor none -border 32 +append \) \
  -append -strip "PNG32:$tmp/bookshelf-handdrawn.png"
magick -background none -gravity center \
  \( samples/S01.webp samples/S02.webp -bordercolor none -border 32 +append \) \
  \( samples/S03.webp samples/S04.webp samples/S05.webp -bordercolor none -border 32 +append \) \
  \( samples/S06.webp samples/S07.webp -bordercolor none -border 32 +append \) \
  -append -strip "PNG32:$tmp/concept-handdrawn.png"
magick -background none \
  \( samples/T01.webp samples/T02.webp -bordercolor none -border 32 +append \) \
  \( samples/T03.webp samples/T04.webp -bordercolor none -border 32 +append \) \
  \( samples/T05.webp samples/T06.webp -bordercolor none -border 32 +append \) \
  -append -strip "PNG32:$tmp/scene-handdrawn.png"
mv "$tmp"/*.png style-references/
