#!/bin/sh
# Builds dist/StoneMonkey-Windows.zip on Linux: a folder Windows players unzip and run, with nothing to install.
# Cross-compiles with zig (from PyPI, so no system packages are needed) and bundles the game's data, art and maps.
# Needs: python3 with venv, zip, and the assets/ folder. The build folder is build-windows/.
# Run the native build first: its content check is the one that guards the data (a Windows checker cannot run here).
set -e
cd "$(dirname "$0")/.."
ROOT=$PWD; W=$ROOT/build-windows; TC=$W/toolchain
mkdir -p "$TC"
[ -x "$TC/venv/bin/python" ] || { python3 -m venv "$TC/venv"; "$TC/venv/bin/pip" install -q ziglang; }
command -v cmake >/dev/null || { [ -x "$TC/venv/bin/cmake" ] || "$TC/venv/bin/pip" install -q cmake; PATH=$TC/venv/bin:$PATH; }
for t in cc c++ ar ranlib rc; do
  target=""; [ "$t" = cc ] || [ "$t" = c++ ] && target="-target x86_64-windows-gnu"
  printf '#!/bin/sh\nexec "%s" -m ziglang %s %s "$@"\n' "$TC/venv/bin/python" "$t" "$target" > "$TC/zig-$t"; chmod +x "$TC/zig-$t"
done
cat > "$TC/windows.cmake" <<EOF
set(CMAKE_SYSTEM_NAME Windows)
set(CMAKE_SYSTEM_PROCESSOR x86_64)
set(CMAKE_C_COMPILER $TC/zig-cc)
set(CMAKE_CXX_COMPILER $TC/zig-c++)
set(CMAKE_AR $TC/zig-ar)
set(CMAKE_RANLIB $TC/zig-ranlib)
set(CMAKE_RC_COMPILER $TC/zig-rc)
EOF
RAYLIB=""; [ -d build/_deps/raylib-src ] && RAYLIB="-DFETCHCONTENT_SOURCE_DIR_RAYLIB=$ROOT/build/_deps/raylib-src"
cmake -S . -B "$W" -DCMAKE_TOOLCHAIN_FILE="$TC/windows.cmake" -DCMAKE_BUILD_TYPE=Release -DSM_DEBUG_TOOLS=OFF $RAYLIB
cmake --build "$W" -j"$(nproc)" --target stone_monkey

D=$W/package/StoneMonkey
rm -rf "$W/package"; mkdir -p "$D/maps" "$D/licenses"
cp "$W/stone_monkey.exe" "$D/Stone Monkey.exe"
cp -r data assets "$D/"; cp maps/*.tmj "$D/maps/"
cp assets/JIANGHU_LICENSE.txt assets/IMMORTAL_PEAKS_LICENSE.txt "$D/licenses/"; cp assets/fonts/OFL.txt "$D/licenses/FONT_OFL.txt"
sed 's/$/\r/' tools/windows_readme.txt > "$D/README.txt"
mkdir -p dist; rm -f dist/StoneMonkey-Windows.zip
(cd "$W/package" && zip -qr -9 "$ROOT/dist/StoneMonkey-Windows.zip" StoneMonkey)
echo "dist/StoneMonkey-Windows.zip"
