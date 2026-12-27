#!/bin/zsh
# Αυτόνομες εκδόσεις για Mac και Windows στο dist/: zsh drive/app/release.sh [έκδοση]
set -e; cd "${0:A:h}"; V=${1:-1.0}; R="${PWD:h:h}"; O="$R/dist"; T=$(mktemp -d); W="$PWD/../web"; mkdir -p $O; find "$W" -name .DS_Store -delete
[ -z "$(print -l "$W"/data/*.bin(N))" ] || { echo "Τρέξε πρώτα: python3 drive/tools/pack.py"; exit 1; }
python3 icon.py $T/i.png
# --- macOS, Apple και Intel
A="$T/Κωνσταντινούπολη 1452.app"; mkdir -p "$A/Contents/MacOS" "$A/Contents/Resources" $T/i.iconset
for s in 16 32 128 256 512; do sips -z $s $s $T/i.png --out $T/i.iconset/icon_${s}x$s.png >/dev/null; d=$((s*2)); sips -z $d $d $T/i.png --out $T/i.iconset/icon_${s}x$s@2x.png >/dev/null; done
iconutil -c icns $T/i.iconset -o "$A/Contents/Resources/icon.icns"
for a in arm64 x86_64; do swiftc -O -target $a-apple-macos13.3 main.swift -o $T/m-$a; done; lipo -create $T/m-arm64 $T/m-x86_64 -output "$A/Contents/MacOS/Poli1452"; strip -x "$A/Contents/MacOS/Poli1452"
cp -Rc "$W" "$A/Contents/Resources/web"; find "$A/Contents/Resources/web" -name .DS_Store -delete
cat > "$A/Contents/Info.plist" <<P
<?xml version="1.0" encoding="UTF-8"?><!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd"><plist version="1.0"><dict><key>CFBundleName</key><string>Κωνσταντινούπολη 1452</string><key>CFBundleDisplayName</key><string>Κωνσταντινούπολη 1452</string><key>CFBundleExecutable</key><string>Poli1452</string><key>CFBundleIdentifier</key><string>game.constantinople1452</string><key>CFBundleIconFile</key><string>icon</string><key>CFBundlePackageType</key><string>APPL</string><key>CFBundleShortVersionString</key><string>$V</string><key>CFBundleVersion</key><string>$V</string><key>NSHumanReadableCopyright</key><string>Εκδότης: Dimitris. © 2026</string><key>LSMinimumSystemVersion</key><string>13.3</string><key>NSHighResolutionCapable</key><true/><key>LSApplicationCategoryType</key><string>public.app-category.games</string></dict></plist>
P
codesign --force -s - "$A"; codesign --verify --strict "$A"; rm -f $O/Constantinople1452-macOS.zip; ditto -c -k --keepParent "$A" $O/Constantinople1452-macOS.zip
# --- Windows
G=$T/win; mkdir $G; cp windows/*.go windows/go.mod $G/; cp -Rc "$W" $G/web; find $G/web -name .DS_Store -delete; python3 windows/icon.py $T/i.png $G/icon_windows_amd64.syso $V
(cd $G; go vet . ; GOOS=windows GOARCH=amd64 go vet .; GOOS=windows GOARCH=amd64 CGO_ENABLED=0 go build -trimpath -ldflags "-s -w -H windowsgui" -o $O/Constantinople1452-Windows.exe .; CGO_ENABLED=0 go build -trimpath -o ${TESTBIN:-$T/test} .)
ls -la $O; du -sm "$A" | cut -f1; [ -z "$KEEP" ] || { rm -rf "$KEEP"; mv "$A" "$KEEP"; }; rm -rf $T
