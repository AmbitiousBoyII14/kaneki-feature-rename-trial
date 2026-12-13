# v2.18-device-context-dlc: RefreshInfo context + real DLC retries
# Device evidence: Modify calls GetRealGunSkinIcon with equip_id=0 from
# HudGunrefitBackpackComp.RefreshInfo.  Carry that method's real gun/equipment
# context through the nested call.  Separately, real kill-HUD config can remain
# is_dlc_ready=False after the one-shot downloader dedupe; permit bounded real
# item-download retries without changing the config or forcing readiness.

_v218li_refresh_stack = []

def _v218li2_record_from_object(value, depth=0):
    """Find a selected record only from real gun/equip/proto context fields."""
    if value is None:
        return None
    try:
        if isinstance(value, int) and not isinstance(value, bool):
            number = _safe_int(value, 0)
            gun_ids = globals().get('WEP_GUN_IDS') or {}
            if number in gun_ids:
                return _v218li_selected_equip(number)
            if number in set(gun_ids.values()):
                return _v843l_selected_record(number)
            return None
        if isinstance(value, (str, bytes, float, bool)):
            return None
        gun_id = _safe_int(getattr(value, 'gun_id', 0), 0)
        if gun_id:
            record = _v843l_selected_record(gun_id)
            if record:
                return record
        equip_id = _safe_int(getattr(value, 'equip_id', 0), 0)
        if equip_id:
            record = _v218li_selected_equip(equip_id)
            if record:
                return record
        equip_proto = getattr(value, 'equip_proto', None)
        if equip_proto is not None:
            equip_id = _safe_int(
                getattr(equip_proto, 'equip_id', 0)
                or getattr(equip_proto, 'id', 0), 0)
            if equip_id:
                record = _v218li_selected_equip(equip_id)
                if record:
                    return record
        gun_proto = getattr(value, 'gun_proto', None)
        if gun_proto is not None:
            gun_id = _safe_int(
                getattr(gun_proto, 'gun_id', 0)
                or getattr(gun_proto, 'id', 0), 0)
            if gun_id:
                record = _v843l_selected_record(gun_id)
                if record:
                    return record
        item_proto = getattr(value, 'item_proto', None)
        if item_proto is not None:
            gun_id = _safe_int(getattr(item_proto, 'gun_id', 0), 0)
            if gun_id:
                record = _v843l_selected_record(gun_id)
                if record:
                    return record
            equip_id = _safe_int(getattr(item_proto, 'equip_id', 0), 0)
            if equip_id:
                record = _v218li_selected_equip(equip_id)
                if record:
                    return record
        if depth < 1:
            for name in ('gun_info', '_gun_info', 'equipment',
                         'hall_equipment', 'item', 'gun', 'cur_gun',
                         'current_gun'):
                nested = getattr(value, name, None)
                if nested is None or nested is value or callable(nested):
                    continue
                record = _v218li2_record_from_object(nested, depth + 1)
                if record:
                    return record
    except Exception:
        return None
    return None

def _v218li2_refresh_factory(previous):
    def wrapper(self, *args, **kwargs):
        record = None
        if sync_attrs.get('bSkinHack', False):
            # v10.4: an explicit row/drop identity wins over the panel's
            # currently selected gun.  The display-sync resolver also prevents
            # an unselected explicit row from inheriting that panel selection.
            resolver = globals().get('_v218display_refresh_record')
            if callable(resolver):
                record = resolver(self, args, kwargs)
            else:
                for value in (self,) + tuple(args) + tuple(kwargs.values()):
                    record = _v218li2_record_from_object(value)
                    if record:
                        break
        _v218li_refresh_stack.append(record)
        try:
            if record:
                _v218li_log(('refresh-context', record[0], record[1],
                             record[2]),
                            'RefreshInfo context equip=%d template=%d item=%d'
                            % (record[0], record[1], record[2]), 2)
            else:
                signature = (type(self).__name__,
                             tuple(type(value).__name__ for value in args[:3]))
                _v218li_log(('refresh-no-context', signature),
                            'RefreshInfo no selected context self=%s args=%r'
                            % signature, 1)
            call_args = args
            call_kwargs = kwargs
            # r51: NO argument proxying.  The feature only ever needed the
            # panel's own ATTRIBUTES (weapon/combatitem/item_proto) to read
            # back our visual values; wrapping the positional arguments put
            # a Python object into engine functions that expect the native
            # layout, and that aborted the interpreter:
            #   SystemError: tupleobject.c:927: bad argument to internal
            #                function   (RefreshInfo -> our shim)
            # The panel attributes are proxied by _v218display_restore_panel
            # and the staged views below; the call itself gets real objects.
            return previous(self, *call_args, **call_kwargs)
        finally:
            try:
                _v218li_refresh_stack.pop()
            except Exception:
                pass
    wrapper._v218li2_refresh = True
    return wrapper

def _v218li_install_refresh():
    installed = 0
    try:
        module = sys.modules.get(
            'gclient.gameplay.uicomponents.uigunrefit.'
            'hud_gunrefit_backpack_comp')
        if module is not None:
            for value in list(vars(module).values()):
                if not isinstance(value, type):
                    continue
                if getattr(value, '__module__', None) != module.__name__:
                    continue
                if not callable(getattr(value, 'RefreshInfo', None)):
                    continue
                installed += int(bool(_v839_wrap_method(
                    value, 'RefreshInfo', _v218li2_refresh_factory)))
        if installed:
            _v218li_log(('refresh-installed', installed),
                        'Modify RefreshInfo context hooks=%d' % installed, 2)
    except Exception as exc:
        _v218li_log(('refresh-install-error', repr(exc)),
                    'RefreshInfo context install skipped: %r' % (exc,), 1)
    return installed

# The established icon retry now covers both the helper and its UI caller.
if not getattr(_v218li_install, '_v218li2_install', False):
    _v218li2_previous_icon_install = _v218li_install

    def _v218li2_install():
        installed = _v218li2_previous_icon_install()
        installed += _v218li_install_refresh()
        return installed

    _v218li2_install._v218li2_install = True
    _v218li_install = _v218li2_install

try:
    _v218li_install()
except Exception as _v218li2_boot_error:
    _v218li_log(('refresh-boot-error', repr(_v218li2_boot_error)),
                'initial RefreshInfo context install failed: %r'
                % (_v218li2_boot_error,), 1)
