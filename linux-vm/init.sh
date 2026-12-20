#!/bin/sh
mount -t proc proc /proc 2>/dev/null
mount -t sysfs sys /sys 2>/dev/null
mount -t devtmpfs dev /dev 2>/dev/null
export SDL_VIDEODRIVER=dummy
export HOME=/root
cd /
echo "WPUI-BOOT $(uname -a)" > /dev/ttyAMA0
./wpui /scene.json /out.bmp /fonts/msyh.ttc /fonts/segmdl2.ttf > /dev/ttyAMA0 2>&1
echo "WPUI-SHOT-DONE $(ls -la /out.bmp)" > /dev/ttyAMA0
echo "===WPUI_B64_BEGIN===" > /dev/ttyAMA0
base64 /out.bmp > /dev/ttyAMA0
echo "===WPUI_B64_END===" > /dev/ttyAMA0
poweroff -f
