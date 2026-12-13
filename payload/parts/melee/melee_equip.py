# v8.42-striker-melee: late catalog, explicit equip, and merged rows
# This block is deliberately sys.modules-only.  The lobby object walk stays
# in the established background collector; only the short native call blocks
# below cross to the game-thread pump.

_V842_MERGED_DAGGER_ROWS = frozenset((97, 107, 141))
_V842_DAGGER_ROWS = frozenset((33, 97, 107, 141))

def _v842_int(value, default=0):
    try:
        return _safe_int(value, default)
    except Exception:
        return default

_V67_EQUIP_GUN_CACHE = {}
_V67_GUN_CANON_EQUIP = {}

def _v67_equip_to_gun(equip_id):
    """Resolve gun_id for any equip_id (WEP_GUN_IDS -> equip_data fallback)."""
    eid = _v842_int(equip_id, 0)
    if not eid:
        return 0
    gun = _v842_int((globals().get('WEP_GUN_IDS') or {}).get(eid), 0)
    if gun:
        return gun
    gun = _v842_int((globals().get('_V2138_EQUIP_GUN') or {}).get(eid), 0)
    if gun:
        return gun
    hit = _V67_EQUIP_GUN_CACHE.get(eid)
    if hit is not None:
        return hit
    for mname in ('gclient.data.equip_data', 'gshare.data.equip_data'):
        mod = sys.modules.get(mname)
        data = getattr(mod, 'data', None) if mod is not None else None
        row = _data_get(data, eid, None) if data is not None else None
        if row is not None:
            gun = _v842_int(_proto_get(row, 'gun_id', 0), 0)
            if gun:
                _V67_EQUIP_GUN_CACHE[eid] = gun
                return gun
    return 0

def _v67_canonical_equip(equip_id):
    """Map match/loot variant equip_id to its canonical WEP equip_id."""
    eid = _v842_int(equip_id, 0)
    if not eid:
        return 0
    if eid in WEP or eid in (globals().get('WEP_MERGED_DISPLAY') or {}):
        return eid
    gun = _v67_equip_to_gun(eid)
    if not gun:
        return 0
    canon = _V67_GUN_CANON_EQUIP.get(gun)
    if canon:
        return canon
    wgun = globals().get('WEP_GUN_IDS') or {}
    for cand_e, cand_g in wgun.items():
        if _v842_int(cand_g, 0) == gun and cand_e in WEP:
            _V67_GUN_CANON_EQUIP[gun] = cand_e
            return cand_e
    for cand_e in WEP:
        if _v67_equip_to_gun(cand_e) == gun:
            _V67_GUN_CANON_EQUIP[gun] = cand_e
            return cand_e
    return 0

def _v842_weapon_row(equip_id):
    """Return (display row, row) for real, merged, and match-variant equips."""
    equip_id = _v842_int(equip_id, 0)
    if not equip_id:
        return 0, None
    try:
        row = WEP.get(equip_id)
        if row:
            return equip_id, row
    except Exception:
        pass
    try:
        row = (globals().get('WEP_MERGED_DISPLAY') or {}).get(equip_id)
        if row:
            return equip_id, row
    except Exception:
        pass
    try:
        canon = _v67_canonical_equip(equip_id)
        if canon and canon != equip_id:
            row = WEP.get(canon) or (
                globals().get('WEP_MERGED_DISPLAY') or {}).get(canon)
            if row:
                return canon, row
    except Exception:
        pass
    return equip_id, None

def _v842_melee_source_row():
    """Resolve the display row most recently equipped on actual Dagger 33.

    New menus write iSkinMeleeSource.  The fallback keeps old configs useful:
    if exactly one merged row has a selection and ordinary Dagger has none,
    that row is the only unambiguous legacy choice.  An explicit source always
    wins, including source=97 with index zero (Default).
    """
    try:
        source = _v842_int(sync_attrs.get('iSkinMeleeSource', 0), 0)
        if source in _V842_DAGGER_ROWS:
            return source
        candidates = []
        for row_id in (33, 97, 107, 141):
            _rid, row = _v842_weapon_row(row_id)
            if not row:
                continue
            idx = _v842_int(sync_attrs.get('iSkin_%s' % row_id, 0), 0)
            if 0 < idx <= len(row) - 1:
                candidates.append(row_id)
        if 33 in candidates:
            return 33
        if len(candidates) == 1:
            return candidates[0]
    except Exception:
        pass
    return 33

def _v842_selected_weapon_skin(equip_id):
    equip_id = _v842_int(equip_id, 0)
    if not equip_id:
        return None
    row_id = _v842_melee_source_row() if equip_id == 33 else equip_id
    _rid, row = _v842_weapon_row(row_id)
    if not row:
        return None
    try:
        idx = _v842_int(sync_attrs.get('iSkin_%s' % row_id, 0), 0)
        skins = list(row[1:])
        if 0 < idx <= len(skins):
            return skins[idx - 1]
    except Exception:
        pass
    return None

# All weapon consumers, including the factory and Doll/showroom hooks, use
# this one resolver.  In particular actual equip 33 can resolve display 97.
def _v842_get_forced_weapon_skin(equip_id):
    # A native Vault melee owns its authentic CItem/case lifecycle.  The old
    # menu painter must yield everywhere (create, setter hooks, current-weapon
    # pump and rebuild enforcement), not only at EquipCaseFactory.Create.
    # Native gun behavior is unchanged in a match; its takeover gate remains
    # scene-scoped exactly as defined by _v109_native_arm_takeover.
    native_gate = globals().get('_v109_native_equip_takeover')
    try:
        if callable(native_gate) and native_gate(equip_id):
            return None
    except Exception:
        pass
    return _v842_selected_weapon_skin(equip_id)

_get_forced_weapon_skin = _v842_get_forced_weapon_skin

def _v842_has_weapon_row(equip_id):
    return _v842_weapon_row(equip_id)[1] is not None

# Hero catalog recovery / stable indices
_hero_catalog_state = {
    'sig': None, 'built': False, 'complete': False,
    'next_retry': 0.0, 'last': None, 'sizes': None, 'table_ids': None,
}
# Native config sync is one-way.  Keep the selected skin ID when a catalog
# remap cannot be written back to the native integer index.
_hero_selection_override = {}

def _v842_get_forced_skin(hero_id):
    hid = _v842_int(hero_id, 0)
    if not hid:
        return None
    # v10.12.0: once the native Unlock All equip has completed, every legacy
    # hall/emote/MVP/combat consumer must resolve the SAME actual item as the
    # native path (including maximum evolution and explicit lower appearances).
    # Before that equip, or for genuine/default state, retain the stable menu
    # selection below.  The runtime lookup avoids a definition-order dependency.
    try:
        native_resolver = globals().get('_v109_striker_legacy_skin')
        native_item = (_v842_int(native_resolver(hid), 0)
                       if callable(native_resolver) else 0)
        if native_item:
            return native_item
    except Exception:
        pass
    try:
        entries = (HERO.get(hid) or HERO.get(str(hid)) or [])
        ids = list(entries[1:])
        key = 'iHeroSkin_%s' % hid
        raw_idx = _v842_int(dict.get(sync_attrs, key, 0), 0)
        override = _hero_selection_override.get(hid)
        if override:
            if raw_idx in (override['old_idx'], override['new_idx']):
                # A removed selection is an honest Default, never the next
                # row which happens to inherit its old numeric index.
                return (override['skin_id']
                        if override['skin_id'] in ids else None)
            # A different native index is a new user selection.  The explicit
            # nonce path also clears this map before resolving the new pick.
            _hero_selection_override.pop(hid, None)
        if 0 < raw_idx <= len(ids):
            return ids[raw_idx - 1]
    except Exception:
        pass
    return None

_get_forced_skin = _v842_get_forced_skin

def _v842_items(table):
    try:
        return list(table.items()) if table is not None else []
    except Exception:
        return []

def _v842_field(proto, key, default=None):
    try:
        getter = globals().get('_hero_proto_get')
        if callable(getter):
            return getter(proto, key, default)
    except Exception:
        pass
    try:
        if isinstance(proto, dict):
            return proto.get(key, default)
        value = getattr(proto, key, default)
        return value() if callable(value) else value
    except Exception:
        return default

def _v842_model_ready(proto):
    # Keep the established stub guard, but accept every model field used by
    # the supported hall/match paths rather than dropping FPS-only rows.
    for key in ('model_id', 'fps_model_id', 'model_id_alb'):
        if _v842_int(_v842_field(proto, key, 0), 0):
            return True
    return False

def _v842_refresh_hero_catalog(reason='retry'):
    """Rebuild after delayed data loads without reshuffling saved skin IDs."""
    global HERO, HERO_SKIN_INFO, hd, lid
    st = _hero_catalog_state
    now = time.time()
    try:
        hm = sys.modules.get('gclient.data.hero_data')
        lm = sys.modules.get('gclient.data.lobby_item_data')
        if hm is None:
            hm = sys.modules.get('gclient.data.hero_template_data')
        if lm is None:
            lm = sys.modules.get('gclient.data.lobby_item_template_data')
        if hm is not None:
            hd = hm
        if lm is not None:
            lid = lm
        hdata = getattr(hd, 'data', None) if 'hd' in globals() else None
        ldata = getattr(lid, 'data', None) if 'lid' in globals() else None
        if hdata is None and ldata is None:
            st['next_retry'] = now + 5.0
            return False
        sig = (len(hdata or {}), len(ldata or {}))
        table_ids = (id(hdata), id(ldata))
        previous_sizes = st.get('sizes')
        if (st.get('table_ids') == table_ids and previous_sizes
                and (sig[0] < previous_sizes[0]
                     or sig[1] < previous_sizes[1])):
            # Live game tables can be cleared/refilled in place during a
            # scene/data reload.  Never erase a good catalog against that
            # transient subset; a replacement table object is authoritative.
            st['sig'] = sig
            st['complete'] = False
            st['next_retry'] = now + 5.0
            return False
        if (st['built'] and st['sig'] == sig
                and st.get('table_ids') == table_ids
                and (st['complete'] or now < st['next_retry'])):
            return False
        if (st['sig'] == sig and st.get('table_ids') == table_ids
                and now < st['next_retry']):
            return False
        # An item table without its hero table is still a cold/partial load.
        # Do not erase a previously usable catalog in that state.
        if not hdata:
            st['sig'] = sig
            st['next_retry'] = now + 5.0
            return False

        old_hero = globals().get('HERO') or {}
        old_info = globals().get('HERO_SKIN_INFO') or {}
        old_selection = {}
        for hero_id, entries in _v842_items(old_hero):
            try:
                hid = _v842_int(hero_id, 0)
                old_ids = list(entries[1:])
                key = 'iHeroSkin_%s' % hid
                idx = _v842_int(dict.get(sync_attrs, key, 0), 0)
                if not hid or idx <= 0:
                    if hid:
                        _hero_selection_override.pop(hid, None)
                    continue
                override = _hero_selection_override.get(hid)
                if override and idx in (override['old_idx'], override['new_idx']):
                    # Read the effective ID, not the neighbor now occupying
                    # the stale native index after an earlier remap.
                    old_iid = override['skin_id']
                elif idx <= len(old_ids):
                    old_iid = old_ids[idx - 1]
                else:
                    old_iid = None
                if old_iid:
                    old_selection[hid] = (idx, old_iid)
                else:
                    _hero_selection_override.pop(hid, None)
            except Exception:
                continue

        new_hero = {}
        hero_rows = {}
        for hero_id, proto in _v842_items(hdata):
            hid = _v842_int(hero_id, 0)
            if not hid:
                continue
            hero_rows[hid] = proto
            name = _v842_field(proto, 'hero_name', None)
            if name is None:
                name = str(hid)
            new_hero[hid] = [name]

        new_info = {}
        source_order = {}
        for item_id, proto in _v842_items(ldata):
            try:
                iid = _v842_int(item_id, 0)
                hid = _v842_int(_v842_field(proto, 'hero_id', 0), 0)
                if not iid or not hid or hid not in new_hero:
                    continue
                sub_type = _v842_int(_v842_field(proto, 'sub_type', 0), 0)
                short_desc = _v842_field(proto, 'short_desc', None)
                hero_skin_id = _v842_field(proto, 'hero_skin_id', None)
                is_skin = (sub_type == 300 or short_desc == 'Striker'
                           or hero_skin_id is not None)
                if not is_skin or not _v842_model_ready(proto):
                    continue
                default_item = _v842_int(
                    _v842_field(hero_rows.get(hid), 'hero_item_id', 0), 0)
                if default_item and iid == default_item:
                    continue
                if iid in new_info:
                    continue
                new_info[iid] = proto
                source_order.setdefault(hid, []).append(iid)
            except Exception:
                continue

        # Preserve every old position that still exists; append newly arrived
        # rows in game-table order.  This is what makes index remapping safe.
        for hid, source_ids in source_order.items():
            source_set = set(source_ids)
            old_entries = old_hero.get(hid, [])
            old_ids = list(old_entries[1:]) if old_entries else []
            ordered = [iid for iid in old_ids if iid in source_set]
            ordered_set = set(ordered)
            ordered.extend(iid for iid in source_ids if iid not in ordered_set)
            new_hero[hid].extend(ordered)

        # Native config sync is C++ -> Python only.  Do not pretend that a
        # Python-side index write updates the menu's saved integer.  Instead
        # retain the selected skin ID and let _v842_get_forced_skin resolve
        # both the old native index and the new catalog index.  An explicit
        # equip nonce clears this override before a new pick is resolved.
        for hid, (old_idx, old_iid) in old_selection.items():
            try:
                key = 'iHeroSkin_%s' % hid
                raw_idx = _v842_int(dict.get(sync_attrs, key, 0), 0)
                if raw_idx != old_idx:
                    _hero_selection_override.pop(hid, None)
                    continue
                ids = new_hero.get(hid, [])[1:]
                new_idx = ids.index(old_iid) + 1 if old_iid in ids else 0
                if new_idx == old_idx and old_iid in ids:
                    _hero_selection_override.pop(hid, None)
                else:
                    _hero_selection_override[hid] = {
                        'old_idx': old_idx, 'new_idx': new_idx,
                        'skin_id': old_iid,
                    }
            except Exception:
                continue

        changed = (dict(old_hero) != new_hero
                   or set(old_info) != set(new_info))
        HERO = new_hero
        HERO_SKIN_INFO = new_info
        st.update({'sig': sig, 'built': True, 'complete': bool(new_info),
                   'next_retry': now + (30.0 if new_info else 5.0),
                   'sizes': sig, 'table_ids': table_ids,
                   'last': (reason, len(new_hero), len(new_info))})
        builder = (globals().get('_build_hero_info_lines')
                   or globals().get('_build_hero_info_lines_r21'))
        if callable(builder):
            text = builder()
            if isinstance(text, (list, tuple)):
                text = '\n'.join(str(x) for x in text)
            text = str(text)
            if not text.endswith('\n'):
                text += '\n'
            old_text = _hero_lines_cache[0]
            _hero_lines_cache[0] = text
            if changed or old_text != text:
                _hero_udp_last[0] = None
                _write_udp_hero(text)
        if changed:
            _plog('[V842] hero catalog refresh reason=%s heroes=%d skins=%d'
                  % (reason, len(new_hero), len(new_info)))
        return changed
    except Exception as exc:
        st['next_retry'] = now + 5.0
        try:
            _plog('[V842] hero catalog refresh deferred: %r' % (exc,))
        except Exception:
            pass
        return False

def _v842_hero_text():
    builder = (globals().get('_build_hero_info_lines')
               or globals().get('_build_hero_info_lines_r21'))
    if not callable(builder):
        return 'END\n'
    text = builder()
    if isinstance(text, (list, tuple)):
        text = '\n'.join(str(x) for x in text)
    text = str(text)
    return text if text.endswith('\n') else text + '\n'

# Replace the old sender, whose list-only join corrupted the sanitized string
# builder on every periodic feed.  No character-wise joins, no import storm.
def _v842_send_hero_info():
    try:
        _v842_refresh_hero_catalog('feed')
        text = _v842_hero_text()
        _hero_lines_cache[0] = text
        _write_udp_hero(text)
    except Exception as exc:
        try:
            _plog('[V842] hero feed deferred: %r' % (exc,))
        except Exception:
            pass

_send_hero_info = _v842_send_hero_info

# Game-thread completion helper and latest-show coalescing
_v842_show_latest = {}

def _v842_safe_game_thread():
    try:
        if _game_on_game_thread():
            return True
    except Exception:
        pass
    # Host tests and the early boot path have no established tid yet.  Keep
    # their historical inline-main behavior; real worker threads still queue.
    try:
        return (_GAME_TID[0] is None
                and threading.current_thread() is threading.main_thread())
    except Exception:
        return False

def _v842_game_call_sync(name, fn, timeout=4.0):
    if _v842_safe_game_thread():
        try:
            return True, fn()
        except Exception:
            return False, None
    done = threading.Event()
    result = [None]
    failed = [False]

    def action():
        try:
            result[0] = fn()
        except Exception as exc:
            failed[0] = True
            try:
                _plog('[V842] queued call %s failed: %r' % (name, exc))
            except Exception:
                pass
        finally:
            done.set()

    try:
        if not _game_post(name, action):
            return False, None
    except Exception:
        return False, None
    if not done.wait(timeout):
        return False, None
    if failed[0]:
        return False, None
    return True, result[0]

def _v842_show_dispatch(kind, obj, fn, failure, selection=None):
    key = (kind, id(obj))
    token = object()
    _v842_show_latest[key] = token
    try:
        generation = (_hero_apply_sig[0], _v8_paint_hero[0], id(selection))
    except Exception:
        generation = None

    def action():
        if _v842_show_latest.get(key) is not token:
            return failure
        if generation is not None:
            try:
                if generation != (_hero_apply_sig[0], _v8_paint_hero[0],
                                  id(selection)):
                    return failure
            except Exception:
                pass
        try:
            return fn()
        finally:
            if _v842_show_latest.get(key) is token:
                _v842_show_latest.pop(key, None)

    name = 'hero-show-%s-%x' % (kind, id(obj))
    if _v842_safe_game_thread():
        try:
            return action()
        except Exception:
            return failure
    ok, value = _v842_game_call_sync(name, action)
    if not ok and _v842_show_latest.get(key) is token:
        # Cancel an action which has not started.  A late queue drain must not
        # paint an old pick or write its painted signature after a timeout.
        _v842_show_latest.pop(key, None)
    return value if ok else failure

# Keep the established gate/dedup implementation, but execute its short native
# call section on the game thread.  Scene collection remains in the caller.
_v842_doll_show_direct = globals().get('_striker_show_on_doll')
if callable(_v842_doll_show_direct):
    def _v842_striker_show_on_doll(obj, proto, sticky=False):
        return _v842_show_dispatch(
            'doll', obj,
            lambda: _v842_doll_show_direct(obj, proto, sticky=sticky), False,
            selection=proto)
    _striker_show_on_doll = _v842_striker_show_on_doll

_v842_proto_show_direct = globals().get('_striker_show_proto')
if callable(_v842_proto_show_direct):
    def _v842_striker_show_proto(hsm, proto, sticky=False):
        return _v842_show_dispatch(
            'proto', hsm,
            lambda: _v842_proto_show_direct(hsm, proto, sticky=sticky), None,
            selection=proto)
    _striker_show_proto = _v842_striker_show_proto

# Explicit Striker Equip/Default requests
_hero_menu_request = [None]       # (nonce, hero_id), survives no-avatar boot
_hero_menu_last_try = [0.0]
_v842_hero_equip_latest = [None]
_v842_hero_equip_target = [None]

def _v842_current_hero_sig():
    try:
        return tuple(sorted(
            (key, value) for key, value in sync_attrs.items()
            if str(key).startswith('iHeroSkin_')
            and _v842_int(value, 0) > 0))
    except Exception:
        return ()

def _v842_default_hero_item(hero_id):
    """Use the game's real default item; never invent a skin namespace."""
    hero_id = _v842_int(hero_id, 0)
    if not hero_id:
        return 0
    try:
        data = getattr(hd, 'data', {}) if 'hd' in globals() else {}
        proto = data.get(hero_id, {})
        for key in ('hero_item_id', 'default_hero_skin_item_id',
                    'default_hero_skin_id'):
            value = _v842_int(_v842_field(proto, key, 0), 0)
            if not value:
                continue
            if key == 'hero_item_id':
                return value
            try:
                lobby = getattr(lid, 'data', {}) if 'lid' in globals() else {}
                if value in lobby or value in (HERO_SKIN_INFO or {}):
                    return value
            except Exception:
                pass
    except Exception:
        pass
    return 0

def _v842_pending_for(hero_id):
    pending = _hero_menu_request[0]
    if not pending:
        return None
    _nonce, requested_hero = pending
    if requested_hero and hero_id and requested_hero != hero_id:
        return None
    return pending

def _v842_avatar_try_equip(avatar, force=False, restore_default=False,
                           hero_id=None, request_nonce=None):
    """Queue the real ArmHeroSkin call; never run it on a worker thread."""
    try:
        if avatar is None or not sync_attrs.get('bHeroSkinHack', False):
            return False
        if _hero_in_match():
            return False
        hid = _v842_int(hero_id, 0)
        actual_hid = None
        try:
            actual_hid = _hero_id_deep(avatar)
        except Exception:
            pass
        pending_before = _hero_menu_request[0]
        if (pending_before and pending_before[1] and actual_hid
                and pending_before[1] != actual_hid
                and (request_nonce is None
                     or pending_before[0] == request_nonce)):
            # The player swapped heroes before the old queued request landed.
            # Do not let that stale request suppress the new hero forever.
            _hero_menu_request[0] = None
        if hid and actual_hid and hid != actual_hid:
            return False
        hid = hid or actual_hid
        if not hid:
            return False

        pending = _v842_pending_for(hid)
        if pending and request_nonce is None:
            request_nonce = pending[0]
            force = True
            restore_default = True
        if not force and pending:
            # The explicit menu request wins over passive getter callbacks.
            return False

        if request_nonce is not None:
            # An explicit menu action supersedes a catalog-remap override.
            _hero_selection_override.pop(hid, None)
        gf = globals().get('_get_forced_skin')
        if not callable(gf):
            return False
        forced = gf(hid)
        target = forced
        if not target and (restore_default or pending):
            target = _v842_default_hero_item(hid)
        if not target:
            # Never acknowledge an unverified zero-ID reset.  The hero table's
            # real default item may arrive on the next cold-catalog retry.
            return False

        sig = _v842_current_hero_sig() if force else _hero_apply_sig[0]
        aid = id(avatar)
        key = (sig, aid, hid, target, request_nonce)
        if (not force and _avatar_equip_sig[0] == sig
                and _avatar_equip_aid[0] == aid
                and _v842_hero_equip_target[0] in (None, target)):
            return False
        if _avatar_equip_busy[0]:
            if not force or _v842_hero_equip_latest[0] == key:
                return False
        _v842_hero_equip_latest[0] = key

        def _run():
            _avatar_equip_busy[0] = True
            try:
                if _v842_hero_equip_latest[0] != key:
                    return
                try:
                    _v8_data_write(avatar)
                except Exception:
                    pass
                arm = getattr(avatar, 'ArmHeroSkin', None)
                if not callable(arm):
                    _plog('[V842] ArmHeroSkin unavailable for hero=%r' % (hid,))
                    return
                equipped = False
                for shape, args, kwargs in (
                        ('(hero_id, skin_item_id)', (hid, target), {}),
                        ('(skin_item_id=)', (), {'skin_item_id': target}),
                        ('(item_id=)', (), {'item_id': target}),
                        ('(skin_id,)', (target,), {})):
                    try:
                        result = arm(*args, **kwargs)
                        _plog('[V842] ArmHeroSkin%s hero=%r target=%r -> %r'
                              % (shape, hid, target, result))
                        if result is False:
                            # The established native success result is None;
                            # an explicit False is a rejected equip, not an
                            # acknowledgement that should suppress retries.
                            break
                        equipped = True
                        break
                    except TypeError:
                        continue
                    except Exception as exc:
                        _plog('[V842] ArmHeroSkin%s error=%r' % (shape, exc))
                        break
                if equipped and _v842_hero_equip_latest[0] == key:
                    _avatar_equip_sig[0] = sig
                    _avatar_equip_aid[0] = aid
                    _v842_hero_equip_target[0] = target
                    if request_nonce is not None:
                        pending_now = _hero_menu_request[0]
                        if pending_now and pending_now[0] == request_nonce:
                            _hero_menu_request[0] = None
            except Exception as exc:
                try:
                    _plog('[V842] queued hero equip error=%r' % (exc,))
                except Exception:
                    pass
            finally:
                _avatar_equip_busy[0] = False

        # _game_post coalesces this name, so a rapid pick burst executes only
        # the newest request.  The request is acknowledged inside _run, not
        # when it is merely queued.
        return bool(_game_post('hero-equip', _run))
    except Exception as exc:
        try:
            _plog('[V842] hero equip request error=%r' % (exc,))
        except Exception:
            pass
        return False

_avatar_try_equip = _v842_avatar_try_equip

_v842_base_process_nonces = globals().get('_process_equip_nonces')
if callable(_v842_base_process_nonces):
    def _v842_process_equip_nonces(reason='tick'):
        processed = False
        try:
            processed = bool(_v842_base_process_nonces(reason))
        except Exception:
            pass
        try:
            nonce = _v842_int(sync_attrs.get('iHeroEquipNonce', 0), 0)
            changed = nonce != _hero_equip_nonce_seen[0]
            if changed:
                _hero_equip_nonce_seen[0] = nonce
                hid = _v842_int(sync_attrs.get('iRecentStrikerHero', 0), 0)
                if hid:
                    _hero_selection_override.pop(hid, None)
                _striker_invalidate_skin_caches('equip')
                _striker_refresh_tries[0] = 0
                _striker_refresh_ok[0] = False
                _hero_menu_request[0] = (nonce, hid)
                _hero_menu_last_try[0] = 0.0
                _plog('[V842] Striker equip nonce=%d hero=%r' % (nonce, hid))
            pending = _hero_menu_request[0]
            now = time.time()
            if pending and (changed or now - _hero_menu_last_try[0] >= 3.0):
                avatar = None
                try:
                    avatar = _avatar_seen_ref() if _avatar_seen_ref else None
                except Exception:
                    avatar = None
                if avatar is not None:
                    _hero_menu_last_try[0] = now
                    _avatar_try_equip(
                        avatar, force=True, restore_default=True,
                        hero_id=pending[1], request_nonce=pending[0])
                processed = True
        except Exception as exc:
            try:
                _plog('[V842] Striker nonce error=%r' % (exc,))
            except Exception:
                pass
        return processed
    _process_equip_nonces = _v842_process_equip_nonces

def _v842_tick():
    # Called by the established 1.5 s worker.  The function is cheap when the
    # data signature is unchanged and performs no game imports or heap walks.
    _v842_refresh_hero_catalog('apply')

def _treacky_apply_loop(gen=0):
    while _loop_alive('apply', gen):
        try:
            _v842_tick()
        except Exception:
            pass
        # Keep optic catalog work; tracer diagnostics were removed.
        try:
            if not _optic_catalog_done[0] and (WEP_SKIN_INFO or WEP):
                _optic_catalog_done[0] = True
                threading.Thread(target=_harvest_optics,
                                 daemon=True).start()
        except Exception:
            pass
        try:
            fn = globals().get('_process_equip_nonces')
            if callable(fn):
                fn('lobby')
        except Exception as e:
            _plog('[APPLY] loop error=%r' % (e,))
        # v6.1: don't wait for the Equip button. If a striker is selected and
        # the switch is on, keep the lobby model showing it.
        try:
            # v7.30R19: "show in lobby" - when a pick CHANGES, re-show
            # the live hall models through their own ShowHeroSkinModel
            # (the same call the original block makes after Clear/Cue).
            # v7.30R20: the R19 trigger only fired on a pick CHANGE -
            # but the picks arrive seconds after boot (from the saved
            # menu config), the refresh then found an EMPTY registry
            # (the lobby model loads before injection) and NOTHING ever
            # retried. Now: retry every 3 s in the hall until ONE model
            # has actually re-shown (max 15 tries per hall entry), and
            # every return to the hall (after a match) resets the
            # retries so the fresh lobby model gets its pick too.
            try:
                if (sync_attrs.get('bHeroSkinHack', False)
                        and not _hero_in_match()):
                    # hall-entry edge: arm a refresh burst
                    if _striker_hall_entry_at[0] <= 0.0:
                        _striker_hall_entry_at[0] = now = time.time()
                        _striker_refresh_tries[0] = 0
                        _striker_refresh_ok[0] = False
                        _striker_last_refresh[0] = 0.0
                    sig = tuple(sorted(
                        (k, v) for k, v in sync_attrs.items()
                        if str(k).startswith('iHeroSkin_')
                        and _safe_int(v, 0) > 0))
                    now = time.time()
                    sig_changed = sig != _hero_apply_sig[0]
                    if sig_changed:
                        _hero_apply_sig[0] = sig
                        _striker_invalidate_skin_caches('selection')
                        _striker_refresh_ok[0] = False
                        _striker_refresh_tries[0] = 0
                        _striker_last_refresh[0] = 0.0
                    # v8.18: the 10 s maintenance cadence is RETIRED -
                    # every maintenance re-show was a full model
                    # rebuild (weapon drop + pose reset), i.e. one
                    # visible glitch per pass in a long lobby stay
                    # (the 'apply, unapply, apply...' report). The
                    # passive state force + the game's own Load keep
                    # the skin on; the active retry burst only exists
                    # to land a NEW pick, six 3 s tries are plenty.
                    # v8.19: ten tries - the v8.18 device log showed
                    # slow scene entries where the dolls only appear
                    # late; the never-rule makes extra tries free.
                    # optimized1: two quick attempts cover normal slow loads;
                    # later passes are spaced out instead of repeatedly walking/
                    # showing when prior attempts painted nothing. Native Load,
                    # controller, pick, and scene triggers remain intact.
                    _interval = 3.0 if _striker_refresh_tries[0] < 2 else 8.0
                    _may = _striker_refresh_tries[0] < 10
                    if (_may
                            and (sig_changed
                                 or now - _striker_last_refresh[0] >= _interval)):
                        _striker_refresh_tries[0] += 1
                        n = _striker_lobby_refresh(
                            'pick' if sig_changed else 'retry%d'
                            % _striker_refresh_tries[0])
                        # Start the interval AFTER the pass. The old start-time
                        # stamp expired during a multi-second pass and allowed
                        # another expensive retry on the very next worker tick.
                        _striker_last_refresh[0] = time.time()
                        if n:
                            if not _striker_refresh_ok[0]:
                                _plog('[HERO-SCENE] lobby refresh '
                                      're-show=%d' % (n,))
                            _striker_refresh_ok[0] = True
                else:
                    # left the hall (match / elsewhere): re-arm the
                    # next hall entry
                    _striker_hall_entry_at[0] = 0.0
            except Exception:
                pass
        except Exception as e:
            _plog('[HERO] auto-apply error=%r' % (e,))
        try:
            time.sleep(1.5)
        except Exception:
            return

# v7.30R18: the hero-compat boot step is REMOVED. No proto conversion,
# no resend - the original block builds its own catalog (real protos
# straight from lid.data) and its own 2 s feed loop feeds the menu.
# Exactly as the original shipped.

_plog('[BOOT] step: apply-loop')
try:
    threading.Thread(target=_treacky_apply_loop, args=(_loop_gen('apply'),),
                     daemon=True).start()
    _plog('[APPLY] lobby apply loop started (1.5 s)')
except Exception as _al_err:
    _plog('[APPLY] loop start failed: %r' % (_al_err,))

_plog("[PAYLOAD] %s ready utc=%s" % (PAYLOAD_BUILD, _utc_stamp()))
_plog(_payload_stamp_line())
