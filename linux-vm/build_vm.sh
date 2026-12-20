#!/bin/bash
# Build the WPUI Linux VM demo: a bootable aarch64 Linux initramfs that runs the
# native WPUI shell (native/main.c) and renders the reversed start screen.
#
# Requirements (host): macOS arm64, QEMU (qemu-system-aarch64), Android NDK clang
# (used only as an ELF cross-compiler: clang + ld.lld), curl, cpio, gzip.
#
# Output: /tmp/wpui-vm/vm_out.png  (screenshot rendered INSIDE the Linux VM)
set -e
cd "$(dirname "$0")/.."
WPUI=$(pwd)
W=/tmp/wpui-vm
mkdir -p "$W/sysroot" "$W/apks"
NDK=${NDK:-/Users/apple/Library/Android/sdk/ndk/28.2.13676358/toolchains/llvm/prebuilt/darwin-x86_64}
QEMU=${QEMU:-/opt/homebrew/bin/qemu-system-aarch64}
ALP=https://dl-cdn.alpinelinux.org/alpine

# ---- 1. Alpine aarch64 rootfs + kernel + packages (for SDL2/freetype/png/zlib) ----
if [ ! -f "$W/sysroot/bin/busybox" ]; then
  curl -sSL -o "$W/minirootfs.tgz" "$ALP/latest-stable/releases/aarch64/alpine-minirootfs-3.25.1-aarch64.tar.gz"
  tar xzf "$W/minirootfs.tgz" -C "$W/sysroot"
fi
[ -f "$W/vmlinuz-virt" ] || curl -sSL -o "$W/vmlinuz-virt" "$ALP/latest-stable/releases/aarch64/netboot/vmlinuz-virt"

pkgs=(
  "main/aarch64/freetype-2.14.3-r0"
  "main/aarch64/freetype-dev-2.14.3-r0"
  "main/aarch64/libpng-1.6.59-r0"
  "main/aarch64/libpng-dev-1.6.59-r0"
  "main/aarch64/zlib-1.4-r0"
  "main/aarch64/zlib-dev-1.4-r0"
  "main/aarch64/musl-dev-1.2.6-r7"
  "main/aarch64/libgcc-15.2.0-r9"
  "main/aarch64/libbz2-1.0.8-r6"
  "main/aarch64/brotli-libs-1.2.1-r0"
  "community/aarch64/sdl2-2.32.10-r0"
)
for p in "${pkgs[@]}"; do
  base=$(basename "$p")
  [ -f "$W/apks/$base.apk" ] || curl -sSL -o "$W/apks/$base.apk" "$ALP/v3.25/$p.apk"
  mkdir -p "$W/apks/x/$base"
  tar xzf "$W/apks/$base.apk" -C "$W/apks/x/$base"
  cp -a "$W/apks/x/$base/." "$W/sysroot/"
done

# ---- 2. cross-compile native/main.c -> aarch64 Linux (musl) ----
export PATH="$NDK/bin:$PATH"
clang --target=aarch64-linux-musl --sysroot="$W/sysroot" -fuse-ld=lld -O2 \
  -I/opt/homebrew/include -I"$W/sysroot/usr/include" -I"$W/sysroot/usr/include/freetype2" \
  native/main.c -nostdlib -nostartfiles \
  "$W/sysroot/usr/lib/crt1.o" "$W/sysroot/usr/lib/crti.o" "$W/sysroot/usr/lib/crtn.o" \
  -L"$W/sysroot/usr/lib" -lSDL2 -lfreetype -lpng -lz -lc "$W/sysroot/usr/lib/libgcc_s.so.1" \
  -o "$W/wpui"

# ---- 3. initramfs: shell + fonts + scene + tiles + init ----
cp "$W/wpui" "$W/sysroot/wpui"
mkdir -p "$W/sysroot/fonts" "$W/sysroot/native"
cp fonts/msyh.ttc fonts/segmdl2.ttf "$W/sysroot/fonts/"
cp native/scene_final.json "$W/sysroot/scene.json"
cp -a native/tiles "$W/sysroot/native/tiles"
cp linux-vm/init.sh "$W/sysroot/init"
chmod +x "$W/sysroot/init"
( cd "$W/sysroot" && find . | cpio -o -H newc 2>/dev/null | gzip -1 > "$W/initramfs.gz" )

# ---- 4. boot the VM and pull the screenshot back over the serial console ----
rm -f "$W/serial.log"
"$QEMU" -M virt -cpu cortex-a72 -m 512 -kernel "$W/vmlinuz-virt" -initrd "$W/initramfs.gz" \
  -append "console=ttyAMA0 rdinit=/init quiet" -display none -serial "file:$W/serial.log" -monitor none &
QPID=$!
for i in $(seq 1 60); do
  if grep -q "===WPUI_B64_END===" "$W/serial.log" 2>/dev/null; then break; fi
  sleep 1
done
wait $QPID 2>/dev/null || true
python3 - "$W" <<'PY'
import base64, sys, os
w = sys.argv[1]
d = open(os.path.join(w, 'serial.log'), 'rb').read().replace(b'\r', b'')
a = d.find(b'===WPUI_B64_BEGIN===') + len(b'===WPUI_B64_BEGIN===')
b = d.find(b'===WPUI_B64_END===')
open(os.path.join(w, 'vm_out.bmp'), 'wb').write(base64.b64decode(d[a:b]))
print('vm_out.bmp', os.path.getsize(os.path.join(w, 'vm_out.bmp')))
PY
python3 -c "from PIL import Image; Image.open('$W/vm_out.bmp').save('$W/vm_out.png')"
echo "screenshot: $W/vm_out.png"
