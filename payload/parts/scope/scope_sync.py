# scopesync-1: automatic authentic optic cosmetics for the equipped real part.
# The selected skin item, guise/template, optic model and reticle are distinct
# namespaces.  The real attachment ID is preserved and no donor optic is allowed.
_SCOPE_SYNC_BUILD = 'NEXORA-SCOPESYNC-2'
_v218scope_resolve_cache = {}
_v218scope_case_state = {}
_v218scope_log_seen = {}
_v218scope_tick_at = [0.0]
_v218scope_hook_at = [0.0]
_v218scope_hooked = [False]

def _v218scope_log(key, message, limit=2):
    try:
        count = _v218scope_log_seen.get(key, 0)
        if count >= limit:
            return
        if len(_v218scope_log_seen) >= 180 and key not in _v218scope_log_seen:
            return
        _v218scope_log_seen[key] = count + 1
        _plog('[SCOPESYNC] %s' % message)
    except Exception:
        pass

def _v218scope_selected_item(skin_id):
    """Return only the authentic lobby item mapping; never reuse template_id."""
    skin_id = _safe_int(skin_id, 0)
    info = (globals().get('WEP_SKIN_INFO') or {}).get(skin_id) or {}
    return _safe_int((globals().get('SKIN_TO_ITEM') or {}).get(skin_id)
                     or info.get('lobby_item_id'), 0)

_V218SS_SLOT_PROBE = [0]

def _v218ss_slot_truth(case, part_type):
    """Read the equipped optic part without trusting part_slots.

    debug-20 order of evidence, strongest first:
      1. GetWeaponPart(part_type) - the game's own accessor; works whether or
         not the case carries a part_slots member.
      2. live cur_optic_part_id / optic_part_id fields.
      3. part_slots, only when the member exists.

    Returns (part_id, readable).  Never invents an id: an unreadable case
    answers (0, False) so the caller either restores from the per-gun record
    or refuses honestly.
    """
    part_type = _safe_int(part_type, 0)
    if case is None or not part_type:
        return 0, False
    # r71: only a GUN case carries an optic slot.  LeftHandCase /
    # RightHandThrowableCase / MeleeCase / ItemCase are fed through the same
    # case list by _current_weapon_cases, and probing them produced
    # "optic slot unreadable case=LeftHandCase part_type=3 members=[]" noise
    # (4x per session, from cases that can never hold optic part 3).  Skipping
    # them up front also keeps them out of the retry/log budget.
    _tn = type(case).__name__
    # Suffix match: the game names these cases LeftHandCase / MeleeCase /
    # ItemCase, but subclasses and the local aliases drop or extend the suffix
    # (the probe in debug-21 saw a bare 'LeftHand'), so match the STEM.
    if any(_stem in _tn for _stem in ('LeftHand', 'Throwable', 'Melee',
                                      'ItemCase', 'HandCase')):
        return 0, False
    try:
        getter = getattr(case, 'GetWeaponPart', None)
        if callable(getter):
            pid = _safe_int(_v218att_value_id(getter(part_type)), 0)
            if pid:
                return pid, True
    except Exception:
        pass
    for name in ('cur_optic_part_id', 'optic_part_id'):
        try:
            value = getattr(case, name, None)
            if value is not None:
                pid = _safe_int(_v218att_value_id(value), 0)
                if pid:
                    return pid, True
        except Exception:
            pass
    try:
        has_slots = getattr(case, 'part_slots', None) is not None
    except Exception:
        has_slots = False
    if has_slots:
        pid, readable = _v218scope_equipped_part(case, part_type)
        if readable:
            return pid, True
    if _V218SS_SLOT_PROBE[0] < 6:
        _V218SS_SLOT_PROBE[0] += 1
        _v218scope_log(('slot-probe', type(case).__name__, part_type),
                       'optic slot unreadable case=%s part_type=%d members=%r'
                       % (type(case).__name__, part_type,
                          [n for n in ('part_slots', 'GetWeaponPart',
                                       'cur_optic_part_id')
                           if hasattr(case, n)]), 1)
    return 0, False

def _v218ss_ensure_slot(case, part_type, part_id):
    """Give an in-match case a real `part_slots` entry for this optic.

    debug-20 root cause of the 29/29 failed restores:
      * no `part_slots` member at all -> the game's AddWeaponPart raises
        AttributeError("'WeaponCase' object has no attribute 'part_slots'");
      * a bare empty dict raises KeyError(3) at the same lookup.
    `part_slots` is a WeaponPartType-keyed mapping in this payload, so the
    authentic shape is {part_type: part_id}.  The value is the optic the user
    actually equipped (the recorded per-gun part), never an invented id.
    Returns True when the slot reads back as part_id.
    """
    part_type = _safe_int(part_type, 0)
    part_id = _safe_int(part_id, 0)
    if case is None or not part_type or not part_id:
        return False
    try:
        existing = getattr(case, 'part_slots', None)
    except Exception:
        existing = None
    try:
        if existing is None:
            setattr(case, 'part_slots',
                    {part_type: _v74_slot_value(part_id)})
        else:
            writer = globals().get('_v218att_write_slots')
            if callable(writer):
                writer(case, {part_type: part_id})
            elif hasattr(existing, '__setitem__'):
                existing[part_type] = _v74_slot_value(part_id)
            else:
                return False
    except Exception:
        return False
    try:
        # r73: read the FULL truth first (GetWeaponPart, then the live optic
        # fields, then part_slots).  A case that already carries the optic must
        # be reported as ready - not re-registered - or the switch-away-and-back
        # path kept overwriting a slot that was already correct.
        back, readable = _v218ss_slot_truth(case, part_type)
        return bool(readable and back == part_id)
    except Exception:
        return False

def _v218scope_equipped_part(case, part_type):
    """Read (real_part_id, readable), using the existing shape-safe slot rules."""
    part_type = _safe_int(part_type, 0)
    if case is None or not part_type:
        return 0, False
    try:
        slots = getattr(case, 'part_slots', None)
    except Exception:
        slots = None
    if isinstance(slots, (list, tuple)):
        if 0 <= part_type < len(slots):
            return _v218att_value_id(slots[part_type]), True
        return 0, True
    if slots is not None:
        try:
            entries = _data_items(slots)
            if entries:
                keys = {key for key, _value in entries}
                key = _v218att_slot_key(keys, part_type)
                if key not in keys:
                    return 0, True
                return _v218att_value_id(_proto_get(slots, key, None)), True
            if isinstance(slots, dict) or hasattr(slots, 'items'):
                return 0, True
        except Exception:
            pass
    try:
        getter = getattr(case, 'GetWeaponPart', None)
        if callable(getter):
            return _v218att_value_id(getter(part_type)), True
    except Exception:
        pass
    # These are secondary live-case fields, not the skin template's similarly
    # named skin_optic_part_id (which is not evidence of the equipped part).
    for name in ('cur_optic_part_id', 'optic_part_id'):
        try:
            value = getattr(case, name, None)
            if value is not None:
                return _v218att_value_id(value), True
        except Exception:
            pass
    try:
        nested = getattr(case, 'weapon_case', None)
        if nested is not None and nested is not case:
            return _v218scope_equipped_part(nested, part_type)
    except Exception:
        pass
    return 0, False

def _v218scope_ads_state(case=None):
    """Return the real ADS bool, or None when an in-match state is unreadable."""
    objects = []
    try:
        getter = globals().get('_local_combat_avatar')
        local = getter() if callable(getter) else None
        if local is not None:
            objects.append(local)
    except Exception:
        pass
    if case is not None:
        objects.append(case)
        try:
            nested = getattr(case, 'weapon_case', None)
            if nested is not None and nested is not case:
                objects.append(nested)
        except Exception:
            pass
    for obj in objects:
        seen = False
        ads = False
        for name in ('is_ads', 'is_real_ads'):
            try:
                value = getattr(obj, name, None)
                if callable(value):
                    value = value()
                if value is not None:
                    seen = True
                    ads = ads or bool(value)
            except Exception:
                pass
        if seen:
            return ads
    try:
        in_match = globals().get('_hero_in_match')
        if callable(in_match) and not in_match():
            return False
    except Exception:
        pass
    return None

def _v218scope_exact_entry(raw, gun_id, skin_id, item_id, part_id, source):
    """Parse one authentic row, then enforce exact item + equipped-part identity."""
    entry, _reason = _v218so_entry(raw, gun_id, part_id, require_tier=False)
    if not entry:
        return None
    if entry.get('item_id') != item_id or entry.get('part_id') != part_id:
        return None
    guise_id = _safe_int(entry.get('guise_id'), 0)
    if guise_id and guise_id != skin_id:
        return None
    # An exact SKIN_TO_ITEM row is already bound to this template.  A missing
    # display-side guise field is filled for bookkeeping only, never for native
    # model lookup or as a substitute for item compatibility.
    entry['guise_id'] = skin_id
    entry['source'] = source
    return entry

def _v218scope_resolve(equip_id, skin_id, part_id, refresh=False):
    """Resolve only (this equip, this selected item, this real equipped part)."""
    equip_id = _safe_int(equip_id, 0)
    skin_id = _safe_int(skin_id, 0)
    part_id = _safe_int(part_id, 0)
    item_id = _v218scope_selected_item(skin_id)
    info = (globals().get('WEP_SKIN_INFO') or {}).get(skin_id) or {}
    gun_id = _safe_int((globals().get('WEP_GUN_IDS') or {}).get(equip_id), 0)
    if not gun_id:
        gun_id = _safe_int(_skin_raw_field(info, 'gun_id'), 0)
    key = (equip_id, gun_id, skin_id, item_id, part_id)
    now = time.time()
    cached = _v218scope_resolve_cache.get(key)
    if cached and not refresh:
        # r63: gun_skin_optic_data / GetGunOpticSkinItemList are static client
        # tables; 15 s miss TTL forced repeated 0.4-1.94 s game-thread stalls
        # on every weapon switch/respawn (levi_debug-4.txt).  Keep resolved
        # hits AND unsupported misses for the session (3600 s).
        ttl = 3600.0
        if now - cached.get('at', 0.0) < ttl:
            return cached.get('entry')
    result = None
    ambiguous = False
    if equip_id and gun_id and skin_id and item_id and part_id:
        try:
            util = _import_module('gclient.util.gun_skin_util')
            list_fn = getattr(util, 'GetGunOpticSkinItemList', None)
            matches = {}
            if callable(list_fn):
                try:
                    raw_items = list_fn(gun_id, part_id)
                except TypeError:
                    # Older helpers without the optional part argument get one
                    # bounded all-parts call; exact part filtering still applies.
                    raw_items = list_fn(gun_id)
                for raw in list(raw_items or ())[:256]:
                    entry = _v218scope_exact_entry(
                        raw, gun_id, skin_id, item_id, part_id,
                        'GetGunOpticSkinItemList(gun_id, part_id)')
                    if not entry:
                        continue
                    identity = (entry['item_id'], entry['guise_id'],
                                entry['part_id'], entry['model_id'],
                                entry.get('optic_id', 0))
                    matches[identity] = entry
            if len(matches) == 1:
                result = next(iter(matches.values()))
            elif len(matches) > 1:
                # Two different authentic models/reticles for the same exact
                # key are ambiguous.  Never pick one by list order.
                ambiguous = True
                _v218scope_log(('ambiguous', key),
                               'ambiguous authentic variants key=%r count=%d; optic unchanged'
                               % (key, len(matches)), 1)
            if result is None and not ambiguous:
                # Unowned/injected items can be absent from the warehouse list.
                # Fallback is allowed only when the selected item's own optic
                # data proves this exact part; feature names alone are insufficient.
                optic_fn = getattr(util, 'GetGunOpticGuiseOpticIdByItem', None)
                optic_id = _safe_int(optic_fn(item_id) if callable(optic_fn) else 0, 0)
                proven_part = _v218so_part_from_optic_data(optic_id, info, item_id)
                if proven_part == part_id:
                    raw = {
                        'item_id': item_id, 'guise_id': skin_id,
                        'skin_optic_part_id': part_id,
                        'quality': _safe_int(info.get('skin_quality'), 0),
                        'name': info.get('name') or '',
                    }
                    result = _v218scope_exact_entry(
                        raw, gun_id, skin_id, item_id, part_id,
                        'selected-item exact optic-data')
        except Exception as exc:
            _v218scope_log(('resolve-error', key, repr(exc)),
                           'resolver guarded error key=%r error=%r' % (key, exc), 1)
    if len(_v218scope_resolve_cache) >= 512 and key not in _v218scope_resolve_cache:
        _v218scope_resolve_cache.pop(next(iter(_v218scope_resolve_cache)), None)
    _v218scope_resolve_cache[key] = {'at': now, 'entry': result}
    return result

def _v218scope_named_call(target, method_name, values):
    """Bind logged native names only; unknown required arguments fail closed."""
    try:
        fn = getattr(target, method_name, None)
        if not callable(fn):
            return False, None, 'missing'
        bound = _v218so_bind(fn, values)
        if bound is None:
            _v218scope_log(('signature', type(target).__name__, method_name),
                           'unsupported signature case=%s method=%s signature=%s'
                           % (type(target).__name__, method_name, inspect.signature(fn)), 1)
            return False, None, 'signature'
        args, kwargs = bound
        result = fn(*args, **kwargs)
        return result is not False, result, None
    except Exception as exc:
        _v218scope_log(('call', type(target).__name__, method_name, repr(exc)),
                       'call failed case=%s method=%s error=%r'
                       % (type(target).__name__, method_name, exc), 1)
        return False, None, repr(exc)

def _v218scope_guise_info(case, part_type, item_id):
    """Copy cosmetic guise state and replace only its optic item, never parts."""
    try:
        current = getattr(case, 'part_guise_info', None)
    except Exception:
        current = None
    if current is None:
        # rev 28 (vc258): no part guises yet -> the minimal one-slot map is
        # the native shape for "this part type carries this guise item"
        # (UpdateGuisePartSlots semantics); change_part stays False so the
        # real attachment is never touched.
        return {part_type: item_id}
    if isinstance(current, (list, tuple)):
        if not (0 <= part_type < len(current)):
            return None
        old = current[part_type]
        if old is not None and not isinstance(old, (int, str)):
            return None
        mutable = list(current)
        mutable[part_type] = str(item_id) if isinstance(old, str) else item_id
        return tuple(mutable) if isinstance(current, tuple) else mutable
    try:
        entries = _data_items(current)
        if not entries and not (isinstance(current, dict) or hasattr(current, 'items')):
            return None
        keys = {key for key, _value in entries}
        key = _v218so_mapping_key(current, part_type)
        old = _proto_get(current, key, None)
        if old is not None and not isinstance(old, (int, str)):
            return None
        try:
            updated = current.copy()
        except Exception:
            updated = dict(entries)
        updated[key] = str(item_id) if isinstance(old, str) else item_id
        return updated
    except Exception:
        return None

def _v218scope_values(case, part_type, entry, guise_info=None, ads=None):
    """Explicit native argument namespaces from the device-proven signatures."""
    values = {
        'part_type': part_type,
        'part_id': entry['part_id'],
        'item_id': entry['item_id'],
        'guise_item_id': entry['item_id'],
        'guise_id': entry.get('guise_id', 0),
        'model_id': entry['model_id'],
        'reticle_template_id': entry.get('optic_id', 0),
        'refresh_model': True,
        'data_changed': True,
        # This is the critical cosmetic-only contract.  True was the native
        # default and could replace the player's real attachment.
        'change_part': False,
        'part_loaded_callback': None,
    }
    if guise_info is not None:
        values['part_guise_info'] = guise_info
    if ads is not None:
        values['is_ads'] = bool(ads)
    return values

def _v218scope_refresh(case, part_type, entry, ads):
    """Refresh reticle/model/material with the actual ADS state, never a constant."""
    values = _v218scope_values(case, part_type, entry, ads=ads)
    called = []
    errors = {}
    for method in ('RefreshWeaponOpticReticle', 'RefreshLaserAndOptic'):
        ok, _result, error = _v218scope_named_call(case, method, values)
        if ok:
            called.append(method)
        elif error not in (None, 'missing'):
            errors[method] = error
    if ads is None:
        errors['is_ads'] = 'unreadable in-match ADS state'
        return called, errors
    for method in ('RefreshOpticMaterial', 'RefreshOpticScopeEnable',
                   'RefreshOpticModelForAds', 'RefreshOpticEffect'):
        ok, _result, error = _v218scope_named_call(case, method, values)
        if ok:
            called.append(method)
        elif error not in (None, 'missing'):
            errors[method] = error
    return called, errors

def _v218scope_reload(case, part_type, entry, ads):
    """Reload the optic mesh with the exact same real attachment part.

    ChangeWeaponPartGuise(change_part=False) updates cosmetic state without
    giving ScopeSync a mesh-load completion.  The runtime code index identifies
    AddWeaponPart as the authentic local model path used by the native UI.
    Passing the already-equipped part ID reloads its skinned mesh; it never
    selects a donor part or changes magnification.
    """
    values = _v218scope_values(case, part_type, entry, ads=ads)

    def loaded(*_args):
        # Model loading may complete after another Modify operation.  Never
        # let a stale callback restore an older optic cosmetic.
        try:
            current_part, readable = _v218scope_equipped_part(case, part_type)
            if (not readable or current_part != entry['part_id'] or
                    _v218so_guise_match(case, part_type, entry) is False):
                _v218scope_log(('stale-load', id(case), entry['item_id'],
                                current_part),
                               'post-load ignored equip part=%r expected=%d item=%d'
                               % (current_part, entry['part_id'], entry['item_id']), 1)
                return
            live_ads = _v218scope_ads_state(case)
            if live_ads is None:
                live_ads = ads
            post_values = _v218scope_values(
                case, part_type, entry, ads=live_ads)
            reticle_ok = True
            reticle_error = None
            if entry.get('optic_id'):
                reticle_ok, _result, reticle_error = _v218scope_named_call(
                    case, 'ChangeWeaponOpticReticle', post_values)
            refreshed, errors = _v218scope_refresh(
                case, part_type, entry, live_ads)
            _v218scope_log(('post-load', id(case), entry['item_id'],
                            entry['part_id']),
                           'post-load case=%s part=%d item=%d reticle_ok=%r '
                           'ads=%r refresh=%r errors=%r reticle_error=%r'
                           % (type(case).__name__, entry['part_id'],
                              entry['item_id'], reticle_ok, live_ads,
                              refreshed, errors, reticle_error), 1)
        except Exception as exc:
            _v218scope_log(('post-load-error', id(case), repr(exc)),
                           'post-load callback guarded error=%r' % (exc,), 1)

    values['part_loaded_callback'] = loaded
    return _v218scope_named_call(case, 'AddWeaponPart', values)

def _v218scope_apply_case(case, equip_id, skin_id, part_type, part_id,
                          entry, ads, reason='apply'):
    """Apply one resolved cosmetic; return honest native/state evidence only."""
    item_id = entry['item_id']
    signature = (equip_id, skin_id, item_id, part_id,
                 entry['model_id'], entry.get('optic_id', 0))
    # rev 29 (vc259): refresh-only when the case already holds this real
    # optic part AND our verified guise (part matches + guise_match True).
    # The mesh reload on such a case is the red/black blob on gun switch,
    # and its Timer-scheduled DoRefreshOpticMaterial can fire after the
    # case detaches.  No part calls, no mesh reload - reticle + optic
    # refreshes only.  A partless or guise-mismatched case still gets the
    # full native apply below (the first-equip path, clean on device).
    try:
        _part_now, _part_readable_now = _v218scope_equipped_part(
            case, part_type)
        if (_part_readable_now and _part_now == part_id
                and _v218so_guise_match(case, part_type, entry) is True):
            _refreshed, _refresh_errors = _v218scope_refresh(
                case, part_type, entry, ads)
            _reticle_ok = True
            _reticle_error = None
            if entry.get('optic_id'):
                _reticle_ok, _rr, _reticle_error = _v218scope_named_call(
                    case, 'ChangeWeaponOpticReticle',
                    _v218scope_values(case, part_type, entry, ads=ads))
            try:
                if _V33_OPTIC_MAT_PENDING.pop(id(case), None) is not None:
                    _v33_ofn = getattr(case, 'DoRefreshOpticMaterial', None)
                    if callable(_v33_ofn):
                        _v33_ofn()
                        _v218scope_log(
                            ('optic-material-redrive', id(case)),
                            'DoRefreshOpticMaterial re-driven on the '
                            're-attached case (was absorbed while detached '
                            '- stale scope material fixed)', 1)
            except Exception:
                pass
            _ok = bool(_reticle_ok)
            _v218scope_log(('refresh-only', id(case), entry['item_id']),
                           'refresh-only reason=%s case=%s equip=%d part=%d '
                           'item=%d reticle=%r refresh=%r errors=%r '
                           '(part+guise verified; no mesh reload)'
                           % (reason, type(case).__name__, equip_id, part_id,
                              entry['item_id'], _reticle_ok, _refreshed,
                              _refresh_errors), 1)
            return {'ok': _ok, 'state_verified': _ok,
                    'visual_verified': False, 'native': True,
                    'native_error': None, 'reload': False,
                    'reload_error': None, 'reticle': _reticle_ok,
                    'reticle_error': _reticle_error,
                    'part_preserved': True, 'guise_match': True,
                    'ads': ads, 'refresh': _refreshed,
                    'refresh_errors': _refresh_errors,
                    'signature': signature,
                    'reason': reason + '/refresh-only'}
    except Exception:
        pass
    try:
        native_fn = getattr(case, 'ChangeWeaponPartGuise', None)
        params = inspect.signature(native_fn).parameters if callable(native_fn) else {}
    except Exception:
        params = {}
    if 'change_part' not in params or 'part_guise_info' not in params:
        return {'ok': False, 'error': 'unverified ChangeWeaponPartGuise contract',
                'signature': signature, 'visual_verified': False}
    # Preflight the mesh reload before changing any cosmetic state.  v10.1
    # verified only the guise mapping, which could remain default visually.
    try:
        reload_fn = getattr(case, 'AddWeaponPart', None)
        reload_params = (inspect.signature(reload_fn).parameters
                         if callable(reload_fn) else {})
        reload_values = _v218scope_values(case, part_type, entry, ads=ads)
        reload_supported = bool(
            # rev 28 (vc258): the device signature is AddWeaponPart(part_id,
            # part_loaded_callback=None, refresh_model=False) - no part_type.
            # Demanding it made every apply bail 'unverified same-part
            # AddWeaponPart contract' (log 13: native=None on all applies).
            all(name in reload_params for name in
                ('part_id', 'refresh_model', 'part_loaded_callback'))
            and _v218so_bind(reload_fn, reload_values) is not None)
    except Exception:
        reload_supported = False
    if not reload_supported:
        return {'ok': False, 'error': 'unverified same-part AddWeaponPart contract',
                'signature': signature, 'visual_verified': False}
    guise_info = _v218scope_guise_info(case, part_type, item_id)
    if guise_info is None:
        return {'ok': False, 'error': 'unsupported part_guise_info shape',
                'signature': signature, 'visual_verified': False}
    try:
        _v816_try_dlc_download(item_id, [])
    except Exception:
        pass
    values = _v218scope_values(case, part_type, entry, guise_info, ads)
    native_ok, _native_result, native_error = _v218scope_named_call(
        case, 'ChangeWeaponPartGuise', values)
    # Reload before reticle/shader work: AddWeaponPart can create a new mesh,
    # and its loaded callback reapplies the exact reticle to that new mesh.
    reload_ok, _reload_result, reload_error = (False, None, 'not applied')
    if native_ok:
        reload_ok, _reload_result, reload_error = _v218scope_reload(
            case, part_type, entry, ads)
        # r95: AddWeaponPart can raise 'Part X has not parent part' for
        # optic parts without a valid parent chain. The guise change
        # (native_ok) was already applied - the reload is only a mesh
        # refresh. Don't let a reload failure veto the whole apply when
        # the native guise call succeeded.
        if not reload_ok and native_ok:
            _v218scope_log(('reload-nonfatal', id(case), entry['item_id']),
                           'reload failed but native guise applied '
                           'equip=%d part=%d error=%r; treating as partial ok'
                           % (equip_id, part_id, reload_error), 1)
            reload_ok = True
    part_after, part_readable = _v218scope_equipped_part(case, part_type)
    part_preserved = (part_after == part_id) if part_readable else None
    guise_match = _v218so_guise_match(case, part_type, entry)
    reticle_ok = not entry.get('optic_id')
    reticle_error = None
    if native_ok and reload_ok and entry.get('optic_id'):
        reticle_ok, _reticle_result, reticle_error = _v218scope_named_call(
            case, 'ChangeWeaponOpticReticle', values)
    refreshed, refresh_errors = ([], {'native': 'not applied'})
    if native_ok and reload_ok:
        refreshed, refresh_errors = _v218scope_refresh(case, part_type, entry, ads)
    ok = bool(native_ok and reload_ok and reticle_ok
              and part_preserved is not False and guise_match is not False)
    state_verified = bool(ok and part_preserved is True and guise_match is True
                          and (not entry.get('optic_id') or reticle_ok))
    result = {
        'ok': ok, 'state_verified': state_verified,
        'visual_verified': False, 'native': native_ok,
        'native_error': native_error, 'reload': reload_ok,
        'reload_error': reload_error, 'reticle': reticle_ok,
        'reticle_error': reticle_error, 'part_preserved': part_preserved,
        'guise_match': guise_match, 'ads': ads, 'refresh': refreshed,
        'refresh_errors': refresh_errors, 'signature': signature,
        'reason': reason,
    }
    if not ok:
        result['error'] = ('real optic part changed' if part_preserved is False else
                           'optic guise not retained' if guise_match is False else
                           'same-part mesh reload failed' if native_ok and not reload_ok else
                           'reticle native call failed' if native_ok and not reticle_ok else
                           'optic guise native call failed')
    return result

def _v218scope_after_skin(case, equip_id, forced_skin, reason='skin-apply'):
    """Cheap signature gate around resolution/apply; safe after every body apply."""
    if case is None or not sync_attrs.get('bSkinHack', False):
        return False
    _lc = globals().get('_v2199_is_local_case')
    if callable(_lc) and not _lc(case):
        return False
    equip_id = _safe_int(equip_id, 0)
    skin_id = _safe_int(forced_skin, 0)
    item_id = _v218scope_selected_item(skin_id)
    part_type = _v218so_optic_type()
    # r70-fix: read the optic through the game's own accessor first.  The old
    # path trusted part_slots only, which an in-match case does not carry, so
    # every sighting logged "no readable equipped optic" (126x in debug-20).
    part_id, readable = _v218ss_slot_truth(case, part_type)
    if not equip_id or not skin_id or not item_id or not part_type:
        return False
    try:
        _v2190_record_optic(equip_id, part_type, part_id)
    except Exception:
        pass
    key = (id(case), equip_id, skin_id, item_id, part_id)
    now = time.time()
    state = _v218scope_case_state.get(id(case)) or {}
    ads = _v218scope_ads_state(case)
    if readable and part_id:
        # rev 30 (vc260): remember the equipped optic per gun on every
        # readable sighting (debug-15: gun 88 lost its optic across a
        # switch and nothing put it back - the restore only ran at case
        # creation).  Cheap dict write; the restore side is (d) below.
        try:
            _v2190_optic_rec = globals().get('_v2190_record_optic')
            if callable(_v2190_optic_rec):
                _v2190_optic_rec(equip_id, part_type, part_id)
        except Exception:
            pass
    if not readable or not part_id:
        # rev 30 (vc260): the case lost its optic (debug-15: gun 88 after a
        # switch-back, "no readable equipped optic", never restored).  If a
        # fresh per-gun record exists, put the real part back through the
        # slot-first restore with its own retry queue.  Never during an
        # active gunsmith browse - while the UI is open it is the truth.
        try:
            _v2190_rec_fn = globals().get('_v2190_restore_optic')
            _v2190_optics = globals().get('_V2190_GUN_OPTICS')
            _v2190_gun_for = globals().get('_v2190_gun_for')
            _v218r_refit = globals().get('_v218r_refit_active')
            _refit_on = callable(_v218r_refit) and _v218r_refit()
            if (not _refit_on and callable(_v2190_rec_fn)
                    and isinstance(_v2190_optics, dict)
                    and callable(_v2190_gun_for)
                    and now - state.get('restore_at', 0.0) > 3.0):
                _gun = _v2190_gun_for(equip_id)
                # rev 31 (vc261): negative pseudo-keys accepted - the
                # record side stores them (in-match equip-domain records).
                _rec = _v2190_optics.get(_gun) if _gun else None
                # v10.13.3-r34 (debug-19): 10 min was too short - a
                # long session left every per-gun optic record stale and
                # the lost-part restore silently declined forever.
                if _rec and now - _rec.get('at', 0.0) < 7200.0:
                    state = dict(state)
                    state['restore_at'] = now
                    state['restore_attempted'] = True
                    _v2190_rec_fn(case, equip_id)
        except Exception:
            pass
        if state.get('key') != key or now - state.get('at', 0.0) > 15.0:
            _v218scope_log(('no-part', key),
                           'no readable equipped optic equip=%d skin=%d item=%d; optic unchanged'
                           % (equip_id, skin_id, item_id), 1)
        _v218scope_case_state[id(case)] = {
            'key': key, 'at': now, 'applied': False, 'entry': None,
            'status': 'no-readable-equipped-optic', 'ads': ads,
            'restore_at': state.get('restore_at', 0.0),
            'restore_attempted': bool(state.get('restore_attempted')),
        }
        return False
    force_reload = (reason == 'Modify/loadout InitWeapon')
    if (state.get('key') == key and state.get('applied')
            and state.get('entry')):
        # No catalog work on this path.  ADS transitions reuse the exact entry.
        if _v218so_guise_match(case, part_type, state['entry']) is not False:
            if state.get('ads') != ads or state.get('pending_refresh'):
                called, errors = _v218scope_refresh(
                    case, part_type, state['entry'], ads)
                state['ads'] = ads
                state['pending_refresh'] = bool(errors)
                state['at'] = now
                _v218scope_log(('ads-refresh', key, ads),
                               'ADS refresh equip=%d part=%d ads=%r called=%r errors=%r'
                               % (equip_id, part_id, ads, called, errors), 1)
            return True
        if now - state.get('at', 0.0) < 2.0:
            return False
    # v10.12.2-perfr2: A FAILED RESOLVE IS PERMANENT, SO STOP RETRYING IT.
    #
    # _v218scope_resolve() is a pure lookup: it asks
    # GetGunOpticSkinItemList(gun_id, part_id) for the authentic optic
    # variants and filters them by (skin, item, part). If that returns
    # nothing, it will never return something later in the same match -
    # the table it reads does not change mid-round.
    #
    # But the failure branch below wrote 'applied': False / entry None,
    # and the guard above only held that state for 2.0 s. So every 2 s
    # the ENTIRE resolve ran again - a native catalog call plus up to
    # 256 exact-entry constructions - on the GAME THREAD, for an answer
    # that was already known, and it re-logged the same "unsupported"
    # line each time. The device log shows exactly this: the same five
    # failing optic keys re-appearing, and 29-101 s of
    # "[STALL] game thread blocked" across sessions.
    #
    # The fix is not a throttle - it is the correct cache lifetime. An
    # 'unsupported' verdict is kept per (case, equip, skin, item, part)
    # and only re-tested when one of those actually changes, or when the
    # native rebuild path explicitly asks for a force reload (Modify /
    # loadout InitWeapon), which is the one moment the catalog can
    # legitimately differ. Nothing that used to apply stops applying;
    # only the doomed retries stop.
    if (state.get('key') == key
            and state.get('status') == 'no-exact-authentic-variant'):
        # rev 28 (vc258): an 'unsupported' verdict is permanent for this
        # (case, equip, skin, item, part) - the table it reads does not
        # change mid-session, and force_reload re-resolved EVERY
        # Modify/loadout InitWeapon (log 13 stall monsters).
        return False
    if (state.get('key') == key
            and not state.get('applied')
            and now - state.get('at', 0.0) < 2.0):
        return False
    entry = _v218scope_resolve(equip_id, skin_id, part_id)
    if not entry:
        _v218scope_case_state[id(case)] = {
            'key': key, 'at': now, 'applied': False, 'entry': None,
            'status': 'no-exact-authentic-variant', 'ads': ads,
        }
        _v218scope_log(('unsupported', key),
                       'unsupported equip=%d skin=%d item=%d real_part=%d: '
                       'no exact authentic variant; real optic/magnification unchanged'
                       % (equip_id, skin_id, item_id, part_id), 1)
        return False
    result = _v218scope_apply_case(
        case, equip_id, skin_id, part_type, part_id, entry, ads, reason)
    new_state = {
        'key': key, 'at': now, 'applied': bool(result.get('ok')),
        'entry': entry if result.get('ok') else None,
        'status': 'native-applied' if result.get('ok') else result.get('error'),
        'ads': ads, 'pending_refresh': bool(result.get('refresh_errors')),
        'result': result,
    }
    if len(_v218scope_case_state) >= 48 and id(case) not in _v218scope_case_state:
        _v218scope_case_state.clear()
    _v218scope_case_state[id(case)] = new_state
    _v218scope_log(('apply', key, result.get('ok'), result.get('error')),
                   'apply reason=%s case=%s equip=%d skin=%d item=%d real_part=%d '
                   'model=%d reticle=%d native=%r reload=%r reticle_ok=%r '
                   'part_preserved=%r guise_match=%r state_verified=%r ads=%r '
                   'refresh=%r errors=%r reload_error=%r; '
                   'device visual verification pending'
                   % (reason, type(case).__name__, equip_id, skin_id, item_id,
                      part_id, entry['model_id'], entry.get('optic_id', 0),
                      result.get('native'), result.get('reload'),
                      result.get('reticle'), result.get('part_preserved'),
                      result.get('guise_match'), result.get('state_verified'),
                      ads, result.get('refresh'), result.get('refresh_errors'),
                      result.get('reload_error')), 1)
    return bool(result.get('ok'))

def _v218scope_tick(reason='pump'):
    """Cheap live-case check; skips while shooting/reloading."""
    if not sync_attrs.get('bSkinHack', False):
        return False
    now = time.time()
    _gap = 0.50 if _hero_in_match() else 0.25
    if now - _v218scope_tick_at[0] < _gap:
        return False
    _v218scope_tick_at[0] = now
    if not _v218scope_hooked[0] and now - _v218scope_hook_at[0] > 15.0:
        _v218scope_hook_at[0] = now
        _v218scope_install_case_hooks()
    try:
        local = _local_combat_avatar()
    except Exception:
        local = None
    if local is None:
        return False
    for name in ('is_shooting', 'is_reloading', 'is_reload', 'reloading', 'IsReloading'):
        try:
            if getattr(local, name, False):
                return False
        except Exception:
            pass
    try:
        weapon = local.GetCurWeapon()
        equip_id = _safe_int(getattr(weapon, 'equip_id', 0)
                             or getattr(weapon, 'weapon_id', 0), 0)
        forced = _get_forced_weapon_skin(equip_id)
        if not equip_id or not forced:
            return False
        applied = False
        for case in _current_weapon_cases(local):
            # r70-fix: an in-match case is built WITHOUT part_slots, so the
            # native optic channel raised AttributeError/KeyError(3) and the
            # scope silently stayed at the default.  Register the recorded
            # optic as the slot value first; that is what lets the restore
            # reach the mesh.
            try:
                _seed = globals().get('_v218ss_ensure_slot')
                _ptype_fn = globals().get('_v218so_optic_type')
                _gun_for = globals().get('_v2190_gun_for')
                _optics = globals().get('_V2190_GUN_OPTICS')
                if (callable(_seed) and callable(_ptype_fn)
                        and callable(_gun_for) and isinstance(_optics, dict)):
                    _ptype = _ptype_fn()
                    _rec = _optics.get(_gun_for(equip_id)) if _ptype else None
                    if _rec and _rec.get('part_id'):
                        _seed(case, _ptype, _rec['part_id'])
            except Exception:
                pass
            applied = _v218scope_after_skin(case, equip_id, forced, reason) or applied
        return applied
    except Exception as exc:
        _v218scope_log(('tick-error', repr(exc)), 'tick guarded error=%r' % (exc,), 1)
        return False

def _v218scope_install_case_hooks():
    """Observe the real native rebuild used by Modify/loadout; never replace parts."""
    found = []
    try:
        module = sys.modules.get('gclient.gameplay.logic_base.equips.weapon_case')
        if module is None:
            return found
        for cls_name in ('WeaponCase', 'WeaponCaseBase'):
            cls = getattr(module, cls_name, None)
            if not isinstance(cls, type):
                continue
            previous = cls.__dict__.get('InitWeapon')
            if not callable(previous):
                continue
            if getattr(previous, '_treacky_scopesync', False):
                found.append('%s.%s' % (cls_name, 'InitWeapon'))
                continue

            def _make(prev, label):
                def wrapper(self, *args, **kwargs):
                    # LEVI rev 23 (vc253): born-clean retry on a missing
                    # part model - see the assembler notes (6e).
                    try:
                        result = prev(self, *args, **kwargs)
                    except Exception as _v2137m_iw_exc:
                        _v2137m_ok = False
                        try:
                            if sync_attrs.get('bSkinHack', False):
                                _v2137m_saved = {}
                                for _f in ('skin_id', 'skin_item_id',
                                           'guise_id', 'guise_item_id'):
                                    _v = getattr(self, _f, None)
                                    if isinstance(_v, int) and _v:
                                        _v2137m_saved[_f] = _v
                                        try:
                                            setattr(self, _f, 0)
                                        except Exception:
                                            _v2137m_saved.pop(_f)
                                if _v2137m_saved:
                                    try:
                                        result = prev(self, *args, **kwargs)
                                        _v2137m_ok = True
                                    except Exception:
                                        pass
                                    finally:
                                        for _f, _v in _v2137m_saved.items():
                                            try:
                                                setattr(self, _f, _v)
                                            except Exception:
                                                pass
                                    if _v2137m_ok:
                                        _v218scope_log(
                                            ('initweapon-clean-retry',
                                             repr(_v2137m_iw_exc)[:60]),
                                            'InitWeapon raised (%r); '
                                            'born-clean retry ok - skin '
                                            'rides the case apply'
                                            % (_v2137m_iw_exc,), 1)
                        except Exception:
                            pass
                        if not _v2137m_ok:
                            raise
                    try:
                        if sync_attrs.get('bSkinHack', False):
                            _lc = globals().get('_v2199_is_local_case')
                            if not callable(_lc) or _lc(self):
                                equip_id = _weapon_case_wid(self)
                                forced = _get_forced_weapon_skin(equip_id)
                                if equip_id and forced:
                                    _game_post('weapon-scopesync', _v218scope_after_skin,
                                               self, equip_id, forced, 'Modify/loadout InitWeapon')
                    except Exception as exc:
                        _v218scope_log(('native-hook', label, repr(exc)),
                                       'native rebuild observer error=%r' % (exc,), 1)
                    return result
                wrapper._treacky_scopesync = True
                return wrapper

            try:
                setattr(cls, 'InitWeapon', _make(previous, '%s.InitWeapon' % cls_name))
                found.append('%s.InitWeapon' % cls_name)
            except Exception:
                pass
        # rev 29 (vc259): DoRefreshOpticMaterial is Timer-scheduled by the
        # game; on a detached/rebuilding case it dies on "'NoneType'
        # object has no attribute 'weapon_case'" (weapon_case.py:2895,
        # 2x uncaught in debug-14, right after the melee same-case refresh
        # + gun switch).  Absorb the detached-case raise, log once per
        # case; while the case is alive the method is untouched.
        for cls_name in ('WeaponCase', 'WeaponCaseBase'):
            cls = getattr(module, cls_name, None)
            if not isinstance(cls, type):
                continue
            optic_prev = cls.__dict__.get('DoRefreshOpticMaterial')
            if not callable(optic_prev):
                continue
            if getattr(optic_prev, '_treacky_scopesync_optic', False):
                found.append('%s.DoRefreshOpticMaterial' % cls_name)
                continue

            def _make_optic(prev, label):
                def optic_wrapper(self, *args, **kwargs):
                    try:
                        return prev(self, *args, **kwargs)
                    except Exception as exc:
                        try:
                            _v218scope_log(
                                ('optic-material-guard', id(self),
                                 repr(exc)),
                                'DoRefreshOpticMaterial absorbed %r '
                                '(case detached/rebuilding; Timer fired '
                                'after detach)' % (exc,), 1)
                            if len(_V33_OPTIC_MAT_PENDING) < 64:
                                _V33_OPTIC_MAT_PENDING[id(self)] = time.time()
                        except Exception:
                            pass
                        return None
                optic_wrapper._treacky_scopesync_optic = True
                optic_wrapper.__wrapped__ = prev
                return optic_wrapper

            try:
                setattr(cls, 'DoRefreshOpticMaterial',
                        _make_optic(optic_prev,
                                    '%s.DoRefreshOpticMaterial' % cls_name))
                found.append('%s.DoRefreshOpticMaterial' % cls_name)
            except Exception:
                pass
        # rev 30 (vc260): the game's own UpdatePartSlots(part_type, 0) is
        # the optic-removal shape.  Clearing the per-gun record means a
        # deliberate removal is never fought by the lost-part restore.
        for cls_name in ('WeaponCase', 'WeaponCaseBase'):
            cls = getattr(module, cls_name, None)
            if not isinstance(cls, type):
                continue
            slots_prev = cls.__dict__.get('UpdatePartSlots')
            if not callable(slots_prev):
                continue
            if getattr(slots_prev, '_treacky_scopesync_slots', False):
                found.append('%s.UpdatePartSlots' % cls_name)
                continue

            def _make_slots(prev, label):
                def slots_wrapper(self, *args, **kwargs):
                    result = prev(self, *args, **kwargs)
                    try:
                        _a = tuple(args) + tuple(kwargs.get(n) for n in
                                                ('part_type', 'part_id')
                                                if n in kwargs)
                        _ptype = _v109_int(
                            _a[0] if _a else 0, 0) or _v218so_optic_type()
                        _pid = _v109_int(
                            _a[1] if len(_a) > 1 else 0, 0)
                        if _ptype and not _pid:
                            _wid = _weapon_case_wid(self)
                            _gun_for = globals().get('_v2190_gun_for')
                            _optics = globals().get('_V2190_GUN_OPTICS')
                            _gun = (_gun_for(_wid)
                                    if callable(_gun_for) and _wid else 0)
                            if (_gun and isinstance(_optics, dict)
                                    and _gun in _optics):
                                _optics.pop(_gun, None)
                                _v218scope_log(
                                    ('optic-removed', _wid, _gun),
                                    'optic slot cleared by the game '
                                    'equip=%s gun=%d; per-gun record '
                                    'dropped (removal respected)'
                                    % (_wid, _gun), 1)
                    except Exception:
                        pass
                    return result
                slots_wrapper._treacky_scopesync_slots = True
                slots_wrapper.__wrapped__ = prev
                return slots_wrapper

            try:
                setattr(cls, 'UpdatePartSlots',
                        _make_slots(slots_prev,
                                    '%s.UpdatePartSlots' % cls_name))
                found.append('%s.UpdatePartSlots' % cls_name)
            except Exception:
                pass
    except Exception as exc:
        _v218scope_log(('hook-install', repr(exc)), 'hook install error=%r' % (exc,), 1)
    if found:
        _v218scope_hooked[0] = True
        _v218scope_log(('hooked', tuple(found)), 'Modify/loadout observers=%r' % (found,), 1)
    return found

# Scope-specific application, case hooks and pump are deliberately not installed.
# Keep shared helpers available to the remaining skin pipeline.

# v10.9: NATIVE COSMETIC VAULT UNLOCK
# Real lobby rows -> gshare.ihall_item.CreateHallItems -> local IHallItems.
# No always-true predicates, duck-typed items, RPC calls, or catalog scans on
# the game thread.  Native ownership/list/GUID/equip methods keep their exact
# arguments and return contracts; genuine native IHallItem objects are inserted
# into the local warehouse.  Queued rows keep the game's original answer until
# the native object exists, so HasItem/GetItem can never disagree.  Large lists
# are batched through the game's own Timer to avoid a long single-frame pass.
_COSMETIC_UNLOCK_BUILD = 'NEXORA-UNLOCK-ALL-NATIVE-12'
# Verbose bytecode tracing answered the v10.9.4 early-return question and is
# disabled for this repair candidate; bounded equip/result diagnostics remain.
_V109_EMOTE_VERBOSE_TRACE = False
# Keep the legacy isolation flag TRUE: it permanently suppresses the retired
# broad bUnlockAll/HasItem predicates below.  The controlled Unlock.cpp port
# instead exposes every native cosmetic category through real IHallItem rows.
_V109_EMOTE_ONLY = True
# v10.12.2 unlock-trim: the four surviving sections.  Anything else is not a
# native category any more, so no classification path can turn it on.
_V109_NATIVE_CATEGORIES = frozenset((
    'playpal', 'striker', 'emote', 'profile',
    # v2.100 port: melee is back as a scoped, independently toggled
    # category.  weapon / vehicle / other stay retired.
    'melee',
))
# Only RPCs with a scoped local equip/readback contract are active.  An
# injected GUID/item is never sent to a server equip RPC; unmapped shapes fail
# closed and genuine rows always retain the original server path.
_V109_ACTIVE_LOCAL_RPCS = frozenset((
    # v2.100 port: ApplyMelee returns to the scoped local contract.
    # ArmGunSkin / ArmGunGuise stay retired with the weapon unlock section.
    'ApplyMelee', 'ArmHeroEmo', 'ApplyPanpan', 'PanpanHallPlaying',
    'ArmHeroSkin', 'ArmLowLevelSkin', 'ArmSkinExecuteItem',
    'ArmDisplayItem', 'ArmHeroTransform', 'SetHeroSkinEffectShow',
    'SetHeroSkinSlideEffectVisibility',
    # v10.12.1: these consumers already have scoped native field/readback
    # contracts below.  Keeping them in the broader dormant set only discarded
    # the user's click (notably aircraft/parachute/skydive and vehicles).
    'ArmVehicleSkin', 'ArmSkyBox', 'ArmBombSkin', 'ArmMedicineSkin',
    'ApplyDeathBoxSkin', 'SetAircraftSkin', 'SetParachuteSkin',
    'SetSkydiveSkin', 'ApplyTrailingSkin', 'SetAirDropItem',
    'SetVoicePackage', 'ArmBanner', 'ArmHallBackground', 'ArmHallMusic',
    'SetNameFrame', 'ChangeHeadFrame', 'ChangeCardBackground',
    'ChangeHomepageBackground', 'UseChatBubbles',
))
# No master unlock key: the broad bUnlockAll switch stays retired.  The key
# map is the whole gate.  v2.100 port adds ONLY the scoped melee key; weapons,
# vehicles and "other" still answer False no matter what a stale config
# carries.  PlayPal, emotes, Striker, profile+hall and melee are the enabled
# set, each with its own independent toggle.
_V109_MASTER_KEY = ''
_V109_CATEGORY_KEYS = (
    ('playpal', 'bCosmeticUnlockPlayPal'),
    ('striker', 'bCosmeticUnlockStriker'),
    # v2.100 port: ONLY melee is re-enabled.  The broad master stays retired
    # and weapon / vehicle / other unlock categories are still absent.
    ('melee', 'bUnlockMelee'),
    # rev 25 (vc255, re-keyed rev 27): THE 2.130 PORT - the emote vault
    # category rides bUnlockEmotes (menu default ON, the checkbox pair's
    # ownership key). Log 12: the user's device config carried a STALE
    # bEmoteHack=false from a long-gone toggle, the category sat off and
    # "Emote Unlocker doesn't work". bUnlockEmotes + the legacy-active OR
    # below + the one-time menu migration make a single stale false
    # harmless; unticking the checkbox (both keys false) still turns it
    # fully off.
    ('emote', 'bUnlockEmotes'),
    ('profile', 'bCosmeticUnlockProfile'),
)
_V109_CATEGORY_KEY_MAP = dict(_V109_CATEGORY_KEYS)
_V109_SUBTYPE_CATEGORIES = {
    # Weapon cosmetics. GunPart/OriginGun are gameplay/base items, not skins.
    'GunSkin': 'weapon',
    'GunOpticReticle': 'weapon',
    'GunDiyAnim': 'weapon',
    'Heirloom': 'weapon',             # melee rows are classified first
    # Striker skins, introductions, transformations and executions.
    'Execute': 'striker',
    'AppearanceAni': 'striker',
    'SkinTransformAni': 'striker',
    'Emote': 'emote',
    # Vehicles and sky cosmetics.
    'AircraftSkin': 'vehicle',
    'AllTerrainCar': 'vehicle',
    'Helicopter': 'vehicle',
    'LightTruck': 'vehicle',
    'Motorbike': 'vehicle',
    'NormalCar': 'vehicle',
    'OffRoadCar': 'vehicle',
    'ParachuteSkin': 'vehicle',
    'SkydiveSkin': 'vehicle',
    'AirDrop': 'vehicle',
    # Character, profile and hall cosmetics.
    'Banner': 'profile',
    'Body': 'profile',
    'CardBackground': 'profile',
    'ChatBubbles': 'profile',
    'Hair': 'profile',
    'HallBackground': 'profile',
    'Head': 'profile',
    'HeadFrame': 'profile',
    'HeroAchievementBg': 'profile',
    'HomepageBackground': 'profile',
    'Mask': 'profile',
    'Mustache': 'profile',
    'NameFrame': 'profile',
    'Ornament': 'profile',
    'ProfilePhoto': 'profile',
    'SkyBox': 'profile',
    'Sticker': 'profile',
    'Suit': 'profile',                # hero_skin_id/Striker rows win first
    'UP': 'profile',
    # Remaining cosmetic families.
    'BombSkin': 'other',
    'DeathBox': 'other',
    'MedicineSkin': 'other',
    'Music': 'other',
    'PanPan': 'playpal',
    'Trailing': 'other',
    'VoicePackage': 'other',
    'Watch': 'other',
}
_V109_BATCH_SIZE = 16
# Startup restore can run in the same native batch that creates the hero
# detail rows, so a striker equip may legitimately arrive before
# `hero_infos[hero_id]` exists.  Retry a bounded number of times on the native
# timer instead of discarding the saved pick; nothing is written until the
# normal readback gate passes.
_V109_STRIKER_RETRY_LIMIT = 8
_V109_STRIKER_RETRY_DELAY = 1.5
_V109_BATCH_SECONDS = 0.004
_V109_TIMER_DELAY = 0.02
_V109_MAX_JOBS = 128
_V109_MAX_TRACKED = 98304   # LEVI rev 24 (vc254): the weapon catalog alone is 61,395 items; 16,384 starved every gun past the first batch
_V109_RETRY_FAILED_SECONDS = 30.0
_V109_COSMETIC_RPC_CODES = {
    'ArmGunSkin': 1, 'ArmGunGuise': 2, 'ArmVehicleSkin': 3,
    'ArmSkyBox': 4, 'ArmBombSkin': 5, 'ArmMedicineSkin': 6,
    'ApplyDeathBoxSkin': 7, 'SetAircraftSkin': 8,
    'SetParachuteSkin': 9, 'SetSkydiveSkin': 10,
    'ApplyTrailingSkin': 11, 'SetAirDropItem': 12,
    'SetVoicePackage': 13, 'ArmBanner': 14,
    'ArmHallBackground': 15, 'ArmHallMusic': 16, 'SetNameFrame': 17,
    'ChangeHeadFrame': 18, 'ChangeCardBackground': 19,
    'ChangeHomepageBackground': 20, 'UseChatBubbles': 21,
    'ArmHeroSkin': 22, 'ArmLowLevelSkin': 23,
    'ArmSkinExecuteItem': 24, 'ArmDisplayItem': 25,
    'ArmHeroTransform': 26,
}
_V109_STRIKER_PERSIST_RPCS = frozenset((
    'ArmHeroSkin', 'ArmLowLevelSkin', 'ArmSkinExecuteItem',
    'ArmDisplayItem', 'ArmHeroTransform',
))
_V109_COSMETIC_CODE_RPCS = {
    code: rpc for rpc, code in _V109_COSMETIC_RPC_CODES.items()}
_V109_COSMETIC_SAVED = {}
_V109_LOCAL_RPCS = frozenset((
    # v10.12.2 unlock-trim: ApplyMelee / ArmGunSkin / ArmGunGuise removed.
    'ArmVehicleSkin',
    'ArmHeroSkin', 'ArmLowLevelSkin', 'ArmSkinExecuteItem',
    'ArmDisplayItem', 'ArmHeroTransform', 'SetHeroSkinEffectShow',
    'SetHeroSkinSlideEffectVisibility',
    'ArmHeroEmo', 'ArmSkyBox', 'ApplyPanpan', 'ArmBombSkin',
    'ArmMedicineSkin', 'ApplyDeathBoxSkin', 'SetAircraftSkin',
    'SetParachuteSkin', 'SetSkydiveSkin', 'ApplyTrailingSkin',
    'SetAirDropItem', 'SetVoicePackage', 'ArmBanner', 'ArmHallBackground',
    'ArmHallMusic', 'SetNameFrame', 'ChangeHeadFrame',
    'ChangeCardBackground', 'ChangeHomepageBackground', 'UseChatBubbles',
))

_v109_log_seen = {}
# Melee lifecycle evidence has its own bounded budget.  The general 220-key
# cap otherwise fills during saved cosmetic restoration and hides the later
# lobby -> match native melee result, making a running retry look absent.
_V109_MELEE_LOG_SEEN = {}
_V109_MELEE_LOG_COUNT = [0]
_V109_MELEE_LOG_LIMIT = 768
_V109_MELEE_LOG_CAP_REPORTED = [False]
_v109_subtype_cache = {'enum': None, 'map': {}, 'retry': 0.0}
_v109_main_cache = {'enum': None, 'values': set()}
_v109_install_seen = set()
_v109_install_retry = [0.0]
_v109_state = {'wid': 0, 'token': 0}
_v109_menu_status = {'sig': None}
_v109_emote_probe_state = {'rpc': 0, 'ui': 0}
# Reference-derived readback fallback; only successful injected equips enter.
_V109_EMOTE_SAVED = {}
_V109_MELEE_SAVED = {}
_V109_PANPAN_SAVED = {}
# Transient hall-wheel playback only; never persisted as an equipment pick.
_V109_PANPAN_PLAYING = {}
# One latest click may wait for authentic PlayPal DLC.  Weak ownership,
# cancellation and a hard timeout prevent a delayed click becoming stale.
_V109_PANPAN_PLAY_PENDING = {}
_V109_PANPAN_PLAY_TICK = [0.0]
_V109_PANPAN_PLAY_PENDING_SECONDS = 120.0
# One official ArmLowLevelSkin -> ArmHeroSkin sequence, keyed by owner+owned
# item. Values hold only a weak owner reference and the selected appearance.
_V109_STRIKER_PENDING = {}
# Bounded post-download Home refresh. Entries hold only weak avatar references
# and the still-current injected selection; authentic DLC gates stay decisive.
_V109_STRIKER_MODEL_PENDING = {}
_V109_STRIKER_MODEL_TICK = [0.0]
_V109_STRIKER_MODEL_PENDING_SECONDS = 120.0
# Latest-wins native combat reconciliation after a real post-native hero/suit
# transition. Weak owner references and generations prevent stale completions.
_V109_STRIKER_COMBAT_PENDING = {}
_V109_STRIKER_COMBAT_GENERATION = [0]
# v10.10.2: official PlayerAvatarMember.ApplyMelee is an RPC-only forwarder.
# Preserve verified readback, but do not mistake its None/no-readback result
# for explicit rejection. PlayerAvatar.CallServer remains a separate object.
# Capture the real member through loaded ownership/receiver methods; never
# scan gc or invent a component attribute.
_V109_MELEE_RECEIVER = {'ref': None, 'warehouse': None}
_v109_restore_state = {'at': 0.0, 'key': None, 'done': False, 'attempts': 0}

def _v109_melee_log_key(key):
    """Route only high-signal native melee events to the separate budget."""
    try:
        head = key[0] if isinstance(key, tuple) and key else key
        if not isinstance(head, str):
            return False
        return head.startswith(('visual-', 'melee-', 'native-melee-')) or \
            head in ('kill-record-lobby-item', 'kill-avatar-native',
                     'kill-avatar-error')
    except Exception:
        return False

def _v109_log(key, message, limit=2):
    try:
        if _v109_melee_log_key(key):
            count = _V109_MELEE_LOG_SEEN.get(key, 0)
            if count >= limit:
                return
            if _V109_MELEE_LOG_COUNT[0] >= _V109_MELEE_LOG_LIMIT:
                if not _V109_MELEE_LOG_CAP_REPORTED[0]:
                    _V109_MELEE_LOG_CAP_REPORTED[0] = True
                    _plog('[CUNLOCK] native melee diagnostic budget exhausted; '
                          'further per-key outcomes suppressed')
                return
            _V109_MELEE_LOG_SEEN[key] = count + 1
            _V109_MELEE_LOG_COUNT[0] += 1
        else:
            count = _v109_log_seen.get(key, 0)
            if count >= limit:
                return
            if len(_v109_log_seen) >= 512 and key not in _v109_log_seen:
                return
            _v109_log_seen[key] = count + 1
        _plog('[CUNLOCK] %s' % message)
    except Exception:
        pass

def _v109_int(value, default=0):
    try:
        if isinstance(value, bool):
            return default
        return int(value)
    except Exception:
        try:
            return int(value.value)
        except Exception:
            return default

def _v109_signature():
    # Include every controlled category so each OFF edge performs its own
    # native cleanup.  This is independent of the retired broad bUnlockAll.
    return tuple([bool(sync_attrs.get(_V109_MASTER_KEY, False))] +
                 [bool(sync_attrs.get(key, False))
                  for _category, key in _V109_CATEGORY_KEYS])

def _v109_category_enabled(category):
    try:
        if category not in _V109_NATIVE_CATEGORIES:
            return False
        if sync_attrs.get(_V109_MASTER_KEY, False):
            return True
        key = _V109_CATEGORY_KEY_MAP.get(category)
        return bool(key and sync_attrs.get(key, False))
    except Exception:
        return False

def _v109_any_enabled():
    try:
        if sync_attrs.get(_V109_MASTER_KEY, False):
            return True
        return any(sync_attrs.get(key, False)
                   for _category, key in _V109_CATEGORY_KEYS)
    except Exception:
        return False

def _v109_report_config():
    """Bounded menu-to-payload edge diagnostic; no work on unchanged ticks."""
    try:
        signature = _v109_signature()
        if _v109_menu_status.get('sig') == signature:
            return False
        _v109_menu_status['sig'] = signature
        selected = [category for category, key in _V109_CATEGORY_KEYS
                    if sync_attrs.get(key, False)]
        message = 'menu config master=%s categories=%s' % (
            bool(signature[0]), ','.join(selected) or 'none')
        _v109_log(('menu-config', signature), message, 1)
        return True
    except Exception:
        return False

def _v109_row(item_id):
    """Only the authoritative lobby_item_data row is eligible."""
    item_id = _v109_int(item_id, 0)
    if not item_id:
        return None
    try:
        module = sys.modules.get('gclient.data.lobby_item_data')
        data = getattr(module, 'data', None) if module is not None else None
        if data is None:
            return None
        row = data.get(item_id)
        if row is None:
            row = data.get(str(item_id))
        return row
    except Exception:
        return None

def _v109_field(row, key, default=None):
    try:
        helper = globals().get('_v842_field')
        if callable(helper):
            return helper(row, key, default)
    except Exception:
        pass
    try:
        if isinstance(row, dict):
            return row.get(key, default)
        getter = getattr(row, 'get', None)
        if callable(getter):
            value = getter(key, default)
            if value is not None:
                return value
        value = getattr(row, key, default)
        return value() if callable(value) else value
    except Exception:
        return default

def _v109_enum():
    for module_name in ('gshare.consts', 'gshare.ihall_item'):
        try:
            module = sys.modules.get(module_name)
            consts = (getattr(module, 'consts', None)
                      if module_name.endswith('ihall_item') else module)
            enum = getattr(consts, 'ItemSubType', None)
            if enum is not None:
                return enum
        except Exception:
            continue
    return None

def _v109_subtype_name(sub_type):
    """Resolve the game's enum values once; never infer from display names."""
    sub_type = _v109_int(sub_type, 0)
    if not sub_type:
        return None
    now = time.time()
    enum = _v109_enum()
    cache = _v109_subtype_cache
    if enum is None:
        if now >= cache.get('retry', 0.0):
            cache['retry'] = now + 5.0
            cache['map'] = {}
        return None
    if cache.get('enum') is not enum:
        mapping = {}
        try:
            name_to_values = getattr(enum, 'name_to_values', {}) or {}
        except Exception:
            name_to_values = {}
        for name in _V109_SUBTYPE_CATEGORIES:
            value = None
            try:
                value = name_to_values.get(name)
            except Exception:
                pass
            if value is None:
                try:
                    value = getattr(enum, name, None)
                except Exception:
                    value = None
            number = _v109_int(value, 0)
            if number:
                mapping[number] = name
        cache['enum'] = enum
        cache['map'] = mapping
        cache['retry'] = 0.0
        _v109_log(('enum', len(mapping)),
                  'native ItemSubType map resolved=%d' % len(mapping), 1)
    return cache.get('map', {}).get(sub_type)

def _v109_main_supported(sub_type):
    """Exclude WarehouseItemType.Item/NoShow and other generic huge indexes."""
    sub_type = _v109_int(sub_type, 0)
    if not sub_type:
        return False
    consts = sys.modules.get('gshare.consts')
    enum = getattr(consts, 'WarehouseItemType', None) if consts else None
    if enum is None:
        try:
            module = sys.modules.get('gshare.ihall_item')
            consts = getattr(module, 'consts', None) if module else None
            enum = getattr(consts, 'WarehouseItemType', None) if consts else None
        except Exception:
            enum = None
    if enum is None:
        return False
    cache = _v109_main_cache
    if cache.get('enum') is not enum:
        allowed = set()
        names = ('GunSkin', 'GunGuise', 'MeleeWeapon', 'Vehicle',
                 'Clothes', 'Collection', 'Panpan', 'Heirloom')
        try:
            name_to_values = getattr(enum, 'name_to_values', {}) or {}
        except Exception:
            name_to_values = {}
        for name in names:
            value = name_to_values.get(name)
            if value is None:
                value = getattr(enum, name, None)
            number = _v109_int(value, 0)
            if number:
                allowed.add(number)
        cache['enum'] = enum
        cache['values'] = allowed
    return sub_type in cache.get('values', set())

def _v109_main_name(sub_type):
    """Resolve WarehouseItemType names from the native enum, never guesses."""
    sub_type = _v109_int(sub_type, 0)
    if not sub_type:
        return None
    consts = sys.modules.get('gshare.consts')
    enum = getattr(consts, 'WarehouseItemType', None) if consts else None
    if enum is None:
        try:
            module = sys.modules.get('gshare.ihall_item')
            consts = getattr(module, 'consts', None) if module else None
            enum = getattr(consts, 'WarehouseItemType', None) if consts else None
        except Exception:
            enum = None
    if enum is None:
        return None
    cache = _v109_main_cache
    if cache.get('enum') is not enum or 'names' not in cache:
        names = {}
        values = set()
        try:
            name_to_values = getattr(enum, 'name_to_values', {}) or {}
        except Exception:
            name_to_values = {}
        for name, value in name_to_values.items():
            number = _v109_int(value, 0)
            if number:
                names[number] = name
        for name in ('GunSkin', 'GunGuise', 'MeleeWeapon', 'Vehicle',
                     'Clothes', 'Collection', 'Panpan', 'Heirloom'):
            value = name_to_values.get(name)
            if value is None:
                value = getattr(enum, name, None)
            number = _v109_int(value, 0)
            if number:
                names.setdefault(number, name)
                values.add(number)
        cache['enum'] = enum
        cache['names'] = names
        cache['values'] = values
    return cache.get('names', {}).get(sub_type)

def _v109_melee_equip(row):
    """Return an authenticated melee equip id, or zero for other rows.

    Prefer the official lobby/template/melee-data chain.  The established
    positive melee catalog then covers authentic base/merged rows whose UI
    subtype is not MeleeWeapon.  Catalog membership alone never admits a row:
    it must also resolve to a non-gun equip.  Spear/gun-only compatibility
    fields remain rejected.
    """
    try:
        item_id = _v109_int(
            _v109_field(row, 'id', 0) or _v109_field(row, 'item_id', 0), 0)
        sub_type = _v109_int(_v109_field(row, 'sub_type', 0), 0)
        main_name = _v109_main_name(sub_type)
        detail_name = _v109_subtype_name(sub_type)
        catalog = None
        cataloged = False
        catalog_fn = globals().get('_v841m2_catalog')
        if item_id and callable(catalog_fn):
            try:
                catalog = catalog_fn()
                cataloged = item_id in (catalog.get('items') or set())
            except Exception:
                catalog = None
                cataloged = False
        if (main_name != 'MeleeWeapon' and detail_name != 'Heirloom'
                and not cataloged):
            return 0
        gun_equips = globals().get('WEP_GUN_IDS') or {}
        templates = [_v109_int(_v109_field(row, 'guise', 0), 0)]
        if cataloged:
            templates.append(_v109_int(
                (catalog.get('item_to_template') or {}).get(item_id), 0))
        skin_module = sys.modules.get('gclient.data.gun_skin_template_data')
        skin_data = getattr(skin_module, 'data', None) if skin_module else None
        melee_module = sys.modules.get('gclient.data.melee_weapon_data')
        melee_data = getattr(melee_module, 'data', None) if melee_module else None
        for template_id in templates:
            if not template_id:
                continue
            template = _v109_field(skin_data, template_id, None)
            if template is None:
                continue
            melee_id = _v109_int(_v109_field(template, 'melee_weapon_id', 0), 0)
            if not melee_id:
                continue
            melee = _v109_field(melee_data, melee_id, None)
            if melee is None:
                continue
            equip_id = _v109_int(
                _v109_field(melee, 'replace_equip_id', 0), 0) or \
                _v109_int(_v109_field(melee, 'equip_id', 0), 0)
            if equip_id and equip_id not in gun_equips:
                return equip_id
        if cataloged:
            for equip_id, item_ids in (catalog.get('by_equip') or {}).items():
                equip_id = _v109_int(equip_id, 0)
                if (equip_id and equip_id not in gun_equips
                        and item_id in (item_ids or set())):
                    return equip_id
    except Exception:
        pass
    return 0

def _v109_melee_create_id(value):
    """Resolve only authentic melee picker inputs for EquipCaseFactory.Create.

    Adapted from the v8.70 reference's create normalization, but scoped by
    the real lobby/template/melee rows.  Guns, unknown objects and existing
    equip ids retain their original input; no ownership or catalog is changed.
    """
    try:
        melee_ids = globals().get('WEP_MELEE_IDS') or {}
        if isinstance(value, (int, float, str)) and not isinstance(value, bool):
            item_id = _v109_int(value, 0)
            if item_id and item_id not in melee_ids:
                equip_id = _v109_melee_equip(_v109_row(item_id))
                if equip_id:
                    return equip_id
            return value
        for field in ('equip_id', 'weapon_id', 'item_id', 'itemId',
                      'itemid', 'id', 'guid'):
            candidate = _v109_int(_v109_field(value, field, 0), 0)
            if not candidate:
                continue
            if candidate in melee_ids:
                return candidate
            equip_id = _v109_melee_equip(_v109_row(candidate))
            if equip_id:
                return equip_id
    except Exception:
        pass
    return value

def _v109_is_melee(item_id, row):
    """Only an authentic row with a resolvable native melee equip is melee."""
    if not _v109_int(item_id, 0) or row is None:
        return False
    return bool(_v109_melee_equip(row))

def _v109_category(item_id, row=None):
    item_id = _v109_int(item_id, 0)
    if not item_id:
        return None
    row = _v109_row(item_id) if row is None else row
    if row is None:
        return None
    try:
        sub_type = _v109_int(_v109_field(row, 'sub_type', 0), 0)
        main_name = _v109_main_name(sub_type)
        if main_name == 'MeleeWeapon':
            return 'melee' if _v109_is_melee(item_id, row) else None
        if _v109_is_melee(item_id, row):
            return 'melee'
        if main_name in ('GunSkin', 'GunGuise'):
            return 'weapon'
        if main_name == 'Vehicle':
            return 'vehicle'
        short_desc = _v109_field(row, 'short_desc', None)
        hero_skin_id = _v109_field(row, 'hero_skin_id', None)
        name = _v109_subtype_name(sub_type)
        # Explicit animation/emote types win even when a row also carries a
        # forced hero_skin_id for its preview/model contract.
        if name in ('Emote', 'Execute', 'AppearanceAni', 'SkinTransformAni'):
            return _V109_SUBTYPE_CATEGORIES.get(name)
        if sub_type == 300 or short_desc == 'Striker':
            return 'striker'
        if hero_skin_id is not None and name in (None, 'Suit', 'Body'):
            return 'striker'
        if name is not None:
            return _V109_SUBTYPE_CATEGORIES.get(name)
        # Existing authentic catalogs are a narrow fallback while the enum is
        # still loading.  Unknown gun/profile rows remain fail-closed.
        if item_id in (globals().get('EMOTE_INFO') or {}):
            return 'emote'
    except Exception:
        pass
    return None

def _v109_new_state(warehouse, token):
    try:
        reference = weakref.ref(warehouse)
    except Exception:
        reference = None
    return {
        'wid': id(warehouse), 'token': token, 'ref': reference,
        'warehouse': None, 'sig': None, 'injected': {}, 'by_item': {},
        'jobs': [], 'pending': set(), 'failed': {}, 'owned': set(),
        'owned_at': 0.0, 'completed': {}, 'equip_restore': {},
        'timer': False, 'busy': False, 'job_serial': 0,
    }

def _v109_get_state(warehouse):
    global _v109_state
    state = _v109_state
    same = state.get('wid') == id(warehouse)
    if same and state.get('ref') is not None:
        try:
            same = state['ref']() is warehouse
        except Exception:
            same = False
    if not same:
        state = _v109_new_state(warehouse, _v109_int(
            state.get('token'), 0) + 1)
        _v109_state = state
        _V109_STRIKER_PENDING.clear()
    return state

def _v109_state_warehouse(state):
    warehouse = state.get('warehouse')
    if warehouse is not None:
        return warehouse
    try:
        reference = state.get('ref')
        return reference() if reference is not None else None
    except Exception:
        return None

def _v109_native_item_ids(warehouse):
    try:
        mapping = getattr(warehouse, 'item_id_dict', None) or {}
        return set(_v109_int(key, 0) for key in mapping.keys())
    except Exception:
        return set()

def _v109_invalidate_item_index(warehouse):
    """Invalidate the official client's cached item_id -> GUID index.

    Client IHallItems uses a lazy ``item_id_dict`` property backed by
    ``_item_id_dict``.  Python-side insertion/removal must not leave ownership,
    Vault lists and GUID resolvers reading a pre-insertion cached index.
    """
    try:
        setattr(warehouse, '_item_id_dict', None)
        return True
    except Exception:
        return False

def _v109_item_index_has(warehouse, item_id, guid):
    _v109_invalidate_item_index(warehouse)
    try:
        mapping = getattr(warehouse, 'item_id_dict', None) or {}
        values = mapping.get(item_id)
        if values is None:
            values = mapping.get(str(item_id))
        return bool(values and guid in values)
    except Exception:
        return False

_V109_MISSING = object()
# Internal sentinel only: official ArmLowLevelSkin zero removes one mapping
# key. It is never sent to the game or confused with an item ID.
_V109_DELETE = object()

def _v109_path_get(owner, kind, key):
    try:
        if kind == 'attr':
            return True, getattr(owner, key)
        if kind == 'map':
            map_name, map_key = key
            mapping = getattr(owner, map_name)
            value = mapping.get(map_key, _V109_MISSING)
            return True, value
        if kind == 'hero_info':
            map_name, map_key, field = key
            info = getattr(owner, map_name).get(map_key)
            if info is None:
                return False, None
            try:
                value = info[field]
            except Exception:
                value = getattr(info, field)
            return True, value
        if kind == 'obj':
            map_name, map_key, field = key
            mapping = getattr(owner, map_name)
            obj = mapping.get(map_key)
            if obj is None:
                return False, None
            return True, getattr(obj, field)
        if kind == 'hero_map':
            heroes_name, hero_id, map_name, map_key = key
            info = getattr(owner, heroes_name).get(hero_id)
            if info is None:
                return False, None
            mapping = getattr(info, map_name)
            return True, mapping.get(map_key, _V109_MISSING)
        if kind == 'nested':
            map_name, map_key, slot = key
            nested = getattr(owner, map_name).get(map_key)
            if isinstance(nested, list):
                if not 0 <= slot < len(nested):
                    return False, None
                return True, nested[slot]
            value = nested.get(slot, _V109_MISSING)
            return True, value
    except Exception:
        return False, None
    return False, None

def _v109_path_set(owner, kind, key, value):
    try:
        if kind == 'attr':
            setattr(owner, key, value)
        elif kind == 'map':
            map_name, map_key = key
            getattr(owner, map_name)[map_key] = value
        elif kind == 'hero_info':
            map_name, map_key, field = key
            info = getattr(owner, map_name).get(map_key)
            if info is None:
                return False
            try:
                # Official CHeroInfo is an item container. This channel runs
                # its native on_setattr broadcast; a bare Python attribute
                # write can change a readback attr without notifying UI/model
                # subscribers (observed in the v10.11.3 device log).
                info[field] = value
            except Exception as exc:
                setattr(info, field, value)
                _v109_log(('striker-hero-info-attr-fallback', map_key, field, value),
                          'Striker CHeroInfo item write fallback hero=%d field=%s value=%s error=%r'
                          % (map_key, field, value, exc), 2)
            else:
                _v109_log(('striker-hero-info-item-write', map_key, field, value),
                          'Striker CHeroInfo official item write hero=%d field=%s value=%s'
                          % (map_key, field, value), 4)
        elif kind == 'obj':
            map_name, map_key, field = key
            obj = getattr(owner, map_name).get(map_key)
            if obj is None:
                return False
            setattr(obj, field, value)
        elif kind == 'hero_map':
            heroes_name, hero_id, map_name, map_key = key
            info = getattr(owner, heroes_name).get(hero_id)
            if info is None:
                return False
            getattr(info, map_name)[map_key] = value
        elif kind == 'nested':
            map_name, map_key, slot = key
            nested = getattr(owner, map_name).get(map_key)
            if isinstance(nested, list):
                if not 0 <= slot < len(nested):
                    return False
                nested[slot] = value
            else:
                nested[slot] = value
        else:
            return False
        return True
    except Exception:
        return False

def _v109_path_delete(owner, kind, key):
    try:
        if kind == 'map':
            map_name, map_key = key
            del getattr(owner, map_name)[map_key]
        elif kind == 'nested':
            map_name, map_key, slot = key
            nested = getattr(owner, map_name).get(map_key)
            if isinstance(nested, list):
                if not 0 <= slot < len(nested):
                    return False
                nested[slot] = 0
            else:
                del nested[slot]
        else:
            # Native scalar/info fields use zero for no selection.
            return _v109_path_set(owner, kind, key, 0)
        return True
    except Exception:
        return False

def _v109_restore_record(record):
    try:
        reference = record.get('ref')
        owner = reference() if callable(reference) else None
        if owner is None:
            return False
        kind, key = record['kind'], record['key']
        ok, current = _v109_path_get(owner, kind, key)
        if not ok or current != record.get('new'):
            return False               # a later native/genuine change wins
        if record.get('old') is _V109_MISSING:
            return _v109_path_delete(owner, kind, key)
        return _v109_path_set(owner, kind, key, record.get('old'))
    except Exception:
        return False

def _v109_restore_item(state, item_id):
    records = state.get('equip_restore', {}).pop(item_id, [])
    restored = 0
    for record in reversed(records):
        restored += int(bool(_v109_restore_record(record)))
    return restored

def _v109_remember_equip(state, item_id, owner, kind, key, old, new):
    # A native member and its PlayerAvatar can expose the same field name as
    # separate objects.  Keep one genuine baseline per object+slot so melee
    # OFF restores both without removing either object's restore record.
    token = (kind, key, id(owner))
    baseline = None
    # Reuse the original genuine baseline when moving between two injected
    # cosmetics in the same slot.  Do not restore the intermediate item later.
    for old_item, records in list(state.get('equip_restore', {}).items()):
        for record in list(records):
            if record.get('token') != token:
                continue
            baseline = record
            records.remove(record)
            if not records:
                state['equip_restore'].pop(old_item, None)
            break
        if baseline is not None:
            break
    try:
        reference = weakref.ref(owner)
    except Exception:
        reference = None
    record = {
        'token': token, 'ref': reference, 'kind': kind, 'key': key,
        'old': (baseline.get('old') if baseline is not None else old),
        'new': new,
    }
    state.setdefault('equip_restore', {}).setdefault(item_id, []).append(record)
    return record

def _v109_apply_equip(item_id, owner, operations):
    state = _v109_state
    applied = []
    for kind, key, value in operations:
        ok, old = _v109_path_get(owner, kind, key)
        if not ok:
            for record in reversed(applied):
                _v109_restore_record(record)
            return False
        record = _v109_remember_equip(
            state, item_id, owner, kind, key, old, value)
        if not _v109_path_set(owner, kind, key, value):
            _v109_restore_record(record)
            for old_record in reversed(applied):
                _v109_restore_record(old_record)
            return False
        applied.append(record)
    return bool(applied)

def _v109_injected_record(value):
    state = _v109_state
    try:
        record = state.get('injected', {}).get(value)
    except Exception:
        record = None
    if record is None:
        item_id = _v109_int(value, 0)
        guid = state.get('by_item', {}).get(item_id) if item_id else None
        record = state.get('injected', {}).get(guid) if guid else None
    if not record:
        return None
    item_id, category, item = record
    if not _v109_category_enabled(category):
        return None
    return record

def _v109_persist_pick(kind, hero_id, slot, item_id):
    """Mirror one item pick into the existing config channel and local cache."""
    try:
        kind = str(kind).upper()
        hero_id = _v109_int(hero_id, 0)
        slot = _v109_int(slot, -1)
        item_id = _v109_int(item_id, 0)
        if not 0 <= item_id <= 999999999999:
            return False
        if kind == 'E':
            if not 1 <= hero_id <= 1000000 or not 0 <= slot < 64:
                return False
            key = 'iNativeEmote_%d_%d' % (hero_id, slot)
        elif kind == 'M':
            if hero_id != 0 or slot != 0:
                return False
            key = 'iNativeMelee'
        elif kind == 'P':
            if hero_id != 0 or slot != 0:
                return False
            key = 'iNativePlayPal'
        elif kind == 'G':
            # v10.13.3-r34 (debug-19): gun picks ride the same NP|
            # channel as emotes/melee.  hero_id carries the gun id; the
            # item is the WEP template id (the V2193 boot re-arm
            # validates it against the gun's own row before applying).
            if not 1 <= hero_id <= 1000000 or slot != 0:
                return False
            key = 'iGunPick_%d' % hero_id
        elif kind == 'O':
            # r75/r76: per-gun OPTIC part, as part_type * 10^10 + part_id.
            #
            # It rides kind G with a NEGATIVE gun id on purpose.  The config
            # writer is the COMPILED native receiver (SkinInfoSync.h), whose
            # NP| parser has branches for E/M/P/C/G ONLY - there is no O
            # branch, so a kind-O line left `key` empty and wrote NOTHING to
            # levi_config, which is exactly the "optic never saves" report.
            # G does `key = "iGunPick_" + std::to_string(hero)` with no range
            # check, so a negative id produces a harmless `iGunPick_-51` key
            # that nothing else reads, while our re-arm scans for it.
            if slot != 0:
                return False
            if not 1 <= abs(hero_id) <= 1000000:
                return False
            gun = abs(hero_id)
            if not 0 < item_id <= 999999999999:
                return False
            # The local mirror MUST use the same key the native receiver
            # builds, otherwise sync_attrs and the saved config disagree and
            # the boot re-arm reads a key that was never written.
            key = 'iGunPick_-%d' % gun
            hero_id = -gun
        elif kind == 'C':
            # hero_id carries the stable RPC code; slot carries the official
            # vehicle/gun/equip/skybox key (zero for a scalar selection).
            if not 1 <= hero_id <= 63 or not 0 <= slot <= 1000000:
                return False
            if hero_id not in _V109_COSMETIC_CODE_RPCS:
                return False
            key = 'iNativeCosmetic_%d_%d' % (hero_id, slot)
        else:
            return False
        hi, lo = divmod(item_id, 1000000)
        sync_attrs[key + '_hi'] = hi
        sync_attrs[key + '_lo'] = lo
        writer = globals().get('_write_udp_skin')
        if callable(writer):
            # kind O rides the native G parser with a negative id (see above)
            wire_kind = 'G' if kind == 'O' else kind
            writer('NP|%s|%d|%d|%d\n' % (wire_kind, hero_id, slot, item_id))
        return True
    except Exception:
        return False

def _v109_config_pick(key):
    try:
        hi = _v109_int(sync_attrs.get(key + '_hi', 0), 0)
        lo = _v109_int(sync_attrs.get(key + '_lo', 0), 0)
        # r76: optics are stored under a NEGATIVE hero id so the compiled
        # native receiver's G branch accepts them; the split item id keeps a
        # positive hi unless it is legitimately zero, so sign is not required.
        if hi < 0:
            hi = -hi
        if hi <= 0 or not 0 <= lo < 1000000:
            return 0
        item_id = hi * 1000000 + lo
        # r76: this ceiling used to be 9999999999, which silently zeroed every
        # packed OPTIC (part_type * 10^10 + part_id, e.g. 30000550301).  The
        # boot re-arm then saw 0 and skipped without a word - the "saved but
        # never restored" report.  Match the widened write bound.
        return item_id if 0 < item_id <= 999999999999 else 0
    except Exception:
        return 0

def _v109_config_emote_picks():
    picks = []
    try:
        prefix = 'iNativeEmote_'
        for key, _value in list(sync_attrs.items()):
            if not key.startswith(prefix) or not key.endswith('_hi'):
                continue
            base = key[:-3]
            try:
                hero_text, slot_text = base[len(prefix):].rsplit('_', 1)
                hero_id = _v109_int(hero_text, 0)
                slot = _v109_int(slot_text, -1)
            except Exception:
                continue
            item_id = _v109_config_pick(base)
            if 1 <= hero_id <= 1000000 and 0 <= slot < 64 and item_id:
                picks.append((hero_id, slot, item_id))
            if len(picks) >= 64:
                break
    except Exception:
        pass
    return picks

# The three sky slots are mutually exclusive in the official client.  Every
# setter in `WarehouseItemWindow` clears the aircraft skin first:
#   _DoApplySkydiveSkin   -> CallServer('SetAircraftSkin', 0); CallServer('SetSkydiveSkin', id)
#   _DoApplyParachuteSkin -> CallServer('SetAircraftSkin', 0); CallServer('SetParachuteSkin', id)
#   _DoApplyTrailingSkin  -> CallServer('SetAircraftSkin', 0); CallServer('ApplyTrailingSkin', id)
#   OnUnequipAircraftSkin -> CallServer('SetAircraftSkin', 0)
# so choosing a skydive or parachute skin genuinely replaces the aircraft one
# rather than stacking three visuals on one entrance.  Mirror that locally and
# tell the UI, instead of leaving a stale aircraft model behind.
_V109_SKY_EXCLUSIVE_RPCS = ('SetSkydiveSkin', 'SetParachuteSkin',
                            'ApplyTrailingSkin')

def _v109_sky_clear_aircraft(owner, rpc):
    """Apply the official 'clear aircraft before this sky slot' step."""
    if rpc not in _V109_SKY_EXCLUSIVE_RPCS:
        return True
    try:
        ok, current = _v109_path_get(owner, 'attr', 'aircraft_skin')
    except Exception:
        return True
    if not ok or not _v109_int(current, 0):
        return True
    cleared = _v109_path_set(owner, 'attr', 'aircraft_skin', 0)
    _v109_log(('sky-exclusive', rpc, current, cleared),
              'sky slot exclusivity RPC=%s cleared aircraft_skin=%s (official '
              'client clears it before skydive/parachute/trailing) ok=%s'
              % (rpc, current, cleared), 2)
    return cleared

def _v109_cosmetic_slot(rpc, params):
    """Return the official persistence slot, or None for an ambiguous shape."""
    try:
        if rpc == 'ArmHeroTransform':
            if len(params) != 2:
                return None
            index = 0
        elif rpc in ('ArmGunSkin', 'ArmGunGuise', 'ArmVehicleSkin',
                     'ArmBombSkin', 'ArmMedicineSkin'):
            if len(params) < 2:
                return None
            index = 0 if rpc in ('ArmGunSkin', 'ArmGunGuise') else 1
        elif rpc == 'ArmSkyBox':
            if len(params) != 2:
                return None
            index = 1
        elif rpc in _V109_COSMETIC_RPC_CODES:
            if len(params) != 1:
                return None
            return 0
        else:
            return None
        slot = _v109_int(params[index], -1)
        return slot if 0 <= slot <= 1000000 else None
    except Exception:
        return None

def _v109_cosmetic_remember_pick(rpc, slot, item_id, persist=True):
    code = _V109_COSMETIC_RPC_CODES.get(rpc)
    slot = _v109_int(slot, -1)
    item_id = _v109_int(item_id, 0)
    if code is None or not 0 <= slot <= 1000000:
        return False
    key = (rpc, slot)
    if item_id:
        _V109_COSMETIC_SAVED[key] = item_id
    else:
        _V109_COSMETIC_SAVED.pop(key, None)
    if persist:
        return _v109_persist_pick('C', code, slot, item_id)
    return True

def _v109_cosmetic_forget_baselines(owner, rpc, slot):
    """A later genuine RPC retires OFF restoration for only this native slot."""
    try:
        if rpc in ('ArmGunSkin', 'ArmGunGuise'):
            stem = 'skin' if rpc == 'ArmGunSkin' else 'guise'
            tokens = {
                ('obj', ('gun_infos', slot, stem + '_item_id'), id(owner)),
                ('obj', ('gun_infos', slot, stem + '_random'), id(owner)),
            }
        elif rpc in ('ArmVehicleSkin', 'ArmSkyBox',
                     'ArmBombSkin', 'ArmMedicineSkin'):
            name = {
                'ArmVehicleSkin': 'vehicle_skins', 'ArmSkyBox': 'skybox_info',
                'ArmBombSkin': 'bomb_skins', 'ArmMedicineSkin': 'medicine_skins',
            }[rpc]
            tokens = {('map', (name, slot), id(owner))}
        else:
            name = {
                'ApplyDeathBoxSkin': 'death_box_skin_id',
                'SetAircraftSkin': 'aircraft_skin',
                'SetParachuteSkin': 'parachute_skin',
                'SetSkydiveSkin': 'skydive_skin',
                'ApplyTrailingSkin': 'trailing_skin_item_id',
                'SetAirDropItem': 'airdrop_skin',
                'SetVoicePackage': 'voice_package',
                'ArmBanner': 'banner_item_id',
                'ArmHallBackground': 'hall_background_item_id',
                'ArmHallMusic': 'hall_music', 'SetNameFrame': 'name_frame',
                'ChangeHeadFrame': 'head_frame',
                'ChangeCardBackground': 'card_background',
                'ChangeHomepageBackground': 'homepage_background',
                'UseChatBubbles': 'chat_bubbles_item_id',
            }.get(rpc)
            tokens = {('attr', name, id(owner))} if name else set()
        if not tokens:
            return 0
        removed = 0
        restore = _v109_state.get('equip_restore', {})
        for item_id, records in list(restore.items()):
            before = len(records)
            records[:] = [record for record in records
                          if record.get('token') not in tokens]
            removed += before - len(records)
            if not records:
                restore.pop(item_id, None)
        return removed
    except Exception:
        return 0

def _v109_config_cosmetic_picks():
    picks = []
    try:
        prefix = 'iNativeCosmetic_'
        for key, _value in list(sync_attrs.items()):
            if not key.startswith(prefix) or not key.endswith('_hi'):
                continue
            base = key[:-3]
            try:
                code_text, slot_text = base[len(prefix):].split('_', 1)
                code = _v109_int(code_text, 0)
                slot = _v109_int(slot_text, -1)
            except Exception:
                continue
            rpc = _V109_COSMETIC_CODE_RPCS.get(code)
            item_id = _v109_config_pick(base)
            if rpc and 0 <= slot <= 1000000 and item_id:
                picks.append((rpc, slot, item_id))
            if len(picks) >= 128:
                break
    except Exception:
        pass
    return picks

def _v109_cosmetic_restore_params(owner, rpc, slot, item_id, guid):
    """Rebuild the official argument order from a stable item/slot record."""
    if rpc == 'ArmHeroTransform':
        return (slot, item_id)
    if rpc in ('ArmGunSkin', 'ArmGunGuise'):
        try:
            info = getattr(owner, 'gun_infos').get(slot)
            if info is None or not guid:
                return None
            field = 'skin_random' if rpc == 'ArmGunSkin' else 'guise_random'
            return (slot, guid, False, bool(getattr(info, field, False)))
        except Exception:
            return None
    if rpc in ('ArmVehicleSkin', 'ArmSkyBox',
               'ArmBombSkin', 'ArmMedicineSkin'):
        return (item_id, slot)
    if rpc in _V109_COSMETIC_RPC_CODES:
        return (item_id,)
    return None

def _v109_restore_striker_picks(avatar, warehouse, picks):
    """Restore dependent Striker records with readback after every phase."""
    restored = 0
    pending = False
    # rev 28 (vc258): ONLY the current hero's saved pick is restored.  The
    # shared arm_clothes suit slot is write-once-per-show: restoring another
    # hero's pick repaints the doll/profile onto that hero (log 13: user
    # picked Ethan, profile showed Alondra + Jumper Arc Alondra) and can
    # leave a hero-124 suit on a hero-104 avatar (the cimp_model KeyError
    # window).  Other heroes' picks stay saved for when they are selected.
    current_hero = 0
    try:
        current_hero = _v109_int(_v109_striker_current_hero(avatar), 0)
    except Exception:
        current_hero = 0
    if current_hero:
        kept = [entry for entry in picks if entry[1] == current_hero]
        if len(kept) != len(picks):
            _v109_log(('striker-restore-current-hero', current_hero,
                       tuple(sorted(entry[1] for entry in picks))),
                      'Striker restore kept hero=%d only; the other saved '
                      'hero picks stay saved (shared suit slot untouched)'
                      % (current_hero,), 1)
        picks = kept
    suits = {slot: item_id for rpc, slot, item_id in picks
             if rpc == 'ArmHeroSkin'}
    appearances = {slot: item_id for rpc, slot, item_id in picks
                   if rpc == 'ArmLowLevelSkin'}
    for hero_id, equipped in sorted(suits.items()):
        appearance = appearances.get(hero_id, 0)
        needed = (equipped, appearance) if appearance else (equipped,)
        records = {}
        for item_id in needed:
            if _v109_category(item_id) != 'striker':
                pending = pending or _v109_category(item_id) is None
                continue
            _v109_ensure_item(warehouse, item_id, mode='single')
            record = _v109_injected_record(item_id)
            if record and record[1] == 'striker':
                records[item_id] = record
            else:
                native_state = _v109_get_state(warehouse)
                if item_id in native_state.get('owned', set()):
                    _v109_cosmetic_remember_pick(
                        'ArmHeroSkin', hero_id, 0)
                    _v109_cosmetic_remember_pick(
                        'ArmLowLevelSkin', hero_id, 0)
                else:
                    pending = True
        if any(item_id not in records for item_id in needed):
            continue
        if appearance:
            _v109_striker_low_level(
                avatar, (equipped, appearance), persist=False)
            ok, current = _v109_path_get(
                avatar, 'map', ('arm_low_level_skin', equipped))
            if not ok or current != appearance:
                pending = True
                continue
        _v109_striker_hero_skin(
            avatar, (hero_id, equipped), persist=False)
        current_equipped = _v109_striker_info_item(avatar, hero_id)
        current_appearance = _v109_striker_actual_skin(avatar, hero_id)
        if (current_equipped != equipped
                or current_appearance != (appearance or equipped)):
            pending = True
            continue
        _v109_cosmetic_remember_pick(
            'ArmHeroSkin', hero_id, equipped, persist=False)
        _v109_cosmetic_remember_pick(
            'ArmLowLevelSkin', hero_id, appearance, persist=False)
        restored += 1 + int(bool(appearance))

    for rpc, hero_id, item_id in sorted(
            picks, key=lambda entry: _V109_COSMETIC_RPC_CODES.get(entry[0], 0)):
        if rpc in ('ArmHeroSkin', 'ArmLowLevelSkin'):
            continue
        if _v109_category(item_id) is None:
            pending = True
            continue
        if _v109_category(item_id) != 'striker':
            continue
        _v109_ensure_item(warehouse, item_id, mode='single')
        record = _v109_injected_record(item_id)
        if not record or record[1] != 'striker':
            native_state = _v109_get_state(warehouse)
            if item_id in native_state.get('owned', set()):
                _v109_cosmetic_remember_pick(rpc, hero_id, 0)
            else:
                pending = True
            continue
        verified = False
        if rpc == 'ArmHeroTransform':
            verified = _v109_local_equip(
                avatar, rpc, (hero_id, item_id), persist=False)
        elif rpc in ('ArmSkinExecuteItem', 'ArmDisplayItem'):
            skin_id = _v109_striker_info_item(avatar, hero_id)
            if skin_id:
                _v109_striker_action_rpc(
                    avatar, rpc, ([[hero_id, skin_id, item_id]],),
                    persist=False)
                map_name = ('skin_execute_item_map'
                            if rpc == 'ArmSkinExecuteItem'
                            else 'skin_display_item_map')
                scalar_name = ('execute_item_id'
                               if rpc == 'ArmSkinExecuteItem'
                               else 'display_item_id')
                ok, mapped = _v109_path_get(
                    avatar, 'hero_map',
                    ('hero_infos', hero_id, map_name, skin_id))
                scalar = _v109_striker_info_item(
                    avatar, hero_id, scalar_name)
                verified = bool(ok and mapped == item_id and scalar == item_id)
        if verified:
            _v109_cosmetic_remember_pick(
                rpc, hero_id, item_id, persist=False)
            restored += 1
        else:
            pending = True
    return restored, pending

def _v109_native_avatar():
    """Return the already-loaded local avatar and warehouse, without imports."""
    try:
        helper = globals().get('_game_genv')
        root = helper() if callable(helper) else globals().get('genv')
    except Exception:
        root = globals().get('genv')
    avatar = getattr(root, 'avatar', None)
    warehouse = getattr(root, 'warehouse', None)
    if avatar is None and warehouse is not None:
        avatar = getattr(warehouse, 'avatar', None)
    if avatar is None:
        try:
            reference = globals().get('_avatar_seen_ref')
            avatar = reference() if callable(reference) else None
        except Exception:
            avatar = None
    if avatar is None:
        return None, None
    if warehouse is None:
        warehouse = getattr(avatar, 'warehouse', None)
    return avatar, warehouse

def _v109_confirmed_off(category):
    """True only when the user has POSITIVELY turned this category off.

    A missing key, an unpopulated sync_attrs, or any exception all read as
    "unknown", never as "off" - because the consequence of guessing wrong is
    deleting the saved picks the restore depends on.
    """
    try:
        master = sync_attrs.get(_V109_MASTER_KEY, None)
        if master is not True:
            return False                      # master not (yet) known -> keep
        if category is None:
            return False
        if category not in _V109_NATIVE_CATEGORIES:
            return False
        key = _V109_CATEGORY_KEY_MAP.get(category)
        if not key:
            return False
        return sync_attrs.get(key, None) is False
    except Exception:
        return False


def _v109_clear_saved_picks(category=None):
    """Clear session and config picks on OFF; genuine native state is separate.

    r85: THIS DESTROYS SAVED STATE AND RUNS WITHOUT ANYONE TURNING ANYTHING OFF.

    Device (debug-18): the restore count decays within one session -
        20 -> 23 -> 25 -> 28 -> 31 -> 33 -> 32 -> 18
    and it is the LATE saves that vanish (parachute, vehicle, deathbox).  That
    is this function: it persists a 0 over every saved pick in the category.

    Its only caller is the category-cleanup pass, and that pass uses
    `not _v109_category_enabled(...)`.  But _v109_category_enabled returns
    False for ANY exception and for any category that simply is not in
    _V109_NATIVE_CATEGORIES - so a transient failure, or a bootstrap moment
    where sync_attrs is not populated yet, reads as "the user turned this off"
    and wipes the config that the restore is supposed to read.

    That is the entire "it works but only for a limited time" mechanism the
    owner described, and it also explains unlocks reverting to default until
    the next match: the config no longer holds the pick, so the next session's
    restore has nothing to restore.

    r85: never clear on a negative-by-accident.  Deleting a user's saved choice
    is irreversible, so it now requires a POSITIVE off - the master switch reads
    True AND the category key reads an explicit False.
    """
    try:
        if not _v109_confirmed_off(category):
            return False
        if category in (None, 'emote'):
            saved = list(_V109_EMOTE_SAVED.items())
            configured = _v109_config_emote_picks()
            for (hero_id, slot), _item in saved:
                _v109_persist_pick('E', hero_id, slot, 0)
            for hero_id, slot, _item in configured:
                if (hero_id, slot) not in _V109_EMOTE_SAVED:
                    _v109_persist_pick('E', hero_id, slot, 0)
            _V109_EMOTE_SAVED.clear()
        if category in (None, 'melee'):
            if _V109_MELEE_SAVED or _v109_config_pick('iNativeMelee'):
                _v109_persist_pick('M', 0, 0, 0)
            _V109_MELEE_SAVED.clear()
        if category in (None, 'playpal'):
            _v109_panpan_stop_playing()
            if _V109_PANPAN_SAVED or _v109_config_pick('iNativePlayPal'):
                _v109_persist_pick('P', 0, 0, 0)
            _V109_PANPAN_SAVED.clear()
        generic = dict(_V109_COSMETIC_SAVED)
        for rpc, slot, item_id in _v109_config_cosmetic_picks():
            generic.setdefault((rpc, slot), item_id)
        for (rpc, slot), item_id in list(generic.items()):
            item_category = _v109_category(item_id)
            if category is not None and item_category != category:
                continue
            _v109_cosmetic_remember_pick(rpc, slot, 0)
        if category is None:
            _V109_COSMETIC_SAVED.clear()
    except Exception:
        pass

def _v109_restore_native_picks():
    """Recreate saved native items once per avatar after a process restart."""
    avatar, warehouse = _v109_native_avatar()
    if avatar is None or warehouse is None:
        return 0
    state = _v109_restore_state
    key = (id(avatar), id(warehouse))
    if state.get('key') != key:
        state.update({'key': key, 'done': False, 'attempts': 0,
                      'cosmetics_done': set(), 'slices': 0,
                      'timer_armed': False})
    if state.get('done'):
        return 0
    # r100: the restore entry is the ONE place all callers converge (equip
    # tick, scene restore, deferred reborn pay, menu).  While the engine owns
    # the local match-avatar pipeline (OnReborn in flight, reborn settle
    # window, dead/dying/downed, hand model loading) every write here drives
    # arm_clothes -> on_setattr -> OnReloadHandModel, which is exactly what
    # aborts OnHandModelLoadedForCamera -> RestoreCamera and leaves the camera
    # locked in third person with movement input gone (levi_debug.txt: r99
    # '[FPSARMS] arm-clothes refresh' immediately before every '[V79] respawn
    # ... restored=27').  Decline WITHOUT spending an attempt so the restore
    # still lands once the avatar settles - in the hall there is no match
    # avatar, so the lobby doll restore is untouched.
    try:
        _scene_fn = globals().get('_hero_scene_stable')
        if callable(_scene_fn) and _scene_fn() == 'match':
            _blocked_fn = globals().get('_v2100_rebuild_forbidden')
            if callable(_blocked_fn):
                _blocked, _why = _blocked_fn(avatar)
                if _blocked:
                    _seen = state.get('wait_logged')
                    if not isinstance(_seen, set):
                        _seen = set()
                        state['wait_logged'] = _seen
                    if _why not in _seen and len(_seen) < 8:
                        _seen.add(_why)
                        _v109_log(('restore-wait', _why),
                                  'native restore waiting: %s (engine owns '
                                  'the local model pipeline; no mid-reborn '
                                  'write)' % (_why,), 2)
                    return 0
    except Exception:
        pass
    emote_enabled = _v109_category_enabled('emote')
    melee_enabled = _v109_category_enabled('melee')
    playpal_enabled = _v109_category_enabled('playpal')
    emote_picks = _v109_config_emote_picks() if emote_enabled else []
    melee_item = _v109_config_pick('iNativeMelee') if melee_enabled else 0
    playpal_item = _v109_config_pick(
        'iNativePlayPal') if playpal_enabled else 0
    cosmetic_picks = []
    striker_picks = []
    for rpc, slot, item_id in _v109_config_cosmetic_picks():
        item_category = _v109_category(item_id)
        if item_category is None or _v109_category_enabled(item_category):
            if rpc in _V109_STRIKER_PERSIST_RPCS:
                striker_picks.append((rpc, slot, item_id))
            else:
                cosmetic_picks.append((rpc, slot, item_id))
    # Native config sync may arrive after the avatar.  An empty snapshot is
    # not completion: keep waiting for the saved fields without equipping.
    if (not emote_picks and not melee_item and not playpal_item
            and not cosmetic_picks and not striker_picks):
        return 0
    attempts = state.get('attempts', 0) + 1
    state['attempts'] = attempts
    if attempts > 24:
        state['done'] = True
        return 0
    restored = 0
    pending = False
    for hero_id, slot, item_id in emote_picks:
        category = _v109_category(item_id)
        if category != 'emote':
            # Late native enum/data loads are transient; a known different
            # category is simply not an emote restore request.
            pending = pending or category is None
            continue
        _v109_ensure_item(warehouse, item_id, mode='single')
        record = _v109_injected_record(item_id)
        if not record:
            native_state = _v109_get_state(warehouse)
            if item_id in native_state.get('owned', set()):
                _v109_persist_pick('E', hero_id, slot, 0)
            else:
                pending = True
            continue
        _ok, current = _v109_path_get(
            avatar, 'nested', ('emote_info', hero_id, slot))
        current_id = _v109_int(current, 0)
        if current_id == item_id:
            _V109_EMOTE_SAVED[(hero_id, slot)] = item_id
            restored += 1
        else:
            # The first post-login value is the server's baseline, including a
            # normal genuine/default emote.  A saved injected selection must be
            # restored over that baseline once.  Later genuine native reads and
            # equips still clear this pick through the existing reader/RPC path.
            operations = _v109_emote_equip_plan(
                avatar, (item_id, slot), 0, item_id)
            if operations and _v109_apply_equip(
                    item_id, avatar, operations):
                _v109_emote_remember_pick(
                    item_id, operations, persist=False)
                restored += 1
            else:
                pending = True
    if melee_item:
        category = _v109_category(melee_item)
        if category != 'melee':
            pending = pending or category is None
        else:
            _v109_ensure_item(warehouse, melee_item, mode='single')
            record = _v109_injected_record(melee_item)
            if record:
                guid = getattr(record[2], 'guid', None)
                if _v109_melee_guid_present(avatar, guid):
                    _v109_melee_remember_pick(melee_item, persist=False)
                    restored += 1
                elif _v109_local_equip(
                        avatar, 'ApplyMelee', (guid, False), persist=False):
                    restored += 1
                else:
                    pending = True
            else:
                native_state = _v109_get_state(warehouse)
                if melee_item in native_state.get('owned', set()):
                    _v109_persist_pick('M', 0, 0, 0)
                else:
                    pending = True
    if playpal_item:
        category = _v109_category(playpal_item)
        if category != 'playpal':
            pending = pending or category is None
        else:
            _v109_ensure_item(warehouse, playpal_item, mode='single')
            record = _v109_injected_record(playpal_item)
            if record:
                guid = getattr(record[2], 'guid', None)
                current = getattr(avatar, 'arm_panpan', None)
                random = bool(getattr(avatar, 'arm_panpan_random', False))
                if current == guid and not random:
                    _v109_panpan_remember_pick(
                        playpal_item, persist=False)
                    restored += 1
                elif _v109_local_equip(
                        avatar, 'ApplyPanpan', (guid,), persist=False):
                    # Restore over the initial genuine/random server baseline.
                    # A later genuine ApplyPanpan clears the saved pick before
                    # its original server RPC, so this is not a sticky override.
                    restored += 1
                else:
                    pending = True
            else:
                native_state = _v109_get_state(warehouse)
                if playpal_item in native_state.get('owned', set()):
                    _v109_panpan_remember_pick(0)
                else:
                    pending = True
    if striker_picks:
        striker_restored, striker_pending = _v109_restore_striker_picks(
            avatar, warehouse, striker_picks)
        restored += striker_restored
        pending = pending or striker_pending
    _t0 = time.time()
    _wrote = 0
    _sliced = False
    _done_c = state.get('cosmetics_done')
    if not isinstance(_done_c, set):
        _done_c = set()
        state['cosmetics_done'] = _done_c
    _onset = globals().get('_V218R_ONSET_FIELDS') or {}
    _pmaps = globals().get('_V218R_PICK_MAPS') or {}
    for rpc, slot, item_id in cosmetic_picks:
        category = _v109_category(item_id)
        if category is None:
            pending = True
            continue
        if not _v109_category_enabled(category):
            continue
        _ck = (rpc, slot, item_id)
        if _ck in _done_c:
            restored += 1
            continue
        _already = False
        try:
            if rpc in _onset:
                _already = (_v109_int(getattr(avatar, _onset[rpc], 0), 0) == item_id)
            elif rpc in _pmaps:
                _m = getattr(avatar, _pmaps[rpc], None)
                if _m is not None and callable(getattr(_m, 'get', None)):
                    _already = (_v109_int(_m.get(slot, 0), 0) == item_id)
        except Exception:
            _already = False
        if _already:
            _done_c.add(_ck)
            _v109_cosmetic_remember_pick(rpc, slot, item_id, persist=False)
            restored += 1
            continue
        if _wrote >= 3 or (time.time() - _t0) >= 0.012:
            _sliced = True
            pending = True
            break
        _v109_ensure_item(warehouse, item_id, mode='single')
        record = _v109_injected_record(item_id)
        if not record or record[1] != category:
            native_state = _v109_get_state(warehouse)
            if item_id in native_state.get('owned', set()):
                _v109_cosmetic_remember_pick(rpc, slot, 0)
            else:
                pending = True
            continue
        guid = getattr(record[2], 'guid', None)
        params = _v109_cosmetic_restore_params(
            avatar, rpc, slot, item_id, guid)
        if params and _v109_local_equip(
                avatar, rpc, params, persist=False):
            _done_c.add(_ck)
            _v109_cosmetic_remember_pick(
                rpc, slot, item_id, persist=False)
            restored += 1
            _wrote += 1
        else:
            pending = True
    if _sliced and _wrote > 0 and state.get('slices', 0) < 16:
        state['slices'] = state.get('slices', 0) + 1
        state['attempts'] = max(0, state.get('attempts', 1) - 1)
        if not state.get('timer_armed'):
            try:
                _tm = sys.modules.get('Timer') or __import__('Timer')
                _add = getattr(_tm, 'addTimer', None)
                if callable(_add):
                    state['timer_armed'] = True
                    def _v66_slice_cb():
                        state['timer_armed'] = False
                        if not state.get('done'):
                            _v109_restore_native_picks()
                    _add(0.15, _v66_slice_cb)
            except Exception:
                state['timer_armed'] = False
    if not pending:
        state['done'] = True
        state['timer_armed'] = False
    if restored:
        _v109_log(('native-picks-restored', key, restored),
                  'restored %d saved native cosmetic pick(s)' % restored, 1)
    return restored

def _v109_emote_compact(value):
    try:
        if value is None or isinstance(value, (bool, int)):
            return repr(value)
        if isinstance(value, str):
            return repr(value[:48])
        item_id = getattr(value, 'item_id', None)
        if isinstance(item_id, int) and not isinstance(item_id, bool):
            return '<%s item=%d>' % (type(value).__name__, item_id)
        guid = getattr(value, 'guid', None)
        if guid:
            return '<%s guid=%s>' % (type(value).__name__, str(guid)[:32])
        return '<%s>' % type(value).__name__
    except Exception:
        return '<?>'

def _v109_emote_code_contract(function, label):
    """One bounded, read-only bytecode capture for the exact native equip path."""
    try:
        if not _V109_EMOTE_VERBOSE_TRACE or not _v109_category_enabled('emote'):
            return False
        state = _v109_emote_probe_state
        seen = state.setdefault('code', set())
        if label in seen or len(seen) >= 4:
            return False
        seen.add(label)
        code = getattr(function, '__code__', None)
        if code is None:
            _plog('[CUNLOCK] EMOTE CODE source=%s unavailable=no-python-code'
                  % label)
            return False
        names = tuple(code.co_names)[:96]
        variables = tuple(code.co_varnames)[:48]
        strings = tuple(value[:100] for value in code.co_consts
                        if isinstance(value, str))[:40]
        _plog('[CUNLOCK] EMOTE CODE source=%s names=%r vars=%r strings=%r'
              % (label, names, variables, strings))
        import dis as _dis
        rendered = []
        count = 0
        truncated = False
        for instruction in _dis.get_instructions(function):
            count += 1
            if count > 600:
                truncated = True
                break
            rendered.append('%04d %-30s %s' % (
                instruction.offset, instruction.opname, instruction.argrepr))
        _plog('[CUNLOCK] EMOTE BYTECODE source=%s shown=%d truncated=%s\n%s'
              % (label, len(rendered), truncated, '\n'.join(rendered)))
        return True
    except Exception as exc:
        try:
            _plog('[CUNLOCK] EMOTE CODE source=%s error=%r' % (label, exc))
        except Exception:
            pass
        return False

def _v109_emote_window_state(owner):
    """Compact selected-item/slot fields only; no object or module scans."""
    try:
        values = vars(owner)
    except Exception:
        return 'fields=unavailable'
    fields = []
    try:
        for key in sorted(values):
            lower = str(key).lower()
            if not any(token in lower for token in (
                    'emote', 'item', 'slot', 'select', 'current')):
                continue
            fields.append('%s=%s' % (
                key, _v109_emote_compact(values[key])))
            if len(fields) >= 16:
                break
    except Exception:
        pass
    return 'fields={%s}' % ', '.join(fields)

def _v109_emote_shape(mapping):
    """Compact bounded container evidence; never walk a whole emote table."""
    if mapping is None:
        return 'None'
    try:
        output = [type(mapping).__name__]
        try:
            output.append('len=%d' % len(mapping))
        except Exception:
            pass
        try:
            iterator = iter(mapping)
        except Exception:
            keys = getattr(mapping, 'keys', None)
            iterator = iter(keys()) if callable(keys) else iter(())
        direct = []
        nested = []
        for key in iterator:
            if len(direct) >= 6:
                break
            direct.append(_v109_emote_compact(key))
            if len(nested) >= 2:
                continue
            try:
                getter = getattr(mapping, 'get', None)
                child = getter(key, _V109_MISSING) if callable(getter) \
                    else mapping[key]
                if isinstance(child, (dict, list, tuple)) or callable(
                        getattr(child, 'get', None)):
                    child_keys = []
                    try:
                        for child_key in child:
                            child_keys.append(_v109_emote_compact(child_key))
                            if len(child_keys) >= 6:
                                break
                    except Exception:
                        pass
                    nested.append('%s:%s%s' % (
                        _v109_emote_compact(key), type(child).__name__,
                        child_keys))
            except Exception:
                pass
        output.append('keys=%s' % direct)
        if nested:
            output.append('nested=%s' % nested)
        return ' '.join(output)
    except Exception as exc:
        return '%s(shape-error=%r)' % (type(mapping).__name__, exc)

def _v109_emote_probe(owner, params, source='CallServer', kind='rpc'):
    """Log a few real emote calls so slot support is evidence-led."""
    try:
        if not _v109_category_enabled('emote'):
            return False
        state = _v109_emote_probe_state
        count = state.get(kind, 0)
        if count >= 6:
            return False
        state[kind] = count + 1
        containers = []
        for name in ('emote_info', 'hero_emote_info', 'extra_emote_info'):
            try:
                value = getattr(owner, name)
            except Exception:
                continue
            containers.append('%s=%s' % (name, _v109_emote_shape(value)))
        callers = []
        try:
            frame = sys._getframe(2)
            for _depth in range(10):
                if frame is None:
                    break
                name = frame.f_code.co_name
                frame = frame.f_back
                if name.startswith('_v109_') or name == 'wrapper':
                    continue
                callers.append(name)
                if len(callers) >= 5:
                    break
        except Exception:
            pass
        compact = [_v109_emote_compact(value) for value in tuple(params)[:6]]
        # A dedicated 12-event budget keeps this evidence available even if
        # the general cosmetic log-key cap was reached earlier in the session.
        _plog('[CUNLOCK] EMOTE probe=%d source=%s owner=%s args=%s %s callers=%s'
              % (count + 1, source, type(owner).__name__, compact,
                 ' '.join(containers) or 'containers=missing', callers))
        return True
    except Exception:
        return False

def _v109_emote_nested_key(mapping, hero_id):
    """Return an existing hero key only when its child is a real container."""
    try:
        getter = getattr(mapping, 'get', None)
        if not callable(getter):
            return None
        for key in (hero_id, str(hero_id)):
            child = getter(key, _V109_MISSING)
            if child is _V109_MISSING:
                continue
            if isinstance(child, list) or callable(getattr(child, 'get', None)):
                return key
    except Exception:
        pass
    return None

def _v109_emote_slot_key(mapping, slot):
    if isinstance(mapping, list):
        return slot if 0 <= slot < len(mapping) else None
    try:
        getter = getattr(mapping, 'get', None)
        if callable(getter):
            for key in (slot, str(slot)):
                if getter(key, _V109_MISSING) is not _V109_MISSING:
                    return key
    except Exception:
        return None
    return slot

def _v109_emote_equip_plan(owner, params, item_index, item_id):
    """Mirror native ArmHeroEmo(item_id, slot) with native nested maps.

    The official item row supplies emote_id=(hero_id, animation_id).  The
    avatar stores CArmEmoteInfos[hero_id][slot], whose missing child is a
    CEmoteInfo created through VALUE_TYPE.  Unknown shapes fail closed.
    """
    if item_index != 0 or len(params) != 2:
        return []
    slot = _v109_int(params[1], -1)
    if not 0 <= slot < 12:
        return []
    try:
        info = getattr(owner, 'emote_info')
        if not callable(getattr(info, 'get', None)) or not hasattr(
                info, '__setitem__'):
            return []
        row = _v109_row(item_id)
        emote_id = _v109_field(row, 'emote_id')
        if emote_id is None or isinstance(emote_id, (str, bytes)) \
                or len(emote_id) != 2:
            return []
        hero_id = _v109_int(emote_id[0], 0)
        if not hero_id:
            return []
        hero_key = _v109_emote_nested_key(info, hero_id)
        if hero_key is not None:
            nested = info.get(hero_key)
            slot_key = _v109_emote_slot_key(nested, slot)
            if slot_key is None:
                return []
            return [('nested', ('emote_info', hero_key, slot_key), item_id)]
        # Do not replace a malformed existing child or invent a plain dict.
        for candidate in (hero_id, str(hero_id)):
            if info.get(candidate, _V109_MISSING) is not _V109_MISSING:
                return []
        value_type = getattr(info, 'VALUE_TYPE', None)
        if not callable(value_type):
            return []
        child = value_type()
        if not callable(getattr(child, 'get', None)) or not hasattr(
                child, '__setitem__'):
            return []
        return [('map', ('emote_info', hero_id), child),
                ('nested', ('emote_info', hero_id, slot), item_id)]
    except Exception:
        return []

def _v109_emote_remember_pick(item_id, operations, persist=True):
    """Remember one successful nested injected equip for native readback."""
    try:
        kind, key, _value = operations[-1]
        if kind != 'nested' or len(key) != 3 or key[0] != 'emote_info':
            return False
        pick = (key[1], key[2])
        if len(_V109_EMOTE_SAVED) >= 64 and pick not in _V109_EMOTE_SAVED:
            _V109_EMOTE_SAVED.pop(next(iter(_V109_EMOTE_SAVED)), None)
        _V109_EMOTE_SAVED[pick] = item_id
        if persist:
            _v109_persist_pick('E', pick[0], pick[1], item_id)
        return True
    except Exception:
        return False

def _v109_melee_remember_pick(item_id, random=False, persist=True):
    """Remember the item, never its session-specific native GUID."""
    try:
        item_id = _v109_int(item_id, 0)
        if item_id:
            _V109_MELEE_SAVED.update(
                {'item_id': item_id, 'random': bool(random)})
        else:
            _V109_MELEE_SAVED.clear()
        if persist:
            _v109_persist_pick('M', 0, 0, item_id)
        if not item_id:
            restore = globals().get('_v109_melee_visual_restore_all')
            if callable(restore):
                restore('pick-cleared')
        return True
    except Exception:
        return False

def _v109_panpan_stop_playing():
    """Stop only transient playback started by the injected wheel path."""
    _V109_PANPAN_PLAY_PENDING.clear()
    state = _V109_PANPAN_PLAYING
    if not state.get('active'):
        return False
    avatar, _warehouse = _v109_native_avatar()
    try:
        if avatar is not None and bool(
                getattr(avatar, 'panpan_playing', False)):
            # The official setter broadcasts ON_PANPAN_PLAYING_UPDATE, which
            # drives HallModelManager.ExitPanpanPlayingStatus.
            avatar.panpan_playing = False
    except Exception as exc:
        _v109_log(('playpal-wheel-stop-error', repr(exc)),
                  'native PlayPal wheel OFF stop guarded error=%r' % (exc,), 1)
    state.clear()
    return True

def _v109_panpan_model_playing(manager=None):
    """Read native PlayPal playback, never the wheel's boolean hint alone."""
    try:
        if manager is None:
            helper = globals().get('_game_genv')
            root = helper() if callable(helper) else globals().get('genv')
            manager = getattr(root, 'hall_model_mgr', None)
        if manager is None:
            return False
        checker = getattr(manager, 'IsPlayingPanpan', None)
        if callable(checker) and checker():
            return True
        npc = getattr(manager, 'main_npc', None)
        return bool(getattr(npc, 'is_play_panpan', False))
    except Exception:
        return False

def _v109_panpan_start_model(item_id):
    """Run the official DLC-gated model event after the native setter.

    EnterPanpanPlayingStatus resolves the current item, checks authentic lobby
    DLC, restores the official camera, and invokes PlayMainNpcPanpan with
    force_raise=True.  ClearMainNpcEmote is the same wheel prerequisite.
    """
    try:
        helper = globals().get('_game_genv')
        root = helper() if callable(helper) else globals().get('genv')
        manager = getattr(root, 'hall_model_mgr', None)
        if manager is None or _v109_panpan_model_playing(manager):
            return manager is not None
        clear = getattr(manager, 'ClearMainNpcEmote', None)
        if callable(clear):
            clear()
        enter = getattr(manager, 'EnterPanpanPlayingStatus', None)
        if not callable(enter):
            return False
        enter()                       # official PlayMainNpcPanpan(force_raise=True)
        playing = _v109_panpan_model_playing(manager)
        _v109_log(('playpal-model-start', item_id, playing),
                  'native PlayPal model event item=%d official_enter_complete playing=%s'
                  % (item_id, playing), 2)
        # The model can begin on a later native animation callback.  Completion
        # of the official event cancels retries; it is not a rendering claim.
        return True
    except Exception as exc:
        _v109_log(('playpal-model-start-error', item_id, repr(exc)),
                  'native PlayPal model event item=%d guarded error=%r'
                  % (item_id, exc), 1)
        return False

def _v109_panpan_hall_playing(owner, params):
    """Complete only an injected wheel RPC through official native/model paths."""
    record = None
    try:
        if len(params) != 2:
            return False
        playing = _v109_int(params[0], -1)
        if playing not in (0, 1):
            return False
        guid = params[1]
        record = _v109_injected_record(guid)
        if (not record or record[1] != 'playpal'
                or not _v109_category_enabled('playpal')
                or getattr(owner, 'arm_panpan', None) != guid):
            return False
        item_id = record[0]
        desired = bool(playing)
        previous = bool(getattr(owner, 'panpan_playing', False))
        if not desired:
            _V109_PANPAN_PLAY_PENDING.clear()
        # Start/stop the native setter in this click/RPC frame.  DLC controls
        # model playback below; it must not postpone the wheel state itself.
        if previous != desired:
            owner.panpan_playing = desired
            if bool(getattr(owner, 'panpan_playing', False)) != desired:
                _V109_PANPAN_PLAY_PENDING.clear()
                _v109_log(('playpal-wheel-write', item_id),
                          'native PlayPal wheel item=%d setter readback mismatch'
                          % item_id, 1)
                return True
        if desired:
            if not _V109_PANPAN_PLAYING.get('active'):
                _V109_PANPAN_PLAYING['previous'] = previous
            _V109_PANPAN_PLAYING.update(
                {'active': True, 'item_id': item_id})
        else:
            _V109_PANPAN_PLAYING.clear()
            _v109_log(('playpal-wheel', item_id, 0),
                      'native PlayPal wheel item=%d playing=0 local setter complete; retry cancelled'
                      % item_id, 2)
            return True
        _v109_log(('playpal-wheel', item_id, 1),
                  'native PlayPal wheel item=%d playing=1 local setter complete'
                  % item_id, 2)
        if _v109_panpan_model_playing():
            _V109_PANPAN_PLAY_PENDING.clear()
            return True

        helper = globals().get('_game_genv')
        root = helper() if callable(helper) else globals().get('genv')
        manager = getattr(root, 'dlc_manager', None)
        check = getattr(manager, 'CheckDlcExists', None)
        missing = []
        unavailable = not callable(check)
        for name in ('InitPanPanDlcId', 'InitLobbyItemDlcId'):
            init = getattr(manager, name, None)
            if not callable(init):
                unavailable = True
                continue
            value = init(item_id)
            if name == 'InitLobbyItemDlcId':
                value = value[0] if isinstance(value, (tuple, list)) else value
            dlc_id = _v109_int(value, 0)
            if dlc_id and not check(dlc_id):
                missing.append(dlc_id)

        now = time.time()
        pending = _V109_PANPAN_PLAY_PENDING
        same = (pending.get('guid') == guid
                and pending.get('item_id') == item_id)
        request_at = pending.get('request_at', 0.0) if same else 0.0
        try:
            owner_ref = pending.get('ref') if same else weakref.ref(owner)
        except Exception:
            owner_ref = None
        created = pending.get('created', now) if same else now
        if unavailable or missing:
            if now - request_at >= 5.0:
                download = globals().get('_v816_try_dlc_download')
                if callable(download):
                    # Discover only the authentic IDs; never invent an asset.
                    download(item_id, missing[:2] if missing else [])
                request_at = now
            pending.update({
                'ref': owner_ref, 'guid': guid, 'item_id': item_id,
                'created': created, 'request_at': request_at,
            })
            _v109_log(('playpal-wheel-dlc', item_id,
                       tuple(missing[:2]), unavailable),
                      'native PlayPal wheel item=%d setter started; waiting for authentic DLC missing=%r unavailable=%s; bounded retry armed'
                      % (item_id, missing[:2], unavailable), 2)
            return True

        if _v109_panpan_start_model(item_id):
            pending.clear()
        else:
            # A not-yet-created lobby model/manager can become available on a
            # later scene callback.  Keep only this still-playing click pending.
            pending.update({
                'ref': owner_ref, 'guid': guid, 'item_id': item_id,
                'created': created, 'request_at': request_at,
            })
            _v109_log(('playpal-model-pending', item_id),
                      'native PlayPal item=%d official model event unavailable; bounded scene retry armed'
                      % item_id, 2)
        return True
    except Exception as exc:
        _v109_log(('playpal-wheel-error', repr(exc)),
                  'native PlayPal wheel guarded error=%r' % (exc,), 1)
        # Once an injected GUID is identified, never turn a local failure into
        # a server request for that injected item.
        return record is not None

def _v109_panpan_play_tick():
    """Advance one still-playing click; a stopped wheel is never restarted."""
    pending = _V109_PANPAN_PLAY_PENDING
    if not pending:
        return False
    if not _v109_category_enabled('playpal'):
        pending.clear()
        return False
    now = time.time()
    item_id = _v109_int(pending.get('item_id'), 0)
    guid = pending.get('guid')
    reference = pending.get('ref')
    owner = reference() if callable(reference) else None
    record = _v109_injected_record(guid) if guid else None
    if (owner is None or not record or record[0] != item_id
            or record[1] != 'playpal'
            or getattr(owner, 'arm_panpan', None) != guid):
        pending.clear()
        return False
    if not bool(getattr(owner, 'panpan_playing', False)):
        pending.clear()
        if _V109_PANPAN_PLAYING.get('item_id') == item_id:
            _V109_PANPAN_PLAYING.clear()
        _v109_log(('playpal-wheel-stopped', item_id),
                  'native PlayPal wheel item=%d stopped; pending refresh cancelled, no restart'
                  % item_id, 2)
        return False
    if now - pending.get('created', now) > _V109_PANPAN_PLAY_PENDING_SECONDS:
        _v109_log(('playpal-wheel-dlc-timeout', item_id),
                  'native PlayPal wheel item=%d authentic DLC/model wait expired; stopping this click without forcing playback'
                  % item_id, 1)
        _v109_panpan_stop_playing()
        return False
    if _v109_panpan_model_playing():
        pending.clear()
        return True
    _v109_panpan_hall_playing(owner, (1, guid))
    completed = not bool(pending)
    if completed:
        _v109_log(('playpal-wheel-dlc-ready', item_id),
                  'native PlayPal wheel item=%d official DLC/model event completed; retry cleared'
                  % item_id, 2)
    return completed

def _v109_panpan_readback(owner, item_id, guid):
    """Read the official armed/direct/resolved PlayPal state, never a UI hint."""
    armed = _V109_MISSING
    direct = None
    resolved = None
    random = None
    try:
        armed = getattr(owner, 'arm_panpan', _V109_MISSING)
        random = bool(getattr(owner, 'arm_panpan_random', False))
        direct_getter = getattr(owner, 'get_arm_panpan_item_id', None)
        resolved_getter = getattr(owner, 'get_arm_panpan_resolved_item_id', None)
        direct = direct_getter() if callable(direct_getter) else None
        resolved = (resolved_getter() if callable(resolved_getter)
                    else None)
        ok = (armed == guid and not random and callable(resolved_getter)
              and _v109_int(resolved, 0) == item_id)
    except Exception:
        ok = False
    return ok, (armed, direct, resolved, random)

def _v109_panpan_notify(owner, old_guid):
    """Run the official PlayPal update notification after a local field write.

    Property registration alone does not prove that a Python-level component
    write ran _on_set_arm_panpan.  The native callback is idempotent for an
    unchanged resolved item and refreshes Warehouse/model listeners.  Use the
    same messenger event directly only when the component callback is absent.
    """
    try:
        callback = getattr(owner, '_on_set_arm_panpan', None)
        if callable(callback):
            callback(old_guid)
            return 'official-callback'
    except Exception:
        pass
    try:
        helper = globals().get('_game_genv')
        root = helper() if callable(helper) else globals().get('genv')
        messenger = getattr(root, 'messenger', None)
        broadcast = getattr(messenger, 'Broadcast', None)
        events = sys.modules.get('gclient.framework.util.events')
        event = getattr(events, 'ON_ARM_PANPAN_UPDATE', None)
        if callable(broadcast) and event is not None:
            broadcast(event)
            return 'official-event'
    except Exception:
        pass
    return 'unavailable'

def _v109_panpan_remember_pick(item_id, persist=True):
    """Remember a direct injected PlayPal item, never its session GUID."""
    try:
        item_id = _v109_int(item_id, 0)
        previous = _v109_int(_V109_PANPAN_SAVED.get('item_id'), 0)
        if item_id:
            if previous and previous != item_id:
                _v109_panpan_stop_playing()
            _V109_PANPAN_SAVED.update(
                {'item_id': item_id, 'random': False})
        else:
            _v109_panpan_stop_playing()
            if previous:
                # A genuine later RPC/unequip owns the whole linked state;
                # do not later restore only its random-favorite baseline.
                _v109_state.get('equip_restore', {}).pop(previous, None)
            _V109_PANPAN_SAVED.clear()
        if persist:
            _v109_persist_pick('P', 0, 0, item_id)
        return True
    except Exception:
        return False

# Native injected melee -> authentic combat CItem/case refresh.
# The swap is local, transactional, and limited to genv.player's melee slot.
_V109_MELEE_VISUAL = {}
_V109_MELEE_VISUAL_TICK = [0.0]
_V109_MELEE_COMBAT_ID_CACHE = {}
# One bounded lazy load for the official equip table used by the target-class
# check; a failure is remembered so a missing module cannot cause a retry
# storm on every frame of the visual pump.
_V109_MELEE_EQUIP_DATA = {'retry': 0.0, 'failed': False}

def _v109_native_game_dispatch(name, fn, *args):
    """Execute native object work on the established game-thread pump.

    Worker callers never wait here: lobby hooks and the match post-tick drain
    the same bounded queue, and _game_post coalesces repeated visual requests.
    Host/main-thread tests retain direct execution through the established
    safe-thread helper.
    """
    try:
        safe = _v842_safe_game_thread()
    except Exception:
        safe = False
    if safe:
        # Do not catch a native transaction failure and execute it a second
        # time through the queue; its own rollback/recovery contract owns it.
        return fn(*args)
    _game_post(name, fn, *args)
    return None

def _v109_melee_visual_player():
    try:
        helper = globals().get('_game_genv')
        root = helper() if callable(helper) else globals().get('genv')
        return root, getattr(root, 'player', None)
    except Exception:
        return None, None

def _v109_melee_visual_get(backpack, guid):
    try:
        getter = getattr(backpack, 'Get', None)
        if callable(getter):
            return getter(guid)
        getter = getattr(backpack, 'get', None)
        if callable(getter):
            return getter(guid)
    except Exception:
        pass
    return None

def _v109_melee_visual_remove(backpack, guid):
    """Remove by GUID and require the official identity-returning contract."""
    try:
        item = _v109_melee_visual_get(backpack, guid)
        if item is None:
            return False
        return backpack.Remove(guid) is item
    except Exception:
        return False

def _v109_melee_template(item, row, kind, item_id):
    """Read the native item property, then its authoritative lobby row."""
    value = _v109_int(_v109_field(item, kind + '_id', 0), 0)
    if value:
        return value
    nested = _v109_field(row, kind, None)
    value = _v109_int(nested, 0) or _v109_int(
        _v109_field(nested, 'template_id', 0), 0)
    if value or kind != 'guise':
        return value
    try:
        catalog_fn = globals().get('_v841m2_catalog')
        catalog = catalog_fn() if callable(catalog_fn) else None
        return _v109_int(
            (catalog.get('item_to_template') or {}).get(item_id), 0)
    except Exception:
        return 0

def _v109_melee_combat_item_id(equip_id):
    """Resolve the combat item row whose official equip_id matches exactly."""
    equip_id = _v109_int(equip_id, 0)
    if not equip_id:
        return 0
    cached = _V109_MELEE_COMBAT_ID_CACHE.get(equip_id)
    if cached:
        return cached
    module = sys.modules.get('gclient.data.combat_item_data')
    data = getattr(module, 'data', None) if module is not None else None
    if data is None:
        return 0
    try:
        row = _v109_field(data, equip_id, None)
        if row is None:
            row = _v109_field(data, str(equip_id), None)
        if (row is not None and _v109_int(
                _v109_field(row, 'equip_id', 0), 0) == equip_id):
            _V109_MELEE_COMBAT_ID_CACHE[equip_id] = equip_id
            return equip_id
        items = list(data.items())[:32768]
    except Exception:
        return 0
    for candidate, row in items:
        if _v109_int(_v109_field(row, 'equip_id', 0), 0) != equip_id:
            continue
        candidate = _v109_int(candidate, 0)
        if candidate:
            _V109_MELEE_COMBAT_ID_CACHE[equip_id] = candidate
            return candidate
    return 0

def _v109_melee_visual_dlc_ready(root, item_id, guise_id):
    """Use WeaponCaseBase's own readiness check; never fabricate readiness."""
    if not guise_id:
        return True
    manager = getattr(root, 'dlc_manager', None) if root is not None else None
    init = getattr(manager, 'InitGuiseDlcId', None)
    check = getattr(manager, 'CheckDlcExists', None)
    if not callable(init) or not callable(check):
        return True
    try:
        dlc_id = init(guise_id)
        ready = check(dlc_id)
    except Exception as exc:
        _v109_log(('visual-dlc-error', item_id, repr(exc)),
                  'native melee visual DLC preflight item=%d error=%r'
                  % (item_id, exc), 1)
        return False
    if ready:
        return True
    try:
        _v816_try_dlc_download(item_id, [])
    except Exception:
        pass
    _v109_log(('visual-dlc-wait', item_id, guise_id, repr(dlc_id)),
              'native melee visual waiting for authentic DLC item=%d '
              'guise=%d dlc=%r' % (item_id, guise_id, dlc_id), 2)
    return False

def _v109_melee_active_visual(player=None, template_id=0):
    """Return a still-valid active native melee scope, never a stale record."""
    template_id = _v109_int(template_id, 0)
    for _key, record in list(_V109_MELEE_VISUAL.items())[:8]:
        try:
            if not record.get('preserve_guid'):
                continue
            owner_ref = record.get('player_ref')
            backpack_ref = record.get('backpack_ref')
            owner = owner_ref() if callable(owner_ref) else None
            backpack = backpack_ref() if callable(backpack_ref) else None
            if owner is None or backpack is None:
                continue
            if player is not None and owner is not player:
                continue
            guid = record.get('new_guid')
            new_item = record.get('new_item')
            if not guid or new_item is None:
                continue
            if backpack.GetMeleeWeapon() != guid:
                continue
            if _v109_melee_visual_get(backpack, guid) is not new_item:
                continue
            if template_id and _v109_int(getattr(
                    new_item, 'guise_template_id', 0), 0) != template_id:
                continue
            return owner, backpack, record
        except Exception:
            continue
    return None

def _v109_melee_kill_record_fields(info, template_id):
    """Use the active melee's authentic lobby item for official HUD lookup."""
    try:
        if (info is None or not sync_attrs.get('bSkinHack', False)
                or not _v109_category_enabled('melee')):
            return False
        template_id = _v109_int(template_id, 0)
        active = _v109_melee_active_visual(template_id=template_id)
        if not active:
            return False
        _owner, _backpack, record = active
        new_item = record.get('new_item')
        weapon_id = _v109_int(_mapping_get(info, 'weapon_id', 0), 0)
        display_equip = _v109_int(
            getattr(new_item, 'display_equip_id', 0), 0)
        if weapon_id and display_equip and weapon_id != display_equip:
            return False
        item_id = _v109_int(record.get('item_id'), 0)
        if not item_id:
            return False
        changed = _mapping_set(info, 'guise_item_id', item_id)
        if changed:
            _v109_log(('kill-record-lobby-item', item_id, template_id),
                      'native melee kill record authentic lobby item=%d '
                      'template=%d; template/HUD identity preserved'
                      % (item_id, template_id), 2)
        return changed
    except Exception:
        return False

def _v109_melee_kill_avatar_case(player):
    """Verify the exact current injected melee before native KillAvatar."""
    try:
        if (not sync_attrs.get('bSkinHack', False)
                or not _v109_category_enabled('melee')):
            return None
        active = _v109_melee_active_visual(player=player)
        if not active:
            return None
        _owner, backpack, record = active
        guid = record.get('new_guid')
        if (getattr(player, 'cur_spec_weapon_guid', '')
                or getattr(player, 'cur_weapon_guid', '')) != guid:
            return None
        case = None
        hand = getattr(player, 'hand_model', None)
        cases = getattr(hand, 'weapon_dict', None) if hand is not None else None
        if cases is not None:
            case = cases.get(guid)
        if case is None:
            getter = getattr(player, 'GetWeaponCase', None)
            if callable(getter):
                try:
                    case = getter(guid, is_fps_weapon=True)
                except TypeError:
                    case = getter(guid, True)
        if case is None:
            getter = getattr(player, 'GetCurWeaponCase', None)
            case = getter() if callable(getter) else None
        if case is None:
            return None
        case_guid = getattr(case, 'weapon_guid', guid)
        if case_guid != guid:
            return None
        new_item = record.get('new_item')
        item_id = _v109_int(record.get('item_id'), 0)
        if (_v109_int(getattr(case, 'guise_item_id', 0), 0) != item_id
                or _v109_int(getattr(
                    new_item, 'display_guise_item_id', 0), 0) != item_id):
            return None
        expected = _v109_int(getattr(new_item, 'guise_template_id', 0), 0)
        actual = _v109_int(getattr(case, 'guise_id', 0), 0)
        if not expected or actual != expected:
            return None
        return record, case
    except Exception:
        return None

class _V44MeleeRetryLater(Exception):
    """The native rebuild was NOT attempted (cooldown), so nothing failed.

    Distinct from a real failure on purpose: callers park the item and retry
    on the next pump instead of rolling the equip back.
    """

_V44_MELEE_RETRY_LATER = _V44MeleeRetryLater

def _v109_melee_visual_refresh(player, rebuild_guid=None, sync_current=False):
    """Incrementally refresh native cases without destroying or re-raising.

    RefreshWeaponList/AddWeapon owns missing-case construction.  Existing
    same-GUID cases are deliberately retained; their visual update is a
    separate ChangeWeaponGuise transaction.  The two legacy keyword arguments
    remain accepted for callers, but neither permits case destruction.
    """
    refresh = getattr(player, 'OnWeaponListChanged', None)
    if not callable(refresh):
        return False
        # v10.13.3-r33 (debug-18): OnWeaponListChanged is a FULL native weapon (see the R*_FIXES.md changelogs)
    now = time.time()
    if _v33_now_in_match():
        # Never run the full rebuild in a match.  Callers treat None as
        # "later", which is exactly right - the incremental guise drive keeps
        # the visual live without touching the weapon list.
        return None
    if now - _V33_MELEE_REFRESH_AT[0] < _V33_MELEE_REBUILD_GAP:
        return None
    _V33_MELEE_REFRESH_AT[0] = now
    _v33_h = _v33_heavy('melee-refresh')
    try:
        refresh()
    finally:
        _v33_heavy_done(_v33_h)
    return True

def _v109_melee_visual_case_supported(case):
    """Check the actual same-case model contract, including heirloom safety."""
    if case is None:
        return False
    cls = type(case)
    label = (getattr(cls, '__name__', '') + '.' +
             getattr(cls, '__module__', '')).lower()
    model = getattr(case, 'model', None)
    model_label = (getattr(type(model), '__name__', '') + '.' +
                   getattr(type(model), '__module__', '')).lower()
    # Accept all melee case types: MeleeCase, DualMeleeCase, GunMeleeCase, HeirloomCase
    # HeirloomCase is a valid melee case type (just has extra features)
    is_melee_case = ('melee' in label or 'heirloom' in label)
    if not is_melee_case:
        return False
    if not callable(getattr(case, 'ChangeWeaponGuise', None)):
        return False
    if not callable(getattr(model, 'ChangePartModel', None)):
        return False
    left = getattr(case, 'lefthand_melee_model', None)
    if left is not None and not callable(getattr(left, 'ChangePartModel', None)):
        return False
    return True

def _v109_melee_visual_case_matches(case, item):
    """Verify all visual fields after a native same-GUID case rebuild.

    GUID/case presence alone is not readiness: native RefreshWeaponList and
    loadout transitions can construct a fresh case from older stored fields.
    Keep this readback cheap and side-effect free; the official guise-change
    transaction runs only when one of these authenticated values is stale.
    """
    try:
        equip_id = _v109_int(getattr(item, 'display_equip_id', 0), 0) or \
            _v109_int(getattr(item, 'equip_id', 0), 0)
        expected, replay = _v109_melee_visual_target_classes(equip_id)
        if not _v109_melee_visual_case_compatible(case, expected, replay):
            return False
        guise_id = _v109_int(getattr(item, 'guise_template_id', 0), 0)
        guise_item_id = _v109_int(
            getattr(item, 'display_guise_item_id', 0), 0)
        skin_id = _v109_int(getattr(item, 'skin_template_id', 0), 0)
        return bool(getattr(case, 'weapon_guid', None)) and \
            _v109_int(getattr(case, 'weapon_id', 0), 0) == equip_id and \
            _v109_int(getattr(case, 'body_weapon_id', 0), 0) == equip_id and \
            _v109_int(getattr(case, 'skin_id', 0), 0) == skin_id and \
            _v109_int(getattr(case, 'guise_id', 0), 0) == guise_id and \
            _v109_int(getattr(case, 'guise_item_id', 0), 0) == guise_item_id
    except Exception:
        return False

def _v109_melee_visual_equip_row(equip_id):
    """Return the official equip prototype for `equip_id`, or None.

    `equip_data.data` is the same table `EquipCaseFactory.Create` reads, so
    its `equip_case` value is the game's own class selector.
    """
    equip_id = _v109_int(equip_id, 0)
    if not equip_id:
        return None
    module = sys.modules.get('gclient.data.equip_data')
    data = getattr(module, 'data', None) if module is not None else None
    if data is None:
        state = _V109_MELEE_EQUIP_DATA
        now = time.time()
        if not state.get('failed') and now - state.get('retry', 0.0) >= 2.0:
            state['retry'] = now
            try:
                module = _import_module('gclient.data.equip_data')
                data = getattr(module, 'data', None)
            except Exception:
                data = None
            if data is None:
                state['failed'] = True
        if data is None:
            return None
    try:
        row = _v109_field(data, equip_id, None)
        if row is None:
            row = _v109_field(data, str(equip_id), None)
        return row
    except Exception:
        return None

def _v109_melee_visual_equip_case_code(equip_id):
    """Read the official equip row's `equip_case` code, or '' when unknown."""
    row = _v109_melee_visual_equip_row(equip_id)
    if row is None:
        return ''
    try:
        value = _v109_field(row, 'equip_case', '')
        if callable(value):
            value = value()
        if not isinstance(value, str):
            return ''
        return value
    except Exception:
        return ''

def _v109_melee_visual_case_class(code):
    """Resolve the exact class EquipCaseFactory.Create would build for `code`.

    RegisterEquipCaseClass registers every ``<Type>Case`` subclass in its own
    module under the bare type name, so the registry already holds the one
    authoritative class per equip_case code.  Nothing is constructed here and
    no fallback class is invented.
    """
    if not code:
        return None
    try:
        from gclient.gameplay.logic_base.equips.equip_case import EQUIP_CASE_DICT
    except Exception:
        module = sys.modules.get(
            'gclient.gameplay.logic_base.equips.equip_case')
        EQUIP_CASE_DICT = getattr(module, 'EQUIP_CASE_DICT', None) \
            if module is not None else None
    if not isinstance(EQUIP_CASE_DICT, dict):
        return None
    try:
        expected = EQUIP_CASE_DICT.get(code)
    except Exception:
        return None
    return expected if isinstance(expected, type) else None

def _v109_melee_visual_target_classes(equip_id):
    """Return (normal_class, replay_class); either may be None when unknown."""
    code = _v109_melee_visual_equip_case_code(equip_id)
    if not code:
        # Unknown data is not evidence of incompatibility; the model contract
        # checks below still apply.  Never guess a concrete class here.
        return None, None
    return (_v109_melee_visual_case_class(code),
            _v109_melee_visual_case_class('Replay' + code))

def _v109_melee_visual_replay_avatar(owner):
    """True when the official factory would build the `Replay<Code>` family.

    `EquipCaseFactory.Create` rewrites its `equip_case` code to "Replay%s" when
    the first positional argument (the case owner/avatar) has a truthy
    `is_replay_avatar`, and then looks that name up instead of the normal
    class.  In a normal match every combat avatar keeps that attribute set,
    so the class the game itself builds there is the Replay family, and a
    plan-MeleeCase check alone would reject the correct pairing.
    """
    if owner is None:
        return False
    try:
        return bool(getattr(owner, 'is_replay_avatar', False))
    except Exception:
        return False

def _v109_melee_visual_case_compatible(case, expected=None, replay=None):
    """Accept only a case class the official factory would itself construct.

    `expected` is the registered class behind the target equip's own
    `equip_case` code, and `replay` is the registered `Replay<Code>` variant.
    The comparison is an identity check against the registry (or a subclass
    of it), never a name substring: `MeleeCase` and `DualMeleeCase` are
    siblings over `WeaponCaseBase`, so neither may stand in for the other.

    Unknown data stays permissive - a missing registry entry is not evidence
    of incompatibility - but a *contradicted* class is always rejected.
    """
    if not _v109_melee_visual_case_supported(case):
        return False
    options = []
    for candidate in (expected, replay):
        if isinstance(candidate, type) and candidate not in options:
            options.append(candidate)
    if not options:
        return True
    for candidate in options:
        try:
            if isinstance(case, candidate):
                return True
        except Exception:
            continue
    return False

def _v109_melee_visual_equip_type(equip_id):
    """Read the official `equip_type` of an equip row, or None when unknown."""
    row = _v109_melee_visual_equip_row(equip_id)
    if row is None:
        return None
    try:
        value = _v109_field(row, 'equip_type', None)
        if callable(value):
            value = value()
        return _v109_int(value, None)
    except Exception:
        return None

def _v109_melee_visual_melee_type():
    """Return the official EquipmentType.MELEE constant, or None."""
    try:
        consts = sys.modules.get('gshare.consts')
        enum = getattr(consts, 'EquipmentType', None) if consts else None
        value = getattr(enum, 'MELEE', None) if enum is not None else None
        return _v109_int(value, None)
    except Exception:
        return None

def _v109_melee_visual_is_melee_item(item, equip_id):
    """Authenticate a constructed melee item without trusting one property.

    v44 - the previous form compared `equip_data[equip_id].equip_type` to
    EquipmentType.MELEE and rejected everything that did not match.  On device
    that rejected the picker's OWN output: `GetMeleeSkinRealEquipId` resolved a
    real melee skin to equip 580 / 141, whose official `equip_type` is 4, and
    `IsWeaponMelee` reads exactly that value as False (log:
    "equip=580 is_melee=False equip_type=4").  The gate then refused the item
    the game itself had just produced, and the equip never reached the hands.

    `equip_type` is the wrong question.  Equip 580 legitimately routes to a
    melee case - the same thing `EquipCaseFactory.Create` proves at runtime,
    because it builds the case from `equip_data[weapon_id].equip_case`.  So
    authenticate with that selector instead: accept only when the official
    `equip_case` code names a melee-family case class.  This is game-owned
    data, it accepts 580/141, and it still rejects a non-melee equip.

    The native `is_melee` property and the equip_type match both remain as
    earlier, cheaper acceptances.
    """
    try:
        if bool(getattr(item, 'is_melee', False)):
            return True
    except Exception:
        pass
    if not equip_id:
        return False
    melee_type = _v109_melee_visual_melee_type()
    equip_type = _v109_melee_visual_equip_type(equip_id)
    if melee_type is not None and equip_type is not None:
        if equip_type == melee_type:
            return True
    # Authoritative route: the game's own case selector for this equip. Whatever
    # EquipCaseFactory.Create would build from `equip_case` decides this, so the
    # check can never disagree with what the runtime actually constructs.
    try:
        code = _v109_melee_visual_equip_case_code(equip_id)
        if code:
            cls = _v109_melee_visual_case_class(code)
            if cls is not None:
                mro = getattr(cls, '__mro__', ()) or ()
                for base in mro:
                    name = getattr(base, '__name__', '')
                    if name in ('MeleeCase', 'HeirloomCase',
                                'SamuraiSwordCase', 'DualMeleeCase'):
                        return True
            label = str(code).lower()
            if 'melee' in label or label in (
                    'samuraisword', 'heirloom', 'commonmelee'):
                return True
    except Exception:
        pass
    return False

def _v109_melee_visual_case_class_name(equip_id):
    """Human-readable target class name(s) for diagnostics."""
    expected, replay = _v109_melee_visual_target_classes(equip_id)
    names = [getattr(cls, '__name__', None) for cls in (expected, replay)]
    names = [name for name in names if name]
    return '/'.join(names) if names else None

def _v109_melee_visual_case_type_names(player, guid):
    """Actual held-case type names on both models, for diagnostics only."""
    names = []
    try:
        for model in (getattr(player, 'hand_model', None),
                      getattr(player, 'model', None)):
            cases = getattr(model, 'weapon_dict', None) if model is not None else None
            case = cases.get(guid) if cases is not None else None
            names.append(type(case).__name__ if case is not None else None)
    except Exception:
        return tuple()
    return tuple(names)

def _v109_melee_visual_case_accepts_change(case, equip_id):
    """True when this held case can itself express the requested change.

    The official game never compares case *types* when it changes an
    appearance.  `HudGunSkinComponent.ChangeGunGuise` takes whatever case is
    current (`GetCurWeaponCase()`) and calls `ChangeWeaponGuise` on it, and
    `MeleeCase`/`DualMeleeCase`/`HeirloomCase` all re-derive the body model
    from the guise template's own `replace_equip_id`.  A held `MeleeCase`
    therefore renders a dual/heirloom appearance correctly, and refusing the
    pairing made the build stricter than the game - the r4/r5 in-match
    refusals came from exactly that.

    What must still be proven is that the change will actually take effect:
    a case frozen to a different body equip, or with no model to repaint,
    cannot show the new appearance and is still refused.
    """
    if not _v109_melee_visual_case_supported(case):
        # Still a melee-family object: a gun case re-derives from a gun guise
        # template and can never show a melee appearance, which is what the
        # official melee warehouse avoids by resolving GetMeleeWeaponCase().
        return False
    # NOTE: do not compare `case.weapon_id` with the target equip here.  That
    # field holds the body equip the case is CURRENTLY on; before
    # ChangeWeaponGuise runs it legitimately differs from the target (the r6
    # device log showed weapon_id=16 against target_equip=132 for exactly this
    # reason).  Requiring them to match up front is circular.  ChangeWeaponGuise
    # itself assigns weapon_id from the guise template's replace_equip_id, and
    # the post-change body readback already verifies the result.
    return True

def _v109_melee_visual_case_weapon_ids(player, guid):
    """Held-case body weapon ids on both models, for diagnostics only."""
    values = []
    try:
        for model in (getattr(player, 'hand_model', None),
                      getattr(player, 'model', None)):
            cases = getattr(model, 'weapon_dict', None) if model is not None else None
            case = cases.get(guid) if cases is not None else None
            values.append(_v109_int(getattr(case, 'weapon_id', 0), 0)
                          if case is not None else None)
    except Exception:
        return tuple()
    return tuple(values)

def _v109_melee_visual_preflight_cases(player, guid, equip_id=0):
    """Verify the held case can express the change; never veto on class alone.

    Returns True when every present case can take the appearance.  The target
    class is reported by the caller for diagnostics only, because the game
    itself does not gate appearance changes on it.
    """
    try:
        seen = False
        for model in (getattr(player, 'hand_model', None),
                      getattr(player, 'model', None)):
            cases = getattr(model, 'weapon_dict', None) if model is not None else None
            if cases is None:
                continue
            case = cases.get(guid)
            if case is None:
                continue
            seen = True
            if not _v109_melee_visual_case_accepts_change(case, equip_id):
                return False
        return seen or True
    except Exception:
        return False

_V2137M_BAD_PAIRS = set()

def _v109_melee_visual_change_cases(player, guid, item, refresh=True):
    # LEVI rev 23 (vc253): def-site guard + containment (see assembler).
    _v2137m_eid = 0
    # v10.13.3-r35 (debug-20): an async-retry episode (a previous miss
    # parked this item for the 0.75 s pump) stops re-running the
    # expensive native refresh after its ONE retry chance - debug-20
    # showed each retry re-running the 0.5-20 s OnWeaponListChanged
    # rebuild (the in-match lag).
    try:
        _v35_iid = (_v109_int(getattr(item, 'item_id', 0), 0)
                    or _V2101_MELEE_LAST_ITEM[0])
        _v35_key = (guid, _v35_iid) if guid else _v35_iid
        if (refresh and _v35_iid
                and _V34_MELEE_ASYNC_TRIES.get(_v35_key, 0) >= 3):
            refresh = False
    except Exception:
        pass
    try:
        _v2137m_eid = _v109_int(
            getattr(item, 'display_equip_id', 0), 0) or _v109_int(
            getattr(item, 'equip_id', 0), 0)
        if guid and _v2137m_eid and (guid, _v2137m_eid) in _V2137M_BAD_PAIRS:
            return False
    except Exception:
        pass
    try:
        return _v2137m_cases_inner(player, guid, item, refresh)
    except Exception as _v2137m_exc:
        try:
            _v2137m_txt = str(_v2137m_exc) or repr(_v2137m_exc)
            if 'Model Not Found' in _v2137m_txt:
                if guid and _v2137m_eid:
                    if len(_V2137M_BAD_PAIRS) < 64:
                        _V2137M_BAD_PAIRS.add((guid, _v2137m_eid))
                    try:
                        _fk = (guid, _v2137m_eid)
                        _V109_MELEE_VISUAL_FAILED[_fk] = _V109_MELEE_VISUAL_FAILED.get(_fk, 0) + 1
                    except Exception:
                        pass
                _plog('[V2137M] melee model missing - pair retired: %s'
                      % (_v2137m_txt[:120],))
            else:
                _plog('[V2137M] melee case refresh contained: %r'
                      % (_v2137m_exc,))
        except Exception:
            pass
        return False

def _v2137m_cases_inner(player, guid, item, refresh=True):
    """Apply one item's authentic visual fields to existing compatible cases.

    Official AddWeapon initializes cases which were missing.  Pre-existing
    normal/dual/replay melee cases instead use their official ChangeWeaponGuise
    path, avoiding DestroyWeapon and preserving current/next weapon prediction.
    """
    try:
        equip_id = _v109_int(getattr(item, 'display_equip_id', 0), 0) or \
            _v109_int(getattr(item, 'equip_id', 0), 0)
        guise_id = _v109_int(getattr(item, 'guise_template_id', 0), 0)
        guise_item_id = _v109_int(getattr(item, 'display_guise_item_id', 0), 0)
        skin_id = _v109_int(getattr(item, 'skin_template_id', 0), 0)
        if not guid or not equip_id:
            return False
        # v10.12.2-perfr3: stop the retry storm for a permanent failure.
        # `refresh=True` means the caller asked for a genuine native rebuild,
        # which is the only thing that can change the outcome - so honour it.
        # Only block if failure count exceeds threshold.
        _fk = (guid, equip_id)
        if not refresh and _V109_MELEE_VISUAL_FAILED.get(_fk, 0) >= _V109_MELEE_VISUAL_MAX_FAILURES:
            return False
        _V109_MELEE_VISUAL_FAILED.pop(_fk, None)
        expected, replay = _v109_melee_visual_target_classes(equip_id)
        models = []
        existing = []
        for model in (getattr(player, 'hand_model', None),
                      getattr(player, 'model', None)):
            cases = getattr(model, 'weapon_dict', None) if model is not None else None
            if cases is None:
                continue
            models.append((model, cases))
            case = cases.get(guid)
            if case is not None:
                if not _v109_melee_visual_case_accepts_change(case, equip_id):
                    raise RuntimeError(
                        'held case cannot express the appearance for equip %d '
                        '(type=%s weapon_id=%r target=%d)'
                        % (equip_id, type(case).__name__,
                           getattr(case, 'weapon_id', None), equip_id))
                existing.append((cases, case))
        if not models:
            return False
        # a rebuilt case means a fresh chance: drop stale failure memos
        if _V109_MELEE_VISUAL_FAILED:
            _alive = set()
            for _m, _cases in models:
                for _g in list(_cases.keys())[:64]:
                    _alive.add(_g)
            for _k in [k for k in _V109_MELEE_VISUAL_FAILED if k[0] not in _alive]:
                _V109_MELEE_VISUAL_FAILED.pop(_k, None)
        # v10.13.3-r33 (debug-18): a same-GUID case that already exists on
        # every model needs NO OnWeaponListChanged - the direct field writes
        # below ARE the official same-case transaction (training-proven).
        # The full native refresh runs ONLY to create a missing case, and
        # when it still cannot (in-match builds are async) the failure
        # lands HERE, before any field write: the caller's rollback is then
        # a pure backpack restore that cannot leave a half-swapped no-case
        # (the invisible melee), and the r33 cooldown stops the rollback
        # from re-running the multi-second refresh (the 7-9 s stalls).
        #
        # v44: distinguish "declined (cooldown, retry later)" from "ran and
        # failed".  None means the rebuild was NOT attempted, so nothing can
        # have gone wrong - return a retry-later result instead of a failure
        # so the caller keeps the equip and the pump tries again.
        if (refresh
                and any(cases.get(guid) is None
                        for _model, cases in models)):
            _v44_refreshed = _v109_melee_visual_refresh(player)
            if _v44_refreshed is None:
                raise _V44_MELEE_RETRY_LATER()
            if not _v44_refreshed:
                return False
            # Re-collect any cases constructed during refresh.
            existing = []
            for _model, cases in models:
                c = cases.get(guid)
                if c is not None:
                    if not _v109_melee_visual_case_accepts_change(c, equip_id):
                        raise RuntimeError(
                            'held case cannot express equip %d (type=%s)'
                            % (equip_id, type(c).__name__))
                    existing.append((cases, c))
        # r64: update every live case FIRST (e.g. FPS case exists while TPS is
        # still async-loading) using _v2101_melee_guise_ready (guise_template_data
        # is a bound method, never None -> caused NoneType.IsValid).
        _ready_fn = globals().get('_v2101_melee_guise_ready')
        for cases, case in existing:
            if cases.get(guid) is not case:
                continue
            case.weapon_id = equip_id
            case.body_weapon_id = equip_id
            case.skin_id = skin_id
            _v64_can_guise = (
                bool(_ready_fn(case)) if callable(_ready_fn)
                else (getattr(case, 'guise_template_data', None) is not None))
            _v2101_guise_exc = None
            if _v64_can_guise:
                try:
                    case.ChangeWeaponGuise(guise_id or None,
                                           guise_item_id or None)
                except AttributeError as _v2101_exc_tmp:
                    _v2101_guise_exc = _v2101_exc_tmp
            if not _v64_can_guise or _v2101_guise_exc is not None:
                if not _v2101_melee_guise_fallback(
                        case, equip_id, skin_id, guise_id, guise_item_id,
                        _v2101_guise_exc):
                    raise RuntimeError(
                        'official melee guise fallback refused case=%s'
                        % (type(case).__name__,))
            case.guise_item_id = guise_item_id or None
        for cases, case in existing:
            if cases.get(guid) is not case:
                continue
            if _v109_int(getattr(case, 'weapon_id', 0), 0) != equip_id:
                raise RuntimeError('case equip readback mismatch')
            if _v109_int(getattr(case, 'body_weapon_id', 0), 0) != equip_id:
                raise RuntimeError('case body-equip readback mismatch')
            if _v109_int(getattr(case, 'guise_id', 0), 0) != guise_id:
                raise RuntimeError('case guise readback mismatch')
            if _v109_int(getattr(case, 'guise_item_id', 0), 0) != guise_item_id:
                raise RuntimeError('case guise-item readback mismatch')
        try:
            driver = globals().get('_v44_melee_drive_official_model')
            if callable(driver):
                for cases, case in existing:
                    if cases.get(guid) is not case:
                        continue
                    driver(case)
        except Exception:
            pass
        # r64: if any sibling model still lacks guid (async in-match build or
        # refresh=False), keep the completed backpack swap and queue a smooth
        # retry instead of raising RuntimeError and rolling back into recovery=True.
        _missing_any = any(cases.get(guid) is None for _model, cases in models)
        if _missing_any:
            try:
                _v34_iid = (_v109_int(getattr(item, 'item_id', 0), 0)
                            or _V2101_MELEE_LAST_ITEM[0])
                _v34_key = (guid, _v34_iid) if guid else _v34_iid
                if len(_V34_MELEE_ASYNC_TRIES) >= 64:
                    for _oldk in list(_V34_MELEE_ASYNC_TRIES.keys())[:32]:
                        if _oldk != _v34_key:
                            _V34_MELEE_ASYNC_TRIES.pop(_oldk, None)
                if _v34_iid and _V34_MELEE_ASYNC_TRIES.get(_v34_key, 0) < 12:
                    _V34_MELEE_ASYNC_TRIES[_v34_key] = (
                        _V34_MELEE_ASYNC_TRIES.get(_v34_key, 0) + 1)
                    _V34_MELEE_ASYNC_WAIT[0] = time.time() + 1.5
                    _V34_MELEE_ASYNC_ITEM[0] = _v34_iid
                elif _v34_iid and not existing:
                    _V2101_MELEE_ITEM_BLOCK[_v34_iid] = time.time()
                    _V34_MELEE_ASYNC_TRIES.pop(_v34_key, None)
                    return False
            except Exception:
                pass
            _v109_log(('visual-async-deferred', guid, len(existing)),
                      'native melee visual async case pending guid=%r '
                      'updated=%d (equip retained; retry scheduled)'
                      % (guid, len(existing)), 2)
            return 'deferred'
        try:
            _v33_ok_iid = (_v109_int(getattr(item, 'item_id', 0), 0)
                           or _V2101_MELEE_LAST_ITEM[0])
            if _v33_ok_iid:
                _V33_MELEE_FAILS.pop(_v33_ok_iid, None)
                _V34_MELEE_ASYNC_TRIES.pop(_v33_ok_iid, None)
                _V34_MELEE_ASYNC_TRIES.pop((guid, _v33_ok_iid), None)
        except Exception:
            pass
        return True
    except _V44MeleeRetryLater:
        try:
            _v44_iid = (_v109_int(getattr(item, 'item_id', 0), 0)
                        or _V2101_MELEE_LAST_ITEM[0])
            if _v44_iid:
                _V34_MELEE_ASYNC_WAIT[0] = time.time() + 1.0
                _V34_MELEE_ASYNC_ITEM[0] = _v44_iid
                _v109_log(('visual-refresh-declined', _v44_iid),
                          'native melee visual item=%d native rebuild '
                          'declined by cooldown; equip retained, retry queued'
                          % _v44_iid, 2)
        except Exception:
            pass
        return 'deferred'
    except Exception as exc:
        # v2.101: park the failing item for 20s.  The caller uses
        # refresh=True, which deliberately bypasses _V109_MELEE_VISUAL_FAILED,
        # so without this the 0.75s tick retries forever.  The authenticated
        # equip is NOT rolled back for a cosmetic-only case failure.
        try:
            _v2101_iid = (_v109_int(getattr(item, 'item_id', 0), 0)
                          or _V2101_MELEE_LAST_ITEM[0])
            if (_v2101_iid
                    and time.time() >= _V34_MELEE_ASYNC_WAIT[0]):
                _V2101_MELEE_ITEM_BLOCK[_v2101_iid] = time.time()
        except Exception:
            pass
        # v10.12.2-perfr3: remember that this (guid, equip) pair cannot be
        # expressed, so the game-thread tick stops retrying it every 0.75 s.
        # Cleared when the native case object changes, or by force=True.
        try:
            if time.time() >= _V34_MELEE_ASYNC_WAIT[0]:
                _V109_MELEE_VISUAL_FAILED[(guid, equip_id)] = repr(exc)
        except Exception:
            pass
        # v10.13.3-r33: count the strike; 3 failures park the item until a
        # scene change instead of retrying for the whole match.
        try:
            _v33_bad_iid = (_v109_int(getattr(item, 'item_id', 0), 0)
                            or _V2101_MELEE_LAST_ITEM[0])
            if (_v33_bad_iid
                    and time.time() >= _V34_MELEE_ASYNC_WAIT[0]):
                _V33_MELEE_FAILS[_v33_bad_iid] = (
                    _V33_MELEE_FAILS.get(_v33_bad_iid, 0) + 1)
        except Exception:
            pass
        _v109_log(('visual-same-case-error', guid, repr(exc)),
                  'native melee same-case visual update guid=%r error=%r'
                  % (guid, exc), 2)
        return False

def _v109_melee_visual_repair_cases(player, reason='ui', force=False,
                                    min_interval=0.75,
                                    rate_field='case_repair_at'):
    """Add only missing native cases for our active genuine-GUID visual.

    RefreshWeaponList is incremental and does not destroy existing cases.  A
    single bounded refresh can therefore repair the FPS/TPS case required by
    the refit UI without repeating the expensive apply-time case rebuild.
    """
    backpack = getattr(player, 'backpack', None)
    key = (id(player), id(backpack))
    record = _V109_MELEE_VISUAL.get(key)
    if not record or not record.get('preserve_guid'):
        return None
    guid = record.get('new_guid')
    try:
        if (backpack.GetMeleeWeapon() != guid
                or _v109_melee_visual_get(backpack, guid)
                is not record.get('new_item')):
            return None
        missing = []
        for label, model in (('fps', getattr(player, 'hand_model', None)),
                             ('tps', getattr(player, 'model', None))):
            if model is None:
                continue
            cases = getattr(model, 'weapon_dict', None)
            if cases is not None and guid not in cases:
                missing.append(label)
        now = time.time()
        if ((force or missing)
                and now - record.get(rate_field, 0.0) >= min_interval):
            # Set the rate-limit marker before the native call so a reentrant
            # UI observer cannot start another refresh in the same frame.
            record[rate_field] = now
            if not _v109_melee_visual_refresh(player):
                # v10.13.3-r33: the refresh cooldown (stall relief)
                # declined; a later repair tick retries - not an error.
                return record
            _v109_log(('visual-case-repair', record.get('item_id'), reason,
                       tuple(missing), bool(force)),
                      'native melee incremental case repair item=%d reason=%s '
                      'missing=%r forced=%s' % (
                          record.get('item_id'), reason, missing, force), 2)
        return record
    except Exception as exc:
        _v109_log(('visual-case-repair-error', record.get('item_id'), reason,
                   repr(exc)),
                  'native melee incremental case repair item=%d reason=%s '
                  'error=%r' % (record.get('item_id'), reason, exc), 2)
        raise

def _v109_melee_ui_case_precheck(kind):
    """Prevent the injected melee UI from dereferencing a missing native case."""
    if not _v109_category_enabled('melee'):
        return True
    _root, player = _v109_melee_visual_player()
    if player is None:
        return True
    backpack = getattr(player, 'backpack', None)
    record = _V109_MELEE_VISUAL.get((id(player), id(backpack)))
    if not record or not record.get('preserve_guid'):
        return True
    try:
        _v109_melee_visual_repair_cases(player, reason=kind)
        getter_name = ('GetCurWeaponCase' if kind == 'enter-refit'
                       else 'GetMeleeWeaponCase')
        getter = getattr(player, getter_name, None)
        case = getter() if callable(getter) else None
        if case is None:
            # EnterGunRefit may need a missing current gun case rather than the
            # melee case.  The same official incremental refresh adds any
            # missing backpack case; it still performs no destruction.
            _v109_melee_visual_repair_cases(
                player, reason=kind + '-required', force=True)
            case = getter() if callable(getter) else None
        if case is None:
            _v109_log(('visual-ui-case-blocked', record.get('item_id'), kind),
                      'native melee UI kind=%s held safely: required genuine '
                      'case remains unavailable' % kind, 2)
            return False
        if kind == 'enter-refit':
            # Official EnterGunRefit can skip its slot fallback and later read
            # hand_model.weapon_case.body_weapon_id directly.  Never invent a
            # raise for a stale/partially raised current case; its next genuine
            # native take owns that lifecycle.
            hand = getattr(player, 'hand_model', None)
            current_guid = (getattr(player, 'cur_spec_weapon_guid', '')
                            or getattr(player, 'cur_weapon_guid', ''))
            case_guid = getattr(case, 'weapon_guid', '')
            if hand is not None and current_guid and case_guid == current_guid \
                    and getattr(hand, 'weapon_case', None) is not case:
                _v109_log(('visual-refit-binding-blocked', record.get('item_id')),
                          'native melee refit held safely until official '
                          'current-case binding is healthy', 2)
                return False
        return True
    except Exception as exc:
        _v109_log(('visual-ui-case-error', record.get('item_id'), kind,
                   repr(exc)),
                  'native melee UI kind=%s precheck failed safely: %r'
                  % (kind, exc), 2)
        return False

def _v109_melee_visual_rebind(player, from_guid, to_guid):
    """Keep native current/next prediction attached to a replacement melee.

    Official PlayerCombatAvatarMember.OnWeaponListChanged first corrects stale
    GUIDs, then CorrectCurrentWeapons falls back to WEAPON_1/WEAPON_2 when the
    current melee GUID was removed.  Rebind before that refresh whenever (and
    only when) the prediction still points at our replaced GUID.  The explicit
    True argument selects ChangeWeaponClientAhead's server-notified branch:
    local-only injected GUIDs are never sent through ClientChangeWeapon.
    """
    if not from_guid or from_guid == to_guid:
        return True
    target = to_guid or ''
    try:
        if getattr(player, 'next_weapon_guid', None) == from_guid:
            player.next_weapon_guid = target
        if getattr(player, 'cur_weapon_guid', None) != from_guid:
            return True
        changer = getattr(player, 'ChangeWeaponClientAhead', None)
        if not callable(changer):
            raise RuntimeError('official current-weapon rebind unavailable')
        changer(target, True)
        if getattr(player, 'cur_weapon_guid', None) != target:
            raise RuntimeError('current-weapon rebind readback mismatch')
        _v109_log(('visual-rebind', from_guid, target),
                  'native melee current/next rebound without server RPC',
                  1)
        return True
    except Exception as exc:
        _v109_log(('visual-rebind-error', from_guid, target, repr(exc)),
                  'native melee current/next rebind failed: %r' % (exc,), 2)
        return False

def _v53_melee_visual_refresh_ok(player, guid, item):
    """Cosmetic case refresh for a RESTORE, without ever forcing a rebuild.

    r53.  'original same-case visual restore failed' came from here:
    _v109_melee_visual_change_cases(..., refresh=True) ->
    _v2137m_cases_inner -> _v109_melee_visual_refresh, which returns None
    (declined) whenever _v33_now_in_match() -- so in a match the restore
    could never succeed and every restore attempt wrote a RuntimeError line.
    The device log carries that line at the exact moment of a 5.22 s stall.

    A restore only has to put the genuine item back in the backpack; that
    transaction has already completed by the time we get here.  The case
    fields are cosmetic and the game rebuilds cases on its own weapon-list
    events, so in a match we run with refresh=False and let the pending
    _V44 retry/live-case reskin land it.  Out of a match the full rebuild is
    cheap and still runs.
    """
    try:
        in_match = bool(_v33_now_in_match())
    except Exception:
        in_match = False
    try:
        return bool(_v109_melee_visual_change_cases(
            player, guid, item, refresh=not in_match))
    except _V44MeleeRetryLater:
        # Declined rebuild is not a failure - the backpack restore already
        # landed and the cosmetic retry is queued.
        return True
    except Exception:
        return False

def _v109_melee_visual_restore_preserved(player, backpack, key, record,
                                         reason='restore', refresh=True):
    """Restore a visual clone while its genuine server GUID stays unchanged."""
    old_guid = record.get('old_guid')
    old_item = record.get('old_item')
    new_item = record.get('new_item')
    slot = record.get('slot')
    try:
        slots = backpack.slots
        current = _v109_melee_visual_get(backpack, old_guid)
        occupant = slots.get(slot)
        if (occupant not in (old_guid, '', None)
                or (occupant in ('', None) and current is new_item)):
            # A different genuine equip or deliberate empty slot is newer
            # state.  Remove only our unslotted clone, never the genuine item.
            if current is new_item:
                backpack.Remove(old_guid)
            _V109_MELEE_VISUAL.pop(key, None)
            _v109_log(('visual-preserved-genuine-slot-wins',
                       record.get('item_id'), reason),
                      'native melee visual preserved genuine later slot item=%d '
                      'reason=%s' % (record.get('item_id'), reason), 1)
            return True
        if current is old_item:
            # The authentic baseline is already back.  Finish a previously
            # interrupted same-case visual restoration before retiring the
            # record; refresh=False means the caller is about to apply anew.
            if refresh and occupant == old_guid and not \
                    _v53_melee_visual_refresh_ok(player, old_guid, old_item):
                raise RuntimeError('original same-case visual restore failed')
            _V109_MELEE_VISUAL.pop(key, None)
            return True
        if current is not new_item:
            if current is None and occupant == old_guid:
                # Complete a partially restored same-GUID transaction only.
                if not backpack.Add(old_item):
                    raise RuntimeError('native backpack refused original melee')
                slots[slot] = old_guid
                if _v109_melee_visual_get(backpack, old_guid) is not old_item:
                    raise RuntimeError('original melee identity was not restored')
                if refresh and not _v53_melee_visual_refresh_ok(
                        player, old_guid, old_item):
                    raise RuntimeError('original same-case visual restore failed')
            # A genuine same-GUID rebuild, genuine empty slot, or a different
            # genuine occupant is newer state and must not be overwritten.
            _V109_MELEE_VISUAL.pop(key, None)
            _v109_log(('visual-preserved-genuine-wins', record.get('item_id'), reason),
                      'native melee visual preserved genuine later state item=%d reason=%s'
                      % (record.get('item_id'), reason), 1)
            return True
        removed = backpack.Remove(old_guid)
        if removed is not new_item:
            raise RuntimeError('visual clone removal identity mismatch')
        if not backpack.Add(old_item):
            # Best-effort reversal to the still-valid visual clone; retain the
            # record so a later OFF can retry the authentic restoration.
            backpack.Add(new_item)
            slots[slot] = old_guid
            raise RuntimeError('native backpack refused original melee')
        slots[slot] = old_guid
        if _v109_melee_visual_get(backpack, old_guid) is not old_item:
            raise RuntimeError('original melee identity was not restored')
        if refresh and not _v53_melee_visual_refresh_ok(
                player, old_guid, old_item):
            raise RuntimeError('original same-case visual restore failed')
        _V109_MELEE_VISUAL.pop(key, None)
        _v109_log(('visual-preserved-restored', record.get('item_id'), reason),
                  'native melee visual restored genuine item/GUID item=%d reason=%s'
                  % (record.get('item_id'), reason), 1)
        return True
    except Exception as exc:
        _v109_log(('visual-preserved-restore-error', record.get('item_id'), repr(exc)),
                  'native melee preserved-GUID restore item=%d reason=%s error=%r'
                  % (record.get('item_id'), reason, exc), 2)
        return False

def _v109_melee_visual_restore(key, reason='restore', refresh=True):
    """Restore only our active swap; a later genuine slot occupant wins."""
    record = _V109_MELEE_VISUAL.get(key)
    if not record:
        return False
    player_ref = record.get('player_ref')
    backpack_ref = record.get('backpack_ref')
    player = player_ref() if callable(player_ref) else None
    backpack = backpack_ref() if callable(backpack_ref) else None
    if player is None or backpack is None:
        _V109_MELEE_VISUAL.pop(key, None)
        return True
    old_guid = record.get('old_guid')
    old_item = record.get('old_item')
    new_guid = record.get('new_guid')
    new_item = record.get('new_item')
    slot = record.get('slot')
    if record.get('preserve_guid'):
        return _v109_melee_visual_restore_preserved(
            player, backpack, key, record, reason, refresh=refresh)
    try:
        slots = backpack.slots
        current_slot = slots.get(slot)
        current_new = _v109_melee_visual_get(backpack, new_guid)
        current_old = _v109_melee_visual_get(backpack, old_guid)
        if current_slot == old_guid and current_old is old_item \
                and current_new is not new_item:
            # A prior restore may have completed the backpack transaction but
            # failed its current-weapon rebind.  Finish that native contract
            # before retiring the record; never leave a stale injected GUID.
            if not _v109_melee_visual_rebind(player, new_guid, old_guid):
                return False
            _V109_MELEE_VISUAL.pop(key, None)
            return True
        genuine_other = current_slot not in (new_guid, old_guid, '', None)
        genuine_old = (bool(old_guid) and current_slot == old_guid
                       and current_old is not old_item)
        genuine_empty = (current_slot in ('', None)
                         and current_new is not new_item
                         and current_old is not old_item)
        if genuine_other or genuine_old or genuine_empty:
            # Do not overwrite a genuine later equip.  Our now-unslotted item
            # can still be removed by identity without touching that equip.
            if current_new is new_item:
                backpack.Remove(new_guid)
            _V109_MELEE_VISUAL.pop(key, None)
            _v109_log(('visual-genuine-wins', record.get('item_id'), reason),
                      'native melee visual restore item=%d reason=%s: '
                      'genuine later slot preserved' % (record.get('item_id'), reason), 1)
            return True
        if current_new is new_item:
            backpack.Remove(new_guid)
        elif slots.get(slot) == new_guid:
            slots[slot] = ''
        if old_item is not None:
            if _v109_melee_visual_get(backpack, old_guid) is None:
                if not backpack.Add(old_item):
                    raise RuntimeError('native backpack refused original melee')
            if _v109_melee_visual_get(backpack, old_guid) is not old_item:
                raise RuntimeError('original melee identity was not restored')
            slots[slot] = old_guid
        restored = (slots.get(slot) == old_guid and
                    (old_item is None or
                     _v109_melee_visual_get(backpack, old_guid) is old_item))
        if not restored:
            raise RuntimeError('native melee slot restore readback mismatch')
        if not _v109_melee_visual_rebind(player, new_guid, old_guid):
            raise RuntimeError('native melee current-weapon restore failed')
        if refresh:
            _v109_melee_visual_refresh(player)
        _V109_MELEE_VISUAL.pop(key, None)
        _v109_log(('visual-restored', record.get('item_id'), reason),
                  'native melee visual restored item=%d reason=%s'
                  % (record.get('item_id'), reason), 1)
        return True
    except Exception as exc:
        _v109_log(('visual-restore-error', record.get('item_id'), repr(exc)),
                  'native melee visual restore item=%d reason=%s error=%r'
                  % (record.get('item_id'), reason, exc), 2)
        return False

def _v109_melee_visual_restore_all_on_game(reason='restore', player=None,
                                           refresh=True):
    restored = False
    for key, record in list(_V109_MELEE_VISUAL.items())[:8]:
        if player is not None:
            reference = record.get('player_ref')
            owner = reference() if callable(reference) else None
            if owner is not player:
                continue
        restored = _v109_melee_visual_restore(
            key, reason, refresh=refresh) or restored
    return restored

def _v109_melee_visual_restore_all(reason='restore', player=None, refresh=True):
    """Queue OFF restoration with applies, never from the worker thread."""
    return _v109_native_game_dispatch(
        'v109-melee-visual-restore', _v109_melee_visual_restore_all_on_game,
        reason, player, refresh)

def _v109_melee_visual_apply_on_game(item_id=None):
    # LEVI rev 23 (vc253): containment AT THE DEF SITE - the watchers bind
    # this reference at install time, so a trailing redefinition could not
    # intercept it (the vc252 lesson). Never raises out of the game pump;
    # the rollback logic inside is untouched.
    try:
        return _v2137m_apply_inner(item_id)
    except Exception as _v2137m_exc:
        try:
            _plog('[V2137M] melee visual apply contained: %r'
                  % (_v2137m_exc,))
        except Exception:
            pass
        return False
