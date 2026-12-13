# v2.18-loadout-icon: gun-refit caller-scoped selected skin icon
# Device evidence showed GetBackpackGunSkinItemId was installed but never
# called by Modify. GetRealGunSkinIcon carries item/equip/skin/guise directly.
# Change only its skin_item_id argument for actual gun-refit UI callers.

_v218li_log_seen = {}

def _v218li_log(key, message, limit=3):
    try:
        count = _v218li_log_seen.get(key, 0)
        if count >= limit:
            return
        if len(_v218li_log_seen) >= 120 and key not in _v218li_log_seen:
            return
        _v218li_log_seen[key] = count + 1
        _plog('[V218ICON] %s' % message)
    except Exception:
        pass

def _v218li_selected_equip(equip_id):
    """Resolve through the real equip->gun map and the existing loadout gate.

    r56.  This used to require `record[0] == equip_id`, i.e. "the picked skin
    lives on THIS equip".  That is the wrong identity for the HUD/backpack:
    `hud_backpack_select_comp.RefreshInfo` asks once per EQUIP SLOT, while
    `_V2190_GUN_SKINS` is keyed by GUN.  A gun usually owns several equips
    (loadout, range, drop, re-arm), so whenever the pick was recorded against a
    different equip of the same gun the equality check returned None and the
    slot kept the default art - exactly the r55 device symptom (equip 38 with
    pick 3811/990142, equip 77 paired to gun 18 with pick 181/100019: both had
    real `v2153 create pick` records and both stayed default).

    So: resolve the gun for this equip, take that gun's pick, and confirm the
    resulting record is authentic for the pair.  The rewrite target is still
    the gun's own row for this equip, so this cannot leak onto another gun.
    """
    try:
        equip_id = _safe_int(equip_id, 0)
        gun_id = _safe_int((globals().get('WEP_GUN_IDS') or {}).get(
            equip_id), 0)
        if not gun_id and equip_id:
            _eg = globals().get('_v67_equip_to_gun')
            if callable(_eg):
                gun_id = _safe_int(_eg(equip_id), 0)
        if not equip_id or not gun_id:
            return None
        record = _v843l_selected_record(gun_id)
        if not record:
            return None
        record_equip = _safe_int(record[0], 0)
        if record_equip == equip_id:
            return record
        # The pick lives on a different equip of the same gun.  Re-express it
        # against THIS equip, and only when this equip's own row actually
        # carries the picked template (so the icon art we hand back is real for
        # this slot).
        template_id = _safe_int(record[1], 0)
        item_id = _safe_int(record[2], 0)
        if not template_id:
            return None
        try:
            _wrow = _v842_weapon_row(equip_id)[1] if callable(globals().get('_v842_weapon_row')) else (globals().get('WEP') or {}).get(equip_id)
            row = list(_wrow or ())
            if template_id not in [_safe_int(t, 0) for t in row[1:]]:
                return None
        except Exception:
            return None
        touched = globals().get('_v2195_pair_touched')
        if callable(touched) and not touched(equip_id, template_id, item_id):
            return None
        return (equip_id, template_id, item_id)
    except Exception:
        return None

def _v218li_caller_info():
    """Return (immediate caller, actual gun-refit caller), without gc walks."""
    frame = None
    try:
        # helper -> wrapper -> original Python caller
        frame = sys._getframe(2)
        first = ''
        for _ in range(10):
            if frame is None:
                break
            module = str(frame.f_globals.get('__name__', ''))
            label = '%s.%s' % (module, frame.f_code.co_name)
            if not first:
                first = label
            lowered = module.lower()
            if ('gunrefit' in lowered or 'gun_diy_ui_component' in lowered
                    or 'hud_backpack_select_comp' in lowered):
                return first, label
            frame = frame.f_back
        return first, ''
    except Exception:
        return '', ''
    finally:
        # Do not retain frame/reference cycles in the payload.
        frame = None

def _v218li_icon_values(args, kwargs):
    keys = ('item_id', 'equip_id', 'skin_item_id', 'guise_item_id')
    values = {key: kwargs.get(key) for key in keys}
    base = 0
    if (args and args[0] is not None
            and not (isinstance(args[0], int)
                     and not isinstance(args[0], bool))):
        # classmethod/instancemethod subject before the four documented args.
        # None is a real static-method item_id, never a subject: Gunsmith's
        # canonical (None, equip, skin, guise) shape used to be logged/shifted.
        base = 1
    for index, value in enumerate(args[base:base + 4]):
        values[keys[index]] = value
    return base, values

def _v218li_real_icon_factory(previous):
    def wrapper(*args, **kwargs):
        if not sync_attrs.get('bSkinHack', False):
            return previous(*args, **kwargs)
        base = 0
        values = {}
        first = ''
        loadout = ''
        equip_id = 0
        try:
            base, values = _v218li_icon_values(args, kwargs)
            equip_id = _safe_int(values.get('equip_id'), 0)
            first, loadout = _v218li_caller_info()
        except Exception:
            pass
        record = _v218li_selected_equip(equip_id) if loadout else None
        if loadout and not record:
            # The device backpack/loadout RefreshInfo passes the equip id in
            # its first (item_id) slot and leaves equip_id=0.  Accept it only
            # through the real WEP_GUN_IDS + selected-record validation; an
            # arbitrary lobby item id must never be guessed as an equip id.
            record = _v218li_selected_equip(values.get('item_id'))
        if loadout and not record:
            try:
                record = (_v218li_refresh_stack[-1]
                          if _v218li_refresh_stack else None)
            except Exception:
                record = None
        if record:
            # r56: the r54 Ultra-tier gate is GONE.  It was built on a wrong
            # premise: `hud_backpack_select_comp.RefreshInfo`
            # (hud_backpack_select_comp.py:81) does not gate on quality at all -
            # it calls GetRealGunSkinIcon and paints img_gun with the result -
            # and `_v2195_skin_quality` fell back to the lobby row's `quality`,
            # which on a hero-skin row is COSMETIC RARITY (6), not the weapon
            # ladder in `_v218so_tiers` (5 Ultra .. 8 Xtreme).  So the gate read
            # 6 >= 5 and admitted everything: it never blocked, it only added
            # risk.  Scope is now exactly the per-gun pick, which the record
            # resolver already enforces (`_v218li_selected_equip` ->
            # `_v843l_selected_record` -> `_v2195_pair_touched`).
            # Pairicon4: the pre-match Backpack and bottom HUD reach this
            # established wrapper with both cosmetic arguments empty.  The
            # working gunsmith path proved that a real lobby row must use its
            # own skin/guise branch.  Reuse that exact canonical call here;
            # explicit cosmetics and unknown rows keep the legacy behavior.
            kind = ''
            if (not _safe_int(values.get('skin_item_id'), 0)
                    and not _safe_int(values.get('guise_item_id'), 0)):
                resolver = globals().get('_v218pair_cosmetic_kind')
                if callable(resolver):
                    kind = resolver(record)
            canonical = globals().get('_v218pair_canonical_call')
            if kind in ('skin', 'guise') and callable(canonical):
                result = canonical(previous, base, args, kwargs, record, kind)
                shape = 'canonical-' + kind
            else:
                new_args = list(args)
                new_kwargs = dict(kwargs)
                skin_index = base + 2
                if len(new_args) > skin_index:
                    new_args[skin_index] = record[2]
                else:
                    new_kwargs['skin_item_id'] = record[2]
                result = previous(*new_args, **new_kwargs)
                shape = 'legacy-skin'
            _v218li_log(('apply', equip_id, record[1], record[2], loadout),
                        'loadout icon input_item=%r equip=%d template=%d '
                        'skin=%r -> real item=%d guise=%r shape=%s result=%s '
                        'caller=%s'
                        % (values.get('item_id'), equip_id, record[1],
                           values.get('skin_item_id'), record[2],
                           values.get('guise_item_id'), shape,
                           repr(result)[:80], loadout), 2)
            return result
        try:
            if loadout:
                _v2190_note_icon(equip_id, values.get('skin_item_id'),
                                 values.get('guise_item_id'),
                                 values.get('item_id'))
        except Exception:
            pass
        result = previous(*args, **kwargs)
        # Bounded evidence for a missed caller or unresolved selection. This
        # does not change Nearby/HUD/other consumers of the same helper.
        _v218li_log(('original', equip_id, values.get('skin_item_id'),
                     first, loadout),
                    'icon original item=%r equip=%d skin=%r guise=%r '
                    'caller=%s loadout=%s'
                    % (values.get('item_id'), equip_id,
                       values.get('skin_item_id'), values.get('guise_item_id'),
                       loadout or first or 'unknown', bool(loadout)), 1)
        return result
    wrapper._v218li_wrap = True
    return wrapper

def _v218li_install():
    installed = 0
    try:
        module = sys.modules.get('gclient.util.gun_skin_util')
        for target in _v841m2_gun_skin_targets(module):
            if isinstance(target, type):
                installed += int(bool(_v839_wrap_method(
                    target, 'GetRealGunSkinIcon', _v218li_real_icon_factory)))
            else:
                installed += int(bool(_v841m2_install_module(
                    target, 'GetRealGunSkinIcon', _v218li_real_icon_factory)))
        if installed:
            _v218li_log(('installed', installed),
                        'gun-refit selected-skin icon hooks=%d' % installed, 2)
    except Exception as exc:
        _v218li_log(('install-error', repr(exc)),
                    'icon hook install skipped: %r' % (exc,), 1)
    return installed

if not getattr(_v842g_install, '_v218li_install', False):
    _v218li_previous_install = _v842g_install

    def _v218li_install_with_loadout():
        stats = _v218li_previous_install()
        try:
            stats['loadout_icon'] = _v218li_install()
        except Exception:
            pass
        return stats

    _v218li_install_with_loadout._v218li_install = True
    _v842g_install = _v218li_install_with_loadout

try:
    _v842g_install()
except Exception as _v218li_boot_error:
    _v218li_log(('boot-error', repr(_v218li_boot_error)),
                'initial loadout icon install failed: %r'
                % (_v218li_boot_error,), 1)
