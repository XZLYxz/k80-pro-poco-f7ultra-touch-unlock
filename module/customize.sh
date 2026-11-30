[ "$BOOTMODE" = true ] || abort 'Install in Magisk.'
sh "$MODPATH/check.sh" || abort 'Unsupported device, ROM or driver hash.'
set_perm_recursive "$MODPATH" 0 0 0755 0644
for f in service.sh check.sh action.sh touchctl thpctl halgame halsuper; do set_perm "$MODPATH/$f" 0 0 0755; done
ui_print 'THP @MODE@ control profile; measure actual event frequency separately.'
