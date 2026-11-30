#!/system/bin/sh
MODDIR=${0%/*}
sh "$MODDIR/check.sh" || { touch "$MODDIR/disable"; echo VERSION_OR_CONFLICT_MISMATCH > "$MODDIR/status"; exit 1; }
i=0
while [ "$(getprop sys.boot_completed)" != 1 ]; do
 [ "$i" -ge 120 ] && { echo BOOT_NOT_COMPLETED > "$MODDIR/status"; exit 1; }
 sleep 2; i=$((i+1))
done
[ -e "$MODDIR/disable" ] && exit 0
[ -e "$MODDIR/remove" ] && exit 0
boot=$(cat /proc/sys/kernel/random/boot_id)
if [ "$(cat "$MODDIR/boot_id" 2>/dev/null)" != "$boot" ]; then rm -rf "$MODDIR/runlock"; fi
mkdir "$MODDIR/runlock" 2>/dev/null || exit 0
echo "$boot" > "$MODDIR/boot_id"
original=$("$MODDIR/touchctl" g) || { rmdir "$MODDIR/runlock"; echo QUERY_FAILED > "$MODDIR/status"; exit 1; }
case "$original" in 0|1) ;; *) rmdir "$MODDIR/runlock"; exit 1;; esac
echo "$original" > "$MODDIR/original_mode"
restore() {
 if [ '@MODE@' = 480 ]; then
  "$MODDIR/halsuper" 0
  "$MODDIR/halgame" 0
 fi
 "$MODDIR/thpctl" 0
 "$MODDIR/touchctl" "$original"
 echo STOPPED_RESTORED > "$MODDIR/status"
 rmdir "$MODDIR/runlock" 2>/dev/null
}
trap restore EXIT
trap 'exit 0' TERM INT
failures=0
while [ ! -e "$MODDIR/disable" ] && [ ! -e "$MODDIR/remove" ]; do
 [ "$(getprop ro.build.version.incremental)" = '@ROM@' ] || break
 ok=1
 if [ '@MODE@' = 480 ]; then
  "$MODDIR/thpctl" 0 || ok=0
  "$MODDIR/halgame" 1 || ok=0
  "$MODDIR/halsuper" 1 || ok=0
 else
  "$MODDIR/thpctl" 1 || ok=0
 fi
 current=$("$MODDIR/touchctl" g)
 if [ "$current" = 0 ]; then
  "$MODDIR/touchctl" 1 || ok=0
  sleep 1
  current=$("$MODDIR/touchctl" g)
 fi
 if [ "$current" = 1 ] && [ "$ok" = 1 ]; then
  failures=0
  echo ACTIVE_CONTROL_PROFILE_@MODE@ > "$MODDIR/status"
 else
  failures=$((failures+1))
  echo QUERY_OR_SET_FAILED > "$MODDIR/status"
 fi
 [ "$failures" -ge 3 ] && { touch "$MODDIR/disable"; break; }
 sleep 5
done
