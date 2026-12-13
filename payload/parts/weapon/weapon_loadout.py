# v2.18-loadout: selected ECLIPSE gun skin on backpack/loadout UI
# GetBackpackGunSkinItemId is the game's own local backpack display query.
# Override only a real selected GUN row with a real lobby-item mapping.  Do not
# rewrite inventory, unlock rows, force DLC, or touch melee/other players.

_v843l_log_seen = {}

def _v843l_log(key, message, limit=3):
    try:
        count = _v843l_log_seen.get(key, 0)
        if count >= limit:
            return
        if len(_v843l_log_seen) >= 100 and key not in _v843l_log_seen:
            return
        _v843l_log_seen[key] = count + 1
        _plog('[V218LOAD] %s' % message)
    except Exception:
        pass

def _v843l_selected_record(gun_id):
    """Return (equip, template, REAL lobby item) for one selected local gun."""
    try:
        if not sync_attrs.get('bSkinHack', False):
            return None
        gun_id = _safe_int(gun_id, 0)
        gun_ids = globals().get('WEP_GUN_IDS') or {}
        melee_ids = globals().get('WEP_MELEE_IDS') or {}
        if not gun_id or not gun_ids:
            return None
        # r55: the pick is keyed by GUN, so resolve it FIRST and then find the
        # equip that can express it.  The r54 order - scan equips, gate each
        # scanned pair against the pick - was over-blocking: the first equip of
        # a gun with a live `iSkin_` slot decided the whole gun, and when that
        # equip was not the pick the loop `continue`d past the equip that WAS.
        # Device proof: equip 38 (pick 3811/990142) and equip 77 (gun 18, pick
        # 181/100019) both had real `v2153 create pick` records and both stayed
        # on the default icon.
        pick_fn = globals().get('_v2195_gun_pick')
        pick = pick_fn(gun_id) if callable(pick_fn) else None
        pick_template = _safe_int(pick[0], 0) if pick else 0
        pick_item = _safe_int(pick[1], 0) if pick else 0
        if not pick_template and not pick_item:
            # No deliberate pick for this gun -> the game's own art everywhere.
            # This is the scope rule (only guns the user picked get the modded
            # pair); the weapon-card leak cannot come back through here.
            return None
        for equip_id, row in list(WEP.items()):
            try:
                equip_id = _safe_int(equip_id, 0)
                if (not equip_id or equip_id in melee_ids
                        or _safe_int(gun_ids.get(equip_id), 0) != gun_id):
                    continue
                skins = list(row[1:])
                # r55: the pick is authoritative - if this equip's row carries
                # the picked template, use it without consulting the slot index
                # at all.  `iSkin_<equip>` is only set for equips that went
                # through `_V2190_SESSION_WIDS` (create/armgun), so drop-only
                # and re-armed equips used to fall out of the scan entirely.
                template_id = 0
                if pick_template:
                    for candidate in skins:
                        if _safe_int(candidate, 0) == pick_template:
                            template_id = pick_template
                            break
                if not template_id:
                    index = _safe_int(
                        sync_attrs.get('iSkin_%s' % equip_id, 0) or 0, 0)
                    if 0 < index <= len(skins):
                        template_id = _safe_int(skins[index - 1], 0)
                if not template_id:
                    # rev 25 (vc255): another equip of the SAME gun can
                    # carry the pick (loadout/range equips) - keep
                    # scanning instead of failing the whole gun.
                    continue
                info = WEP_SKIN_INFO.get(template_id) or {}
                if not info:
                    continue
                # r54/r55: the pair must BE the stored pick for this gun.  The
                # per-gun resolve above already guarantees that for the
                # template, but a slot-index fallback can still land on a
                # different skin, so re-check before returning.
                item_probe = _safe_int(
                    SKIN_TO_ITEM.get(template_id)
                    or info.get('lobby_item_id'), 0)
                touched = globals().get('_v2195_pair_touched')
                if callable(touched) and not touched(
                        equip_id, template_id, item_probe):
                    continue
                item_id = _safe_int(
                    SKIN_TO_ITEM.get(template_id)
                    or info.get('lobby_item_id'), 0)
                if not item_id:
                    # Use the established real upgrade-table refresh, but never
                    # accept its template-ID fallback as a lobby display item.
                    resolver = globals().get('_v842r_item_id')
                    if callable(resolver):
                        resolver(template_id)
                    info = WEP_SKIN_INFO.get(template_id) or {}
                    item_id = _safe_int(
                        SKIN_TO_ITEM.get(template_id)
                        or info.get('lobby_item_id'), 0)
                if not item_id:
                    _v843l_log(('unmapped', gun_id, template_id),
                               'loadout stays original: no real lobby item for '
                               'gun=%d template=%d' % (gun_id, template_id), 2)
                    return None
                return equip_id, template_id, item_id
            except Exception:
                continue
    except Exception:
        pass
    return None

def _v843l_gun_arg(args, kwargs):
    try:
        value = kwargs.get('gun_id')
        if value is None and args:
            # Module function: (gun_id).  Static/class/instance variants carry
            # their descriptor subject first, so the real gun remains last.
            value = args[-1]
        return _safe_int(value, 0)
    except Exception:
        return 0

def _v843l_backpack_skin_factory(previous):
    def wrapper(*args, **kwargs):
        # Preserve the original call, side effects, return type and exceptions.
        result = previous(*args, **kwargs)
        try:
            if not sync_attrs.get('bSkinHack', False):
                return result
            gun_id = _v843l_gun_arg(args, kwargs)
            record = _v843l_selected_record(gun_id)
            if not record:
                return result
            equip_id, template_id, item_id = record
            if _safe_int(result, 0) == item_id:
                return result
            _v843l_log(('display', gun_id, equip_id, template_id, item_id),
                       'loadout gun=%d equip=%d template=%d -> real item=%d '
                       '(original=%r)' % (gun_id, equip_id, template_id,
                                          item_id, result), 2)
            return item_id
        except Exception as exc:
            _v843l_log(('display-error', repr(exc)),
                       'loadout display override skipped: %r' % (exc,), 1)
            return result
    wrapper._v843l_wrap = True
    return wrapper

def _v843l_install():
    """sys.modules-only, descriptor-preserving and safe on every retry."""
    installed = 0
    try:
        module = sys.modules.get('gclient.util.gun_skin_util')
        for target in _v841m2_gun_skin_targets(module):
            if isinstance(target, type):
                installed += int(bool(_v839_wrap_method(
                    target, 'GetBackpackGunSkinItemId',
                    _v843l_backpack_skin_factory)))
            else:
                installed += int(bool(_v841m2_install_module(
                    target, 'GetBackpackGunSkinItemId',
                    _v843l_backpack_skin_factory)))
        if installed:
            _v843l_log(('installed', installed),
                       'selected-gun loadout display hooks=%d' % installed, 2)
    except Exception as exc:
        _v843l_log(('install-error', repr(exc)),
                   'loadout hook install skipped: %r' % (exc,), 1)
    return installed

# Ride the established FX retry installer so a late-loaded gun_skin_util is
# covered without adding a thread or performing game imports in the watcher.
if not getattr(_v842g_install, '_v843l_install', False):
    _v843l_previous_install = _v842g_install

    def _v843l_install_with_fx():
        stats = _v843l_previous_install()
        try:
            stats['loadout'] = _v843l_install()
        except Exception:
            pass
        return stats

    _v843l_install_with_fx._v843l_install = True
    _v842g_install = _v843l_install_with_fx

try:
    _v842g_install()
except Exception as _v843l_boot_error:
    _v843l_log(('boot-error', repr(_v843l_boot_error)),
               'initial loadout display install failed: %r'
               % (_v843l_boot_error,), 1)
