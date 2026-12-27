#!/bin/zsh
# Ξαναφτιάχνει την εφαρμογή: zsh drive/app/build.sh
set -e; cd "${0:A:h}"; R="${PWD:h:h}"; A="$R/Κωνσταντινούπολη 1452.app"; T=$(mktemp -d)
mkdir -p "$A/Contents/MacOS" "$A/Contents/Resources" $T/i.iconset
python3 icon.py $T/i.png; for s in 16 32 128 256 512; do sips -z $s $s $T/i.png --out $T/i.iconset/icon_${s}x$s.png >/dev/null; d=$((s*2)); sips -z $d $d $T/i.png --out $T/i.iconset/icon_${s}x$s@2x.png >/dev/null; done
iconutil -c icns $T/i.iconset -o "$A/Contents/Resources/icon.icns"
swiftc -O main.swift -o "$A/Contents/MacOS/Poli1452"
cat > "$A/Contents/Info.plist" <<P
<?xml version="1.0" encoding="UTF-8"?><!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd"><plist version="1.0"><dict>
<key>CFBundleName</key><string>Κωνσταντινούπολη 1452</string><key>CFBundleDisplayName</key><string>Κωνσταντινούπολη 1452</string><key>CFBundleExecutable</key><string>Poli1452</string><key>CFBundleIdentifier</key><string>local.poli1452</string><key>CFBundleIconFile</key><string>icon</string><key>CFBundlePackageType</key><string>APPL</string><key>CFBundleShortVersionString</key><string>1.0</string><key>LSMinimumSystemVersion</key><string>13.0</string><key>NSHighResolutionCapable</key><true/><key>LSApplicationCategoryType</key><string>public.app-category.games</string><key>GameFolder</key><string>$R/drive/web</string></dict></plist>
P
codesign --force -s - "$A" 2>/dev/null; touch "$A"; rm -rf $T; echo "$A"
