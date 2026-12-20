# Linux VM demo

The WPUI native shell (`native/main.c`) built as an **aarch64 Linux (musl) ELF** and booted
inside QEMU as a Linux-kernel initramfs. The start screen is rendered **inside the VM** and
pulled back over the serial console as base64.

This is the "Linux-kernel independent phone OS" direction in miniature: the shell is a
userspace process on Linux; no browser, no HTML, no Android.

## Run

```bash
bash linux-vm/build_vm.sh
# -> /tmp/wpui-vm/vm_out.png   (1080x1920, rendered inside the Linux VM)
```

Verified result: [../native/wpui_shot_linux_vm.png](../native/wpui_shot_linux_vm.png)

## What runs inside the VM

- Kernel: Alpine `vmlinuz-virt` (Linux 7.3.9-0-virt, aarch64), QEMU `virt` machine, cortex-a72.
- Rootfs: Alpine minirootfs + musl + SDL2 + freetype + libpng + zlib (+ libbz2/brotli for freetype).
- `/init` (`linux-vm/init.sh`): mounts proc/sys/dev, `SDL_VIDEODRIVER=dummy`, runs
  `./wpui /scene.json /out.bmp /fonts/msyh.ttc /fonts/segmdl2.ttf`, then base64-dumps the BMP
  to the serial console and powers off.
- The scene (`native/scene_final.json`) is the same one the macOS build uses: tile positions from
  `shell/LayoutModification.xml`, names from `uix/appnames.json` (zh-hans resources.pri), tile art
  from appx `Square150x150Logo`.

## Cross-compile note

The host has no Linux toolchain; the Android NDK's `clang` + `ld.lld` is used as a generic ELF
cross-compiler targeting `aarch64-linux-musl` with the Alpine sysroot. `-nostdlib -nostartfiles`
+ explicit `crt1.o/crti.o/crtn.o` and `libgcc_s.so.1` avoid needing gcc's `crtbeginS.o`/`libgcc.a`.

## Screenshot

![start screen rendered inside the Linux VM](../native/wpui_shot_linux_vm.png)
