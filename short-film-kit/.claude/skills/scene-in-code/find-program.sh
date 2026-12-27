#!/bin/sh
# Finds Blender and prints how to call it.  usage: sh find-program.sh ["path the user gave"]
# Order: the path given, the BLENDER environment variable, `blender` on the PATH, then the usual install places.
# It only looks: nothing is installed or changed.

version_of() { "$@" --version 2>/dev/null | grep -m1 '^Blender [0-9]' | awk '{print $2}'; }

report() {  # $1 = how to call it, $2 = version, $3 = where it was found
    echo "FOUND: $1"
    echo "VERSION: $2"
    echo "FROM: $3"
    case "$2" in
        4.5*|5.[23]*) ;;
        [0-3].*|4.[0-4]*) echo "WARNING: this is older than the versions we tested (4.5, 5.2, 5.3). Update Blender if something fails." ;;
        *) echo "WARNING: this is not a version we tested (4.5, 5.2, 5.3). Check its scripting." ;;
    esac
    exit 0
}

try() {  # $1 = file, folder or .app, $2 = where it came from
    p=$1
    [ -d "$p" ] && [ -x "$p/Contents/MacOS/Blender" ] && p="$p/Contents/MacOS/Blender"
    [ -d "$p" ] && [ -f "$p/blender.exe" ] && p="$p/blender.exe"
    [ -d "$p" ] && [ -x "$p/blender" ] && p="$p/blender"
    [ -f "$p" ] || return 1
    v=$(version_of "$p")
    [ -n "$v" ] || return 1
    report "\"$p\"" "$v" "$2"
}

if [ -n "$1" ]; then try "$1" "the path you gave" || echo "NOTE: no working Blender at \"$1\", looking elsewhere."; fi
if [ -n "${BLENDER:-}" ]; then try "$BLENDER" "the BLENDER environment variable" || echo "NOTE: BLENDER is set to \"$BLENDER\" but it does not run."; fi
onpath=$(command -v blender 2>/dev/null) && try "$onpath" "the PATH"

# usual places: take a 4.5 if there is one, otherwise the last one found
best= bestv=
for c in \
    "/c/Program Files/Blender Foundation/Blender "*/blender.exe \
    "C:/Program Files/Blender Foundation/Blender "*/blender.exe \
    "/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe" \
    /Applications/Blender*.app/Contents/MacOS/Blender \
    "$HOME"/Applications/Blender*.app/Contents/MacOS/Blender \
    "$HOME/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender" \
    /snap/bin/blender \
    "$HOME/.steam/steam/steamapps/common/Blender/blender" \
    "$HOME/.local/share/Steam/steamapps/common/Blender/blender" \
    /opt/blender*/blender /usr/local/blender*/blender \
    "$HOME"/blender*/blender "$HOME"/Downloads/blender*/blender "$HOME"/Applications/blender*/blender "$HOME"/apps/blender*/blender \
    ./blender*/blender ../blender*/blender
do
    [ -f "$c" ] || continue
    v=$(version_of "$c")
    [ -n "$v" ] || continue
    case "$bestv" in 4.5*) continue ;; esac
    best=$c bestv=$v
done
if [ -n "$best" ]; then case "$best" in ./*|../*) best="$(cd "$(dirname "$best")" && pwd)/$(basename "$best")" ;; esac; report "\"$best\"" "$bestv" "a usual install place"; fi

# Windows: ask the registry which program opens .blend files (Git Bash has `reg`)
if command -v reg >/dev/null 2>&1; then
    w=$(MSYS_NO_PATHCONV=1 reg query 'HKCR\blendfile\shell\open\command' /ve 2>/dev/null | sed -n 's/.*REG_SZ *"\([^"]*\)".*/\1/p' | sed 's/blender-launcher\.exe/blender.exe/')
    [ -n "$w" ] && try "$w" "the Windows registry"
fi
# Mac: ask Spotlight, in case the app lives somewhere else
if command -v mdfind >/dev/null 2>&1; then
    m=$(mdfind "kMDItemCFBundleIdentifier == 'org.blenderfoundation.blender'" 2>/dev/null | head -1)
    [ -n "$m" ] && try "$m" "Spotlight"
fi

if command -v flatpak >/dev/null 2>&1 && flatpak info org.blender.Blender >/dev/null 2>&1; then
    v=$(version_of flatpak run org.blender.Blender)
    [ -n "$v" ] && report "flatpak run org.blender.Blender" "$v" "flatpak"
fi

printf '%s\n' 'NOT FOUND: I could not find Blender: please tell me where it is, for example C:\Program Files\Blender Foundation\Blender 4.5\blender.exe on Windows, /Applications/Blender.app/Contents/MacOS/Blender on a Mac, or ~/Downloads/blender-4.5.0-linux-x64/blender on Linux.'
exit 1
