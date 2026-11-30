#!/system/bin/sh
MODDIR=${0%/*}
touch "$MODDIR/disable"
echo 'Stopping global touch game mode and restoring saved mode; allow up to 7 seconds.'
echo 'To enable again: enable this module in Magisk and reboot.'
