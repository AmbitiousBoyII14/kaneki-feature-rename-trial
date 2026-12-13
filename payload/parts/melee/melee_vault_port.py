# v2.100 reference port: NATIVE MELEE SKIN VAULT (restored)
# Ported verbatim from levi_src_v2.100_exec.zip.  These 26 names were
# retired by the v10.12.2 unlock-trim; the melee picker in MENU_PORT.h
# stayed, so melee skins were unreachable.  The category key is the new
# scoped bUnlockMelee toggle; the broad retired master switch and the
# weapon/gun observer installers stay retired.  No C++/UI redesign.

_V109_MELEE_RECEIVER_DEPTH = [0]

def _v109_melee_visual_sync_current_case(player):
    """Read current-case identity without forcing a native weapon raise.

    Same-GUID cosmetic changes keep the existing current case.  A readback is
    sufficient; RaiseCurWeaponByCurWeaponGuid is not a visual-refresh API.
    """
    try:
        hand = getattr(player, 'hand_model', None)
        cases = getattr(hand, 'weapon_dict', None) if hand is not None else None
        if cases is None:
            return False
        guid = (getattr(player, 'cur_spec_weapon_guid', '')
                or getattr(player, 'cur_weapon_guid', ''))
        current = cases.get(guid) if guid else None
        return current is not None and getattr(hand, 'weapon_case', None) is current
    except Exception:
        return False

def _v109_melee_kill_avatar_factory(previous):
    """Let the official melee KillAvatar comparison see the local guise.

    The genuine server caster/damage payload is otherwise untouched.  Only
    the verified current injected melee's cosmetic lobby item is aligned;
    WeaponCaseBase then reads its own authentic kill sound/effect fields.
    """
    def wrapper(self, caster, target, critical_spell, *args, **kwargs):
        try:
            verified = _v109_melee_kill_avatar_case(self)
            if verified and caster is not None:
                record, case = verified
                item_id = _v109_int(record.get('item_id'), 0)
                old_item = _mapping_get(caster, 'guise_item_id', None)
                if (item_id and old_item != item_id
                        and _mapping_set(caster, 'guise_item_id', item_id)):
                    _v109_log(('kill-avatar-native', item_id,
                               getattr(case, 'guise_id', 0), old_item),
                              'native melee KillAvatar guise aligned item=%d '
                              'template=%r previous=%r; official sound/effect '
                              'comparison preserved'
                              % (item_id, getattr(case, 'guise_id', 0),
                                 old_item), 2)
        except Exception as exc:
            _v109_log(('kill-avatar-error', repr(exc)),
                      'native melee KillAvatar cosmetic alignment skipped: %r'
                      % (exc,), 1)
        return previous(self, caster, target, critical_spell, *args, **kwargs)
    return wrapper

def _v109_melee_visual_target_class(equip_id):
    """Return the official class for an equip id and whether it is provable."""
    expected, replay = _v109_melee_visual_target_classes(equip_id)
    return expected, expected is not None

def _v109_melee_visual_equip_row_for_type(equip_id):
    """Return the official equip prototype row for `equip_id` (alias)."""
    return _v109_melee_visual_equip_row(equip_id)

def _v109_melee_ui_case_factory(previous, kind):
    def wrapper(*args, **kwargs):
        if not _v109_melee_ui_case_precheck(kind):
            return None
        try:
            return previous(*args, **kwargs)
        except AttributeError as exc:
            # The official melee window and refit entry dereference these two
            # fields directly.  Contain only that exact injected-case failure;
            # every genuine path and every unrelated exception propagates.
            expected = ("'NoneType' object has no attribute 'weapon_id'"
                        if kind != 'enter-refit' else
                        "'NoneType' object has no attribute 'body_weapon_id'")
            if str(exc) != expected:
                raise
            _root, player = _v109_melee_visual_player()
            backpack = getattr(player, 'backpack', None)
            record = _V109_MELEE_VISUAL.get((id(player), id(backpack)))
            if not record or not record.get('preserve_guid'):
                raise
            _v109_log(('visual-ui-case-contained', record.get('item_id'), kind),
                      'native melee UI kind=%s contained missing-case failure '
                      'without a substitute case' % kind, 2)
            return None
    return wrapper

def _v109_melee_case_get_factory(previous, kind):
    """Repair an active injected case only after the native getter misses."""
    def wrapper(player, *args, **kwargs):
        case = previous(player, *args, **kwargs)
        if case is not None or not _v109_category_enabled('melee'):
            return case
        backpack = getattr(player, 'backpack', None)
        record = _V109_MELEE_VISUAL.get((id(player), id(backpack)))
        if not record or not record.get('preserve_guid'):
            return case
        try:
            _v109_melee_visual_repair_cases(
                player, reason=kind, force=True,
                rate_field='case_get_repair_at')
            return previous(player, *args, **kwargs)
        except Exception as exc:
            _v109_log(('visual-case-get-error', record.get('item_id'), kind,
                       repr(exc)),
                      'native melee case getter kind=%s repair error=%r'
                      % (kind, exc), 2)
            return case
    return wrapper

def _v36_live_case_reskin(item_id):
    """v10.13.3-r36: re-apply the melee pick's fields to the LIVE cases.

    debug-21: every official weapon-list rebuild rebuilt the melee case
    from the server-default item, and the full same-GUID swap machinery
    then re-ran (clone + backpack Remove/Add + another OnWeaponListChanged)
    - the 0.42-1.67 s melee-refresh stalls and the visible/invisible
    flapping after every weapon switch.  When a live MeleeCase for the
    pick's equip already exists, the direct field writes ARE the official
    same-case transaction (training-proven in r33): apply them and nothing
    else - no backpack swap, no list refresh, no clone.
    """
    try:
        _v37_note = globals().get('_v2114_note')
        if not callable(_v37_note):
            def _v37_note(key, message, limit=2):
                return None
        if _V2105_BUSY[0] or _V2101_MODEL_BUSY[0]:
            _v37_note('v36-reskin-skip',
                      'r36 reskin declined: render/model busy', 2)
            return False
        _v36_iid = _v2114_int(item_id, 0)
        if not _v36_iid:
            return False
        lookup = globals().get('_v109_injected_record')
        record = lookup(_v36_iid) if callable(lookup) else None
        if not record or record[1] != 'melee':
            _v37_note('v36-reskin-skip',
                      'r36 reskin declined: no injected melee record '
                      'item=%d' % _v36_iid, 2)
            return False
        native = record[2]
        _row36 = _v109_lobby_item_row(_v36_iid) if callable(globals().get('_v109_lobby_item_row')) else None
        _skin36 = (_v2114_int(getattr(native, 'skin_template_id', 0), 0)
                   or (_v109_melee_template(native, _row36, 'skin', _v36_iid)
                       if callable(globals().get('_v109_melee_template')) else 0))
        _guise36 = (_v2114_int(getattr(native, 'guise_template_id', 0), 0)
                    or (_v109_melee_template(native, _row36, 'guise', _v36_iid)
                        if callable(globals().get('_v109_melee_template')) else 0))
        equip_id = (_v2114_int(getattr(native, 'display_equip_id', 0), 0)
                    or _v2114_int(getattr(native, 'equip_id', 0), 0))
        if not equip_id and (_skin36 or _guise36):
            try:
                _wu36 = sys.modules.get('gshare.weapon_util')
                _fn36 = getattr(_wu36, 'GetMeleeSkinRealEquipId', None) if _wu36 else None
                if callable(_fn36):
                    equip_id = _v2114_int(_fn36(_skin36 or _guise36), 0)
            except Exception:
                equip_id = 0
        if not equip_id and _row36 is not None and callable(globals().get('_v109_melee_equip')):
            equip_id = _v2114_int(_v109_melee_equip(_row36), 0)
        if not equip_id:
            _v37_note('v36-reskin-skip',
                      'r36 reskin declined: no equip id item=%d' % _v36_iid,
                      2)
            return False
        fields = {
            'item_id': _v36_iid,
            'equip_id': equip_id,
            'skin_id': _skin36,
            'guise_id': _guise36,
            'guise_item_id': (_v2114_int(getattr(native, 'display_guise_item_id', 0), 0)
                              or (_v36_iid if _guise36 else 0)),
        }
        player = None
        try:
            getter = globals().get('_v2114_player')
            player = getter() if callable(getter) else None
        except Exception:
            player = None
        if player is None:
            _v37_note('v36-reskin-skip',
                      'r36 reskin declined: no live player', 2)
            return False
        pairs = None
        try:
            finder = globals().get('_v2114_cases')
            pairs = finder(player) if callable(finder) else None
        except Exception:
            pairs = None
        if not pairs:
            _v37_note('v36-reskin-skip',
                      'r36 reskin declined: no live MeleeCase pair(s)', 2)
            return False
        touched = 0
        fixed = 0
        for _label, model, case in pairs:
            try:
                if _v2114_int(getattr(case, 'weapon_id', 0), 0) != equip_id:
                    continue
                touched += 1
                if (_v2114_int(getattr(case, 'guise_id', 0), 0)
                        == fields['guise_id']
                        and _v2114_int(getattr(case, 'skin_id', 0), 0)
                        == fields['skin_id']):
                    continue      # already ours
                try:
                    case.body_weapon_id = equip_id
                    case.skin_id = fields['skin_id']
                except Exception:
                    pass
                repair = globals().get('_v2114_guise_repair')
                if callable(repair):
                    repair(case, model, fields)
                if (_v2114_int(getattr(case, 'guise_id', 0), 0)
                        == fields['guise_id']):
                    fixed += 1
            except Exception:
                continue
        if fixed:
            _v2114_note('v36-reskin',
                        'r36 live-case reskin corrected %d case(s) for '
                        'equip=%d after the official rebuild (direct '
                        'same-case writes; no swap, no list refresh)'
                        % (fixed, equip_id), 2)
            try:
                _V34_MELEE_ASYNC_TRIES.pop(_v36_iid, None)
                for _k36 in list(_V34_MELEE_ASYNC_TRIES.keys()):
                    if isinstance(_k36, tuple) and len(_k36) == 2 and _k36[1] == _v36_iid:
                        _V34_MELEE_ASYNC_TRIES.pop(_k36, None)
                _V33_MELEE_FAILS.pop(_v36_iid, None)
                _V2101_MELEE_ITEM_BLOCK.pop(_v36_iid, None)
            except Exception:
                pass
            return True
        if not touched:
            _v37_note('v36-reskin-skip',
                      'r36 reskin declined: live case weapon_id does not '
                      'match the pick equip=%d (switch in flight?)'
                      % equip_id, 2)
        return bool(touched)
    except Exception:
        return False

def _v109_melee_visual_tick():
    """Retry on the game-thread pump for match entry, DLC, and missing cases."""
    try:
        item_id = _v109_int(_V109_MELEE_SAVED.get('item_id'), 0) or \
            _v109_config_pick('iNativeMelee')
        if not _v109_category_enabled('melee') or not item_id:
            _v109_melee_visual_restore_all('visual-tick-inactive')
            return False
        # v10.13.3-r36 (debug-21): the CHEAP path first.  After every
        # official weapon-list rebuild the live cases exist but carry the
        # server-default skin - re-apply the pick's fields directly (the
        # training-proven same-case transaction).  No backpack swap, no
        # OnWeaponListChanged, no clone: the debug-21 swap<->rebuild
        # tug-of-war was the in-match melee lag.
        try:
            _v36_reskin = globals().get('_v36_live_case_reskin')
            if callable(_v36_reskin) and _v36_reskin(item_id):
                return True
        except Exception:
            pass
        record = _v109_injected_record(item_id)
        if not record or record[1] != 'melee':
            _v109_melee_visual_restore_all('visual-record-missing')
            return False
        return _v109_melee_visual_apply(item_id)
    except Exception as exc:
        _v109_log(('visual-tick-error', repr(exc)),
                  'native melee visual tick guarded error=%r' % (exc,), 1)
        return False

def _v109_melee_finish_native(owner, receiver, item_id, guid, random,
                              result, observations, persist=True):
    """Remember verified readback; return None when the RPC has no sync readback."""
    matched = []
    brief = []
    for value, old_melee, old_random in observations:
        try:
            current = getattr(value, 'arm_melee', _V109_MISSING)
            current_random = getattr(
                value, 'arm_melee_random', _V109_MISSING)
            brief.append((type(value).__name__, current, current_random))
            if (current == guid and
                    (current_random is _V109_MISSING or current_random == random)):
                matched.append((value, old_melee, old_random,
                                current, current_random))
        except Exception:
            continue
    if result is False:
        _v109_log(('native-melee-receiver-rejected', item_id, repr(result),
                   repr(brief)),
                  'native ApplyMelee receiver item=%d result=%r readback=%r'
                  % (item_id, result, brief), 1)
        return False
    if not matched:
        # Official PlayerAvatarMember.ApplyMelee only forwards CallServer,
        # discards its result and returns None.  It does not synchronously
        # write arm_melee/arm_melee_random.  No readback is therefore
        # inconclusive, not an RPC rejection: let the tracked injected item
        # continue through the existing bounded local-completion plan.
        _v109_log(('native-melee-receiver-no-readback', item_id, repr(result),
                   repr(brief)),
                  'native ApplyMelee RPC item=%d result=%r has no synchronous '
                  'readback=%r; scoped local completion remains required'
                  % (item_id, result, brief), 1)
        return None
    state = _v109_state
    for value, old_melee, old_random, current, current_random in matched:
        if old_melee != current:
            _v109_remember_equip(
                state, item_id, value, 'attr', 'arm_melee', old_melee, current)
        if (current_random is not _V109_MISSING
                and old_random != current_random):
            _v109_remember_equip(
                state, item_id, value, 'attr', 'arm_melee_random',
                old_random, current_random)
    _v109_melee_remember_pick(item_id, random, persist=persist)
    visual = globals().get('_v109_melee_visual_apply')
    if callable(visual):
        visual(item_id)
    _v109_log(('local-equip-native-receiver', item_id),
              'local equip RPC=ApplyMelee item=%d category=melee '
              'native_receiver=True receiver=%s result=%r readback=%r'
              % (item_id, type(receiver).__name__, result, brief), 1)
    return True

def _v109_melee_native_receiver(owner, item_id, guid, random=False, persist=True):
    """Call the real avatar/member ApplyMelee receiver when it is available."""
    if _V109_MELEE_RECEIVER_DEPTH[0]:
        # The official receiver forwarded here through CallServer.  Returning
        # to that active receiver is mandatory; calling it again recurses.
        return None
    try:
        candidate = owner if callable(getattr(owner, 'ApplyMelee', None)) \
            else _v109_cached_melee_receiver(owner)
    except Exception:
        candidate = None
    if candidate is None:
        _v109_log(('native-melee-receiver-missing', item_id),
                  'native ApplyMelee receiver unavailable item=%d; '
                  'bounded field fallback' % item_id, 1)
        return None
    try:
        receiver = getattr(candidate, 'ApplyMelee', None)
        observations = _v109_melee_observations(owner, candidate)
        _V109_MELEE_RECEIVER_DEPTH[0] += 1
        try:
            result = receiver(guid, random)
        finally:
            _V109_MELEE_RECEIVER_DEPTH[0] -= 1
    except Exception as exc:
        _v109_log(('native-melee-receiver-error', item_id, repr(exc)),
                  'native ApplyMelee receiver item=%d error=%r' % (item_id, exc), 1)
        return False
    return _v109_melee_finish_native(
        owner, candidate, item_id, guid, random, result, observations,
        persist=persist)

def _v109_melee_receiver_factory(previous):
    """Observe one official receiver without re-entering its forwarded RPC."""
    def wrapper(*args, **kwargs):
        owner = args[0] if args else None
        _v109_remember_melee_receiver(owner)
        guid = args[1] if len(args) > 1 else kwargs.get('item_guid')
        random = args[2] if len(args) > 2 else kwargs.get('melee_random', False)
        record = _v109_injected_record(guid)
        observations = None
        if record and not _V109_MELEE_RECEIVER_DEPTH[0]:
            observations = _v109_melee_observations(owner, owner)
        _V109_MELEE_RECEIVER_DEPTH[0] += 1
        try:
            # Keep the official bound (guid, random) call and all kwargs exact.
            result = previous(*args, **kwargs)
        finally:
            _V109_MELEE_RECEIVER_DEPTH[0] -= 1
        if record and observations is not None:
            item_id = record[0]
            completed = _v109_melee_finish_native(
                owner, owner, item_id, guid, random, result, observations)
            if completed is None:
                # Official ApplyMelee is RPC-only.  Its forwarded injected
                # CallServer returned to this frame; complete fields once here.
                _v109_melee_complete_fields(
                    owner, item_id, guid, random, persist=True)
        elif guid and not _V109_MELEE_RECEIVER_DEPTH[0]:
            # A later genuine native equip retires the saved injected pick,
            # just like the established genuine CallServer path.
            if _v109_melee_guid_present(owner, guid):
                _v109_melee_remember_pick(0)
        return result
    return wrapper

def _v109_melee_complete_fields(owner, item_id, guid, random=False,
                                 persist=True):
    """Complete RPC-only melee state once, on the member and native avatar."""
    try:
        receiver = _v109_cached_melee_receiver(owner)
    except Exception:
        receiver = None
    applied = False
    for target, _old, _old_random in _v109_melee_observations(owner, receiver):
        operations = [('attr', 'arm_melee', guid)]
        if getattr(target, 'arm_melee_random', _V109_MISSING) \
                is not _V109_MISSING:
            operations.append(('attr', 'arm_melee_random', random))
        try:
            applied = _v109_apply_equip(item_id, target, operations) or applied
        except Exception:
            continue
    if not applied:
        return False
    _v109_melee_remember_pick(item_id, random, persist=persist)
    visual = globals().get('_v109_melee_visual_apply')
    if callable(visual):
        visual(item_id)
    _v109_log(('local-equip', 'ApplyMelee', item_id),
              'local equip RPC=ApplyMelee item=%d category=melee' % item_id, 1)
    return True

def _v109_melee_catalog():
    try:
        fn = globals().get('_v841m2_catalog')
        return fn() if callable(fn) else None
    except Exception:
        return None

def _v109_melee_int(value, default=0):
    """Read official melee scalars, including callable SDK wrapper values.

    The older melee path accepted these wrappers while the native path only
    accepted int()/`.value`.  A callable melee_id could otherwise hide a real
    Dagger/Axe/Katana context from the native list.  Keep this compatibility
    local to melee rather than invoking callables in the generic converter.
    """
    try:
        if isinstance(value, bool):
            return default
        if callable(value) and not isinstance(value, type):
            value = value()
        return _v109_int(value, default)
    except Exception:
        return default

def _v109_melee_arg_item(value):
    """Resolve an item/object/template argument only through real melee rows."""
    try:
        candidate = _v109_melee_int(value, 0)
        if candidate:
            if _v109_category(candidate) == 'melee':
                return candidate
            catalog = _v109_melee_catalog() or {}
            mapped = _v109_int(
                (catalog.get('template_to_item') or {}).get(candidate), 0)
            if mapped and _v109_category(mapped) == 'melee':
                return mapped
            return 0
        for field in ('item_id', 'guise_item_id', 'skin_item_id', 'id',
                      'skin_id', 'guise_id', 'guise_template_id', 'template_id'):
            candidate = _v109_int(_v109_field(value, field, 0), 0)
            if candidate:
                resolved = _v109_melee_arg_item(candidate)
                if resolved:
                    return resolved
    except Exception:
        pass
    return 0

def _v109_melee_context_ids(values):
    """Return authenticated catalog items for one melee equip/display context."""
    try:
        catalog = _v109_melee_catalog() or {}
        context = 0
        for value in values:
            candidate = _v109_melee_int(value, 0)
            if not candidate:
                continue
            if (candidate in (catalog.get('by_melee') or {})
                    or candidate in (catalog.get('by_equip') or {})
                    or candidate in (catalog.get('by_display') or {})):
                context = candidate
                break
        if context:
            if context in (97, 107, 141):
                ids = (catalog.get('by_display') or {}).get(context)
            else:
                ids = ((catalog.get('by_melee') or {}).get(context)
                       or (catalog.get('by_equip') or {}).get(context)
                       or (catalog.get('by_display') or {}).get(context))
        else:
            # v2.101 post-install fix: levi_debug-15.txt logged four
            # "native melee list context unresolved" shapes from
            # HudMeleeSkinWindow / WarehouseMeleeSkinWindow whose args carry
            # only ints/bools - no catalog key.  The official list then came
            # back EMPTY ("active=True result=list(len=0,first=empty)") so
            # nothing could be selected and ApplyMelee had no ids.  For a
            # genuine melee UI owner, merge the bounded authenticated rows of
            # every known context; other callers keep their original result.
            if _v2101_melee_ui_owner(values):
                ids = set()
                for _table in ('by_melee', 'by_equip', 'by_display'):
                    for _items in (catalog.get(_table) or {}).values():
                        try:
                            ids.update(_v109_int(_i, 0) for _i in _items)
                        except Exception:
                            pass
            else:
                ids = None
        out = []
        for item_id in sorted(ids or ()):
            if _v109_category(item_id) == 'melee':
                out.append(item_id)
            if len(out) >= 256:
                break
        return out
    except Exception:
        return []

def _v109_melee_list_native_entry(warehouse, entry):
    """Resolve one stale locked-list placeholder to its retained native row.

    A genuine warehouse object always wins, even when an injected row with the
    same item ID also exists.  Only a non-retained placeholder may be replaced.
    """
    try:
        if warehouse is None:
            return None
        item_id = _v109_melee_int(getattr(entry, 'item_id', 0), 0)
        if not item_id or _v109_category(item_id) != 'melee':
            return None
        entry_guid = getattr(entry, 'guid', None)
        if entry_guid and warehouse.get(entry_guid) is entry:
            return None
        record = _v109_injected_record(item_id)
        if not record or record[0] != item_id or record[1] != 'melee':
            return None
        item = record[2]
        guid = getattr(item, 'guid', None)
        if not guid or warehouse.get(guid) is not item:
            return None
        if _v109_melee_int(getattr(item, 'item_id', 0), 0) != item_id:
            return None
        return item
    except Exception:
        return None

def _v109_melee_merge(result, item_ids, warehouse=None):
    """Reconcile placeholders and merge real native melee rows in-place.

    The official locked-list builder is synchronous.  If its first pass saw a
    locked placeholder, merely appending the later native object leaves the
    placeholder's foreign GUID in the selection path.  Replace only that
    non-retained placeholder, preserve the original container, and never mix
    native objects into scalar/record-list result shapes.
    """
    try:
        entries = list(result or ())
    except Exception:
        return result
    if entries and isinstance(entries[0], (int, str, bytes, tuple, list, dict)):
        # Never mix native objects into ID/(item, mall) record lists.
        return result
    if warehouse is None:
        try:
            _avatar, warehouse = _v109_native_avatar()
        except Exception:
            warehouse = None
    resolved = []
    reconciled = 0
    for entry in entries[:2048]:
        native = _v109_melee_list_native_entry(warehouse, entry)
        if native is not None and native is not entry:
            resolved.append(native)
            reconciled += 1
        else:
            resolved.append(entry)
    if len(entries) > 2048:
        resolved.extend(entries[2048:])
    existing_guids = set()
    existing_items = set()
    for entry in resolved[:2048]:
        guid = _v109_field(entry, 'guid', None)
        item_id = _v109_int(_v109_field(entry, 'item_id', 0), 0)
        if guid is not None:
            existing_guids.add(guid)
        if item_id:
            existing_items.add(item_id)
    additions = []
    for item_id in item_ids:
        if len(additions) >= 128:
            break
        record = _v109_injected_record(item_id)
        if not record or record[1] != 'melee':
            continue
        item = record[2]
        guid = getattr(item, 'guid', None)
        if warehouse is not None and (
                not guid or warehouse.get(guid) is not item):
            continue
        if guid in existing_guids or item_id in existing_items:
            continue
        additions.append(item)
        existing_guids.add(guid)
        existing_items.add(item_id)
    if reconciled:
        _v109_log(('melee-list-reconciled', tuple(sorted(existing_items))),
                  'native melee list reconciled retained real rows=%d'
                  % reconciled, 2)
    if not reconciled and not additions:
        return result
    if isinstance(result, list):
        # The official caller may retain this exact list object.
        result[:] = resolved + additions
        return result
    if isinstance(result, tuple):
        return tuple(resolved + additions)
    if result is None or result is False:
        return resolved + additions
    return result

def _v109_melee_owned_factory(previous):
    def wrapper(*args, **kwargs):
        item_id = 0
        warehouse = None
        if _v109_category_enabled('melee'):
            _avatar, warehouse = _v109_native_avatar()
            for value in tuple(args) + tuple(kwargs.values()):
                item_id = _v109_melee_arg_item(value)
                if item_id:
                    break
            if item_id and warehouse is not None:
                _v109_ensure_item(warehouse, item_id, mode='single')
        result = previous(*args, **kwargs)
        if result or not item_id:
            return result
        # This is local ownership by an actual native object, not a bool-only
        # ownership override.  Without that object the original False remains.
        record = _v109_injected_record(item_id)
        return True if record and record[1] == 'melee' else result
    return wrapper

def _v109_melee_guise_factory(previous):
    def wrapper(*args, **kwargs):
        item_id = 0
        warehouse = None
        if _v109_category_enabled('melee'):
            catalog = _v109_melee_catalog() or {}
            for value in tuple(args) + tuple(kwargs.values()):
                template_id = _v109_melee_int(value, 0)
                mapped = _v109_int(
                    (catalog.get('template_to_item') or {}).get(template_id), 0)
                if mapped and _v109_category(mapped) == 'melee':
                    item_id = mapped
                    break
            _avatar, warehouse = _v109_native_avatar()
            if item_id and warehouse is not None:
                _v109_ensure_item(warehouse, item_id, mode='single')
        result = previous(*args, **kwargs)
        if result or not item_id:
            return result
        record = _v109_injected_record(item_id)
        return record[2] if record and record[1] == 'melee' else result
    return wrapper

def _v109_melee_list_factory(previous):
    def wrapper(*args, **kwargs):
        enabled = _v109_category_enabled('melee')
        started = time.time() if enabled else 0.0
        item_ids = []
        warehouse = None
        prepared = 0
        values = []
        if enabled:
            owner = args[0] if args else None
            values = list(args) + list(kwargs.values())
            for field in ('cur_gun_id', 'melee_id', 'equip_id', 'gun_id'):
                values.append(_v109_field(owner, field, 0))
            item_ids = _v109_melee_context_ids(values)
            _avatar, warehouse = _v109_native_avatar()
            if warehouse is not None:
                for item_id in item_ids:
                    prepared += int(bool(_v109_ensure_item(
                        warehouse, item_id, mode='single')))
        result = previous(*args, **kwargs)
        merged = (_v109_melee_merge(result, item_ids, warehouse)
                  if item_ids else result)
        if item_ids:
            try:
                rows = len(merged)
            except Exception:
                rows = -1
            _v109_log(('melee-list-ready', tuple(item_ids)),
                      'native melee list ready rows=%d candidates=%d '
                      'prepared=%d total_ms=%.1f'
                      % (rows, len(item_ids), prepared,
                         (time.time() - started) * 1000.0), 1)
        elif enabled:
            signature = tuple(type(value).__name__ for value in values[:8])
            scalars = tuple(_v109_int(value, 0) for value in values[:8]
                            if isinstance(value, int)
                            and not isinstance(value, bool))
            _v109_log(('melee-list-context-missing', signature, scalars),
                      'native melee list context unresolved value_types=%r '
                      'ints=%r' % (signature, scalars), 1)
        return merged
    return wrapper

def _v109_melee_resolver_factory(previous):
    def wrapper(*args, **kwargs):
        result = previous(*args, **kwargs)
        if _v109_int(result, 0) or not _v109_category_enabled('melee'):
            return result
        for value in tuple(args) + tuple(kwargs.values()):
            item_id = _v109_melee_arg_item(value)
            if item_id:
                equip_id = _v109_melee_equip(_v109_row(item_id))
                if equip_id:
                    return equip_id
        return result
    return wrapper

def _v109_melee_field_factory(previous, field_name):
    """Wrapper for cimp_hall_item PlayerAvatarMember field setters.
    
    Observes arm_melee, arm_melee_random, melee_random_reborn field changes
    to keep injected melee visual state in sync with hall item equip state.
    """
    def wrapper(self, value, *args, **kwargs):
        result = previous(self, value, *args, **kwargs)
        if _v109_category_enabled('melee') and value:
            try:
                item_id = _v109_int(value, 0)
                if item_id:
                    _avatar, warehouse = _v109_native_avatar()
                    if warehouse is not None:
                        _v109_ensure_item(warehouse, item_id, mode='field-sync')
                        _v109_log(('melee-field-sync', field_name, item_id),
                                  'melee field %s set item=%d warehouse synced' % (field_name, item_id), 2)
            except Exception as exc:
                _v109_log(('melee-field-sync-error', field_name, repr(exc)),
                          'melee field %s sync guarded error=%r' % (field_name, exc), 1)
        return result
    return wrapper

def _v109_melee_ui_preflight(window):
    """Make the official selected row native before its GUID is consumed.

    OnSelectGuise stores the exact list object in cur_selected_skin_item and
    OnClickEquip later reads its GUID.  Preflight just that selection, replace
    only a stale non-retained placeholder, and keep the selected node pointing
    at the same real object.  Genuine retained rows are never substituted.
    """
    try:
        if window is None or not _v109_category_enabled('melee'):
            return False
        selected = getattr(window, 'cur_selected_skin_item', None)
        item_id = _v109_melee_arg_item(selected)
        if not item_id:
            return False
        _avatar, warehouse = _v109_native_avatar()
        if warehouse is None:
            return False
        _v109_ensure_item(warehouse, item_id, mode='equip')
        native = _v109_melee_list_native_entry(warehouse, selected)
        if native is None:
            return False
        window.cur_selected_skin_item = native
        node = getattr(window, 'cur_selected_skin_node', None)
        if node is not None and getattr(node, 'item', None) is selected:
            node.item = native
        _v109_log(('melee-ui-preflight', item_id),
                  'native melee confirm preflight item=%d retained row ready'
                  % item_id, 2)
        return True
    except Exception as exc:
        _v109_log(('melee-ui-preflight-error', repr(exc)),
                  'native melee confirm preflight guarded error=%r'
                  % (exc,), 1)
        return False

def _v109_melee_apply_window(window):
    """Complete a selected injected melee through the official local RPC state."""
    try:
        if window is None or not _v109_category_enabled('melee'):
            return False
        item_id = 0
        for field in ('cur_selected_skin_item', 'cur_select_skin_item',
                      'selected_skin_item', 'cur_skin_item',
                      'show_model_item_id', 'selected_skin_item_id',
                      'cur_selected_item', 'item_id'):
            item_id = _v109_melee_arg_item(getattr(window, field, None))
            if item_id:
                break
        record = _v109_injected_record(item_id)
        if not record or record[1] != 'melee':
            return False
        avatar, _warehouse = _v109_native_avatar()
        if avatar is None:
            return False
        guid = getattr(record[2], 'guid', None)
        if _v109_melee_guid_present(avatar, guid):
            return False
        return _v109_local_equip(avatar, 'ApplyMelee', (guid, False))
    except Exception as exc:
        _v109_log(('melee-ui-equip-error', repr(exc)),
                  'native melee UI equip guarded error=%r' % (exc,), 2)
        return False

def _v109_melee_ui_factory(previous):
    def wrapper(*args, **kwargs):
        window = args[0] if args else None
        positive_selection = False
        try:
            # Capture the official branch BEFORE UpdateBtnEquipStatus runs.
            # Unequip and cur_gun_id==0 both deliberately send an empty GUID;
            # their stale cur_selected_skin_item is not a new equip request.
            cur_gun_id = _v109_melee_int(
                _v109_field(window, 'cur_gun_id', 0), 0)
            button = getattr(window, 'btn_equip', None)
            equipped = bool(_v109_field(button, 'status', False))
            positive_selection = bool(cur_gun_id and not equipped)
            if positive_selection:
                _v109_melee_ui_preflight(window)
        except Exception as exc:
            _v109_log(('melee-ui-before-error', repr(exc)),
                      'native melee UI preflight guarded error=%r' % (exc,), 1)
        result = previous(*args, **kwargs)
        try:
            if positive_selection:
                _v109_melee_apply_window(window)
        except Exception as exc:
            _v109_log(('melee-ui-after-error', repr(exc)),
                      'native melee UI completion guarded error=%r' % (exc,), 1)
        return result
    return wrapper

def _v109_install_melee_observers():
    """Install native melee coverage only on modules already loaded by the game."""
    added = 0
    # cimp_backpack PlayerAvatarMember.ApplyMelee is the primary melee equip receiver
    # (runtime dump: gclient.gamesystem.entities.avatarmembers.cimp_backpack.PlayerAvatarMember)
    backpack_module = sys.modules.get(
        'gclient.gamesystem.entities.avatarmembers.cimp_backpack')
    backpack_member = getattr(backpack_module, 'PlayerAvatarMember', None)         if backpack_module is not None else None
    if isinstance(backpack_member, type):
        key = (id(backpack_member), 'native-melee-receiver:ApplyMelee')
        if key not in _v109_install_seen and _v109_wrap_method(
                backpack_member, 'ApplyMelee', _v109_melee_receiver_factory):
            _v109_install_seen.add(key)
            added += 1
    # arm_melee / arm_melee_random / melee_random_reborn field observers
    # (runtime dump: gclient.framework.entities.avatarmembers.cimp_space.PlayerAvatar)
    space_module = sys.modules.get(
        'gclient.framework.entities.avatarmembers.cimp_space')
    space_avatar = getattr(space_module, 'PlayerAvatar', None) if space_module is not None else None
    if isinstance(space_avatar, type):
        for field in ('arm_melee', 'arm_melee_random', 'melee_random_reborn'):
            key = (id(space_avatar), 'native-melee-field:' + field)
            if key in _v109_install_seen:
                continue
            if _v109_wrap_method(
                    space_avatar, '_on_set_' + field,
                    lambda prev, f=field: _v109_melee_field_factory(prev, f)):
                _v109_install_seen.add(key)
                added += 1
    # GunSkinUtil methods (may be lazy-loaded)
    gun_module = sys.modules.get('gclient.util.gun_skin_util')
    targets = []
    candidate = getattr(gun_module, 'GunSkinUtil', None) if gun_module else None
    for target in (gun_module, candidate,
                   type(candidate) if candidate is not None and
                   not isinstance(candidate, type) else None):
        if target is not None and all(id(target) != id(old) for old in targets):
            targets.append(target)
    for target in targets:
        for method, factory in (
                ('CheckGunSkinOwned', _v109_melee_owned_factory),
                ('GetAllMeleeSkinItemList', _v109_melee_list_factory),
                ('GetItemByMeleeGuiseId', _v109_melee_guise_factory)):
            key = (id(target), 'native-melee:' + method)
            if key in _v109_install_seen:
                continue
            if _v109_wrap_method(target, method, factory):
                _v109_install_seen.add(key)
                added += 1
    weapon_util = sys.modules.get('gshare.weapon_util')
    if weapon_util is not None:
        key = (id(weapon_util), 'native-melee:GetMeleeSkinRealEquipId')
        if key not in _v109_install_seen and _v109_wrap_method(
                weapon_util, 'GetMeleeSkinRealEquipId',
                _v109_melee_resolver_factory):
            _v109_install_seen.add(key)
            added += 1
    refit_module = sys.modules.get('gclient.gameplay.logic_base.comps.comp_gunrefit')
    if refit_module is not None:
        key = (id(refit_module), 'native-melee-ui-case:EnterGunRefit')
        if key not in _v109_install_seen and _v109_wrap_method(
                refit_module, 'EnterGunRefit',
                lambda prev: _v109_melee_ui_case_factory(prev, 'enter-refit')):
            _v109_install_seen.add(key)
            added += 1
    backpack_combat_module = sys.modules.get(
        'gclient.gameplay.logic_base.entities.combatavatarmembers.cimp_backpack')
    backpack_combat_member = getattr(backpack_combat_module, 'CombatAvatarMember', None)         if backpack_combat_module is not None else None
    if isinstance(backpack_combat_member, type):
        for method, kind in (('GetMeleeWeaponCase', 'get-melee-case'),
                             ('GetCurWeaponCase', 'get-current-case')):
            key = (id(backpack_combat_member), 'native-melee-case-get:' + method)
            if key in _v109_install_seen:
                continue
            if _v109_wrap_method(
                    backpack_combat_member, method,
                    lambda prev, k=kind: _v109_melee_case_get_factory(prev, k)):
                _v109_install_seen.add(key)
                added += 1
    combat_unit_module = sys.modules.get(
        'gclient.gameplay.logic_base.entities.combatavatarmembers.cimp_combat_unit')
    combat_member = getattr(combat_unit_module, 'CombatAvatarMember', None)         if combat_unit_module is not None else None
    if isinstance(combat_member, type):
        key = (id(combat_member), 'native-melee-kill:KillAvatar')
        if key not in _v109_install_seen:
            if _v109_wrap_method(
                    combat_member, 'KillAvatar',
                    _v109_melee_kill_avatar_factory):
                _v109_install_seen.add(key)
                added += 1
            elif getattr(getattr(combat_member, 'KillAvatar', None),
                         '_v109_wrap', False):
                _v109_install_seen.add(key)
    surfaces = (
        ('gclient.gamesystem.uiwarehouse.warehouse_melee_skin_window',
         ('WarehouseMeleeSkinWindow', 'CommonMeleeSkinComponent',
           'WarehouseMeleeSkinComp')),
        ('gclient.gamesystem.uiwarehouse.warehouse_window',
         ('WarehouseMeleeSkinWindow',)),
        ('gclient.gameplay.uicomponents.uigunrefit.hud_weapon_skin_comp',
         ('HudMeleeSkinWindow', 'CommonMeleeSkinComponent',
           'HudMeleeSkinComponent')),
        ('gclient.gameplay.uicomponents.uigunrefit.hud_gunrefit_backpack_comp',
         ('HudMeleeSkinWindow', 'CommonMeleeSkinComponent')),
        ('gclient.ui.common.common_skin_window',
         ('CommonMeleeSkinComponent',)),
    )
    for module_name, class_names in surfaces:
        module = sys.modules.get(module_name)
        for class_name in class_names:
            cls = getattr(module, class_name, None) if module else None
            if not isinstance(cls, type):
                continue
            for method, factory in (
                    ('GetMeleeSkinItemList', _v109_melee_list_factory),
                    ('OnClickEquip', _v109_melee_ui_factory)):
                key = (id(cls), 'native-melee:' + method)
                if key in _v109_install_seen:
                    continue
                if _v109_wrap_method(cls, method, factory):
                    _v109_install_seen.add(key)
                    added += 1
    melee_window_module = sys.modules.get(
        'gclient.gameplay.uicomponents.uigunrefit.hud_weapon_skin_comp')
    melee_window = getattr(melee_window_module, 'HudMeleeSkinWindow', None)         if melee_window_module is not None else None
    if isinstance(melee_window, type):
        key = (id(melee_window), 'native-melee-ui-case:OnShow')
        if key not in _v109_install_seen and _v109_wrap_method(
                melee_window, 'OnShow',
                lambda prev: _v109_melee_ui_case_factory(prev, 'melee-window')):
            _v109_install_seen.add(key)
            added += 1
    return added

def _v109_install():
    """Install only on loaded native classes; repeated calls are idempotent."""
    # v2.100 port: the scoped melee observers are restored.  The gun
    # observer installer and the broad weapon unlock stay retired; emote,
    # PlayPal, Striker and profile observers are untouched.
    added = _v109_install_melee_observers()
    added += _v109_install_emote_observers()
    added += _v109_install_panpan_observers()
    added += _v109_install_wheel_observers()
    added += _v109_install_striker_observers()
    added += _v109_install_member_observers()
    classes = []
    for module_name in (
            'gshare.ihall_item',
            'gclient.gamesystem.entities.avatarmembers.cimp_hall_item'):
        try:
            module = sys.modules.get(module_name)
            cls = getattr(module, 'IHallItems', None) if module else None
            if isinstance(cls, type) and all(id(cls) != id(old) for old in classes):
                classes.append(cls)
        except Exception:
            continue
    for cls in classes:
        for method in ('_HasItemById', 'HasItemByItemId',
                       'ItemCountByItemId', 'GetItemByItemId'):
            key = (id(cls), method)
            if key in _v109_install_seen:
                continue
            factory = lambda prev: _v109_item_factory(prev, direct=True)
            if _v109_wrap_method(cls, method, factory):
                _v109_install_seen.add(key)
                added += 1
            elif getattr(getattr(cls, method, None), '_v109_wrap', False):
                _v109_install_seen.add(key)
        for method, detail in (
                ('GetItemsBySubType', False),
                ('GetItemsByDetailSubType', True),
                ('IterItemsByDetailSubType', True),
                ('HasItemsByDetailSubType', True)):
            key = (id(cls), method)
            if key in _v109_install_seen:
                continue
            factory = lambda prev, detail=detail: _v109_subtype_factory(prev, detail)
            if _v109_wrap_method(cls, method, factory):
                _v109_install_seen.add(key)
                added += 1
            elif getattr(getattr(cls, method, None), '_v109_wrap', False):
                _v109_install_seen.add(key)
        method = 'GetItemsByDetailSubTypeList'
        key = (id(cls), method)
        if key not in _v109_install_seen:
            if _v109_wrap_method(cls, method, _v109_subtype_list_factory):
                _v109_install_seen.add(key)
                added += 1
            elif getattr(getattr(cls, method, None), '_v109_wrap', False):
                _v109_install_seen.add(key)
    avatar_module = sys.modules.get('gclient.framework.entities.avatar')
    avatar_cls = getattr(avatar_module, 'PlayerAvatar', None) if avatar_module else None
    if isinstance(avatar_cls, type):
        # init_from_dict binds CallServer to one of these implementations on
        # each avatar instance, so a class-only CallServer hook is insufficient.
        for method in ('CallServer', 'CallServerOld', 'CallServerOffline'):
            key = (id(avatar_cls), method)
            if key in _v109_install_seen:
                continue
            if _v109_wrap_method(avatar_cls, method, _v109_call_server_factory):
                _v109_install_seen.add(key)
                added += 1
            elif getattr(getattr(avatar_cls, method, None), '_v109_wrap', False):
                _v109_install_seen.add(key)
        key = (id(avatar_cls), 'HasExtraEmote')
        if key not in _v109_install_seen:
            if _v109_wrap_method(
                    avatar_cls, 'HasExtraEmote', _v109_extra_emote_factory):
                _v109_install_seen.add(key)
                added += 1
            elif getattr(getattr(
                    avatar_cls, 'HasExtraEmote', None), '_v109_wrap', False):
                _v109_install_seen.add(key)
        try:
            avatar, _warehouse = _v109_native_avatar()
            if isinstance(avatar, avatar_cls):
                added += _v109_bind_avatar_calls(avatar)
        except Exception:
            pass
    combat_module = sys.modules.get(
        'gclient.gamesystem.entities.avatarmembers.cimp_combat')
    emote_cls = getattr(combat_module, 'CArmEmoteInfos', None) \
        if combat_module else None
    if isinstance(emote_cls, type):
        key = (id(emote_cls), 'GetEmoteItemID')
        if key not in _v109_install_seen:
            if _v109_wrap_method(
                    emote_cls, 'GetEmoteItemID', _v109_emote_reader_factory):
                _v109_install_seen.add(key)
                added += 1
            elif getattr(getattr(
                    emote_cls, 'GetEmoteItemID', None), '_v109_wrap', False):
                _v109_install_seen.add(key)
    # Emote/vault code also asks the avatar member directly.  The wrapper
    # resolves its warehouse and inserts the same real item before the call.
    for module_name in (
            'gclient.gamesystem.entities.avatarmembers',
            'gclient.gamesystem.entities.avatarmembers.cimp_backpack'):
        try:
            module = sys.modules.get(module_name)
            cls = getattr(module, 'PlayerAvatarMember', None) if module else None
            if not isinstance(cls, type):
                continue
            # v2.100 port: the ApplyMelee receiver completes the local
            # melee equip and fires the native melee visual layer.
            for method, factory in (
                    ('HasItemByItemIdIncludeTimeLimit',
                     lambda prev: _v109_item_factory(prev, direct=False)),
                    ('ApplyMelee', _v109_melee_receiver_factory)):
                key = (id(cls), method)
                if key in _v109_install_seen:
                    continue
                if _v109_wrap_method(cls, method, factory):
                    _v109_install_seen.add(key)
                    added += 1
                elif getattr(getattr(cls, method, None), '_v109_wrap', False):
                    _v109_install_seen.add(key)
        except Exception:
            continue
    if added:
        _v109_log(('installed', added), 'native warehouse wrappers added=%d' % added, 1)
    return added

# Module-load watcher for lazy-loaded melee modules
# The game lazy-loads gclient.util.gun_skin_util and warehouse UI modules.
# We install a sys.meta_path hook to catch them when they load and immediately
# install our melee observers on the freshly loaded classes.
_V109_MODULE_WATCH_TARGETS = {
    'gclient.util.gun_skin_util': ('GunSkinUtil', [
        ('CheckGunSkinOwned', _v109_melee_owned_factory),
        ('GetAllMeleeSkinItemList', _v109_melee_list_factory),
        ('GetItemByMeleeGuiseId', _v109_melee_guise_factory),
    ]),
    'gclient.gamesystem.uiwarehouse.warehouse_melee_skin_window': (
        'WarehouseMeleeSkinWindow', [
        ('GetMeleeSkinItemList', _v109_melee_list_factory),
        ('OnClickEquip', _v109_melee_ui_factory),
    ]),
    'gclient.gamesystem.uiwarehouse.warehouse_window': (
        'WarehouseMeleeSkinWindow', [
        ('GetMeleeSkinItemList', _v109_melee_list_factory),
        ('OnClickEquip', _v109_melee_ui_factory),
    ]),
    'gclient.gameplay.uicomponents.uigunrefit.hud_weapon_skin_comp': (
        'HudMeleeSkinWindow', [
        ('GetMeleeSkinItemList', _v109_melee_list_factory),
        ('OnClickEquip', _v109_melee_ui_factory),
        ('OnShow', lambda prev: _v109_melee_ui_case_factory(prev, 'melee-window')),
    ]),
    'gclient.gameplay.uicomponents.uigunrefit.hud_gunrefit_backpack_comp': (
        'HudMeleeSkinWindow', [
        ('GetMeleeSkinItemList', _v109_melee_list_factory),
        ('OnClickEquip', _v109_melee_ui_factory),
    ]),
    'gclient.ui.common.common_skin_window': (
        'CommonMeleeSkinComponent', [
        ('GetMeleeSkinItemList', _v109_melee_list_factory),
        ('OnClickEquip', _v109_melee_ui_factory),
    ]),
    'gclient.framework.entities.avatarmembers.cimp_space': ('PlayerAvatar', [
        ('_on_set_arm_melee', lambda prev: _v109_melee_field_factory(prev, 'arm_melee')),
        ('_on_set_arm_melee_random', lambda prev: _v109_melee_field_factory(prev, 'arm_melee_random')),
        ('_on_set_melee_random_reborn', lambda prev: _v109_melee_field_factory(prev, 'melee_random_reborn')),
    ]),
}

_V109_MODULE_WATCH_INSTALLED = [False]

def _v109_module_watch_hook():
    """Install sys.meta_path hook to catch lazy-loaded melee modules."""
    if _V109_MODULE_WATCH_INSTALLED[0]:
        return
    try:
        import sys
        class _V109ModuleWatcher:
            def find_module(self, fullname, path=None):
                return None  # We don't intercept loading, just watch

            def find_spec(self, fullname, path, target=None):
                return None

            def exec_module(self, module):
                pass  # Not used

        # Simpler approach: wrap __import__ to catch our targets
        _original_import = __import__

        def _v109_watched_import(name, globals=None, locals=None, fromlist=(), level=0):
            module = _original_import(name, globals, locals, fromlist, level)
            # rev 43 hardening: everything past the real import is
            # best-effort - a watcher must NEVER break a game import
            # (the MImporter lesson).
            try:
                if name in _V109_MODULE_WATCH_TARGETS and not getattr(module, '_v109_melee_watched', False):
                    module._v109_melee_watched = True
                    try:
                        class_name, method_factories = _V109_MODULE_WATCH_TARGETS[name]
                        cls = getattr(module, class_name, None)
                        if isinstance(cls, type):
                            for method, factory in method_factories:
                                key = (id(cls), 'native-melee-lazy:' + method)
                                if key not in _v109_install_seen:
                                    if _v109_wrap_method(cls, method, factory):
                                        _v109_install_seen.add(key)
                                        _v109_log(('lazy-melee-install', name, class_name, method),
                                                  'lazy melee observer installed %s.%s.%s' % (name, class_name, method), 1)
                    except Exception as exc:
                        _v109_log(('lazy-melee-error', name, repr(exc)),
                                  'lazy melee module watch error %s: %r' % (name, exc), 1)
            except Exception:
                pass
            return module

        import builtins
        builtins.__import__ = _v109_watched_import
        _V109_MODULE_WATCH_INSTALLED[0] = True
        _v109_log(('module-watch',), 'native melee lazy-module watcher installed', 1)
    except Exception as exc:
        _v109_log(('module-watch-error', repr(exc)),
                  'native melee module watcher install error: %r' % (exc,), 1)

# Call the watcher hook during install
_v109_module_watch_hook()

# v10.12.2 unlock-trim: NATIVE WEAPON MENU EQUIP RETIRED
# This block used to hold the stable-row max-variant metadata loop and the
# validated native weapon equip/clear command consumer. It existed only to
# serve "Unlock Weapons (native vault)" and "Maxed variants only", both of which
# are removed. The menu skin changer (bSkinHack, iSkin_<wid> + iSkinEquipNonce)
# is a separate, untouched consumer, so nothing here is needed any more.

def _v109_native_visual_ticks(now):
    """Run every native combat visual transaction on the game thread."""
    if now - _V109_STRIKER_MODEL_TICK[0] >= 0.75:
        _V109_STRIKER_MODEL_TICK[0] = now
        _v109_striker_model_tick()
    if now - _V109_PANPAN_PLAY_TICK[0] >= 0.75:
        _V109_PANPAN_PLAY_TICK[0] = now
        _v109_panpan_play_tick()
    # v2.100 port: the melee in-match visual retry tick is restored.  The
    # weapon menu visual tick stays retired; PlayPal is unchanged.
    # Increased from 0.75s to 2.0s to reduce hall/vault lag from retry storms.
    # Failure threshold caps retries per GUID to prevent infinite loops.
    if now - _V109_MELEE_VISUAL_TICK[0] >= 2.0:
        _V109_MELEE_VISUAL_TICK[0] = now
        _v109_melee_visual_tick()
    _v109_playpal_combat_tick()

_v109_base_process_nonces = globals().get('_process_equip_nonces')

def _v109_process_nonces(reason='tick'):
    processed = False
    try:
        if callable(_v109_base_process_nonces):
            processed = bool(_v109_base_process_nonces(reason))
    except Exception:
        pass
    try:
        _v109_report_config()
        # v10.12.2 unlock-trim: the retired native weapon menu consumer is no
        # longer dispatched here; only the surviving sections tick.
        now = time.time()
        if _v109_any_enabled() and now - _v109_install_retry[0] >= 5.0:
            _v109_install_retry[0] = now
            _v109_install()             # loaded-module lookup only; no scans
        if (_v109_any_enabled()
                and not _v109_restore_state.get('done')
                and not _v109_restore_state.get('timer_armed')
                and now - _v109_restore_state.get('at', 0.0) >= 0.75):
            _v109_restore_state['at'] = now
            _v109_restore_native_picks()
        _v109_native_game_dispatch(
            'v109-native-visual-ticks', _v109_native_visual_ticks, now)
    except Exception:
        pass
    return processed

_process_equip_nonces = _v109_process_nonces
try:
    _v109_install()
except Exception as _v109_boot_error:
    _v109_log(('boot', repr(_v109_boot_error)),
              'boot install guarded error=%r' % (_v109_boot_error,), 1)
# v10.12.2 unlock-trim: the weapon-menu metadata thread is REMOVED. It only
# fed the retired native weapon skin list; no thread is started here any more.
_plog('[CUNLOCK] native real-row cosmetic vault layer ready (%s)'
      % _COSMETIC_UNLOCK_BUILD)

# v2.19-newhud: complete authentic Ultra/EVO kill-broadcast resources
# Device rows proved that several newer skins use GetKillHudConfigForGameplay's
# new_kill_hud_* bundle while older skins use a self-contained legacy CSB.
# The established record copier intentionally handled legacy fields only.  Add
# the missing bundle at the two final record boundaries; do not rewrite the
# template row, derive resource IDs, force DLC readiness, or borrow a donor.
_V218U_NEW_HUD_FIELDS = (
    'new_kill_hud_bg', 'new_kill_hud_fx',
    'new_kill_hud_head', 'new_kill_hud_vx_node',
)
_V218U_CONFIG_CACHE = {}
_V218U_LOG_SEEN = {}

def _v218u_log(key, message, limit=2):
    try:
        count = _V218U_LOG_SEEN.get(key, 0)
        if count < limit:
            _plog('[V218U] %s' % message)
        _V218U_LOG_SEEN[key] = count + 1
    except Exception:
        pass

def _v218u_real_new_hud_config(skin_id):
    """Return one complete config from the selected skin's real ID family."""
    template_id = _v218m_positive_id(ITEM_TO_SKIN.get(skin_id, skin_id))
    if not template_id:
        return None
    now = time.time()
    cached = _V218U_CONFIG_CACHE.get(template_id)
    if cached:
        cached_config = cached[1]
        cached_ready = (cached_config.get('_is_dlc_ready')
                        if isinstance(cached_config, dict) else None)
        # A not-ready answer must be re-queried promptly after the real DLC
        # request.  Ready and legacy cache behavior remain unchanged.
        ttl = 10.0 if cached_config and cached_ready is not False else 1.0
        if now - cached[0] < ttl:
            return cached_config
    result = None
    try:
        ids = list(_v218m_upgrade_ids(template_id) or
                   _v841_skin_ids(template_id))
        mod = sys.modules.get(
            'gclient.gameplay.uicomponents.hud_killrecord_comp')
        # Call the preserved game function.  Falling back to the current export
        # is safe (it only adds the same selected-ID candidates), but prefer the
        # original so this diagnostic/enrichment layer cannot recurse through
        # another config wrapper.
        previous = None
        if mod is not None:
            previous = (getattr(
                mod, '_orig_v841_GetKillHudConfigForGameplay', None)
                or getattr(mod, '_orig_GetKillHudConfigForGameplay', None)
                or getattr(mod, 'GetKillHudConfigForGameplay', None))
        if ids and callable(previous):
            config = _v841_config_variants(
                previous, (ids[0],), {}, ids, 'v218u-new-hud-config')
            if _proto_get(config, 'use_new_template', None) is True:
                values = {}
                for field in _V218U_NEW_HUD_FIELDS:
                    value = _proto_get(config, field, None)
                    if not _fx_value_ok(value):
                        values = {}
                        break
                    values[field] = value
                if values:
                    # Keep the authentic legacy path with the same bundle.  It
                    # is evidence for diagnostics only; the established copier
                    # remains responsible for writing legacy record fields.
                    result = dict(values)
                    result['_source_ids'] = tuple(ids)
                    # Internal resource-preflight evidence only.  The record
                    # copier still copies exactly the four public HUD fields.
                    result['_is_dlc_ready'] = _proto_get(
                        config, 'is_dlc_ready', None)
                    result['_kill_hud_csb_path'] = _proto_get(
                        config, 'kill_hud_csb_path', None)
    except Exception as exc:
        _v218u_log(('config-error', template_id, repr(exc)),
                   'new-HUD config skipped skin=%d error=%r'
                   % (template_id, exc), 1)
        result = None
    _V218U_CONFIG_CACHE[template_id] = (now, result)
    return result

def _v218u_enrich_new_hud(info, skin_id):
    if info is None or not sync_attrs.get('bSkinHack', False):
        return 0
    template_id = _v218m_positive_id(ITEM_TO_SKIN.get(skin_id, skin_id))
    if not template_id:
        return 0
    config = _v218u_real_new_hud_config(template_id)
    if not config:
        return 0
    copied = []
    for field in _V218U_NEW_HUD_FIELDS:
        value = config[field]
        try:
            if _mapping_get(info, field, None) == value:
                continue
            if _mapping_set(info, field, value):
                copied.append(field)
        except Exception:
            continue
    if copied:
        _v218u_log(('record', template_id, tuple(copied)),
                   'authentic new-HUD bundle skin=%d ids=%r fields=%r '
                   'legacy_path=%r values=%r'
                   % (template_id, config.get('_source_ids'), copied,
                      config.get('_kill_hud_csb_path'),
                      {field: config[field]
                       for field in _V218U_NEW_HUD_FIELDS}), 1)
    return len(copied)

_v218u_previous_copy = globals().get('_copy_skin_kill_broadcast_data')

def _v218u_copy_with_new_hud(info, skin_id):
    result = (_v218u_previous_copy(info, skin_id)
              if callable(_v218u_previous_copy) else None)
    try:
        _v218u_enrich_new_hud(info, skin_id)
    except Exception as exc:
        _v218u_log(('copy-error', skin_id, repr(exc)),
                   'new-HUD record copy skipped skin=%s error=%r'
                   % (skin_id, exc), 1)
    return result

if callable(_v218u_previous_copy):
    _copy_skin_kill_broadcast_data = _v218u_copy_with_new_hud

# panel_kill.Push has its own previously captured legacy copier, so enriching
# only PushKillRecord would still lose the bundle on the final renderer path.
_v218u_previous_panel_invoke = _v218m_panel_invoke

def _v218u_panel_invoke(previous, args, kwargs, has_subject):
    info = kwargs.get('info')
    if info is None:
        index = 1 if has_subject else 0
        if len(args) > index:
            info = args[index]
    try:
        if info is not None and sync_attrs.get('bSkinHack', False):
            _v218u_enrich_new_hud(info, _v218m_forced_template())
    except Exception as exc:
        _v218u_log(('panel-error', repr(exc)),
                   'new-HUD panel copy skipped error=%r' % (exc,), 1)
    return _v218u_previous_panel_invoke(
        previous, args, kwargs, has_subject)

_v218m_panel_invoke = _v218u_panel_invoke
_plog('[V218U] authentic complete Ultra/EVO new-HUD broadcast bundle ready')

# v2.19-newhud-resources: real selected-row DLC completion + final-call evidence
# Hellride's complete new-HUD config still reported is_dlc_ready=False after
# AutoDownloadItem(max_item) returned.  Start the same authentic config lookup
# during the established merge/apply path and, only while that answer is False,
# request the selected row's real string dlc_id through the loaded native API.
# Never copy/force readiness, derive a DLC id, or turn a numeric resource icon
# into a lobby item.  The original PlayKillAnim call and result stay exact.
_V218UR_DLC_STATE = {}
_V218UR_LOG_SEEN = {}
_V218UR_DLC_ATTEMPTS = 3
_V218UR_DLC_SPACING = 1.5

def _v218ur_log(key, message, limit=2):
    try:
        count = _V218UR_LOG_SEEN.get(key, 0)
        if count < limit:
            _plog('[V218UR] %s' % message)
        _V218UR_LOG_SEEN[key] = count + 1
    except Exception:
        pass

def _v218ur_dlc_callback(success, key):
    """Observe the native (success, key) callback; never synthesize readiness."""
    try:
        template_id, dlc_id = key
    except Exception:
        template_id, dlc_id = 0, key
    _v218ur_log(('callback', key, repr(success)),
                'authentic new-HUD DLC callback skin=%s dlc=%r success=%r '
                'readiness_unchanged' % (template_id, dlc_id, success), 1)
    return None

def _v218ur_authentic_dlc_id(template_id, config):
    """Read a real string dlc_id from this selected item/template family."""
    rows = []
    ids = list(config.get('_source_ids') or ())
    if template_id not in ids:
        ids.append(template_id)
    for module_name in ('gclient.data.lobby_item_data',
                        'gclient.data.item_feature_data'):
        module = sys.modules.get(module_name)
        data = getattr(module, 'data', None) if module is not None else None
        if data is None:
            continue
        for row_id in ids:
            try:
                row = _data_get(data, row_id, None)
                if row is not None:
                    rows.append(row)
            except Exception:
                continue
    try:
        for module_name in FX_SOURCE_MODULES:
            row = _fx_row(module_name, template_id)
            if row is not None:
                rows.append(row)
                break
    except Exception:
        pass
    seen = set()
    for row in rows:
        if id(row) in seen:
            continue
        seen.add(id(row))
        try:
            value = _proto_get(row, 'dlc_id', None)
            if isinstance(value, str) and value.strip():
                return value.strip()
        except Exception:
            continue
    return None

def _v218ur_request_real_dlc(template_id, config):
    if not isinstance(config, dict) or config.get('_is_dlc_ready') is not False:
        return 0
    dlc_id = _v218ur_authentic_dlc_id(template_id, config)
    if not dlc_id:
        _v218ur_log(('no-dlc-id', template_id),
                    'new-HUD not ready skin=%d; selected rows expose no '
                    'string dlc_id, nothing fabricated' % template_id, 1)
        return 0
    key = (template_id, dlc_id)
    now = time.time()
    count, last = _V218UR_DLC_STATE.get(key, (0, 0.0))
    if count >= _V218UR_DLC_ATTEMPTS or now - last < _V218UR_DLC_SPACING:
        return 0
    try:
        module = sys.modules.get('gclient.framework.util.dlc_download_request')
        request_cls = getattr(module, 'DlcDownloadRequest', None) \
            if module is not None else None
        instance_fn = getattr(request_cls, 'instance', None) \
            if isinstance(request_cls, type) else None
        owner = instance_fn() if callable(instance_fn) else None
        request = getattr(owner, 'RequestDlc', None) if owner is not None else None
        if not callable(request):
            _v218ur_log(('api-missing', template_id),
                        'new-HUD DLC request API unavailable skin=%d; '
                        'native readiness preserved' % template_id, 1)
            return 0
        _V218UR_DLC_STATE[key] = (count + 1, now)
        # Official signature: RequestDlc(dlc_ids, callback, key).  The first
        # argument is iterated, so a bare string would incorrectly request
        # one DLC per character.  The callback receives (success, key); its
        # result is evidence only and never marks the HUD config ready.
        result = request([dlc_id], _v218ur_dlc_callback, key)
        _v218ur_log(('request', key, count + 1, repr(result)),
                    'authentic new-HUD DLC skin=%d item=%s dlc=%r '
                    'attempt=%d result=%r readiness_unchanged=False'
                    % (template_id,
                       (config.get('_source_ids') or (None,))[0],
                       dlc_id, count + 1, result), 1)
        return 1
    except Exception as exc:
        _v218ur_log(('request-error', key, count + 1, repr(exc)),
                    'new-HUD DLC request skin=%d dlc=%r attempt=%d '
                    'error=%r readiness_unchanged=False'
                    % (template_id, dlc_id, count + 1, exc), 1)
        return 0

_v218ur_previous_real_config = _v218u_real_new_hud_config

def _v218ur_real_config_with_dlc(skin_id):
    config = _v218ur_previous_real_config(skin_id)
    try:
        if config and sync_attrs.get('bSkinHack', False):
            template_id = _v218m_positive_id(ITEM_TO_SKIN.get(skin_id, skin_id))
            _v218ur_request_real_dlc(template_id, config)
    except Exception as exc:
        _v218ur_log(('config-error', skin_id, repr(exc)),
                    'new-HUD resource preflight skipped skin=%s error=%r'
                    % (skin_id, exc), 1)
    return config

_v218u_real_new_hud_config = _v218ur_real_config_with_dlc
_v218ur_previous_merge = _v218m_merge_skin

def _v218ur_merge_with_resource_preflight(skin_id):
    result = _v218ur_previous_merge(skin_id)
    try:
        if sync_attrs.get('bSkinHack', False):
            _v218ur_real_config_with_dlc(skin_id)
    except Exception as exc:
        _v218ur_log(('merge-error', skin_id, repr(exc)),
                    'new-HUD merge preflight skipped skin=%s error=%r'
                    % (skin_id, exc), 1)
    return result

if callable(_v218ur_previous_merge):
    _v218m_merge_skin = _v218ur_merge_with_resource_preflight

def _v218ur_front_factory(previous, label):
    def wrapper(self, *args, **kwargs):
        template_id = 0
        config = None
        if sync_attrs.get('bSkinHack', False):
            try:
                template_id = _v218m_forced_template()
                if template_id:
                    config = _v218ur_real_config_with_dlc(template_id)
            except Exception:
                config = None
        try:
            result = previous(self, *args, **kwargs)
        except Exception as exc:
            if template_id:
                _v218ur_log(('final-error', label, template_id, repr(exc)),
                            'final %s skin=%d args=%r kwargs=%r error=%r'
                            % (label, template_id, args, kwargs, exc), 1)
            raise
        if template_id:
            ready = config.get('_is_dlc_ready') if isinstance(config, dict) else None
            _v218ur_log(('final', label, template_id, ready,
                         repr(args), repr(result)),
                        'final %s skin=%d authentic_ready=%r args=%r '
                        'kwargs=%r result=%r'
                        % (label, template_id, ready, args, kwargs, result), 1)
        return result
    wrapper._v218ur_final = True
    return wrapper

def _v218ur_wrap_final(cls, method):
    guard = '_orig_v218ur_' + method
    try:
        if cls is None or guard in vars(cls):
            return False
        static = inspect.getattr_static(cls, method)
        previous = static.__func__ if isinstance(
            static, (staticmethod, classmethod)) else static
        if not callable(previous):
            return False
        wrapper = _v218ur_front_factory(previous, method)
        setattr(cls, guard, previous)
        if isinstance(static, staticmethod):
            setattr(cls, method, staticmethod(wrapper))
        elif isinstance(static, classmethod):
            setattr(cls, method, classmethod(wrapper))
        else:
            setattr(cls, method, wrapper)
        return True
    except Exception:
        return False

def _v218ur_install_final():
    installed = 0
    try:
        module = sys.modules.get('gclient.gameplay.uicomponents.hud_frontsight_comp')
        cls = getattr(module, 'HudFrontsightComp', None) if module is not None else None
        for method in ('OnShowKillHudAnim', 'PlayKillAnim'):
            installed += int(bool(_v218ur_wrap_final(cls, method)))
    except Exception:
        pass
    return installed

if not getattr(_v842g_install, '_v218ur_install', False):
    _v218ur_previous_install = _v842g_install

    def _v218ur_install_with_final():
        stats = _v218ur_previous_install()
        try:
            stats['newhud_final'] = _v218ur_install_final()
        except Exception:
            pass
        return stats

    _v218ur_install_with_final._v218ur_install = True
    _v842g_install = _v218ur_install_with_final

try:
    _v218ur_install_final()
except Exception:
    pass
_plog('[V218UR] authentic new-HUD resource preflight/final-call layer ready')

        # v10.12.3-v2.101 POST-INSTALL DEFECT ROUND  (levi_debug-15.txt) (see the R*_FIXES.md changelogs)

_V2101_TAG = 'NEXORA-V2101-POSTFIX-v10.12.3-scopesync2'
_V2101_MODEL_METHODS = (
    'Reload3PModelForVehicle', 'RefreshLowerModelForPara',
    'OnLoadModel',
)

def _v2101_note(key, msg, limit=2):
    """Bounded, deduplicated diagnostic line.  Never raises."""
    try:
        n = _V2101_NOTES.get(key, 0) + 1
        _V2101_NOTES[key] = n
        if n <= limit:
            _plog('[V2101FIX] ' + msg)
    except Exception:
        pass

def _v2101_melee_ui_owner(values):
    """True when the caller is a genuine melee skin window/component."""
    try:
        for value in values[:4]:
            if 'Melee' in getattr(type(value), '__name__', ''):
                return True
    except Exception:
        pass
    return False

def _v44_model_loaded(model):
    """True when this WeaponModel actually has a resource behind it.

    The dump lists the two members that answer that question
    (levi_sdk_dump, INST WeaponModel attrs):
        _modelIsValid   - the model passed its own validation
        loaded          - the resource finished loading
    Both are the game's own flags; reading them is what tells
    "constructed" apart from "actually built".
    """
    if model is None:
        return False
    try:
        for name in ('_modelIsValid', 'loaded'):
            try:
                v = getattr(model, name, None)
            except Exception:
                v = None
            if v is True:
                return True
    except Exception:
        pass
    return False

def _v44_model_identity(case):
    """Return a comparable tuple of (case ids) vs (model ids).

    If case.weapon_id != model.weapon_id the case is rendering a resource that
    belongs to a DIFFERENT weapon - the "melee overwrote dagger" observation.
    If case.guise_id != model.guise_id the skin is stale.  Everything here is
    a plain attribute read off the game's own objects.
    """
    def val(obj, name):
        try:
            v = getattr(obj, name, None)
        except Exception:
            return None
        if isinstance(v, (int, float, str)) or v is None:
            return v
        try:
            return int(v)
        except Exception:
            return repr(type(v).__name__)
    model = getattr(case, 'model', None)
    scab = getattr(case, 'scabbard_model', None)
    if model is None:
        return None
    out = {
        'case': (val(case, 'weapon_id'), val(case, 'skin_id'),
                 val(case, 'guise_id')),
        'model': (val(model, 'weapon_id'), val(model, 'skin_id'),
                  val(model, 'guise_id')),
        'model_part': val(model, 'part_type'),
        'model_ok': bool(_v44_model_loaded(model)),
        'valid': val(model, '_modelIsValid'),
        'loaded': val(model, 'loaded'),
        'twin': val(model, 'is_twin'),
        'scab': None if scab is None else (val(scab, 'weapon_id'),
                                           val(scab, 'guise_id')),
    }
    out['match'] = out['case'] == out['model']
    return out

def _v44_melee_drive_official_model(case):
    """Rebuild a MeleeCase visual layers through its OWN official methods.

    The v109/v2101/v2114 layers wrote weapon_id / skin_id / guise_id and then
    hoped for .LoadModelSkin / .RefreshModel / .ChangePartModel.  MeleeCase has
    none of those on itself - its layers live on the case sub-objects, so the
    official channel list is discovered per case.  Trail: R44_FIXES.md.
    """
    used = []
    errors = []
    try:
        # r50: BUILD THE MODEL FIRST.  ChangeWeaponGuise (melee_case.py:153)
        # calls self.model.ChangePartModel(...), and RefreshModelSkin
        # (melee_case.py:439) calls LoadModelSkin on self.model too.  On a
        # case that was constructed but never loaded, self.model is None, so
        # both raise:
        #   ChangeWeaponGuise=AttributeError("'NoneType' object has no
        #                                    attribute 'IsValid'")
        # _CreateWeaponModel (weapon_case_base.py:92) is the case's OWN
        # constructor for that member - it builds a WeaponModel from
        # self.weapon_id / skin_id / is_fps_weapon / owner.  Calling it here
        # is what makes the whole official chain possible; without it every
        # later call is a no-op that throws.
        # r51b: BUILD THE MODEL THE MELEE WAY.
        #
        # The previous revision called weapon_case_base.ShowModel here.  That
        # is structurally wrong for a MeleeCase and the device log proved it (see the R*_FIXES.md changelogs)
        model = getattr(case, 'model', None)
        pre_loaded = _v44_model_loaded(model)
        guise_ready = _v2101_melee_guise_ready(case)
        guise_id = getattr(case, 'guise_id', None)
        guise_item_id = getattr(case, 'guise_item_id', None)
        drove_decorate = False
        drove_guise = False
        if pre_loaded and guise_ready and callable(getattr(case, 'ChangeWeaponGuise', None)):
            try:
                case.ChangeWeaponGuise(guise_id or None, guise_item_id or None)
                used.append('ChangeWeaponGuise')
                drove_guise = True
            except Exception as exc:
                errors.append('ChangeWeaponGuise=%r' % (exc,))
        if not drove_guise:
            try:
                fn = getattr(case, 'RefreshWeaponDecorate', None)
                if callable(fn):
                    fn()
                    used.append('RefreshWeaponDecorate')
                    drove_decorate = True
                else:
                    errors.append('RefreshWeaponDecorate=missing')
            except Exception as exc:
                errors.append('RefreshWeaponDecorate=%r' % (exc,))
        model = getattr(case, 'model', None)
        if model is None and not drove_decorate:
            create = getattr(case, '_CreateWeaponModel', None)
            if callable(create):
                try:
                    made = create()
                    if made is not None and getattr(case, 'model', None) is None:
                        case.model = made
                    used.append('_CreateWeaponModel')
                except Exception as exc:
                    errors.append('_CreateWeaponModel=%r' % (exc,))
        model = getattr(case, 'model', None)
        try:
            ident = _v44_model_identity(case)
            if ident:
                _v2101_note(('melee-model-ident', ident),
                            '[V44MODEL] ident %r' % (ident,), 6)
        except Exception:
            pass
        # Body skin (D1): only when engine model is already present.
        fn = getattr(case, 'RefreshModelSkin', None)
        if callable(fn) and model is not None and getattr(model, 'model', None) is not None:
            try:
                fn()
                used.append('RefreshModelSkin')
            except Exception as exc:
                errors.append('RefreshModelSkin=%r' % (exc,))
        # Scabbard (D2): RefreshWeaponDecorate already calls LoadScabbardModel;
        # only invoke here when ChangeWeaponGuise ran and scabbard is absent.
        fn = getattr(case, 'LoadScabbardModel', None)
        if (callable(fn) and not drove_decorate and guise_ready
                and getattr(case, 'scabbard_model', None) is None):
            try:
                fn()
                used.append('LoadScabbardModel')
            except Exception as exc:
                errors.append('LoadScabbardModel=%r' % (exc,))
        # DUAL MELEE: a DualMeleeCase carries THREE model members
        # (dual_melee_case.__init__, line 17):
        #     model, lefthand_melee_model, melee_extra_model
        # Its ExecAllModelFunc (dual_melee_case.py:164) fans over all three,
        # and its ChangeWeaponGuise (169) drives lefthand_melee_model with
        # _GetGuiseModelId BEFORE calling super().  Driving only `model`
        # therefore leaves the LEFT hand on its previous build - the avatar
        # then holds a two-handed weapon with a one-handed grip, which is
        # exactly the reported "dual melee held like a single melee".
        #
        # r52: DualMeleeCase.RefreshWeaponDecorate (dual_melee_case.py:50)
        # ALREADY references LoadSubModel, so the RefreshWeaponDecorate call
        # above builds both sub-models.  Driving LoadSubModel a second time
        # here rebuilt them again and detached whatever the first pass had
        # attached - the device log shows this loop never even ran
        # (used= has no LoadSubModel entry), so the guard below is what
        # matters: only build a sub-model that is genuinely absent, and never
        # re-build one the official pass just created.
        is_dual = hasattr(case, 'lefthand_melee_model')
        if is_dual:
            for attr in ('lefthand_melee_model', 'melee_extra_model'):
                if not hasattr(case, attr):
                    continue
                if getattr(case, attr, None) is not None:
                    # exists (loaded or not) - the official refresh owns it
                    continue
                fn = getattr(case, 'LoadSubModel', None)
                if callable(fn):
                    try:
                        fn()
                        used.append('LoadSubModel(%s)' % attr)
                    except Exception as exc:
                        errors.append('LoadSubModel=%r' % (exc,))
                break
        # A dual case needs the left hand attached to the LEFT hand slot, not
        # to the shared equip slot - otherwise both models sit in the same
        # tach point (the broken grip).  RaiseLeftHandWeapon is the official
        # attach (dual_melee_case.py:287 -> AttachLeftHandWeaponToLeftHand).
        #
        # r52: this is the ONLY thing that puts the left model in the hand, and
        # the screenshot shows the weapon floating detached from empty fists -
        # a model that exists but was never attached.  Run it for any dual case
        # whose left model exists, and run RaiseWeapon FIRST so the hand graph
        # is up before the attach lands.
        if is_dual:
            raise_fn = getattr(case, 'RaiseWeapon', None)
            if callable(raise_fn):
                try:
                    raise_fn()
                    used.append('RaiseWeapon')
                except Exception as exc:
                    errors.append('RaiseWeapon=%r' % (exc,))
        fn = getattr(case, 'RaiseLeftHandWeapon', None)
        if callable(fn) and getattr(case, 'lefthand_melee_model',
                                    None) is not None:
            try:
                fn()
                used.append('RaiseLeftHandWeapon')
            except Exception as exc:
                errors.append('RaiseLeftHandWeapon=%r' % (exc,))
        # Push a refresh into both loaded parts the official way.
        # r50: ExecAllModelFunc walks self.model AND self.scabbard_model
        # (melee_case.py:148); on a dual case it also walks
        # lefthand_melee_model + melee_extra_model.  With a part missing it
        # raises on the part that exists, so only fan when one is alive.
        fn = getattr(case, 'ExecAllModelFunc', None)
        has_part = (getattr(case, 'model', None) is not None
                    or getattr(case, 'scabbard_model', None) is not None
                    or getattr(case, 'lefthand_melee_model', None) is not None)
        if callable(fn) and has_part:
            for name in ('RefreshModelSkin', 'RefreshHasGuiseDlcId'):
                try:
                    fn(name)
                    used.append('ExecAllModelFunc(%s)' % name)
                except Exception as exc:
                    errors.append('ExecAllModelFunc(%s)=%r' % (name, exc))
    except Exception as exc:
        errors.append('driver=%r' % (exc,))
    try:
        _v2101_note(('melee-official-drive', type(case).__name__,
                     tuple(used)),
                    'melee official model drive case=%s used=%r errors=%r'
                    % (type(case).__name__, tuple(used), tuple(errors)), 3)
    except Exception:
        pass
    return used

def _v2101_melee_guise_ready(case):
    """True only when the case's official guise resolution yields real data.

    r54.  `guise_template_data` is a METHOD on weapon_case_base
    (weapon_case_base.py:262), not an attribute, so the previous
    `getattr(case, 'guise_template_data', None) is not None` gate was always
    True - a bound method is never None.  The official guise path
    (_GetGuiseModelId / _GetGuiseScabbardModelId) calls
    `self.guise_template_data.IsValid()`, so when the method answers None the
    call raises "'NoneType' object has no attribute 'IsValid'" - exactly the
    device-log failure that aborted the whole visual chain on MeleeCase.

    Resolve the method and test its RESULT.  A non-callable attribute is used
    as-is.  Any exception means "not ready" and the caller falls through to
    the field-based skin/model channels, which never touch it.
    """
    try:
        value = getattr(case, 'guise_template_data', None)
        if value is None:
            return False
        if callable(value):
            value = value()
        if value is None:
            return False
        # The official path needs a live proto; IsValid() is what it calls.
        probe = getattr(value, 'IsValid', None)
        if callable(probe):
            return bool(probe())
        return True
    except Exception:
        return False

def _v2101_melee_guise_fallback(case, equip_id, skin_id, guise_id,
                                guise_item_id, exc):
    """Official post-create appearance channel for a half-built MeleeCase.

    v8.36 already established that a melee case born clean is driven through
    ChangeWeaponSkin / ChangeWeaponGuise / LoadModelSkin on a fully-built
    case.  The official MeleeCase.ChangeWeaponGuise resolves its appearance
    through guise_template_data (melee_case.py:153); when that field is still
    None on a half-built case, the resolution dereferences it and raises
    "'NoneType' object has no attribute 'IsValid'".  Commit the same visual
    fields directly, then take the first official model/skin refresh the case
    actually offers.  This is cosmetic-only local state; the authenticated
    backpack item, GUID and slot are untouched.
    """
    try:
        for name, value in (
                ('weapon_id', equip_id), ('body_weapon_id', equip_id),
                ('skin_id', skin_id), ('guise_id', guise_id),
                ('guise_item_id', guise_item_id or None)):
            try:
                setattr(case, name, value)
            except Exception:
                pass
        model = getattr(case, 'model', None)
        left = getattr(case, 'lefthand_melee_model', None)
        # v44: drive the case's OWN official methods first - they are the only
        # thing that (re)builds the scabbard model and the hands.  The old
        # candidate scan below never touched `scabbard_model`.
        _v44_used = []
        try:
            driver = globals().get('_v44_melee_drive_official_model')
            if callable(driver):
                _v44_used = driver(case) or []
        except Exception:
            _v44_used = []
        # guise_template_data is what the official ChangeWeaponGuise resolves
        # through (melee_case.py:153); when it is absent, ChangeWeaponSkin and
        # the guise-taking overloads dereference the same None, so they are
        # not retried here.  The skin/model channels below are field-based and
        # do not depend on it.
        #
        # r54 BUG: weapon_case_base.guise_template_data (weapon_case_base.py:
        # 262) is a METHOD.  getattr(case, 'guise_template_data', None) returns
        # the bound method, which is never None, so this gate was always True.
        # The method itself can still answer None (its data.get(guise_id)
        # misses), and _GetGuiseModelId / _GetGuiseScabbardModelId then run
        # `self.guise_template_data.IsValid()` on that None - the device log's
        # AttributeError("'NoneType' object has no attribute 'IsValid'") from
        # ChangeWeaponGuise on a half-built MeleeCase.  Resolve it and test the
        # RESULT.  Resolving also warms the cache the official path reads.
        can_guise = _v2101_melee_guise_ready(case)
        candidates = [(case, 'LoadModelSkin', (skin_id,)),
                      (case, 'LoadModelSkin', ()),
                      (case, 'RefreshModel', ()),
                      (model, 'ChangePartModel', (skin_id,)),
                      (left, 'ChangePartModel', (skin_id,))]
        if can_guise:
            candidates[:0] = [(case, 'ChangeWeaponSkin', (skin_id,)),
                              (case, 'ChangeWeaponSkin', (skin_id, guise_item_id))]
        used = list(_v44_used)
        for target, name, args in candidates:
            fn = getattr(target, name, None) if target is not None else None
            if not callable(fn):
                continue
            try:
                fn(*args)
                used.append(name)
                break
            except Exception:
                continue
        _v2101_note(('melee-guise-fallback', type(case).__name__,
                     tuple(used)),
                    'melee guise fallback case=%s error=%r official=%r '
                    'visual fields read back directly; equip retained'
                    % (type(case).__name__, exc, tuple(used)), 3)
        return True
    except Exception:
        return False

def _v2101_local_combat():
    try:
        getter = globals().get('_local_combat_avatar')
        cav = getter() if callable(getter) else None
        if cav is not None:
            return cav
        avatar, _warehouse = _v109_native_avatar()
        return avatar
    except Exception:
        return None

def _v2101_nova_evo_selection():
    """(hero, appearance, twin, transform) resolved ONLY from official data."""
    try:
        avatar, _warehouse = _v109_native_avatar()
        if avatar is None:
            return (0, 0, 0, 0)
        hero_id = _v109_int(_v109_striker_current_hero(avatar), 0)
        appearance = _v109_int(
            _v109_striker_actual_skin(avatar, hero_id), 0) if hero_id else 0
        if not hero_id or not appearance:
            return (0, 0, 0, 0)
        util = sys.modules.get('gclient.util.hero_transform_util')
        normalizer = getattr(util, 'GetCombatHeroTransformSkinItemId', None)
        resolver = getattr(util, 'GetHeroTransformItemId', None)
        transform = 0
        if callable(normalizer) and callable(resolver):
            normalized = _v109_int(normalizer(appearance), 0)
            if normalized:
                transform = _v109_int(resolver(normalized), 0)
        module = sys.modules.get(
            'gclient.gameplay.logic_base.models.nova_twin_skin_model_component')
        if module is None:
            importer = globals().get('_ea_import')
            module = importer(
                'gclient.gameplay.logic_base.models.'
                'nova_twin_skin_model_component'
            ) if callable(importer) else None
        twin_resolver = getattr(module, 'GetNovaTwinSkinItemId', None)
        twin = (_v109_int(twin_resolver(appearance), 0)
                if callable(twin_resolver) else 0)
        if not transform and not twin:
            return (0, 0, 0, 0)
        return (hero_id, appearance, twin, transform)
    except Exception as exc:
        _v2101_note(('nova-selection-error', repr(exc)),
                    'NOVA EVO selection guarded error=%r' % (exc,), 2)
        return (0, 0, 0, 0)

def _v2101_nova_switch():
    """Menu 'Switch Form' -> the official NOVA twin-skin transform request."""
    hero_id, appearance, twin, transform = _v2101_nova_evo_selection()
    cav = _v2101_local_combat()
    if not appearance or cav is None:
        _v2101_note(('nova-switch-unavailable', hero_id, appearance),
                    'NOVA Switch Form withheld: no authenticated local EVO '
                    'suit (hero=%d appearance=%d)' % (hero_id, appearance), 2)
        return False
    enum = _v109_enum()
    suit = getattr(enum, 'Suit', None) if enum is not None else None
    results = []
    allowed = None
    try:
        can = getattr(cav, 'CanRequestNovaTwinSkinTransform', None)
        if callable(can):
            allowed = bool(can())
    except Exception:
        allowed = None
    request = getattr(cav, 'RequestNovaTwinSkinTransform', None)
    if callable(request):
        for args in ((), (suit,) if suit is not None else ()):
            try:
                results.append(('RequestNovaTwinSkinTransform',
                                repr(request(*args))))
                break
            except Exception as exc:
                results.append(('RequestNovaTwinSkinTransform',
                                'error:' + repr(exc)[:80]))
    if twin and suit is not None:
        play = getattr(cav, 'TryPlayNovaTwinSkinTransform', None)
        if callable(play):
            try:
                results.append(('TryPlayNovaTwinSkinTransform',
                                repr(play(suit, appearance, twin, True))))
            except Exception as exc:
                results.append(('TryPlayNovaTwinSkinTransform',
                                'error:' + repr(exc)[:80]))
    _v2101_note(('nova-switch', hero_id, appearance, twin),
                'NOVA NOVA EVO Switch Form hero=%d appearance=%d twin=%d '
                'transform=%d gate=%r official=%r (official APIs only; '
                'device result not claimed)'
                % (hero_id, appearance, twin, transform, allowed,
                   tuple(results)), 3)
    return bool(results)

def _v2101_nova_change_look():
    """Menu 'Change Look' -> official EVO appearance refresh + Suit re-drive."""
    hero_id, appearance, twin, transform = _v2101_nova_evo_selection()
    cav = _v2101_local_combat()
    if not appearance or cav is None:
        _v2101_note(('nova-look-unavailable', hero_id, appearance),
                    'NOVA Change Look withheld: no authenticated local EVO '
                    'suit (hero=%d appearance=%d)' % (hero_id, appearance), 2)
        return False
    _V2101_NOVA_STATE['look_on'] = not _V2101_NOVA_STATE['look_on']
    results = []
    for name, args in (
            ('RefreshNovaTwinSkinAppearance', ()),
            ('RefreshNovaTwinSkinAppearance', (appearance,))):
        fn = getattr(cav, name, None)
        if not callable(fn):
            continue
        try:
            results.append((name, repr(fn(*args))))
            break
        except Exception as exc:
            results.append((name, 'error:' + repr(exc)[:80]))
    # Re-drive the SAME authenticated Suit through the established official
    # combat refresh and FPS arm-clothes channels; no new appearance ID.
    try:
        request = globals().get('_v109_striker_request_combat_refresh')
        if callable(request):
            request(cav, hero_id)
            results.append(('combat_refresh', 'queued'))
    except Exception as exc:
        results.append(('combat_refresh', 'error:' + repr(exc)[:80]))
    try:
        fps = globals().get('_v2100_fps_refresh')
        if callable(fps):
            fps(None, hero_id, 0)
            results.append(('fps_arm_refresh', 'done'))
    except Exception as exc:
        results.append(('fps_arm_refresh', 'error:' + repr(exc)[:80]))
    _v2101_note(('nova-look', hero_id, appearance,
                 _V2101_NOVA_STATE['look_on']),
                'NOVA NOVA EVO Change Look hero=%d appearance=%d '
                'twin=%d transform=%d state=%s official=%r'
                % (hero_id, appearance, twin, transform,
                   'alt' if _V2101_NOVA_STATE['look_on'] else 'base',
                   tuple(results)), 3)
    return bool(results)

def _v2101_scene_restore():
    """match -> hall: re-apply saved native picks to the rebuilt hall doll."""
    try:
        if not (_v109_category_enabled('striker')
                or _v109_category_enabled('melee')):
            return False
        state = _v109_restore_state
        state['done'] = False
        state['attempts'] = 0
        state['cosmetics_done'] = set()
        state['slices'] = 0
        state['timer_armed'] = False
        try:
            _v109_restore_native_picks()
        except Exception as exc:
            _v2101_note(('scene-restore-picks-error', repr(exc)),
                        'scene restore pick error=%r' % (exc,), 2)
        avatar, _warehouse = _v109_native_avatar()
        hero_id = 0
        if avatar is not None:
            try:
                hero_id = _v109_int(_v109_striker_current_hero(avatar), 0)
            except Exception:
                hero_id = 0
        _v2101_note(('scene-restore', hero_id),
                    'match -> hall: saved native picks re-applied (hero=%d)' % hero_id, 3)
        return True
    except Exception as exc:
        _v2101_note(('scene-restore-error', repr(exc)),
                    'scene restore guarded error=%r' % (exc,), 2)
        return False

def _v35_snapshot_hall():
    """v10.13.3-r35: the hall avatar's equipped gameplay cosmetics.

    Whatever the user SEES applied in the lobby (their own picks, the
    server state, our restores) is the lobby truth.  The match replay
    merges this snapshot so loot / skydive / parachute / trailing /
    death-box / vehicle / bomb / medicine picks reach gameplay even
    when their save-channel record never landed (a category toggled
    off at pick time never injected the item, so the equip wrapper
    could not record it - debug-20's replay set held 5 bombs + 1
    medicine only).
    """
    try:
        getter = globals().get('_v109_native_avatar')
        avatar, _warehouse = getter() if callable(getter) else (None, None)
        if avatar is None:
            return False
        snap = {}
        for rpc, field in (globals().get('_V218R_ONSET_FIELDS')
                           or {}).items():
            try:
                value = _v109_int(getattr(avatar, field, 0), 0)
            except Exception:
                value = 0
            if value:
                snap[(rpc, 0)] = value
        for rpc, map_name in (globals().get('_V218R_PICK_MAPS')
                              or {}).items():
            try:
                holder = getattr(avatar, map_name, None)
                if holder is None or not callable(
                        getattr(holder, 'get', None)):
                    continue
                for slot, value in list(holder.items())[:64]:
                    item = _v109_int(value, 0)
                    if item:
                        snap[(rpc, _v109_int(slot, -1))] = item
            except Exception:
                continue
        if snap:
            _V35_HALL_SNAPSHOT.clear()
            _V35_HALL_SNAPSHOT.update(snap)
        return True
    except Exception:
        return False

def _v2101_scene_check():
    """Cheap scene-edge check on the EXISTING 0.75s game-thread pump."""
    try:
        scene = _hero_scene_stable()
        # v10.13.3-r35 (debug-20): the r34 game-start model watchdog is
        # REMOVED - the crash dump pins it exactly: _v2101_scene_check
        # -> _v2100_fps_refresh -> arm_clothes setattr -> ShowModel ->
        # ReloadSkeleton -> BindEventSignalNotify SEGFAULT, 6 s after a
        # vehicle model reload while the car transition was still
        # settling.  A delayed blind model rebuild is not safe; the r33
        # event-driven re-drive right after each official reload stays.
        # In its place: while in the hall, snapshot the local avatar's
        # equipped gameplay cosmetics every 2 s (cheap reads) so the
        # match replay re-applies everything the user actually sees in
        # the lobby.
        try:
            if (scene == 'hall'
                    and time.time() - _V35_SNAPSHOT_AT[0] >= 2.0):
                _V35_SNAPSHOT_AT[0] = time.time()
                _v35_snapshot_hall()
        except Exception:
            pass
        # v10.13.3-r37 (debug-22): the r36 churn-settled re-drive is
        # REMOVED - it segfaulted at a melee switch (scene_check ->
        # _v2100_fps_refresh -> arm_clothes setattr -> ShowModel -> Load ->
        # CreateModel) because "quiet" cannot see a load that is IN FLIGHT.
        # Second failed delayed-re-drive after the r34 watchdog: in this
        # engine ANY arm_clothes write outside an official completion call
        # stack can segfault.  Only the r33 post-hook re-drives (inside
        # official stacks, crash-free since rev 33) remain.
        previous = _V2101_SCENE[0]
        if scene == previous:
            return
        _V2101_SCENE[0] = scene
        _V2101_SCENE[1] = time.time()
        # v10.13.3-r36 (debug-21): the match replay state resets on the
        # scene EDGE.  The weapon-fx pump that hosts the replay tick does
        # not run in the hall, so the tick's own "scene != match" reset
        # never fired between matches - every match after the first
        # inherited MATCH_DONE=True / VERIFY_ROUNDS=5 and got NO replay
        # (debug-21: the hall-snapshot merge ran for match #1 only).
        try:
            if scene != 'match':
                _V218R_MATCH_DONE[0] = False
                _V218R_MATCH_AT[0] = 0.0
                _V218R_VERIFY_AT[0] = 0.0
                _V218R_VERIFY_ROUNDS[0] = 0
                _V33_THROWABLE_REDRIVE_AT[0] = 0.0
                for _cn in ('_V109_STRIKER_COMBAT_PENDING',
                            '_V2199_CAM_TPS_VIS', '_V2199_DEFERRED_HAND',
                            '_v218scope_case_state', '_V2190_OPTIC_RETRY'):
                    _c = globals().get(_cn)
                    if isinstance(_c, (dict, list)):
                        _c.clear()
                if scene == 'hall':
                    globals()['_V65_HALL_ENTER_AT'] = [time.time()]
        except Exception:
            pass
        try:
            _V33_MELEE_FAILS.clear()
        except Exception:
            pass
        try:
            _V34_MELEE_ASYNC_TRIES.clear()
            _V34_MELEE_ASYNC_WAIT[0] = 0.0
        except Exception:
            pass
        try:
            if scene == 'match' and previous != 'match':
                _V34_GRENADE_PULSE_AT[0] = time.time() + 6.0
            else:
                _V34_GRENADE_PULSE_AT[0] = 0.0
        except Exception:
            pass
        if previous == 'match' and scene == 'hall':
            _delayed = False
            try:
                _tm = sys.modules.get('Timer') or __import__('Timer')
                _add = getattr(_tm, 'addTimer', None)
                if callable(_add):
                    _add(1.5, lambda: _v109_native_game_dispatch(
                        'v2101-scene-restore', _v2101_scene_restore))
                    _delayed = True
            except Exception:
                _delayed = False
            if not _delayed:
                _v109_native_game_dispatch(
                    'v2101-scene-restore', _v2101_scene_restore)
    except Exception:
        pass

def _v2101_after_model_reload(label, owner):
    """Re-drive FPS arms after an official vehicle/3P model rebuild."""
    if _V2101_MODEL_BUSY[0]:
        return
    now = time.time()
    if now - _V2101_MODEL_LAST[0] < 5.0:
        return
    _V2101_MODEL_LAST[0] = now
    _V2101_MODEL_BUSY[0] = True
    try:
        local = False
        try:
            check = globals().get('_striker_is_local')
            local = bool(callable(check) and check(owner))
        except Exception:
            local = False
        if not local:
            return
        hero_id = 0
        try:
            hero_id = _v109_int(_hero_id_deep(owner), 0)
        except Exception:
            hero_id = 0
        fps = globals().get('_v2100_fps_refresh')
        if callable(fps) and hero_id:
            fps(None, hero_id, 0)
            # v10.13.3-r35: no delayed re-drive - the r34 watchdog
            # segfaulted mid-match (see the scene-check note).
        _v2101_note(('model-reload', label, hero_id),
                    'official model reload %s hero=%d: authenticated FPS '
                    'arm-clothes Suit refresh re-driven' % (label, hero_id), 3)
    finally:
        _V2101_MODEL_BUSY[0] = False

def _v2101_install_model_hooks():
    """Post-hooks only.  Never wraps OnReloadHandModel (recursion)."""
    added = []
    for mod_name, cls_name in _HEROFX_SPECS:
        try:
            module = sys.modules.get(mod_name)
            cls = getattr(module, cls_name, None) if module is not None else None
            if not isinstance(cls, type):
                continue
            for method in _V2101_MODEL_METHODS:
                key = (mod_name, cls_name, method)
                if key in _V2101_INSTALLED:
                    continue
                previous = cls.__dict__.get(method)
                if (not isinstance(previous, type(lambda: 0))
                        or getattr(previous, '_v2101_model', False)):
                    continue
                label = '%s.%s' % (cls_name, method)

                def _make(prev, tag):
                    @functools.wraps(prev)
                    def wrapper(self, *args, **kwargs):
                        result = prev(self, *args, **kwargs)
                        try:
                            _v2101_after_model_reload(tag, self)
                        except Exception:
                            pass
                        return result
                    wrapper._v2101_model = True
                    return wrapper

                setattr(cls, method, _make(previous, label))
                _V2101_INSTALLED.add(key)
                added.append(label)
        except Exception:
            continue
    if added:
        _v2101_note(('model-hooks', tuple(added)),
                    'model-reload persistence hooks installed=%r' % (added,), 1)
    return len(added)

_v2101_base_process_nonces = globals().get('_process_equip_nonces')

def _v2101_process_nonces(reason='tick'):
    """Read the two new ACTION nonces on the established nonce consumer."""
    processed = False
    try:
        if callable(_v2101_base_process_nonces):
            processed = bool(_v2101_base_process_nonces(reason))
    except Exception:
        pass
    try:
        switch = _v109_int(sync_attrs.get('iNovaSwitchNonce', 0), 0)
        look = _v109_int(sync_attrs.get('iChangeLookNonce', 0), 0)
        if switch != _V2101_NOVA_STATE['switch']:
            _V2101_NOVA_STATE['switch'] = switch
            if switch:
                _v109_native_game_dispatch(
                    'v2101-nova-switch', _v2101_nova_switch)
                processed = True
        if look != _V2101_NOVA_STATE['look']:
            _V2101_NOVA_STATE['look'] = look
            if look:
                _v109_native_game_dispatch(
                    'v2101-nova-look', _v2101_nova_change_look)
                processed = True
        _v2101_scene_check()
        now = time.time()
        if now - _V2101_NOVA_STATE['install_at'] >= 5.0:
            _V2101_NOVA_STATE['install_at'] = now
            _v2101_install_model_hooks()
    except Exception as exc:
        _v2101_note(('nonce-error', repr(exc)),
                    'v2.101 nonce consumer guarded error=%r' % (exc,), 2)
    return processed

_process_equip_nonces = _v2101_process_nonces
try:
    _v2101_install_model_hooks()
except Exception:
    pass
_plog('[V2101FIX] post-install defect layer ready %s' % _V2101_TAG)

# v10.12.3 FIX R1 - three additive, evidence-bounded candidate fixes
# This layer is a CANDIDATE, not a device-approved fix.  It is deliberately
# additive: no existing function is removed, no working path is rewritten,
# and every new helper fails closed.  Device evidence for this round is
# levi_debug-14.txt only; device acceptance stays OPEN.
#
#   1. FPP striker arms: Step 0 proved the hand_model_id channel was vetoed
#      twelve times with bHeroSkinHack=False / native_combat_owned=True.
#      The veto now honours the live native striker category, and gate 5 has
#      an own-item authoritative proto fallback.  The four Step 0-probed
#      builder classes are re-asserted on that same property channel.
#   2. Switch Form: data-only completion of missing feature fields on our
#      OWN mirrored EVO family rows, from authentic same-family rows.  No
#      hard-coded appearance ID, no button drawing, no entitlement/RPC write,
#      no animation/alive gate bypass, no forced DLC readiness.  A bounded
#      read-only trace names the exact IDs and predicates for the next log.
#   3. Missing kill broadcast: additive, empty-field-only pass AFTER the
#      established copier/enrichment chain, scoped to the 15 device-logged
#      applied-but-never-enriched IDs.  Only same-family authentic rows are
#      read, only empty fields are filled, no row is created, no derived
#      resource ID, no forced DLC readiness, no forced kill_effect change.

_FIXR1_TAG = 'NEXORA-FIXR1-v10.12.3-three-fix'
_FIXR1_ARM_BUILDERS = (
    'OnReloadHandModel',
    'RefreshLowerModelForPara', 'Reload3PModelForVehicle',
)
_FIXR1_ARM_DONE = set()
_FIXR1_ARM_LOG = {}

# The 15 IDs classified from all 14 device logs as applied but never enriched
# (research section 4.1).  They are a bounded TRIGGER set, not values to copy:
# every filled value still comes from an authentic row of the selected skin
# family.  Working / already-enriched IDs are untouched by construction.
_FIXR1_KB_LOGGED_IDS = frozenset((
    291100011, 1011990155, 4211990163, 501199011, 4311990092,
    20100489, 311199005, 491199002, 61199012, 151100004,
    211990203, 1311990073, 201100009, 5211990042, 451199014,
))

def _fixr1_note(book, key, message, limit=2):
    """One bounded, deduplicated line.  Never raises; never touches disk."""
    try:
        count = book.get(key, 0)
        if count < limit:
            _plog(message)
        book[key] = count + 1
    except Exception:
        pass

def _fixr1_arm_note(key, message, limit=2):
    _fixr1_note(_FIXR1_ARM_LOG, key, '[FIXR1] ' + message, limit)

def _fixr1_own_hand_proto(hid):
    """Own-item authoritative FPP hand proto for the LOCAL striker only.

    Gate 1 of _v109_hand_model_for is now allowed to open on the native
    striker category.  Gate 5 must then not depend on the retired menu
    forced-skin resolver alone: resolve this hero's OWN native actual item
    (the same key the legacy hall/emote consumers use), then read only its
    authoritative lobby_item_data / hero_skin_data rows.  No donor, no
    invented ID, no new row.  Reads are read-only; the return is a proto,
    not a write.
    """
    try:
        hero_id = _v109_int(hid, 0)
        if hero_id <= 0:
            return None
        legacy = globals().get('_v109_striker_legacy_skin')
        item_id = _v109_int(legacy(hero_id), 0) if callable(legacy) else 0
        if item_id <= 0:
            return None
        row = _v109_row(item_id)
        if row is None:
            return None
        row_hero = _v109_int(_v109_field(row, 'hero_id', 0), 0)
        if row_hero and row_hero != hero_id:
            return None
        for proto in (row, _hero_skin_data_row(row)):
            if proto is None:
                continue
            fps = _safe_int(_hero_proto_get(proto, 'fps_model_id', 0), 0)
            # v44: only a modern per-hero fps model may become the hands.
            #
            # This used to accept ANY fps > 0, so a base/universal suit made
            # this resolver return a proto that _v109_hand_model_for's gate
            # then had to decline (device log, 50x each):
            #   [STEP0] gate=answer-declined-fps hid=101 fps_model_id=20356
            #           pick=3000010109 (not a modern per-hero fps model)
            #   [STEP0] gate=answer-declined-fps hid=124 fps_model_id=4408
            #           pick=3000000270
            # 20356 / 4408 are body-scale ids (the giant FPS view the gate
            # guards against), and those picks are BASE suits, not striker
            # skins.  Declining them is correct; producing them was the bug.
            # Same 9-digit rule as the gate, so the two can never disagree,
            # and a real striker suit (510300341, 510700091) is unaffected.
            if fps <= 0:
                continue
            _fixr1_body = _safe_int(_hero_proto_get(proto, 'model_id', 0), 0)
            _fixr1_skin = (_safe_int(_hero_proto_get(proto, 'hero_skin_id', 0), 0) or _v109_int(_v109_field(row, 'hero_skin_id', 0), 0))
            _fixr1_legacy_ok = bool(
                0 < fps < 100000000
                and _fixr1_skin > 0
                and _fixr1_body > 0
                and fps != _fixr1_body)
            if fps >= 100000000 or _fixr1_legacy_ok:
                _fixr1_arm_note(
                    ('own-hand', hero_id, item_id, fps),
                    'own-item hand proto hero=%d item=%d fps_model_id=%d'
                    % (hero_id, item_id, fps), 1)
                return proto
            _fixr1_arm_note(
                ('own-hand-base-suit', hero_id, item_id, fps),
                'own-item hand proto hero=%d item=%d fps_model_id=%d is a '
                'base/universal suit - native hand channel retained'
                % (hero_id, item_id, fps), 1)
            return None
    except Exception:
        pass
    return None

def _fixr1_install_hand_model_builders():
    """Re-assert the four Step 0-probed builders on the hand_model_id channel.

    Strictly idempotent: it only re-applies the EXISTING, self-guarding
    _install_hand_model_native property installer to the classes that own
    those builders.  It does not wrap the builders, does not build a second
    model, does not substitute a value and does not add a tick or thread.
    The established unit-force-before-hand-native install order is kept.
    """
    installed = []
    installer = globals().get('_install_hand_model_native')
    if not callable(installer):
        return installed
    specs = globals().get('_HEROFX_SPECS') or ()
    for mod_name, cls_name in specs:
        try:
            mod = sys.modules.get(mod_name)
            cls = getattr(mod, cls_name, None) if mod is not None else None
            if not isinstance(cls, type):
                continue
            owned = tuple(m for m in _FIXR1_ARM_BUILDERS if m in cls.__dict__)
            if not owned:
                continue
            key = (mod_name, cls_name, owned)
            if key in _FIXR1_ARM_DONE:
                continue
            found = []
            installer(cls, found)
            prop = cls.__dict__.get('hand_model_id')
            fget = getattr(prop, 'fget', None) if prop is not None else None
            ready = bool(getattr(fget, '_treacky_hmn', False))
            _FIXR1_ARM_DONE.add(key)
            installed.extend(found)
            _fixr1_arm_note(
                key, 'builder-class=%s methods=%r hand_model_id_channel=%s'
                % (cls_name, owned, ready), 1)
        except Exception:
            continue
    return installed

# 2. Switch Form - data-only EVO family completion + bounded read-only trace
_FIXR1_FORM_FIELDS = (
    'exclusive_slide_effect', 'hero_effect_lobby',
    'hero_effect_Ingame_self', 'hero_effect_Ingame',
    'hero_effect_Ingame_can_hide', 'twin_skin_item_id',
)
_FIXR1_FORM_LOG = {}

def _fixr1_form_note(key, message, limit=2):
    _fixr1_note(_FIXR1_FORM_LOG, key, '[FORMFIX] ' + message, limit)

def _fixr1_form_skip(hero_id, appearance, reason):
    _fixr1_form_note(('skip', hero_id, appearance, reason),
                     'hero=%d appearance=%d reason=%s changed=False'
                     % (hero_id, appearance, reason), 1)
    return 0

def _fixr1_form_get(table, key):
    if table is None or not key:
        return None
    try:
        if callable(getattr(table, 'get', None)):
            return table.get(key) or table.get(str(key))
    except Exception:
        pass
    return None

def _fixr1_form_field(row, field):
    """Present (including a genuine 0/False/empty) wins; only absent is None."""
    try:
        return _v109_field(row, field, _V109_MISSING)
    except Exception:
        return _V109_MISSING

def _fixr1_striker_form_data(owner, hero_id, equipped, appearance):
    """Complete missing authentic EVO family feature fields, data-only.

    Runs on EVERY verified equip (including a non-maximum level), before the
    native UI queries the row.  Only our own mirrored family rows are ever
    completed, and only from authentic (non-mirrored) rows of the SAME
    official family, validated by the game's own ItemId2BaseLevelItem map via
    _v109_striker_level_info.  Existing genuine values - including zero and
    off - always win.  No row is created, no ID is hard-coded, no button is
    drawn, no entitlement/RPC is written, no DLC readiness is forced.
    """
    try:
        hero_id = _v109_int(hero_id, 0)
        equipped = _v109_int(equipped, 0)
        appearance = _v109_int(appearance, 0)
        if hero_id <= 0 or appearance <= 0:
            return 0
        if not _v109_category_enabled('striker'):
            return _fixr1_form_skip(hero_id, appearance, 'category-off')
        if _v109_injected_record(appearance) is None:
            return _fixr1_form_skip(hero_id, appearance, 'not-our-mirrored-row')
        family = _v109_striker_evolution_family(appearance)
        if not family or len(family) > 32:
            return _fixr1_form_skip(hero_id, appearance,
                                   'no-official-evolution-family')
        members = []
        for _level, item in family:
            item = _v109_int(item, 0)
            if item > 0 and item not in members:
                members.append(item)
        if appearance not in members:
            return _fixr1_form_skip(hero_id, appearance,
                                   'appearance-not-in-family')
        base = None
        for item in members:
            info = _v109_striker_level_info(item)
            if not info:
                continue
            if base is None:
                base = info[0]
            elif info[0] != base:
                return _fixr1_form_skip(hero_id, appearance,
                                       'mixed-official-base-family')

        feature_mod = sys.modules.get('gclient.data.item_feature_data')
        feature_table = getattr(feature_mod, 'data', None)
        skin_mod = sys.modules.get('gclient.data.hero_skin_data')
        skin_table = getattr(skin_mod, 'data', None)
        lobby_mod = sys.modules.get('gclient.data.lobby_item_data')
        lobby_table = getattr(lobby_mod, 'data', None)

        target_lobby = _fixr1_form_get(lobby_table, appearance)
        skin_id = _v109_int(_v109_field(target_lobby, 'hero_skin_id', 0), 0)
        group = _fixr1_form_get(skin_table, hero_id)
        target_skin = _fixr1_form_get(group, skin_id)
        target_feature = _fixr1_form_get(feature_table, appearance)

        # Read-only predicate evidence for the next device log.  Nothing is
        # forced, no transform is requested and no animation/alive gate is
        # bypassed; we only report what the official resolvers answer.
        util = sys.modules.get('gclient.util.hero_transform_util')
        normalizer = getattr(util, 'GetCombatHeroTransformSkinItemId', None)
        resolver = getattr(util, 'GetHeroTransformItemId', None)
        cdata = sys.modules.get('gclient.util.cdata_util')
        upgrade = getattr(cdata, 'GetUpgradeItemInfo', None)
        transform_item = 0
        if callable(normalizer) and callable(resolver):
            normalized = _v109_int(normalizer(appearance), 0)
            if normalized:
                transform_item = _v109_int(resolver(normalized), 0)
        bound = (_v109_striker_transform_binding(transform_item)
                 if transform_item else None)
        level = _v109_striker_level_info(appearance)
        twin = _fixr1_form_field(target_skin, 'twin_skin_item_id')
        slide = _fixr1_form_field(target_feature, 'exclusive_slide_effect')
        effects = dict(
            (name, _fixr1_form_field(target_skin, name))
            for name in ('hero_effect_lobby', 'hero_effect_Ingame_self',
                         'hero_effect_Ingame', 'hero_effect_Ingame_can_hide'))
        _fixr1_form_note(
            ('trace', hero_id, equipped, appearance),
            'hero=%d equipped=%d appearance=%d hero_skin_id=%d level=%r '
            'base=%r family=%d twin=%r slide=%r hero_effects=%r '
            'transform_item=%d bound=%r predicates=upgrade_info:%r '
            'normalizer:%r resolver:%r'
            % (hero_id, equipped, appearance, skin_id, level, base,
               len(members), None if twin is _V109_MISSING else twin,
               None if slide is _V109_MISSING else slide,
               dict((k, None if v is _V109_MISSING else v)
                    for k, v in effects.items()),
               transform_item, bound, callable(upgrade),
               callable(normalizer), callable(resolver)), 1)

        # Complete ONLY absent fields on our OWN existing mirrored rows, from
        # authentic (non-mirrored) rows of the same official family.
        filled = []
        targets = [row for row in (target_feature, target_skin)
                   if row is not None]
        for field in _FIXR1_FORM_FIELDS:
            for row in targets:
                if _fixr1_form_field(row, field) is not _V109_MISSING:
                    continue
                value = _V109_MISSING
                for item in members:
                    if item == appearance \
                            or _v109_injected_record(item) is not None:
                        continue
                    donor_lobby = _fixr1_form_get(lobby_table, item)
                    donor_skin_id = _v109_int(
                        _v109_field(donor_lobby, 'hero_skin_id', 0), 0)
                    for donor in (
                            _fixr1_form_get(feature_table, item),
                            _fixr1_form_get(group, donor_skin_id),
                            donor_lobby):
                        candidate = _fixr1_form_field(donor, field)
                        if candidate is not _V109_MISSING \
                                and _fx_value_ok(candidate):
                            value = candidate
                            break
                    if value is not _V109_MISSING:
                        break
                if value is not _V109_MISSING \
                        and _mapping_set(row, field, value):
                    filled.append((field, value))
        _fixr1_form_note(
            ('fill', hero_id, appearance, tuple(f for f, _v in filled)),
            'hero=%d appearance=%d filled=%r changed=%s'
            % (hero_id, appearance,
               [f for f, _v in filled], bool(filled)), 1)
        return len(filled)
    except Exception:
        return 0

# 3. Missing kill broadcast - additive, empty-field-only same-family pass
_FIXR1_KB_FIELDS = (
    'kill_tip_icon_replace', 'kill_tip_icon_2_replace',
    'kill_avatar_effect', 'kill_mat', 'Team_kill_mat', 'team_kill_mat',
    'kill_fx', 'kill_fx_id', 'kill_effect_id', 'kill_hud_id',
    'kill_hud_csb_path',
)
# These four stay the exclusive property of the established V218U / V218UR
# new-HUD bundle.  They are used below ONLY as a working-record guard; this
# layer never writes them and never re-queries the config/DLC resolver.
_FIXR1_KB_NEW_HUD_FIELDS = (
    'new_kill_hud_bg', 'new_kill_hud_fx',
    'new_kill_hud_head', 'new_kill_hud_vx_node',
)
_FIXR1_KB_LOG = {}

def _fixr1_kb_note(key, message, limit=2):
    _fixr1_note(_FIXR1_KB_LOG, key, '[KBFIX] ' + message, limit)

def _fixr1_kb_row(table, key):
    if table is None or not key:
        return None
    try:
        return _data_get(table, key)
    except Exception:
        return None

def _fixr1_kb_base(value):
    try:
        if isinstance(value, (tuple, list)) and value:
            return _v218m_positive_id(value[0])
        return _v218m_positive_id(value)
    except Exception:
        return 0

def _fixr1_missing_broadcast(info, skin_id, template_id, is_mine=True):
    """Fill ONLY empty broadcast fields from authentic SAME-FAMILY rows.

    Called from the kill-feed hook immediately AFTER the established copier
    and _v841_enrich_kill_config chain, and only for a local kill with the
    weapon master on.  Scoped to the 15 device-logged missing IDs, so all 22
    already-enriched IDs keep byte-identical records.  A record that already
    carries any broadcast effect is returned unchanged (changed=False).  No
    template row is rewritten, no row is created, no resource ID is derived,
    no DLC readiness is forced, no kill_effect flag is changed and no donor
    family is borrowed.
    """
    try:
        if info is None or not is_mine:
            return 0
        if not bool(sync_attrs.get('bSkinHack', False)):
            return 0
        template_id = _v218m_positive_id(
            ITEM_TO_SKIN.get(skin_id, skin_id) or template_id)
        if not template_id:
            return 0
        skin_info = WEP_SKIN_INFO.get(template_id) or {}
        item_id = _v218m_positive_id(
            SKIN_TO_ITEM.get(template_id)
            or skin_info.get('lobby_item_id') or template_id)
        logged = (_v218m_positive_id(skin_id), template_id, item_id)
        if not any(value in _FIXR1_KB_LOGGED_IDS for value in logged):
            return 0

        # Working-path guard: any genuine broadcast value => zero changes.
        # hud_kill_ui / guise_* / kill_effect are set unconditionally by the
        # established copier, so they are deliberately NOT part of the guard.
        for field in _FIXR1_KB_FIELDS + _FIXR1_KB_NEW_HUD_FIELDS:
            if _v842g_info_value(info, field) is not None:
                _fixr1_kb_note(
                    ('working', template_id),
                    'skin=%s item=%s template=%s changed=False working record '
                    'already has broadcast data'
                    % (skin_id, item_id, template_id), 1)
                return 0

        # Official family membership, using the game's own level map.  A
        # foreign max-level row is rejected unless ItemId2BaseLevelItem puts
        # it in the SAME base family as the selected item.
        ids = _v218m_upgrade_ids(template_id) or ()
        max_item = 0
        if ids:
            candidate = _v218m_positive_id(ids[0])
            if candidate:
                if candidate in (item_id, template_id):
                    max_item = candidate
                else:
                    cdata = sys.modules.get('gclient.util.cdata_util')
                    resolver = getattr(cdata, 'ItemId2BaseLevelItem', None)
                    mapping = resolver() if callable(resolver) else None
                    if callable(getattr(mapping, 'get', None)):
                        base_item = _fixr1_kb_base(mapping.get(item_id))
                        base_max = _fixr1_kb_base(mapping.get(candidate))
                        if base_item and base_max and base_item == base_max:
                            max_item = candidate
                    if not max_item:
                        _fixr1_kb_note(
                            ('reject-max', template_id, candidate),
                            'template=%s rejected foreign max item=%s'
                            % (template_id, candidate), 1)

        template_mod = sys.modules.get('gclient.data.gun_skin_template_data')
        template_table = getattr(template_mod, 'data', None)
        feature_mod = sys.modules.get('gclient.data.item_feature_data')
        feature_table = getattr(feature_mod, 'data', None)
        sources = [
            ('gun_skin_template_data[%s]' % template_id,
             _fixr1_kb_row(template_table, template_id)),
        ]
        for key in (item_id, template_id, max_item):
            if key:
                sources.append(('item_feature_data[%s]' % key,
                                _fixr1_kb_row(feature_table, key)))
        raw = skin_info.get('raw_effect_fields') or {}
        sources.append(('raw_effect_fields[%s]' % template_id, raw))
        sources.append(('SKIN_LOBBY_PROTO[%s]' % template_id,
                        SKIN_LOBBY_PROTO.get(template_id)))

        # V218U / V218UR remain the SOLE owners of the four new-HUD fields.
        # The established _v218u_copy_with_new_hud chain already enriches them
        # from the authentic config (and owns the bounded DLC preflight).  We
        # deliberately do not call that resolver a second time and never fill
        # those four fields here: no duplicate config query, no extra DLC
        # request, no forced readiness, no derived resource ID.
        fields = _FIXR1_KB_FIELDS
        use_new = False
        dlc_ready = None
        filled = []
        source_label = ''
        for field in fields:
            if _v842g_info_value(info, field) is not None:
                continue
            value = None
            for label, row in sources:
                candidate = _proto_get(row, field, None) \
                    if row is not None else None
                if _fx_value_ok(candidate):
                    value, source_label = candidate, label
                    break
            if value is None:
                continue
            if _mapping_set(info, field, value):
                filled.append((field, source_label, value))
        _fixr1_kb_note(
            ('fill', template_id, tuple(f for f, _s, _v in filled)),
            'skin=%s item=%s template=%s max_item=%s source=%r fields=%r '
            'use_new_template=%r is_dlc_ready=%r changed=%s'
            % (skin_id, item_id, template_id, max_item, source_label,
               [f for f, _s, _v in filled], use_new, dlc_ready,
               bool(filled)), 1)
        return len(filled)
    except Exception:
        return 0

_plog('[FIXR1] %s candidate layer ready (host validation only; '
      'device acceptance open)' % _FIXR1_TAG)

# >>> V2102_CONTEXT_BLOCK_START
# v2.102 CONTEXT FIX - NOVA EVO + melee context persistence
# Device evidence: nova bug.mp4 (7.49 s, NOVA EVO purple <-> crimson transform
# with unchanged FPP hands), striker skin bug .mp4 (20.39 s, skin picker with
# unchanged FPP weapon/hand model), Screenshot_20261107-185932.jpg (aircraft),
# Screenshot_20261107-180528.jpg (home lobby), levi_debug-2.txt (52,728
# lines).  Official API names below were read from that log, not invented.
#
# ROOT CAUSE (single): every existing refresh layer is scoped to
# scene == 'match' and to CombatAvatar/PlayerCombatAvatar.  The FPP hand model,
# the aircraft/team-lobby Doll, the home-lobby Doll and the range/vault/
# match-lobby melee case are SEPARATE object instances rebuilt by their own
# official callbacks; they never receive the re-apply.
#
# THIS LAYER IS STRICTLY EVENT-DRIVEN.  It adds:
#   * NO thread, NO timer, NO tick, NO per-frame polling, NO sleep call,
#     NO heap walk, NO dynamic import, NO new RPC or property
#     read on any frame.  Hook install reuses the EXISTING 5 s check inside
#     the established 0.75 s nonce pump.
#   * Post-hooks ONLY on official callbacks the game already invokes.
#   * One re-entrancy flag + short per-channel throttles, so a hook cascade
#     or retry storm is impossible.
#   * Local-only, fail-closed, bounded/deduplicated diagnostics.
# Exact 100 ms / 10 Hz ESP ceiling, 26 threads, all v2.100/v2.101/visual
# scopes, all 8 menu pages/controls stay unchanged.  NO hard-coded skin IDs.
# HOST VERIFIABLE ONLY; DEVICE ACCEPTANCE STAYS OPEN.

_V2102_TAG = 'NEXORA-V2102-CONTEXT-FIX-v10.12.3-scopesync2'
_V2102_BUSY = [False]
_V2102_LAST = [0.0]
_V2102_HAND_LAST = [0.0]
_V2102_HALL_LAST = [0.0]
_V2102_MELEE_LAST = [0.0]
_V2102_INSTALL_AT = [0.0]
_V2102_INSTALLED = set()
_V2102_LOG = {}

# Official transform channel (from [HERO-FX] match-probe combat_avatar).
_V2102_TRANSFORM_SPECS = (
    ('gclient.gameplay.logic_base.entities.combat_avatar', 'CombatAvatar',
     ('RequestNovaTwinSkinTransform', 'TryPlayNovaTwinSkinTransform',
      'RefreshNovaTwinSkinAppearance', 'NotifyNovaSkinTransformStateChanged',
      'PlayerInput_OnNovaTwinSkinTransform')),
    ('gclient.gameplay.logic_base.entities.combat_avatar',
     'PlayerCombatAvatar',
     ('RequestNovaTwinSkinTransform', 'TryPlayNovaTwinSkinTransform',
      'RefreshNovaTwinSkinAppearance', 'NotifyNovaSkinTransformStateChanged',
      'EnterNovaTwinSkinEmote')),
)

# Official combat / FPP-hand / vehicle / skydive model rebuild channel.
_V2102_COMBAT_SPECS = (
    ('gclient.gameplay.logic_base.entities.combat_avatar',
     'PlayerCombatAvatar',
     ('OnReloadHandModel', 'OnReloadPlayerModel', 'OnModelLoadedForResetUnit',
      'OnLoadModel',
      'Reload3PModelForVehicle', 'RefreshLowerModelForPara',
      'ClearCloseParachuteAttachModel')),
    ('gclient.gameplay.logic_shootingrange.combat_avatar_shootingrange',
     'PlayerCombatAvatarShootingRange',
     ('OnLoadModel', 'ShowModel', 'InitAvatarModel')),
    ('gclient.gameplay.logic_shootingrange.combat_avatar_shootingrange',
     'RobotCombatAvatarShootingRange', ('OnLoadModel', 'ShowModel')),
)

# Official home lobby / aircraft / skydive / personal-homepage channel.
_V2102_HALL_SPECS = (
    ('gclient.gamesystem.entities.hall_doll', 'Doll',
     ('ShowAircraftModel', 'ShowSkydiveModel', 'ShowParachuteSkinModel',
      'OnHallShowModelLoaded', 'ShowHeroSkinModel', 'ShowDisplayModel')),
    ('gclient.gamesystem.entities.hall_doll', 'HallDollShowModel',
     ('ShowAircraftModel', 'ShowSkydiveModel', 'OnHallShowModelLoaded',
      'ShowModel')),
    ('gclient.gamesystem.models.hall_model_component', 'HallModelComponent',
     ('OnHallShowModelLoaded',)),
    ('gclient.gamesystem.uihall.ui_personal_homepage_v2.'
     'components.personal_homepage_model_comp',
     'PersonalHomepageModelComp',
     ('RefreshPersonalHomepageModel', 'OnPersonalHomepageModelInfoChanged')),
    ('gclient.framework.commoncomps.showroom_component',
     'HeroSelectModelCtrl',
     ('ShowAircraftModel', 'ShowSkydiveModel', 'ShowModel',
      'ChangeArmClothes')),
)

# Official melee-case creation channel (Vault / Range / lobby / match).
_V2102_MELEE_SPECS = (
    ('gclient.gameplay.logic_base.entities.combatavatarmembers.'
     'cimp_backpack', 'CombatAvatarMember',
     ('GetMeleeWeaponCase', 'GetCurWeaponCase')),
    ('gclient.gameplay.logic_base.entities.combat_avatar',
     'PlayerCombatAvatar', ('OnCombatItemModelCreated',)),
)

def _v2102_note(key, msg, limit=2):
    """Bounded, deduplicated diagnostic.  Never raises, never blocks."""
    try:
        n = _V2102_LOG.get(key, 0) + 1
        _V2102_LOG[key] = n
        if n <= limit:
            log = globals().get('_plog')
            if callable(log):
                log('[V2102FIX] ' + msg)
    except Exception:
        pass

def _v2102_int(value, default=0):
    fn = globals().get('_v109_int')
    if callable(fn):
        try:
            return fn(value, default)
        except Exception:
            pass
    try:
        return int(value)
    except Exception:
        return default

def _v2102_local_cav():
    """The LOCAL combat avatar (or the hall avatar when no combat space)."""
    getter = globals().get('_local_combat_avatar')
    if callable(getter):
        try:
            cav = getter()
            if cav is not None:
                return cav
        except Exception:
            pass
    fn = globals().get('_v109_native_avatar')
    if callable(fn):
        try:
            pair = fn()
            return pair[0] if pair else None
        except Exception:
            pass
    return None

def _v2102_local_ok(owner):
    """Local-only gate for combat avatars AND the local hall Doll."""
    if owner is None:
        return False
    check = globals().get('_striker_is_local')
    if callable(check):
        try:
            if check(owner):
                return True
        except Exception:
            pass
    try:
        cav = _v2102_local_cav()
        if cav is not None and owner is cav:
            return True
        get_hero = getattr(owner, 'GetHeroId', None)
        current = globals().get('_v109_striker_current_hero')
        if (callable(get_hero) and callable(current) and cav is not None):
            hid = _v2102_int(get_hero(), 0)
            cur = _v2102_int(current(cav), 0)
            if hid and cur and hid == cur:
                return True
    except Exception:
        pass
    return False

def _v2102_evo_active():
    """(hero, appearance, twin, transform) from OFFICIAL data only."""
    fn = globals().get('_v2101_nova_evo_selection')
    if not callable(fn):
        return (0, 0, 0, 0)
    try:
        sel = fn()
        if sel and _v2102_int(sel[1], 0):
            return sel
    except Exception:
        pass
    return (0, 0, 0, 0)

def _v2102_scene():
    fn = globals().get('_hero_scene_stable')
    if callable(fn):
        try:
            return fn()
        except Exception:
            pass
    return 'unknown'

def _v2102_displayed_skin(cav):
    """Read the CURRENT displayed hero skin from the official getter.

    _v2100_fps_refresh() otherwise resolves the base Suit again, which is
    why a NOVA transform changed the 3P model but the FPP hands kept the
    old form.  This read happens ONCE per transform event, never per frame.
    """
    if cav is None:
        return 0
    for name in ('GetDisplayHeroSkinItemId', 'GetActualSkinItemId'):
        fn = getattr(cav, name, None)
        if callable(fn):
            try:
                value = _v2102_int(fn(), 0)
                if value:
                    return value
            except Exception:
                continue
    return 0

def _v2102_refresh_hand(label, owner):
    """ONE official FPP hand-model rebuild after a real transform event.

    This is the fix for 'skin transforms but FPP hands stay the same'.
    RefreshNovaTwinSkinAppearance changes the 3P appearance only; the
    separate hand_model_id / replay_hand_model channel needs the game's own
    OnReloadHandModel.  _v2100_fps_refresh() already ends in that official
    rebuild, so call it FIRST with the CURRENT displayed form and only fall
    back to a direct rebuild when it was gated out.  Never two rebuilds,
    never per frame.
    """
    now = time.time()
    if now - _V2102_HAND_LAST[0] < 0.5:
        return False
    sel = _v2102_evo_active()
    if not sel[1]:
        return False
    cav = _v2102_local_cav()
    if cav is None:
        return False
    _V2102_HAND_LAST[0] = now
    used = []
    displayed = _v2102_displayed_skin(cav)
    fps = globals().get('_v2100_fps_refresh')
    rebuilt = 0
    if callable(fps) and sel[0]:
        try:
            rebuilt = fps(None, sel[0], displayed)
            used.append('fps_arm_refresh(display=%d,rc=%d)'
                        % (displayed, rebuilt))
        except Exception:
            pass
    if not rebuilt:
        _hl65 = globals().get('_v2199_hand_loading')
        if callable(_hl65) and _hl65(cav):
            try:
                globals()['_V2199_DEFERRED_HAND'][id(cav)] = time.time()
            except Exception:
                pass
            used.append('defer-loading')
        else:
            fn = getattr(cav, 'OnReloadHandModel', None)
            if callable(fn):
                try:
                    fn()
                    used.append('OnReloadHandModel')
                except Exception as exc:
                    _v2102_note('hand-error',
                                'official hand rebuild guarded error=%r'
                                % (exc,), 2)
    _v2102_note('hand',
                'transform %s hero=%d: official FPP hand rebuild=%r '
                '(one shot, event-driven)' % (label, sel[0], tuple(used)), 3)
    return bool(used)

def _v2102_refresh_combat(label, owner):
    """Re-drive FPS arms + official NOVA appearance on a combat model event."""
    if not _v2102_local_ok(owner):
        return False
    sel = _v2102_evo_active()
    hero = sel[0]
    if not hero:
        deep = globals().get('_hero_id_deep')
        hero = _v2102_int(deep(owner), 0) if callable(deep) else 0
    fps = globals().get('_v2100_fps_refresh')
    if callable(fps) and hero:
        try:
            fps(None, hero, 0)
        except Exception:
            pass
    method = label.rsplit('.', 1)[-1]
    if method in ('Reload3PModelForVehicle', 'RefreshLowerModelForPara',
                  'ClearCloseParachuteAttachModel', 'ShowAircraftModel',
                  'ShowSkydiveModel', 'ShowParachuteSkinModel'):
        cav = _v2102_local_cav()
        refresh = getattr(cav, 'RefreshNovaTwinSkinAppearance', None) \
            if cav is not None else None
        if callable(refresh):
            try:
                refresh()
            except Exception:
                pass
    _v2102_note('combat-' + method,
                'official model event %s hero=%d: FPS arms / EVO '
                'appearance re-driven (no new tick)' % (label, hero), 2)
    return True

def _v2102_refresh_hall(label, owner):
    """Re-apply saved picks AFTER the hall/aircraft/homepage model loads.

    v2.101 fired its restore once on the match->hall EDGE, before the Doll
    finished loading; the later official rebuild then reverted to default.
    This is the fix for 'bugs in home lobby and becomes normal sometimes'
    and for 'skin does not change in aircraft before skydive'.
    """
    now = time.time()
    if now - _V2102_HALL_LAST[0] < 3.0:
        return False
    if _v2102_scene() != 'hall':
        return False
    enabled = globals().get('_v109_category_enabled')
    if not callable(enabled):
        return False
    active = False
    for category in ('striker', 'melee'):
        try:
            if enabled(category):
                active = True
                break
        except Exception:
            continue
    if not active:
        return False
    _rst = globals().get('_v109_restore_state')
    if isinstance(_rst, dict) and _rst.get('done'):
        return False
    _V2102_HALL_LAST[0] = now
    restore = globals().get('_v109_restore_native_picks')
    if callable(restore):
        try:
            restore()
        except Exception as exc:
            _v2102_note('hall-error',
                        'hall pick restore guarded error=%r' % (exc,), 2)
    _v2102_note('hall',
                'official hall/aircraft model event %s: saved native picks '
                're-applied after load; default-appearance revert countered'
                % label, 3)
    return True

def _v2102_refresh_melee(label, owner):
    """Re-drive the established melee visual once a case/model is created."""
    now = time.time()
    if now - _V2102_MELEE_LAST[0] < 1.0:
        return False
    enabled = globals().get('_v109_category_enabled')
    if not callable(enabled):
        return False
    try:
        if not enabled('melee'):
            return False
    except Exception:
        return False
    saved = globals().get('_V109_MELEE_SAVED') or {}
    item_id = _v2102_int(saved.get('item_id', 0), 0)
    if not item_id:
        pick = globals().get('_v109_config_pick')
        item_id = (_v2102_int(pick('iNativeMelee'), 0)
                   if callable(pick) else 0)
    if not item_id:
        return False
    _V2102_MELEE_LAST[0] = now
    visual = globals().get('_v109_melee_visual_apply')
    if callable(visual):
        try:
            visual(item_id)
        except Exception:
            pass
    _v2102_note('melee',
                'official melee case/model event %s item=%d: visual apply '
                're-driven once (equip retained)' % (label, item_id), 2)
    return True

def _v2102_on_event(label, owner, kind):
    """Single bounded dispatcher for every official post-hook below."""
    if _V2102_BUSY[0]:
        return
    now = time.time()
    if now - _V2102_LAST[0] < 0.4:
        return
    _V2102_LAST[0] = now
    _V2102_BUSY[0] = True
    try:
        if kind == 'transform':
            _v2102_refresh_hand(label, owner)
        elif kind == 'combat':
            _v2102_refresh_combat(label, owner)
        elif kind == 'hall':
            _v2102_refresh_hall(label, owner)
        elif kind == 'melee':
            _v2102_refresh_melee(label, owner)
    except Exception as exc:
        _v2102_note('event-error',
                    'context event %s guarded error=%r' % (label, exc), 2)
    finally:
        _V2102_BUSY[0] = False

def _v2102_install_hooks():
    """Idempotent POST-hooks only.  No wrapping of the nonce pump itself."""
    added = []
    for specs, kind in ((_V2102_TRANSFORM_SPECS, 'transform'),
                        (_V2102_COMBAT_SPECS, 'combat'),
                        (_V2102_HALL_SPECS, 'hall'),
                        (_V2102_MELEE_SPECS, 'melee')):
        for mod_name, cls_name, methods in specs:
            mod = sys.modules.get(mod_name)
            cls = getattr(mod, cls_name, None) if mod is not None else None
            if not isinstance(cls, type):
                continue
            for method in methods:
                key = (mod_name, cls_name, method)
                if key in _V2102_INSTALLED:
                    continue
                prev = cls.__dict__.get(method)
                if (not isinstance(prev, type(lambda: 0))
                        or getattr(prev, '_v2102_hook', False)):
                    continue
                label = '%s.%s' % (cls_name, method)

                def _make(_prev, _label, _kind):
                    def wrapper(self, *args, **kwargs):
                        result = _prev(self, *args, **kwargs)
                        try:
                            _v2102_on_event(_label, self, _kind)
                        except Exception:
                            pass
                        return result
                    wrapper._v2102_hook = True
                    return wrapper

                try:
                    setattr(cls, method, _make(prev, label, kind))
                    _V2102_INSTALLED.add(key)
                    added.append(label)
                except Exception:
                    continue
    if added:
        _v2102_note('hooks',
                    'context post-hooks installed=%r (no new thread/tick/'
                    'heap scan)' % (tuple(added),), 1)
    return len(added)

_v2102_base_local_equip = globals().get('_v109_local_equip')

def _v2102_local_equip(owner, rpc, params, persist=True):
    if rpc == 'ApplyMelee':
        try:
            lookup = globals().get('_v109_injected_record')
            record = None
            for value in (params or ()):
                record = lookup(value) if callable(lookup) else None
                if record:
                    break
            if record and record[1] == 'melee':
                guid = getattr(record[2], 'guid', None) \
                    or (params[0] if params else '')
                random = bool(params[1]) if len(params) > 1 else False
                complete = globals().get('_v109_melee_complete_fields')
                if callable(complete):
                    return bool(complete(owner, record[0], guid, random,
                                         persist=persist))
        except Exception as exc:
            _v2102_note('melee-equip-error',
                        'ApplyMelee context completion guarded error=%r'
                        % (exc,), 2)
    if callable(_v2102_base_local_equip):
        return _v2102_base_local_equip(owner, rpc, params, persist)
    return False

_v109_local_equip = _v2102_local_equip

_v2102_base_melee_observations = globals().get('_v109_melee_observations')

def _v2102_melee_observations(owner, receiver=None):
    result = []
    if callable(_v2102_base_melee_observations):
        try:
            result = list(_v2102_base_melee_observations(owner, receiver) or ())
        except Exception:
            result = []
    missing = globals().get('_V109_MISSING')
    candidates = []
    getter = globals().get('_local_combat_avatar')
    if callable(getter):
        try:
            cav = getter()
            if cav is not None:
                candidates.append(cav)
        except Exception:
            pass
    player_fn = globals().get('_v109_melee_visual_player')
    if callable(player_fn):
        try:
            _root, player = player_fn()
            if player is not None:
                candidates.append(player)
        except Exception:
            pass
    for value in candidates[:2]:
        try:
            if any(value is entry[0] for entry in result):
                continue
            old = getattr(value, 'arm_melee', missing)
            old_random = getattr(value, 'arm_melee_random', missing)
            if old is missing and old_random is missing:
                continue
            result.append((value, old, old_random))
        except Exception:
            continue
    return result

_v109_melee_observations = _v2102_melee_observations

_v2102_base_nova_switch = globals().get('_v2101_nova_switch')
_v2102_base_nova_look = globals().get('_v2101_nova_change_look')

def _v2102_nova_switch():
    result = False
    if callable(_v2102_base_nova_switch):
        try:
            result = bool(_v2102_base_nova_switch())
        except Exception:
            pass
    try:
        _v2102_on_event('menu.SwitchForm', _v2102_local_cav(), 'transform')
    except Exception:
        pass
    return result

def _v2102_nova_change_look():
    result = False
    if callable(_v2102_base_nova_look):
        try:
            result = bool(_v2102_base_nova_look())
        except Exception:
            pass
    try:
        _v2102_on_event('menu.ChangeLook', _v2102_local_cav(), 'transform')
    except Exception:
        pass
    return result

_v2101_nova_switch = _v2102_nova_switch
_v2101_nova_change_look = _v2102_nova_change_look

_v2102_base_process_nonces = globals().get('_process_equip_nonces')

def _v2102_process_nonces(reason='tick'):
    processed = False
    if callable(_v2102_base_process_nonces):
        try:
            processed = bool(_v2102_base_process_nonces(reason))
        except Exception:
            pass
    try:
        now = time.time()
        if now - _V2102_INSTALL_AT[0] >= 5.0:
            _V2102_INSTALL_AT[0] = now
            _v2102_install_hooks()
    except Exception:
        pass
    return processed

_process_equip_nonces = _v2102_process_nonces

try:
    _v2102_install_hooks()
except Exception:
    pass
log = globals().get('_plog')
if callable(log):
    log('[V2102FIX] context layer ready %s (event-driven; device '
        'acceptance open)' % _V2102_TAG)
# <<< V2102_CONTEXT_BLOCK_END

# >>> V2103_CONTEXT_BLOCK_START

_V2103_TAG = 'NEXORA-V2103-CONTEXT-FIX-v10.12.3-scopesync2'
_V2103_NOTES = {}
_V2103_LOG_KEYS = {}
_V2103_LOG_SUPPRESSED = [0]
_V2103_CRASH_KEYS = {}
_V2103_FORM = [0, 0.0]
_V2103_HAND_FPS = [0]
_V2103_HAND_ITEM = [0]
_V2103_MELEE_LAST = [0.0]

def _v2103_int(value, default=0):
    try:
        if isinstance(value, bool):
            return default
        return int(value)
    except Exception:
        return default

def _v2103_raw_log(msg):
    """Bypass the de-duplicator for our own bounded first-occurrence lines."""
    log = globals().get('_v2103_base_plog')
    if callable(log):
        try:
            log(msg)
        except Exception:
            pass

def _v2103_note(key, msg, limit=2):
    """Bounded, deduplicated diagnostic. Never raises, never blocks."""
    try:
        count = _V2103_NOTES.get(key, 0) + 1
        _V2103_NOTES[key] = count
        if count <= limit:
            _v2103_raw_log(msg)
    except Exception:
        pass

_v2103_base_plog = globals().get('_plog')

def _v2103_plog(msg):
    try:
        text = str(msg)
        if not text.startswith('[V2103FIX]'):
            key = text[:200]
            now = time.time()
            entry = _V2103_LOG_KEYS.get(key)
            if entry is not None:
                if now - entry[0] < 20.0:
                    entry[1] += 1
                    _V2103_LOG_SUPPRESSED[0] += 1
                    return
                skipped = entry[1]
            else:
                skipped = 0
                if len(_V2103_LOG_KEYS) >= 400:
                    _V2103_LOG_KEYS.clear()
                entry = [0.0, 0]
                _V2103_LOG_KEYS[key] = entry
            entry[0] = now
            entry[1] = 0
            if skipped:
                _v2103_base_plog('[V2103PERF] deduped %d repeated lines in '
                                 '20s: %s' % (skipped, key[:110]))
    except Exception:
        pass
    try:
        return _v2103_base_plog(msg)
    except Exception:
        return None

if callable(_v2103_base_plog):
    _plog = _v2103_plog

_v2103_threading = globals().get('threading')
_v2103_prev_hook = getattr(sys, 'excepthook', None)
_v2103_prev_thook = getattr(_v2103_threading, 'excepthook', None) \
    if _v2103_threading is not None else None
_v2103_game_hook = globals().get('_crash_prev_hook')
_v2103_game_thook = globals().get('_crash_prev_thook')

def _v2103_crash_seen(tp, val):
    try:
        key = (getattr(tp, '__name__', str(tp)), str(val)[:160])
        now = time.time()
        entry = _V2103_CRASH_KEYS.get(key)
        if entry is not None and now - entry[0] < 30.0:
            entry[1] += 1
            return True
        if len(_V2103_CRASH_KEYS) >= 128:
            _V2103_CRASH_KEYS.clear()
        _V2103_CRASH_KEYS[key] = [now, 0]
    except Exception:
        pass
    return False

def _v2103_excepthook(tp, val, tb):
    try:
        if _v2103_crash_seen(tp, val):
            hook = _v2103_game_hook
            if callable(hook):
                hook(tp, val, tb)
            return
    except Exception:
        pass
    hook = _v2103_prev_hook
    if callable(hook):
        return hook(tp, val, tb)

def _v2103_threadhook(args):
    try:
        if _v2103_crash_seen(getattr(args, 'exc_type', None),
                             getattr(args, 'exc_value', None)):
            hook = _v2103_game_thook
            if callable(hook):
                hook(args)
            return
    except Exception:
        pass
    hook = _v2103_prev_thook
    if callable(hook):
        return hook(args)

try:
    sys.excepthook = _v2103_excepthook
    if _v2103_threading is not None:
        _v2103_threading.excepthook = _v2103_threadhook
except Exception:
    pass

def _v2103_evo():
    """(hero, appearance, twin, transform) from OFFICIAL data only."""
    fn = globals().get('_v2101_nova_evo_selection')
    if not callable(fn):
        return (0, 0, 0, 0)
    try:
        sel = fn()
        if sel and _v2103_int(sel[1], 0):
            return (sel[0], sel[1], sel[2], sel[3])
    except Exception:
        pass
    return (0, 0, 0, 0)

def _v2103_local_cav():
    getter = globals().get('_local_combat_avatar')
    if callable(getter):
        try:
            cav = getter()
            if cav is not None:
                return cav
        except Exception:
            pass
    fn = globals().get('_v2102_local_cav')
    if callable(fn):
        try:
            return fn()
        except Exception:
            pass
    return None

def _v2103_fps_model(form_item):
    """Official fps_model_id for the CURRENT form. Never invented."""
    row_fn = globals().get('_v109_row')
    field_fn = globals().get('_v109_field')
    row = row_fn(form_item) if callable(row_fn) else None
    if row is not None and callable(field_fn):
        value = _v2103_int(field_fn(row, 'fps_model_id', 0), 0)
        if value:
            return value
    info = (globals().get('HERO_SKIN_INFO') or {}).get(form_item) or {}
    return _v2103_int(info.get('fps_model_id', 0), 0)

def _v2103_form_state(cav, sel):
    """Official twin-state getters win; bounded event toggle is the fallback."""
    _hero, appearance, twin, _transform = sel
    if twin and cav is not None:
        for name in ('GetNovaTwinSkinCurItemId', 'GetCurNovaTwinSkinItemId',
                     'GetNovaTwinSkinState', 'IsNovaTwinSkinTransformed'):
            fn = getattr(cav, name, None)
            if not callable(fn):
                continue
            try:
                value = fn()
            except Exception:
                continue
            number = _v2103_int(value, 0)
            if number and number == twin:
                return 1
            if isinstance(value, bool):
                return 1 if value else 0
    return 1 if _V2103_FORM[0] else 0

def _v2103_toggle_form(label):
    """One toggle per transform BURST (official events fire several times)."""
    now = time.time()
    if now - _V2103_FORM[1] < 0.6:
        return
    _V2103_FORM[1] = now
    _V2103_FORM[0] ^= 1
    _v2103_note('form-toggle',
                '[V2103FIX] NOVA EVO form event %s -> state=%s '
                '(official twin channel)' % (
                    label, 'alt' if _V2103_FORM[0] else 'base'), 4)

def _v2103_apply_form(label, owner):
    """ONE official FPP hand rebuild with the CURRENT EVO form."""
    sel = _v2103_evo()
    if not sel[1]:
        return 0
    cav = _v2103_local_cav()
    if cav is None:
        return 0
    state = _v2103_form_state(cav, sel)
    form_item = sel[2] if (state and sel[2]) else sel[1]
    fps_id = _v2103_fps_model(form_item)
    used = []
    if fps_id:
        _V2103_HAND_FPS[0] = fps_id
        _V2103_HAND_ITEM[0] = form_item
        used.append('hand_model_id=%d' % fps_id)
    _hl65 = globals().get('_v2199_hand_loading')
    hand_loading = callable(_hl65) and bool(_hl65(cav))
    merge = globals().get('_zle_arm_clothes')
    if callable(merge) and not hand_loading:
        try:
            old = getattr(cav, 'arm_clothes', None)
            merged = merge(form_item, old)
            if merged and merged[0] is not None:
                try:
                    cav.arm_clothes = merged[0]
                except Exception:
                    pass
                setter = getattr(cav, 'on_setattr', None)
                if callable(setter):
                    setter('arm_clothes', old, merged[0])
                used.append('arm_clothes=%d' % _v2103_int(merged[1], 0))
        except Exception:
            pass
    for name in ('hero_skin_proto', 'skin_proto'):
        try:
            cav.__dict__.pop(name, None)
        except Exception:
            pass
    if hand_loading:
        try:
            globals()['_V2199_DEFERRED_HAND'][id(cav)] = time.time()
        except Exception:
            pass
        used.append('defer-loading')
    else:
        rebuild = getattr(cav, 'OnReloadHandModel', None)
        if callable(rebuild):
            try:
                rebuild()
                used.append('OnReloadHandModel')
            except Exception as exc:
                _v2103_note('hand-error',
                            '[V2103FIX] official hand rebuild guarded error=%r'
                            % (exc,), 2)
    _v2103_note('hand',
                '[V2103FIX] NOVA EVO form %s hero=%d form=%d state=%s '
                'official FPP hand resolution=%r (one rebuild, '
                'event-driven)' % (label, sel[0], form_item,
                                   'alt' if state else 'base',
                                   tuple(used)), 4)
    return len(used)

_v2103_base_hand_model_for = globals().get('_v109_hand_model_for')

def _v2103_hand_model_for(self):
    base = None
    if callable(_v2103_base_hand_model_for):
        try:
            base = _v2103_base_hand_model_for(self)
        except Exception:
            base = None
    fps = _V2103_HAND_FPS[0]
    if not fps:
        return base
    try:
        local = globals().get('_striker_is_local')
        if not callable(local) or not local(self):
            return base
        scene = globals().get('_hero_scene_stable')
        if callable(scene) and scene() != 'match':
            return base
        sel = _v2103_evo()
        if not sel[1]:
            return base
        hero = globals().get('_hero_id_deep')
        if sel[0] and callable(hero) \
                and _v2103_int(hero(self), 0) != sel[0]:
            return base
    except Exception:
        return base
    return fps

if _v2103_base_hand_model_for is not None:
    _v109_hand_model_for = _v2103_hand_model_for

_v2103_base_refresh_hand = globals().get('_v2102_refresh_hand')

def _v2103_refresh_hand(label, owner):
    result = False
    if callable(_v2103_base_refresh_hand):
        try:
            result = bool(_v2103_base_refresh_hand(label, owner))
        except Exception:
            result = False
    try:
        if _v2103_evo()[1]:
            _v2103_toggle_form(label)
            _v2103_apply_form(label, owner)
    except Exception as exc:
        _v2103_note('form-error',
                    '[V2103FIX] form event %s guarded error=%r'
                    % (label, exc), 2)
    return result

if _v2103_base_refresh_hand is not None:
    _v2102_refresh_hand = _v2103_refresh_hand

_v2103_local_rpcs = globals().get('_V109_LOCAL_RPCS')
if _v2103_local_rpcs is not None and 'ApplyMelee' not in _v2103_local_rpcs:
    _V109_LOCAL_RPCS = frozenset(tuple(_v2103_local_rpcs) + ('ApplyMelee',))

def _v2103_melee_refresh_window(window):
    """Re-drive the OFFICIAL equip-button/window callbacks on the same click."""
    used = []
    for name in ('RefreshEquipState', 'UpdateBtnEquipStatus',
                 'RefreshData', 'RefreshInfo', 'RefreshPanelBuy'):
        fn = getattr(window, name, None)
        if not callable(fn):
            continue
        try:
            if name == 'RefreshEquipState':
                fn(True)
            else:
                fn()
            used.append(name)
        except Exception:
            continue
    getter = globals().get('_v109_native_avatar')
    try:
        avatar, _warehouse = getter() if callable(getter) else (None, None)
    except Exception:
        avatar = None
    for obj in (avatar, _v2103_local_cav()):
        if obj is None:
            continue
        callback = getattr(obj, '_on_set_arm_melee', None)
        if callable(callback):
            try:
                callback(getattr(obj, 'arm_melee', None))
                used.append('_on_set_arm_melee')
            except Exception:
                pass
            break
    if not used:
        button = getattr(window, 'btn_equip', None)
        if button is not None:
            try:
                if getattr(button, 'status', None) is not None:
                    button.status = True
                    used.append('btn_equip.status')
            except Exception:
                pass
    _v2103_note('melee-ui',
                '[V2103FIX] melee equip button/window official refresh=%r '
                '(immediate, equip retained)' % (tuple(used),), 3)
    return bool(used)

_v2103_base_melee_apply_window = globals().get('_v109_melee_apply_window')

def _v2103_melee_apply_window(window):
    result = False
    if callable(_v2103_base_melee_apply_window):
        try:
            result = bool(_v2103_base_melee_apply_window(window))
        except Exception:
            result = False
    if result:
        try:
            _v2103_melee_refresh_window(window)
        except Exception:
            pass
    return result

if _v2103_base_melee_apply_window is not None:
    _v109_melee_apply_window = _v2103_melee_apply_window

_V2103_CASE_CHANNELS = (
    ('ChangeWeaponSkin', 'skin'),
    ('RefreshGuise', ''),
    ('RefreshGuiseEffect', ''),
    ('RefreshIllusionEffect', ''),
    ('RefreshFeatureCache', ''),
    ('RefreshWeaponBody', ''),
    ('RefreshWeaponModelAttach', ''),
    ('RefreshWeaponMaterial', ''),
    ('RefreshExecuteOriginSkinView', ''),
    ('InitWeapon', ''),
    ('ModelAnimArmWeapon', ''),
    ('RefreshModel', ''),
    ('LoadModelSkin', ''),
)

def _v2103_melee_model_refresh(item_id):
    """Build the visible FPP/TPS melee model from the authentic case itself."""
    used = []
    player_fn = globals().get('_v109_melee_visual_player')
    if callable(player_fn):
        try:
            _root, player = player_fn()
        except Exception:
            player = None
    else:
        player = None
    if player is None:
        player = _v2103_local_cav()
    if player is None:
        return used
    models = []
    for name in ('hand_model', 'model'):
        obj = getattr(player, name, None)
        cases = getattr(obj, 'weapon_dict', None)
        if cases is not None:
            models.append((name, obj, cases))
    for label, model, cases in models:
        try:
            values = list(cases.values())[:16] \
                if callable(getattr(cases, 'values', None)) else []
        except Exception:
            values = []
        for case in values:
            if case is None or type(case).__name__ != 'MeleeCase':
                continue
            try:
                before = _v2103_int(getattr(case, 'skin_id', 0), 0)
                guise = (_v2103_int(getattr(case, 'guise_item_id', 0), 0)
                         or _v2103_int(getattr(case, 'guise_id', 0), 0))
                if not before and guise:
                    case.skin_id = guise
                skin = _v2103_int(getattr(case, 'skin_id', 0), 0) or guise
            except Exception:
                skin = 0
            for method, argument in _V2103_CASE_CHANNELS:
                fn = getattr(case, method, None)
                if not callable(fn):
                    continue
                try:
                    if argument == 'skin' and skin:
                        fn(skin)
                    elif argument == '':
                        fn()
                    else:
                        continue
                    used.append(label + '.' + method)
                except Exception:
                    continue
            for method in ('RefreshWeaponModelAttach', 'RefreshWeaponBody'):
                fn = getattr(model, method, None)
                if callable(fn):
                    try:
                        fn()
                        used.append(label + '.' + method)
                    except Exception:
                        continue
    return used

def _v2103_melee_after_equip(owner, params):
    now = time.time()
    if now - _V2103_MELEE_LAST[0] < 0.35:
        return
    _V2103_MELEE_LAST[0] = now
    item_id = 0
    lookup = globals().get('_v109_injected_record')
    for value in (params or ()):
        record = lookup(value) if callable(lookup) else None
        if record and record[1] == 'melee':
            item_id = _v2103_int(record[0], 0)
            break
    visual = globals().get('_v109_melee_visual_apply')
    if item_id and callable(visual):
        try:
            visual(item_id)
        except Exception:
            pass
    used = _v2103_melee_model_refresh(item_id)
    _v2103_note('melee-case',
                '[V2103FIX] unlocked melee equip completed immediately '
                'item=%d official case/effect refresh=%r (visible FPP/TPS '
                'model; authentic hit/kill/special-effect template retained)'
                % (item_id, tuple(used[:12])), 3)

_v2103_base_local_equip = globals().get('_v109_local_equip')

def _v2103_local_equip(owner, rpc, params, persist=True):
    _v2103_missing = object()
    result = _v2103_missing
    if callable(_v2103_base_local_equip):
        try:
            result = _v2103_base_local_equip(owner, rpc, params, persist)
        except Exception:
            result = _v2103_missing
    if result and rpc == 'ApplyMelee':
        try:
            _v2103_melee_after_equip(owner, params)
        except Exception:
            pass
    return False if result is _v2103_missing else result

if _v2103_base_local_equip is not None:
    _v109_local_equip = _v2103_local_equip

_v2103_raw_log('[V2103FIX] context layer ready %s (form-aware FPP hands, '
               'immediate melee button/skin/model, bounded log + traceback '
               'de-duplication; device acceptance open)' % _V2103_TAG)
_v2103_raw_log('[V2103FIX] perf de-duplication active: 400 line keys / 20s, '
               '128 exception keys / 30s; first occurrence always kept, '
               'original exception hooks still chained')
# <<< V2103_CONTEXT_BLOCK_END

# >>> V2104_CONTEXT_BLOCK_START

_V2104_TAG = 'NEXORA-V2104-EVO-PRESENTATION-FIX-v10.12.3-scopesync2'
_V2104_NOTES = {}
_V2104_FORM = [0, 0.0]
_V2104_REAPPLY = [0.0]
_V2104_MELEE = [0.0]
_V2104_BUSY = [False]
_V2104_SINK_KEYS = {}
_V2104_SINK_DROPPED = [0]

_V2104_EXPLICIT = (
    'menu.SwitchForm', 'menu.ChangeLook',
    'PlayerInput_OnNovaTwinSkinTransform')

_V2104_OBSERVE_ONLY = (
    'NotifyNovaSkinTransformStateChanged', 'RefreshNovaTwinSkinAppearance',
    'EnterNovaTwinSkinEmote', 'OnReloadHandModel', 'OnReloadPlayerModel',
    'OnModelLoadedForResetUnit', 'OnReplayHandModelLoaded',
    'OnReplayHandModelReloaded', 'OnLoadModel', 'ShowModel',
    'InitAvatarModel', 'Reload3PModelForVehicle',
    'RefreshLowerModelForPara', 'ClearCloseParachuteAttachModel')

_V2104_ID_KEYS = (
    'id', 'item_id', 'skin_item_id', 'twin_skin_item_id', 'display_item_id',
    'hero_skin_id', 'hand_model_id', 'model_id', 'unit_model_id',
    'fps_model_id')

_V2104_EVO_CHANNELS = (
    ('CheckHeroSkinEffect', ''),
    ('_CheckHeroSkinEffect', ''),
    ('_CanPlayCurrentHeroSkinEffect', ''),
    ('_GetCurrentHeroSkinEffectGames', ''),
    ('_AddHeroSkinEffect', 'effect'),
    ('CueChangeExecuteHeroSkin', 'form'),
    ('EnterNovaTwinSkinEmote', ''),
    ('PlayWingModelAnim', ''),
    ('ShowWingModel', ''),
    ('CreateWingModel', ''),
    ('OnPlayWingModelAnim', ''),
    ('OnGuiseKillCountChanged', 'count'),
    ('RefreshNovaTwinSkinAppearance', ''),
    ('_RefreshExecuteOriginSkinView', ''),
    ('_PrepareExecuteSkinSwitch', ''),
    ('_TryApplyExecuteSkin', 'form'))

_V2104_HALL_ANIM = (
    ('CheckPlayHeroSkinAnim', 'anim'),
    ('ShowHeroSkinModel', 'form'),
    ('ShowDisplayModel', 'form'),
    ('OnHallShowModelLoaded', ''),
    ('ShowModel', ''),
    ('ChangeArmClothes', 'form'))

_V2104_MELEE_CHANNELS = (
    ('_CreateWeaponModel', ''),
    ('ShowModel', ''),
    ('OnWeaponModelLoad', ''),
    ('AttachWeaponToHandEquip', ''),
    ('AttachWeaponToAvatarHand', ''),
    ('AttachWeaponToHandAnimWeapon', ''),
    ('PostWeaponModelTachForAvatar', ''),
    ('BatchRefreshHandGraphAndShader', ''),
    ('RefreshWeaponModelAttach', ''),
    ('RefreshWeaponBody', ''),
    ('RefreshGuiseEffect', ''),
    ('RefreshGuise3PEffectInCombat', ''),
    ('RefreshInspectExtraModel', ''),
    ('RefreshGuiseSkinAnimPoseForHand', ''),
    ('RefreshGuiseSkinAnimPoseForWeapon', ''),
    ('RefreshTpsEffectEntityVisible', ''),
    ('UpdateExtraModelVisible', ''),
    ('ShowWeaponBodyEffectVisible', ''),
    ('RefreshKillCounterForChangeGuise', ''),
    ('GetMeleeWeaponModelId', ''),
    ('IsAllPartsModelLoaded', ''),
    ('ExecAllModelFunc', ''),
    ('OnRefreshWeaponMaterial', ''),
    ('InitWeapon', ''),
    ('ModelAnimArmWeapon', ''),
    ('ChangeWeaponSkin', 'skin'))

_V2104_REBUILD = (
    'OnReloadHandModel', 'OnReloadPlayerModel',
    'ShowModel', 'InitAvatarModel', 'OnLoadModel')

_V2104_NOISY = (
    '[FEED] ', '[FPSARMS] ', '[SCOPESYNC] ', '[V218A] hit caches',
    '[V218ICON] ', '[AIM] ', '[STEP0] ',
    '[CUNLOCK] native melee visual genuine-GUID refresh')

_V2104_KEEP = (
    '[V2104FIX]', '[V2103FIX]', '[V2102FIX]', '[V2101FIX]', '[FORMFIX]',
    '[STALL]', '[CRASH]', '[HERO-FX]', '[EQUIP-SIG]', '[WEAPONFX]',
    '[CUNLOCK] native melee visual item=', '[KILLBC]')

def _v2104_int(value, default=0):
    try:
        if isinstance(value, bool):
            return default
        return int(value)
    except Exception:
        return default

def _v2104_raw_log(msg):
    """Bounded first-occurrence diagnostic; bypasses the collapsing sink."""
    fn = globals().get('_v2103_raw_log')
    if callable(fn):
        try:
            fn(msg)
            return
        except Exception:
            pass
    core = globals().get('_v2104_core_plog')
    if callable(core):
        try:
            core(msg)
        except Exception:
            pass

def _v2104_note(key, msg, limit=2):
    try:
        count = _V2104_NOTES.get(key, 0) + 1
        _V2104_NOTES[key] = count
        if count <= limit:
            _v2104_raw_log(msg)
    except Exception:
        pass

def _v2104_explicit(label):
    text = str(label)
    return any(word in text for word in _V2104_EXPLICIT)

_v2104_core_plog = globals().get('_v2103_base_plog')

def _v2104_sink_key(text):
    family = None
    for prefix in _V2104_NOISY:
        if text.startswith(prefix):
            family = prefix
            break
    if family is None:
        return None
    cut = text.find(' cases=')
    if cut > 0:
        text = text[:cut]
    return text[:160]

def _v2104_plog_sink(msg):
    try:
        text = str(msg)
        for keep in _V2104_KEEP:
            if text.startswith(keep):
                return _v2104_core_plog(msg)
        if text.startswith('[V2103PERF]') \
                and 'deduped 1 repeated lines' in text:
            _V2104_SINK_DROPPED[0] += 1
            return None
        key = _v2104_sink_key(text)
        if key is None:
            return _v2104_core_plog(msg)
        now = time.time()
        entry = _V2104_SINK_KEYS.get(key)
        if entry is not None and now - entry[0] < 60.0:
            entry[1] += 1
            _V2104_SINK_DROPPED[0] += 1
            return None
        skipped = entry[1] if entry is not None else 0
        if len(_V2104_SINK_KEYS) >= 128:
            _V2104_SINK_KEYS.clear()
        _V2104_SINK_KEYS[key] = [now, 0]
        if skipped >= 4:
            _v2104_core_plog('[V2104PERF] collapsed %d repeated %s lines '
                             'in 60s (first occurrence kept)'
                             % (skipped, key[:48]))
        return _v2104_core_plog(msg)
    except Exception:
        if callable(_v2104_core_plog):
            try:
                return _v2104_core_plog(msg)
            except Exception:
                return None
        return None

if callable(_v2104_core_plog):
    _v2103_base_plog = _v2104_plog_sink

def _v2104_deep_match(value, targets):
    if value is None or isinstance(value, (str, bytes, bool)):
        return False
    number = _v2104_int(value, 0)
    if number and number in targets:
        return True
    for key in _V2104_ID_KEYS:
        try:
            part = value[key] if isinstance(value, dict) \
                else getattr(value, key, None)
        except Exception:
            part = None
        if part is None:
            continue
        found = _v2104_int(part, 0)
        if found and found in targets:
            return True
    return False

def _v2104_official_form(cav, sel):
    """POSITIVE official twin evidence only.  Never returns 0.

    The payload deliberately keeps the AUTHENTICATED base skin in
    GetDisplayHeroSkinItemId ([HERO-FX] native EVO form switch keeps the
    authenticated actual Striker skin), so a base/appearance reading is NOT
    evidence that the user switched back and must never revert the display.
    Only a positive twin item or official twin fps_model_id reading can
    override the latched user intent.
    """
    _hero, _appearance, twin, _transform = sel
    if not twin or cav is None:
        return None
    values = []
    for name in ('GetDisplayHeroSkinItemId', '_GetActualHeroSkinItemId',
                 'GetReplaceModelID', 'GetHeroSkinProto', 'GetModelData'):
        fn = getattr(cav, name, None)
        if not callable(fn):
            continue
        try:
            values.append(fn())
        except Exception:
            continue
    for name in ('hero_skin_proto', 'skin_proto', 'unit_model_id',
                 'hand_model_id', 'handmodel_status'):
        try:
            values.append(getattr(cav, name, None))
        except Exception:
            continue
    twin_fps = 0
    fps_fn = globals().get('_v2103_fps_model')
    if callable(fps_fn):
        try:
            twin_fps = _v2104_int(fps_fn(twin), 0)
        except Exception:
            twin_fps = 0
    targets = tuple(v for v in (twin, twin_fps) if v)
    if not targets:
        return None
    for value in values[:10]:
        if _v2104_deep_match(value, targets):
            return 1
    return None

def _v2104_latch_form(label):
    """Only EXPLICIT user actions change the displayed form, one per burst."""
    if not _v2104_explicit(label):
        return _V2104_FORM[0]
    now = time.time()
    if now - _V2104_FORM[1] < 0.6:
        return _V2104_FORM[0]
    _V2104_FORM[1] = now
    _V2104_FORM[0] ^= 1
    prev = globals().get('_V2103_FORM')
    if isinstance(prev, list) and prev:
        prev[0] = _V2104_FORM[0]
    _v2104_note('form-latch',
                '[V2104FIX] explicit EVO action %s -> latched displayed '
                'form=%s (official notifications never toggle)'
                % (label, 'alt' if _V2104_FORM[0] else 'base'), 4)
    return _V2104_FORM[0]

def _v2104_form_state(cav, sel):
    """Authoritative replacement for the inferred-state resolver."""
    official = _v2104_official_form(cav, sel)
    state = 1 if official == 1 else (1 if _V2104_FORM[0] else 0)
    _V2104_FORM[0] = state
    prev = globals().get('_V2103_FORM')
    if isinstance(prev, list) and prev:
        prev[0] = state
    return state

def _v2104_official_effect(form_item):
    """Effect values from official rows only; never an invented ID."""
    values = []
    row_fn = globals().get('_v109_row')
    field_fn = globals().get('_v109_field')
    row = row_fn(form_item) if callable(row_fn) else None
    if row is not None and callable(field_fn):
        for key in ('hero_effect_Ingame', 'hero_effect_lobby',
                    'exclusive_slide_effect'):
            try:
                value = field_fn(row, key, 0)
            except Exception:
                value = 0
            if value and value not in values:
                values.append(value)
    info = (globals().get('HERO_SKIN_INFO') or {}).get(form_item) or {}
    if isinstance(info, dict):
        for key in ('hero_effect_Ingame', 'hero_effect_lobby'):
            value = info.get(key, 0)
            if value and value not in values:
                values.append(value)
    return tuple(values[:4])

def _v2104_call(obj, name, mode, hero, form_item, effect, count):
    """One guarded official call.  Only authentic values are ever passed."""
    fn = getattr(obj, name, None)
    if not callable(fn):
        return False
    attempts = [()]
    if mode == 'form':
        attempts = [(form_item,), (hero, form_item), ()]
    elif mode == 'hero_form':
        attempts = [(hero, form_item), (form_item,), ()]
    elif mode == 'effect':
        attempts = []
        for value in effect[:3]:
            attempts.append((value,))
        attempts.extend([(form_item,), ()])
    elif mode == 'count':
        attempts = [(count,), ()] if count is not None else [()]
    elif mode == 'anim':
        attempts = [(True,), (False,), (form_item,), ()]
    for args in attempts[:5]:
        try:
            fn(*args)
            return True
        except Exception:
            continue
    return False

def _v2104_present_evo(label, owner, kind):
    """Drive the official hero-skill/animation/kill-counter channels."""
    evo = globals().get('_v2103_evo')
    sel = evo() if callable(evo) else (0, 0, 0, 0)
    if not sel[1]:
        return []
    cav = owner
    local = globals().get('_v2103_local_cav')
    if cav is None and callable(local):
        try:
            cav = local()
        except Exception:
            cav = None
    if cav is None:
        return []
    hero = sel[0]
    state = 1 if _V2104_FORM[0] else 0
    form_item = sel[2] if (state and sel[2]) else sel[1]
    effect = _v2104_official_effect(form_item)
    count = None
    for key in ('guise_kill_count', 'kill_num', 'kill_count',
                'guise_kill_num'):
        try:
            value = getattr(cav, key, None)
        except Exception:
            value = None
        if value is not None:
            count = _v2104_int(value, 0)
            break
    used = []
    for name, mode in _V2104_EVO_CHANNELS:
        if _v2104_call(cav, name, mode, hero, form_item, effect, count):
            used.append(name)
    for name in ('_v842g_refresh_kill_feed', '_v218kbc_refresh_kill_feed',
                 '_v218bc2_refresh_kill_feed'):
        fn = globals().get(name)
        if callable(fn):
            try:
                fn()
                used.append(name)
            except Exception:
                continue
    if kind == 'hall':
        for name, mode in _V2104_HALL_ANIM:
            if _v2104_call(owner, name, mode, hero, form_item, effect, count):
                used.append('hall.' + name)
        installer = globals().get('_zle_install_skin_start_anim')
        if callable(installer):
            try:
                installer()
                used.append('SkinStartAnimPlayer')
            except Exception:
                pass
    return used

def _v2104_melee_identity(item_id, case):
    for key in ('guise_item_id', 'guise_id', 'skin_id'):
        value = _v2104_int(getattr(case, key, 0), 0)
        if value:
            return value
    saved = globals().get('_V109_MELEE_SAVED') or {}
    if isinstance(saved, dict):
        for key in ('item_id', 'skin_id', 'guise_item_id'):
            value = _v2104_int(saved.get(key, 0), 0)
            if value:
                return value
    pick = globals().get('_v109_config_pick')
    if callable(pick):
        try:
            value = _v2104_int(pick('iNativeMelee'), 0)
        except Exception:
            value = 0
        if value:
            return value
    return _v2104_int(item_id, 0)

def _v2104_melee_players(owner):
    found = []

    def push_player(obj):
        if obj is None:
            return
        for cur in found:
            if cur is obj:
                return
        if len(found) < 6:
            found.append(obj)

    push_player(owner)
    pair_fn = globals().get('_v109_melee_visual_player')
    if callable(pair_fn):
        try:
            pair = pair_fn()
            if isinstance(pair, (tuple, list)):
                push_player(pair[0] if pair else None)
                if len(pair) > 1:
                    push_player(pair[1])
        except Exception:
            pass
    for name in ('_v2103_local_cav', '_v2102_local_cav',
                 '_v109_native_avatar'):
        fn = globals().get(name)
        if callable(fn):
            try:
                obj = fn()
                if isinstance(obj, (tuple, list)):
                    push_player(obj[0] if obj else None)
                else:
                    push_player(obj)
            except Exception:
                continue
    return found

def _v2104_melee_cases(player, owner):
    cases = []
    seen = set()

    def push_case(case):
        if case is None or type(case).__name__ != 'MeleeCase':
            return
        key = id(case)
        if key in seen:
            return
        seen.add(key)
        if len(cases) < 16:
            cases.append(case)

    for obj in (player, owner):
        if obj is None:
            continue
        for holder_name in ('hand_model', 'model'):
            holder = getattr(obj, holder_name, None)
            wd = getattr(holder, 'weapon_dict', None) \
                if holder is not None else None
            values = getattr(wd, 'values', None) if wd is not None else None
            if callable(values):
                try:
                    for case in list(values())[:16]:
                        push_case(case)
                except Exception:
                    continue
        wd2 = getattr(obj, 'weapon_dict', None)
        values2 = getattr(wd2, 'values', None) if wd2 is not None else None
        if callable(values2):
            try:
                for case in list(values2())[:16]:
                    push_case(case)
            except Exception:
                continue
    for obj in (player, owner):
        if obj is None:
            continue
        for getter in ('GetMeleeWeaponCase', 'GetCurWeaponCase'):
            fn = getattr(obj, getter, None)
            if callable(fn):
                try:
                    push_case(fn())
                except Exception:
                    continue
    return cases

def _v2104_case_call(case, name, skin):
    fn = getattr(case, name, None)
    if not callable(fn):
        return False
    attempts = [(skin,), ()] \
        if name == 'ChangeWeaponSkin' and skin else [()]
    for args in attempts:
        try:
            fn(*args)
            return True
        except Exception:
            continue
    return False

def _v2104_melee_model(item_id, owner):
    """Construct/attach the visible melee model + ONE official hand rebuild."""
    now = time.time()
    if _V2104_BUSY[0] or now - _V2104_MELEE[0] < 0.35:
        return []
    _V2104_MELEE[0] = now
    _V2104_BUSY[0] = True
    used = []
    try:
        players = _v2104_melee_players(owner)
        for player in players:
            for case in _v2104_melee_cases(player, owner):
                skin = _v2104_melee_identity(item_id, case)
                try:
                    if not _v2104_int(getattr(case, 'skin_id', 0), 0) and skin:
                        case.skin_id = skin
                except Exception:
                    pass
                for name, _mode in _V2104_MELEE_CHANNELS:
                    if _v2104_case_call(case, name, skin):
                        used.append(name)
        rebuilt = False
        for player in players:
            for name in _V2104_REBUILD:
                fn = getattr(player, name, None)
                if not callable(fn):
                    continue
                try:
                    fn()
                    used.append('avatar.' + name)
                    rebuilt = True
                    break
                except Exception:
                    continue
            if rebuilt:
                break
    finally:
        _V2104_BUSY[0] = False
    if used:
        _v2104_note('melee-model',
                    '[V2104FIX] Vault/Range melee visible model item=%d '
                    'official construction/attach channels=%r (authentic '
                    'case/GUID retained; device proof pending)'
                    % (_v2104_int(item_id, 0), tuple(used[:14])), 3)
    return used

_v2104_base_melee_visual_apply = globals().get('_v109_melee_visual_apply')

def _v2104_melee_visual_apply(item_id=None):
    result = None
    if callable(_v2104_base_melee_visual_apply):
        try:
            result = _v2104_base_melee_visual_apply(item_id)
        except Exception:
            result = None
    try:
        _v2104_melee_model(item_id, None)
    except Exception:
        pass
    return result

if _v2104_base_melee_visual_apply is not None:
    _v109_melee_visual_apply = _v2104_melee_visual_apply

def _v2104_reapply(label, owner, kind):
    now = time.time()
    if now - _V2104_REAPPLY[0] < 0.6:
        return
    _V2104_REAPPLY[0] = now
    evo = globals().get('_v2103_evo')
    sel = evo() if callable(evo) else (0, 0, 0, 0)
    if sel[1]:
        used = _v2104_present_evo(label, owner, kind)
        if used:
            _v2104_note('presentation',
                        '[V2104FIX] official EVO presentation on %s form=%s '
                        'channels=%r (equip/transform animation, kill '
                        'counter, hero-skill effect; device proof pending)'
                        % (str(kind), 'alt' if _V2104_FORM[0] else 'base',
                           tuple(used[:12])), 3)
        if kind in ('combat', 'melee', 'hall'):
            apply_form = globals().get('_v2103_apply_form')
            if callable(apply_form):
                try:
                    apply_form(label, owner)
                except Exception:
                    pass
    if kind in ('combat', 'melee', 'hall'):
        _v2104_melee_model(0, owner)

_v2104_base_on_event = globals().get('_v2102_on_event')

def _v2104_on_event(label, owner, kind):
    result = None
    if callable(_v2104_base_on_event):
        try:
            result = _v2104_base_on_event(label, owner, kind)
        except Exception:
            result = None
    try:
        _v2104_reapply(label, owner, kind)
    except Exception as exc:
        _v2104_note('event-error',
                    '[V2104FIX] guarded context event %s error=%r'
                    % (label, exc), 2)
    return result

if _v2104_base_on_event is not None:
    _v2102_on_event = _v2104_on_event

_v2103_toggle_form = _v2104_latch_form
_v2103_form_state = _v2104_form_state

_v2104_raw_log('[V2104FIX] corrective layer ready %s (authoritative EVO '
               'form latch, official maxed-EVO presentation, Vault/Range '
               'melee model build, bounded frame-time log sink; device '
               'acceptance open)' % _V2104_TAG)
_v2104_raw_log('[V2104FIX] v2.103 device acceptance FAILED; this layer '
               'replaces inferred state with explicit user actions plus '
               'positive official twin evidence; notifications never toggle')
# <<< V2104_CONTEXT_BLOCK_END

# >>> V2105_CONTEXT_BLOCK_START

_V2105_TAG = 'NEXORA-V2105-OFFICIAL-RENDER-REBUILD-v10.12.3-scopesync3'
_V2105_NOTES = {}
_V2105_SKIN = [0.0]
_V2105_MELEE = [0.0]
_V2105_BUSY = [False]
_V2105_RETIRED = [False]
_V2105_MAX_TARGETS = 4
_V2105_MAX_CASES = 8

_V2105_SKIN_CHANNELS = (
    ('ShowHeroSkinModel', 'proto'),
    ('ShowDisplayModel', 'display'),
    ('ChangeArmClothes', 'clothes'),
    ('CacheModel', 'none'),
    ('GetActualSkinItemId', 'none'),
    ('OnHallShowModelLoaded', 'reload'),
)

_V2105_EVO_NOARG = (
    'CheckHeroSkinEffect', '_CheckHeroSkinEffect',
    '_CanPlayCurrentHeroSkinEffect', '_GetCurrentHeroSkinEffectGames',
    'RefreshNovaTwinSkinAppearance',
)

_V2105_KILL_FEED = (
    '_v842g_refresh_kill_feed', '_v218kbc_refresh_kill_feed',
    '_v218bc2_refresh_kill_feed',
)

_V2105_MELEE_RENDER = (
    'RefreshWeaponModelAttach', 'RefreshGuiseEffect',
    'RefreshGuise3PEffectInCombat', 'RefreshInspectExtraModel',
    'RefreshGuiseSkinAnimPoseForHand', 'RefreshGuiseSkinAnimPoseForWeapon',
    'RefreshTpsEffectEntityVisible', 'UpdateExtraModelVisible',
    'ShowWeaponBodyEffectVisible', 'RefreshKillCounterForChangeGuise',
    'OnRefreshWeaponMaterial',
)

def _v64_drive_melee_channels(case, used, note_fn=None, note_prefix=''):
    """Run side-safe official channels without cross-attaching FPS <-> TPS."""
    is_fps = bool(getattr(case, 'is_fps_weapon', False))
    is_tps = bool(getattr(case, 'is_tps_weapon', False))
    taking = bool(getattr(case, 'is_cur_taking', False))
    cm = getattr(case, 'model', None)
    loaded = (cm is not None and getattr(cm, 'model', None) is not None)
    if loaded and taking:
        attach_name = ('AttachWeaponToHandEquip' if is_fps
                       else ('AttachWeaponToAvatarHand' if is_tps else None))
        if attach_name:
            fn = getattr(case, attach_name, None)
            if callable(fn):
                try:
                    fn()
                    if attach_name not in used:
                        used.append(attach_name)
                except Exception as exc:
                    if callable(note_fn):
                        note_fn(note_prefix + attach_name,
                                'official case channel %s declined %s'
                                % (attach_name, type(exc).__name__), 1)
    for name in _V2105_MELEE_RENDER:
        fn = getattr(case, name, None)
        if not callable(fn):
            continue
        try:
            fn()
            if name not in used:
                used.append(name)
        except Exception as exc:
            if callable(note_fn):
                note_fn(note_prefix + name,
                        'official case channel %s declined %s'
                        % (name, type(exc).__name__), 1)

def _v2105_int(value, default=0):
    try:
        return int(value)
    except Exception:
        return default

def _v2105_core_log(msg):
    """Full, uncollapsed diagnostics (the v2.104 sink is retired)."""
    fn = globals().get('_v2104_core_plog')
    if callable(fn):
        try:
            fn(msg)
            return
        except Exception:
            pass
    fn2 = globals().get('_v2103_base_plog')
    if callable(fn2):
        try:
            fn2(msg)
        except Exception:
            pass

def _v2105_note(key, msg, limit=2):
    """Bounded, de-duplicated diagnostics; never a per-frame log stream."""
    try:
        count = _V2105_NOTES.get(key, 0)
        if count >= limit:
            return
        if len(_V2105_NOTES) >= 64 and key not in _V2105_NOTES:
            for old in list(_V2105_NOTES.keys())[:16]:
                _V2105_NOTES.pop(old, None)
        _V2105_NOTES[key] = count + 1
        _v2105_core_log(msg)
    except Exception:
        pass

def _v2105_mapping(value):
    """The OFFICIAL item_proto SHAPE GUARD.

    Native code does hasattr(item_proto,'get') / item_proto.get(...).  An int
    has no .get, so passing an integer here is what produced the twelve
    "'int' object has no attribute 'get'" errors in the v2.104 session.  Only
    a mapping-like object may ever cross into an item_proto parameter.
    """
    if value is None:
        return False
    if isinstance(value, (int, float, bool, str, bytes, list, tuple, set)):
        return False
    try:
        return hasattr(value, 'get') and callable(getattr(value, 'get', None))
    except Exception:
        return False

def _v2105_hero_id(obj):
    """Resolve a genuine hero id through official getters, bounded to 3 hops."""
    cur = obj
    for _ in range(3):
        if cur is None:
            break
        for name in ('GetHeroId', 'GetHeroID'):
            fn = getattr(cur, name, None)
            if callable(fn):
                try:
                    hid = _v2105_int(fn(), 0)
                    if hid:
                        return hid
                except Exception:
                    continue
        for name in ('hero_id', 'heroId'):
            try:
                hid = _v2105_int(getattr(cur, name, 0), 0)
                if hid:
                    return hid
            except Exception:
                continue
        parent = getattr(cur, 'owner', None)
        if parent is None or parent is cur or parent is obj:
            break
        cur = parent
    return 0

def _v2105_not_detached(obj):
    """Reject destroyed / detached / hall-only state; require a live owner."""
    if obj is None:
        return False
    try:
        if getattr(obj, 'is_destroyed', False):
            return False
        if getattr(obj, 'detached', False):
            return False
    except Exception:
        return False
    if _v2105_hero_id(obj):
        return True
    return callable(getattr(obj, 'GetHeroSkinProto', None))

def _v2105_skin_proto(obj, hero_id, item_id):
    """Genuine mapping-like item_proto from OFFICIAL sources only.

    No invented prototype, no hard-coded id, no integer-as-proto fallback.
    Returns None when the game cannot supply a real mapping - the caller then
    fails closed instead of calling a native channel with a wrong shape.
    """
    getter = getattr(obj, 'GetHeroSkinProto', None)
    if callable(getter):
        try:
            proto = getter()
            if _v2105_mapping(proto):
                return proto
        except Exception:
            pass
    try:
        prop = getattr(obj, 'hero_skin_proto', None)
        if _v2105_mapping(prop):
            return prop
    except Exception:
        pass
    resolver = globals().get('_get_forced_hero_skin_proto')
    if callable(resolver) and hero_id:
        try:
            proto = resolver(hero_id)
            if _v2105_mapping(proto):
                return proto
        except Exception:
            pass
    row = globals().get('_v109_row')
    if callable(row) and item_id:
        try:
            proto = row(item_id)
            if _v2105_mapping(proto):
                return proto
        except Exception:
            pass
    info = globals().get('HERO_SKIN_INFO')
    if _v2105_mapping(info) and item_id:
        try:
            proto = info.get(item_id)
            if _v2105_mapping(proto):
                return proto
        except Exception:
            pass
    return None

def _v2105_arm_clothes(proto):
    """Authentic arm_clothes value from the official row; NEVER an int."""
    for key in ('arm_clothes', 'armClothes', 'clothes', 'additional_models'):
        try:
            value = proto.get(key)
        except Exception:
            value = None
        if value is None:
            continue
        if isinstance(value, (list, tuple)):
            return value
        if _v2105_mapping(value):
            return value
    return None

def _v2105_local_owner(owner):
    """The ACTUAL local player owner, not a detached/hall presentation doll.

    _v109_melee_visual_player() returns (genv, genv.player); in the shooting
    range genv.player IS PlayerCombatAvatarShootingRange.  Prefer that object.
    """
    getter = globals().get('_v109_melee_visual_player')
    if callable(getter):
        try:
            _root, player = getter()
        except Exception:
            player = None
        if player is not None and _v2105_not_detached(player):
            return player
    cav = globals().get('_v2103_local_cav')
    if callable(cav):
        try:
            local = cav()
        except Exception:
            local = None
        if local is not None and _v2105_not_detached(local):
            return local
    if owner is not None and _v2105_not_detached(owner):
        return owner
    return None

def _v2105_official_count(target):
    for key in ('guise_kill_count', 'kill_num', 'kill_count',
                'guise_kill_num'):
        try:
            value = getattr(target, key, None)
        except Exception:
            value = None
        if value is not None:
            number = _v2105_int(value, 0)
            if number:
                return number
    return None

def _v2105_present_evo(label, owner, kind):
    """Guarded replacement for the retired v2.104 presentation hook.

    Drives the official Striker-skin / EVO / kill-feed channels with the
    CORRECT argument shapes.  Fails closed (no call at all) when a genuine
    mapping-like item_proto is unavailable.  Never invokes a bare no-arg
    ShowModel, never touches the hero-skin visibility toggle, never invents
    an id, animation, effect or model id.
    """
    now = time.time()
    if _V2105_BUSY[0] or now - _V2105_SKIN[0] < 0.6:
        return []
    _V2105_SKIN[0] = now
    _V2105_BUSY[0] = True
    try:
        target = _v2105_local_owner(owner)
        if target is None:
            _v2105_note('skin-no-owner',
                        '[V2105FIX] no live local owner for %s; striker render '
                        'deferred (no detached/hall state, device proof '
                        'pending)' % str(kind), 2)
            return []
        evo = globals().get('_v2103_evo')
        sel = evo() if callable(evo) else (0, 0, 0, 0)
        hero = _v2105_int(sel[0], 0) if sel else 0
        latch = globals().get('_V2104_FORM')
        alt = 1 if latch and latch[0] else 0
        twin = _v2105_int(sel[2], 0) if sel and len(sel) > 2 else 0
        base = _v2105_int(sel[1], 0) if sel and len(sel) > 1 else 0
        item_id = twin if (alt and twin) else base
        for name in ('GetDisplayHeroSkinItemId', '_GetActualHeroSkinItemId'):
            getter = getattr(target, name, None)
            if callable(getter):
                try:
                    actual = _v2105_int(getter(), 0)
                    if actual:
                        item_id = actual
                        break
                except Exception:
                    continue
        hero_id = hero or _v2105_hero_id(target)
        proto = _v2105_skin_proto(target, hero_id, item_id)
        if not _v2105_mapping(proto):
            _v2105_note('skin-shape',
                        '[V2105FIX] official item_proto SHAPE GUARD rejected '
                        'item=%d type=%s; NO integer-as-proto channel called '
                        '(v2.104 int.get crash retired)'
                        % (item_id, type(proto).__name__), 3)
            return []
        clothes = _v2105_arm_clothes(proto)
        used = []
        for name, mode in _V2105_SKIN_CHANNELS:
            fn = getattr(target, name, None)
            if not callable(fn):
                continue
            try:
                if mode == 'proto':
                    fn(proto)
                elif mode == 'display':
                    fn(proto, False, None)
                elif mode == 'clothes':
                    if clothes is None:
                        continue
                    fn(clothes)
                elif mode == 'reload':
                    fn(False)
                else:
                    fn()
                used.append(name)
            except Exception as exc:
                _v2105_note('skin-' + name,
                            '[V2105FIX] official %s declined %s'
                            % (name, type(exc).__name__), 1)
        for name in _V2105_EVO_NOARG:
            fn = getattr(target, name, None)
            if callable(fn):
                try:
                    fn()
                    used.append(name)
                except Exception:
                    continue
        count = _v2105_official_count(target)
        if count is not None:
            fn = getattr(target, 'OnGuiseKillCountChanged', None)
            if callable(fn):
                try:
                    fn(count)
                    used.append('OnGuiseKillCountChanged')
                except Exception:
                    pass
        for name in _V2105_KILL_FEED:
            fn = globals().get(name)
            if callable(fn):
                try:
                    fn()
                    used.append(name)
                except Exception:
                    continue
        _v2105_note('skin-render',
                    '[V2105FIX] official Striker skin render owner=%s '
                    'item=%d proto=mapping channels=%r (no bare ShowModel, '
                    'no visibility toggle, no invented id/animation; device '
                    'proof pending)'
                    % (type(target).__name__, item_id, tuple(used[:14])), 3)
        _v2105_note('perf',
                    '[V2105PERF] bounded official render pass channels=%d '
                    '(no thread, no tick, no poll, no per-frame work)'
                    % len(used), 4)
        return used
    finally:
        _V2105_BUSY[0] = False

def _v2105_melee_cases(player, guid, expected, replay, compatible):
    """Only official class-compatible, GENUINE-GUID cases on the local owner."""
    found = []
    seen = set()
    for holder_name in ('hand_model', 'model'):
        holder = getattr(player, holder_name, None)
        table = getattr(holder, 'weapon_dict', None) if holder is not None \
            else None
        if not _v2105_mapping(table):
            continue
        try:
            case = table.get(guid)
        except Exception:
            case = None
        if case is None:
            continue
        if callable(compatible):
            try:
                ok = compatible(case, expected, replay)
            except Exception:
                ok = False
        else:
            ok = True
        if not ok:
            _v2105_note('melee-class',
                        '[V2105FIX] held %s on %s cannot express the genuine '
                        'equip appearance; NOT force-replaced (no invented '
                        'case class)' % (type(case).__name__, holder_name), 2)
            continue
        key = id(case)
        if key in seen:
            continue
        seen.add(key)
        if len(found) < _V2105_MAX_CASES:
            found.append(case)
    if not found:
        getter = getattr(player, 'GetMeleeWeaponCase', None)
        if callable(getter):
            for is_fps in (True, False):
                try:
                    case = getter(is_fps)
                except Exception:
                    case = None
                if case is None:
                    continue
                cguid = getattr(case, 'weapon_guid', None)
                if cguid and guid and str(cguid) != str(guid):
                    continue
                if callable(compatible):
                    try:
                        if not compatible(case, expected, replay):
                            continue
                    except Exception:
                        continue
                key = id(case)
                if key not in seen and len(found) < _V2105_MAX_CASES:
                    seen.add(key)
                    found.append(case)
    return found
