#!/bin/bash
# LibRaw and FFmpeg for the Mac and for Linux, built from their own source at fixed commits (git checks what it fetched against the commit).
#   setup/native.sh <folder>  ->  <folder>/libraw/libraw.*, <folder>/ffmpeg/ffmpeg, with their licences
# Both need nothing but what every such system brings. Same versions as in the Windows build.
# Linux: apt-get install autoconf automake libtool pkg-config cmake nasm zlib1g-dev
set -euo pipefail
out=$(mkdir -p "$1" && cd "$1" && pwd)
[ -f "$out/done" ] && { echo "native parts are there already"; exit 0; }
mac=; [ "$(uname)" = Darwin ] && mac=1
export MACOSX_DEPLOYMENT_TARGET=15.0
JPEG=1c00544ba99ec151c3f4aa3c93c099f9079950cc       # libjpeg-turbo 3.2.2
LIBRAW=b860248a89d9082b8e0a1e202e516f46af9adb29     # 0.22.1
X264=b35605ace3ddf7c1a5d67a2eb553f034aef41d55       # branch stable
FFMPEG=74e4393595cf2b5857f0da925c4e0dd74ea306e5     # 9.1
work=$(mktemp -d); n=$(getconf _NPROCESSORS_ONLN)
get() { git init -q "$work/$1"; git -C "$work/$1" fetch -q --depth 1 "$2" "$3"; git -C "$work/$1" checkout -q FETCH_HEAD; cd "$work/$1"; }

for t in ${mac:+autoconf automake glibtoolize pkg-config nasm}; do
  command -v $t >/dev/null || HOMEBREW_NO_AUTO_UPDATE=1 brew install -q autoconf automake libtool pkgconf nasm
done
rm -rf "$out/libraw" "$out/ffmpeg"; mkdir -p "$out/libraw" "$out/ffmpeg"

echo "== libjpeg-turbo"
get jpeg https://github.com/libjpeg-turbo/libjpeg-turbo.git $JPEG
cp LICENSE.md "$out/libraw/LICENSE.libjpeg-turbo.md"
cmake -S . -B b -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$work/pre" -DCMAKE_INSTALL_LIBDIR=lib -DENABLE_SHARED=OFF -DWITH_JPEG8=ON \
      -DCMAKE_POSITION_INDEPENDENT_CODE=ON >/dev/null
cmake --build b -j "$n" >/dev/null; cmake --install b >/dev/null

echo "== LibRaw"
get libraw https://github.com/LibRaw/LibRaw.git $LIBRAW
cp LICENSE.LGPL "$out/libraw/"
autoreconf -fi >/dev/null 2>&1
CPPFLAGS="-I$work/pre/include" LDFLAGS="-L$work/pre/lib" ./configure --prefix="$work/pre" --disable-static --disable-examples --disable-openmp \
      --disable-lcms --disable-jasper --enable-jpeg --enable-zlib >configure.out || { tail -30 configure.out; exit 1; }
make -j "$n" >/dev/null; make install >/dev/null
so=so; [ $mac ] && so=dylib
lib=$(readlink "$work/pre/lib/libraw.$so")
cp "$work/pre/lib/$lib" "$out/libraw/$lib"
if [ $mac ]; then install_name_tool -id "@rpath/$lib" "$out/libraw/$lib"; else strip --strip-unneeded "$out/libraw/$lib"; fi

echo "== x264"
get x264 https://code.videolan.org/videolan/x264.git $X264
cp COPYING "$out/ffmpeg/LICENSE.x264"
./configure --prefix="$work/pre" --enable-static --disable-cli --disable-opencl --enable-pic >/dev/null
make -j "$n" >/dev/null 2>&1; make install >/dev/null

echo "== FFmpeg"
get ffmpeg https://github.com/FFmpeg/FFmpeg.git $FFMPEG
cp COPYING.GPLv3 "$out/ffmpeg/LICENSE"
flags="--enable-gpl --enable-version3 --enable-static --enable-libx264 --disable-autodetect --disable-network --disable-doc --disable-ffplay --disable-ffprobe"
PKG_CONFIG_PATH="$work/pre/lib/pkgconfig" ./configure --prefix="$work/pre" $flags >configure.out || { tail -30 configure.out ffbuild/config.log; exit 1; }
make -j "$n" ffmpeg >/dev/null 2>&1 || make ffmpeg
cp ffmpeg "$out/ffmpeg/"; strip "$out/ffmpeg/ffmpeg"
cat > "$out/ffmpeg/README.txt" <<R
FFmpeg 9.1 with x264, built for SkyRadar Astro Studio by setup/native.sh. Nothing in the source was changed.
License: GPL v3
Source Code: https://github.com/FFmpeg/FFmpeg/commit/$FFMPEG
x264 (GPL v2 or later): https://code.videolan.org/videolan/x264/-/tree/$X264
Configured with: $flags
R

echo "== only the system itself may be needed"
for f in "$out/libraw/$lib" "$out/ffmpeg/ffmpeg"; do
  [ $mac ] || { ldd "$f"; ldd "$f" | awk '{print $1}' | grep -vE "^(linux-vdso|/lib64/ld-linux|lib(c|m|z|dl|rt|pthread|gcc_s|stdc\+\+)\.so)" && { echo "$f needs the above"; exit 1; }; continue; }
  otool -L "$f"
  if otool -L "$f" | tail -n +2 | awk '{print $1}' | grep -vE '^(/usr/lib/|/System/|@rpath/libraw)'; then echo "$f needs the above"; exit 1; fi
done
touch "$out/done"; rm -rf "$work"
