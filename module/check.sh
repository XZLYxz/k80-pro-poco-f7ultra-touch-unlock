#!/system/bin/sh
[ "$(getprop ro.product.device)" = miro ] || exit 1
[ "$(getprop ro.build.version.incremental)" = @ROM@ ] || exit 1
[ "$(sha256sum /vendor/lib/modules/focaltech_touch.ko | cut -d' ' -f1)" = @FOCALTECH_SHA256@ ] || exit 1
[ "$(sha256sum /vendor/lib/modules/xiaomi_touch.ko | cut -d' ' -f1)" = @XIAOMI_TOUCH_SHA256@ ] || exit 1
[ "$(sha256sum /odm/lib64/libtouchreport_hal.so | cut -d' ' -f1)" = @HAL_SHA256@ ] || exit 1
OTHER=/data/adb/modules/@OTHER_ID@
if [ -d "$OTHER" ] && [ ! -e "$OTHER/disable" ] && [ ! -e "$OTHER/remove" ]; then
 echo 'Conflicting touch module enabled; disable it and reboot first.' >&2
 exit 1
fi
