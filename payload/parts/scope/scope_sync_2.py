
def _v2137m_apply_inner(item_id=None):
    """Apply native melee visuals without replacing the genuine server GUID.

    A local-only combat GUID can render briefly, but normal ClientChangeWeapon
    and damage resolution do not own it.  Clone the authentic melee's stored
    gameplay data instead, retain its GUID, and change only the local combat
    item/template fields.  With no authentic melee base there is no honest
    damage-capable equip, so this path fails closed.
    """
    if not _v109_category_enabled('melee'):
        _v109_melee_visual_restore_all('visual-disabled')
        return False
    item_id = _v109_int(item_id, 0) or _v109_int(
        _V109_MELEE_SAVED.get('item_id'), 0) or _v109_config_pick('iNativeMelee')
    # v2.101: retire the 0.75s retry storm.  A failed same-case swap is
    # parked for 20s even though refresh=True bypasses the older memo.  The
    # equip stays in place; only the cosmetic retry is deferred.  Lazy expiry
    # means no timer, thread or tick is registered.
    try:
        _v2101_now = time.time()
        for _v2101_key, _v2101_at in list(_V2101_MELEE_ITEM_BLOCK.items()):
            if _v2101_now - _v2101_at > 90.0:
                _V2101_MELEE_ITEM_BLOCK.pop(_v2101_key, None)
        _V2101_MELEE_LAST_ITEM[0] = item_id
        if (_V34_MELEE_ASYNC_WAIT[0]
                and time.time() < _V34_MELEE_ASYNC_WAIT[0]
                and (not _V34_MELEE_ASYNC_ITEM[0]
                     or _V34_MELEE_ASYNC_ITEM[0] == item_id)):
            # r34: an async case build is in flight for this item; the
            # pump retries it 2 s after the last attempt.
            return False
        if _V33_MELEE_FAILS.get(item_id, 0) >= 3:
            _v109_log(('visual-retry-terminal', item_id),
                      'native melee visual item=%d terminal after 3 '
                      'guarded case failures this scene; equip retained, '
                      'retry resumes after a scene change' % item_id, 1)
            return False
        if item_id and item_id in _V2101_MELEE_ITEM_BLOCK:
            _v109_log(('visual-retry-parked', item_id),
                      'native melee visual item=%d cosmetic retry parked 90s '
                      'after a guarded case failure; equip retained' % item_id, 1)
            return False
    except Exception:
        pass
    record = _v109_injected_record(item_id) if item_id else None
    if not record or record[1] != 'melee':
        if item_id:
            _v109_log(('visual-record-wait', item_id),
                      'native melee visual item=%d waiting for retained lobby row'
                      % item_id, 1)
        return False
    native_item = record[2]
    lobby_guid = getattr(native_item, 'guid', None)
    row = getattr(native_item, 'item_proto', None) or _v109_row(item_id)
    if not lobby_guid or row is None:
        _v109_log(('visual-row-rejected', item_id),
                  'native melee visual item=%d rejected missing GUID/prototype'
                  % item_id, 1)
        return False
    root, player = _v109_melee_visual_player()
    if player is None:
        # r54: this used to call
        #     _v109_melee_visual_restore_all('no-combat-player')
        # which walks EVERY live record and, with player=None, cannot match
        # any owner - so it either removed the record outright or ran a
        # restore against a backpack whose player had just gone away.  That
        # is the log line '1257/1258 waiting for combat player' followed by
        # '1478 preserved genuine later slot ... reason=visual-genuine-later':
        # the injected case was retired one tick before the combat avatar
        # existed, so the melee never appeared at all.
        #
        # Nothing is owed here.  The request is already recorded in
        # _V109_MELEE_VISUAL_PENDING and _v109_melee_visual_tick re-drives it
        # as soon as _v109_melee_visual_player() resolves; dropping the
        # retained state at this point is exactly what made the weapon
        # invisible.  Report the wait and leave the pending record alone.
        _v109_log(('visual-player-wait', item_id),
                  'native melee visual item=%d waiting for combat player '
                  '(retained, no restore)' % item_id, 1)
        return None
    backpack = getattr(player, 'backpack', None)
    slots = getattr(backpack, 'slots', None)
    consts = sys.modules.get('gshare.consts')
    slot_enum = getattr(consts, 'BackpackSlot', None) if consts else None
    slot = getattr(slot_enum, 'VICE_WEAPON', None) if slot_enum else None
    if (backpack is None or slots is None or slot is None
            or not callable(getattr(backpack, 'Add', None))
            or not callable(getattr(backpack, 'Remove', None))
            or not callable(getattr(player, 'OnWeaponListChanged', None))):
        _v109_log(('visual-backpack-wait', item_id),
                  'native melee visual item=%d waiting for combat backpack/case API'
                  % item_id, 1)
        return None
    key = (id(player), id(backpack))
    active = _V109_MELEE_VISUAL.get(key)
    if (active and active.get('preserve_guid')
            and active.get('item_id') == item_id
            and active.get('lobby_guid') == lobby_guid):
        try:
            genuine_guid = active.get('new_guid')
            if (slots.get(active.get('slot')) == genuine_guid
                    and _v109_melee_visual_get(backpack, genuine_guid)
                    is active.get('new_item')):
                hand = getattr(player, 'hand_model', None)
                model = getattr(player, 'model', None)
                models = [m for m in (hand, model)
                          if m is not None and getattr(
                              m, 'weapon_dict', None) is not None]
                # FPS and TPS readers are independent.  Presence in only one
                # model is not sufficient: HudMeleeSkinWindow can request the
                # other case and otherwise dereference None.
                present = bool(models) and all(
                    genuine_guid in m.weapon_dict for m in models)
                now = time.time()
                if not present and now - active.get('refresh_at', 0.0) >= 2.0:
                    if _v109_melee_visual_refresh(player):
                        active['refresh_at'] = now
                        _v109_log(('visual-case-retry', item_id),
                                  'native melee visual retrying missing case item=%d'
                                  % item_id, 1)
                        present = bool(models) and all(
                            genuine_guid in m.weapon_dict for m in models)
                new_item = active.get('new_item')
                stale = present and any(
                    not _v109_melee_visual_case_matches(
                        m.weapon_dict.get(genuine_guid), new_item)
                    for m in models)
                # r51: the field comparison above says nothing about whether
                # the MODEL is still alive.  The game's own visibility pass
                # drops a WeaponModel whose _modelIsValid / loaded went
                # False, and the case fields stay perfectly correct - so
                # `stale` stayed False, nothing re-drove the case, and the
                # weapon stayed invisible until the next gun->melee swap
                # re-ran _v44_melee_drive_official_model.  That is the
                # "shows 2-3 s, gun switch restores it for 3 s" cycle.
                dead_model = False
                if present:
                    for m in models:
                        case_obj = m.weapon_dict.get(genuine_guid)
                        if case_obj is None:
                            continue
                        cm = getattr(case_obj, 'model', None)
                        if cm is not None and not _v44_model_loaded(cm):
                            dead_model = True
                            break
                if (dead_model
                        and now - active.get('model_repair_at', 0.0) >= 1.5):
                    active['model_repair_at'] = now
                    _v109_log(('visual-model-repair', item_id),
                              'native melee model dead (loaded/_modelIsValid '
                              'False) item=%d - re-driving the official case'
                              % item_id, 2)
                    try:
                        driver = globals().get(
                            '_v44_melee_drive_official_model')
                        if callable(driver):
                            for m in models:
                                case_obj = m.weapon_dict.get(genuine_guid)
                                if case_obj is not None:
                                    driver(case_obj)
                    except Exception:
                        pass
                if (stale and now - active.get('state_repair_at', 0.0)
                        >= 0.75):
                    # A same-GUID native rebuild can retain identity while
                    # restoring default equip/guise fields.  Repair that exact
                    # state through the official path; never clone again or
                    # destroy/re-raise the user's current weapon.
                    active['state_repair_at'] = now
                    # r54: was the raw _v109_melee_visual_change_cases, whose
                    # refresh=True declines in a match and returned False, so
                    # every state repair gave up immediately.
                    repaired = _v53_melee_visual_refresh_ok(
                        player, genuine_guid, new_item)
                    _v109_log(('visual-case-state-repair', item_id,
                               bool(repaired)),
                              'native melee stale same-GUID case repair '
                              'item=%d verified=%s' % (item_id, repaired), 2)
                    if not repaired:
                        return False
                ready = present and all(
                    _v109_melee_visual_case_matches(
                        m.weapon_dict.get(genuine_guid), new_item)
                    for m in models)
                if not ready:
                    _v109_log(('visual-case-state-wait', item_id, present),
                              'native melee visual item=%d waiting for '
                              'verified FPS/TPS case state present=%s'
                              % (item_id, present), 2)
                return ready
        except Exception:
            pass

    skin_id = _v109_melee_template(native_item, row, 'skin', item_id)
    guise_id = _v109_melee_template(native_item, row, 'guise', item_id)
    template_id = skin_id or guise_id
    equip_id = 0
    try:
        module = sys.modules.get('gshare.weapon_util')
        resolver = getattr(module, 'GetMeleeSkinRealEquipId', None) \
            if module is not None else None
        if template_id and callable(resolver):
            equip_id = _v109_int(resolver(template_id), 0)
    except Exception:
        equip_id = 0
    if not equip_id:
        equip_id = _v109_melee_equip(row)
    if not equip_id or equip_id in (globals().get('WEP_GUN_IDS') or {}):
        _v109_log(('visual-equip-unresolved', item_id, template_id),
                  'native melee visual item=%d template=%d has no authentic '
                  'melee equip' % (item_id, template_id), 1)
        return False
    if not _v109_melee_visual_dlc_ready(root, item_id, guise_id):
        return None
    combat_id = _v109_melee_combat_item_id(equip_id)
    clone = globals().get('_v109_combat_clone')
    if not combat_id or not callable(clone):
        _v109_log(('visual-api-missing', item_id, equip_id, combat_id),
                  'native melee visual preflight unavailable item=%d '
                  'equip=%d combat=%d' % (item_id, equip_id, combat_id), 1)
        return False

    try:
        getter = getattr(backpack, 'GetMeleeWeapon', None)
        genuine_guid = getter() if callable(getter) else slots.get(slot, '')
    except Exception:
        genuine_guid = None
    genuine = _v109_melee_visual_get(backpack, genuine_guid) \
        if genuine_guid else None
    if (not genuine_guid or genuine is None
            or genuine_guid == lobby_guid
            or not bool(getattr(genuine, 'is_melee', False))):
        _v109_log(('visual-authentic-base-required', item_id),
                  'native melee visual item=%d requires a genuine combat '
                  'melee/GUID; local-only damage-equip rejected' % item_id, 2)
        return False

    # A prior visual clone is not the authentic baseline.  Build from its
    # saved genuine item, but do not disturb that valid visual until the new
    # candidate has passed every readback.  A different current item/GUID is
    # a genuine later equip and wins instead of receiving our selection.
    baseline = genuine
    if active and active.get('preserve_guid'):
        if (genuine_guid != active.get('new_guid')
                or genuine not in (active.get('new_item'), active.get('old_item'))):
            _old_active_guid = active.get('new_guid')
            _v109_melee_visual_restore(key, 'visual-genuine-later', refresh=False)
            _V109_MELEE_VISUAL.pop(key, None)
            if genuine_guid == _old_active_guid:
                return False
            # r64: new round / respawn issued a fresh genuine melee GUID on the
            # same player/backpack; retire stale record and apply immediately.
            active = None
        elif genuine is active.get('new_item'):
            baseline = active.get('old_item') or genuine
    if not bool(getattr(baseline, 'is_melee', False)):
        return False
    if not _v109_melee_visual_preflight_cases(player, genuine_guid, equip_id):
        _v109_log(('visual-case-unsupported', item_id, genuine_guid, equip_id),
                  'native melee visual item=%d equip=%d held case cannot '
                  'express this appearance guid=%r held=%r weapon_id=%r '
                  'target_equip=%d target_class=%r replay_owner=%s; no case '
                  'rebuild attempted'
                  % (item_id, equip_id, genuine_guid,
                     _v109_melee_visual_case_type_names(player, genuine_guid),
                     _v109_melee_visual_case_weapon_ids(player, genuine_guid),
                     equip_id,
                     _v109_melee_visual_case_class_name(equip_id),
                     _v109_melee_visual_replay_avatar(player)), 2)
        return False

    changes = {
        'skin_item_id': item_id if skin_id else 0,
        'guise_item_id': item_id if guise_id else 0,
    }
    try:
        # Official CreateBackpackItemByData(CItem, data) preserves the genuine
        # item's stored gameplay fields and runs OnCreated.  Only item/template
        # fields change; the server-recognized GUID remains genuine_guid.
        new_item = clone(baseline, genuine_guid, changes, combat_id)
        if new_item is None or getattr(new_item, 'guid', None) != genuine_guid:
            raise RuntimeError('genuine combat GUID was not preserved')
        if _v109_int(getattr(new_item, 'item_id', 0), 0) != combat_id:
            raise RuntimeError('combat item ID readback mismatch')
        display_equip = _v109_int(
            getattr(new_item, 'display_equip_id', 0), 0)
        raw_equip = _v109_int(getattr(new_item, 'equip_id', 0), 0)
        if raw_equip != equip_id or display_equip != equip_id:
            raise RuntimeError('combat equip readback mismatch raw=%r display=%r'
                               % (raw_equip, display_equip))
        # Authenticate the melee channel through the same verified equip id
        # that the official resolved above, not only through IItem.is_melee.
        # `is_melee` is `weapon_util.IsWeaponMelee(equip_id)` -> EquipmentType
        # == MELEE, and it legitimately returns False for real melee equips in
        # the 14x/58x families (observed: 2010000190/equip 580 and
        # 2000000010/equip 141), which would otherwise reject valid swaps.
        if not _v109_melee_visual_is_melee_item(new_item, equip_id):
            raise RuntimeError(
                'replacement is not an authentic melee item (equip=%d '
                'is_melee=%r equip_type=%r)'
                % (equip_id, getattr(new_item, 'is_melee', None),
                   _v109_melee_visual_equip_type(equip_id)))
        if (_v109_int(getattr(new_item, 'skin_template_id', 0), 0)
                != skin_id):
            raise RuntimeError('skin template readback mismatch')
        if (_v109_int(getattr(new_item, 'guise_template_id', 0), 0)
                != guise_id):
            raise RuntimeError('guise template readback mismatch')
        if guise_id and _v109_int(getattr(
                new_item, 'display_guise_item_id', 0), 0) != item_id:
            raise RuntimeError('guise lobby item readback mismatch')
    except Exception as exc:
        _v109_log(('visual-create-error', item_id, equip_id, repr(exc)),
                  'native melee visual item=%d equip=%d creation rejected: %r'
                  % (item_id, equip_id, exc), 2)
        return False

    # Construction succeeded.  Retire the prior visual first, then commit this
    # same-GUID replacement.  Current/next predictions remain valid throughout
    # the subsequent official refresh, so CorrectCurrentWeapons cannot fall
    # back to WEAPON_1 and normal switching still uses the genuine GUID.
    _v109_melee_visual_restore_all(
        'visual-switch', player=player, refresh=False)
    for _key, _record in list(_V109_MELEE_VISUAL.items()):
        _reference = _record.get('player_ref')
        if callable(_reference) and _reference() is player:
            _v109_melee_visual_refresh(player)
            return False
    genuine = _v109_melee_visual_get(backpack, genuine_guid)
    if genuine is not baseline:
        _v109_log(('visual-baseline-changed', item_id),
                  'native melee visual item=%d genuine baseline changed; '
                  'newer state preserved' % item_id, 1)
        _v109_melee_visual_refresh(player)
        return False

    try:
        if backpack.Remove(genuine_guid) is not genuine:
            raise RuntimeError('original melee removal identity mismatch')
        if not backpack.Add(new_item):
            raise RuntimeError('native backpack refused replacement')
        if _v109_melee_visual_get(backpack, genuine_guid) is not new_item:
            raise RuntimeError('replacement backpack readback mismatch')
        slots[slot] = genuine_guid
        if slots.get(slot) != genuine_guid:
            raise RuntimeError('replacement melee slot readback mismatch')
        # r54: this was the RAW _v109_melee_visual_change_cases(refresh=True).
        # In a match _v109_melee_visual_refresh declines (refresh=True is
        # honoured, the rebuild cannot land), so the commit reported
        # 'official same-case visual refresh failed' and rolled back on
        # every equip - the device log has 1330 of those.  The backpack
        # transaction above has already completed; the case refresh is
        # cosmetic.  Use the r53 wrapper (refresh=not in_match,
        # _V44MeleeRetryLater == success) so the commit is not thrown away.
        if not _v53_melee_visual_refresh_ok(player, genuine_guid, new_item):
            raise RuntimeError('official same-case visual refresh failed')
    except Exception as exc:
        rollback_error = None
        try:
            if _v109_melee_visual_get(backpack, genuine_guid) is new_item:
                backpack.Remove(genuine_guid)
            if _v109_melee_visual_get(backpack, genuine_guid) is None:
                backpack.Add(genuine)
            if _v109_melee_visual_get(backpack, genuine_guid) is not genuine:
                raise RuntimeError('rollback backpack identity readback failed')
            slots[slot] = genuine_guid
            if slots.get(slot) != genuine_guid:
                raise RuntimeError('rollback melee slot readback failed')
            # r64: backpack rollback already succeeded; refresh cases best-effort
            # without trapping the slot in recovery=True if cases are async-missing.
            _v53_melee_visual_refresh_ok(player, genuine_guid, genuine)
        except Exception as recovery_exc:
            rollback_error = recovery_exc
        if rollback_error is not None:
            # Keep the authentic baseline reachable.  OFF or a later game-pump
            # restore can retry ChangeWeaponGuise; never claim a rollback which
            # did not pass backpack and native-case readback.
            try:
                player_ref = weakref.ref(player)
                backpack_ref = weakref.ref(backpack)
            except Exception:
                player_ref = lambda: player
                backpack_ref = lambda: backpack
            _V109_MELEE_VISUAL[key] = {
                'player_ref': player_ref, 'backpack_ref': backpack_ref,
                'old_guid': genuine_guid, 'old_item': genuine,
                'new_guid': genuine_guid, 'new_item': new_item,
                'slot': slot, 'item_id': item_id, 'lobby_guid': lobby_guid,
                'preserve_guid': True, 'recovery': True,
                'refresh_at': time.time(),
            }
            _v109_log(('visual-swap-recovery', item_id, repr(exc),
                       repr(rollback_error)),
                      'native melee visual item=%d swap failed; authentic '
                      'recovery pending after %r / %r'
                      % (item_id, exc, rollback_error), 1)
            return False
        _V109_MELEE_VISUAL.pop(key, None)
        _v109_log(('visual-swap-error', item_id, repr(exc)),
                  'native melee visual item=%d swap rolled back and read '
                  'back authentic item/cases: %r' % (item_id, exc), 2)
        return False

    try:
        player_ref = weakref.ref(player)
        backpack_ref = weakref.ref(backpack)
    except Exception:
        player_ref = None
        backpack_ref = None
    if player_ref is None or backpack_ref is None:
        player_ref = lambda: player
        backpack_ref = lambda: backpack
    if len(_V109_MELEE_VISUAL) >= 4 and key not in _V109_MELEE_VISUAL:
        oldest = next(iter(_V109_MELEE_VISUAL))
        _v109_melee_visual_restore(oldest, 'visual-cap', refresh=False)
        _V109_MELEE_VISUAL.pop(oldest, None)
    _V109_MELEE_VISUAL[key] = {
        'player_ref': player_ref, 'backpack_ref': backpack_ref,
        'old_guid': genuine_guid, 'old_item': genuine,
        'new_guid': genuine_guid, 'new_item': new_item,
        'slot': slot, 'item_id': item_id, 'lobby_guid': lobby_guid,
        'preserve_guid': True, 'refresh_at': time.time(),
    }
    try:
        hand = getattr(player, 'hand_model', None)
        model = getattr(player, 'model', None)
        fps_case = getattr(hand, 'weapon_dict', {}).get(genuine_guid) \
            if hand is not None else None
        tps_case = getattr(model, 'weapon_dict', {}).get(genuine_guid) \
            if model is not None else None
        case_names = (type(fps_case).__name__ if fps_case is not None else None,
                      type(tps_case).__name__ if tps_case is not None else None)
    except Exception:
        case_names = (None, None)
    try:
        _v2190_record_melee_native(equip_id, guise_id, item_id)
    except Exception:
        pass
    _v109_log(('visual-refresh-preserved', item_id, equip_id, skin_id, guise_id),
              'native melee visual genuine-GUID refresh item=%d guid=%r '
              'equip=%d combat=%d skin=%d guise=%d cases=%r; '
              'switch/damage identity preserved'
              % (item_id, genuine_guid, equip_id, combat_id, skin_id,
                 guise_id, case_names), 2)
    # v2.130: sync current weapon reference so hit effects see updated melee case.
    # The visual apply updates cases via ChangeWeaponGuise, but GetCurWeapon()
    # may return a stale reference. Force a client-ahead refresh without GUID change.
    #
    # r48: NEVER do this while the hand is mid-fire or mid-rechamber.
    # ChangeWeaponClientAhead rebinds hand_model.weapon_case to the MELEE case.
    # The game's own CueRechamberEnd (hand_model_cue.py:1390) runs on every
    # rechamber-end signal and calls self.weapon_case.SetIsNeedRechamber(...)
    # with NO is_gun guard - compare cur_signal_reload_end (line 1220) which
    # names IsCurTakeGunWeapon. MeleeCase has no SetIsNeedRechamber at all
    # (SDK dump, MeleeCase attrs), so the call raises AttributeError from
    # model_cue_base.SignalNotifyCallback and the whole raise aborts - which
    # is exactly the reported invisible-melee + [CRASH] pair:
    #   [CUNLOCK] native melee visual weapon sync triggered guid='...'
    #   [CRASH] 'MeleeCase' object has no attribute 'SetIsNeedRechamber'
    # Defer the sync instead; the pending-swap record re-runs it on the next
    # tick once the hand is idle again.
    _hand = getattr(player, 'hand_model', None)
    _busy = False
    for _flag in ('is_shooting', 'is_rechambering', 'is_reloading',
                  'is_need_rechamber'):
        try:
            if getattr(_hand, _flag, False) or getattr(player, _flag, False):
                _busy = True
                break
        except Exception:
            continue
    try:
        if getattr(_hand, 'pose_type', None) is not None:
            pass
    except Exception:
        pass
    try:
        _cur = getattr(_hand, 'weapon_case', None) if _hand is not None else None
        if _cur is not None and not getattr(_cur, 'is_gun', True):
            # A melee case is already bound and the hand is idle: the cue that
            # expects a gun cannot fire against it once we stop re-entering.
            pass
    except Exception:
        pass
    if _busy:
        _V109_MELEE_VISUAL.setdefault(key, {})['sync_pending'] = True
        _v109_log(('visual-weapon-sync-deferred', item_id, genuine_guid),
                  'native melee visual weapon sync DEFERRED guid=%r - hand is '
                  'mid-fire/rechamber; a client-ahead rebind here leaves a '
                  'MeleeCase where CueRechamberEnd expects a gun case'
                  % (genuine_guid,), 2)
    else:
        try:
            changer = getattr(player, 'ChangeWeaponClientAhead', None)
            if callable(changer):
                changer(genuine_guid, False)
                _v109_log(('visual-weapon-sync', item_id, genuine_guid),
                          'native melee visual weapon sync triggered guid=%r' % (genuine_guid,), 2)
        except Exception as exc:
            _v109_log(('visual-weapon-sync-error', item_id, repr(exc)),
                      'native melee visual weapon sync error: %r' % (exc,), 1)
    return True

def _v109_melee_visual_apply(item_id=None):
    """Dispatch a latest-only native apply; never run it on a worker thread."""
    return _v109_native_game_dispatch(
        'v109-melee-visual-apply', _v109_melee_visual_apply_on_game, item_id)

# v10.12.3: transactional native combat visuals. Real combat items are
# constructed by the game's factories and committed through IBackpack.
# v10.12.2-perfr3: a same-case visual update that raised once will raise
# again for the same (guid, equip) until that native case is rebuilt. The
# tick retries every 2.0 s on the GAME THREAD (increased from 0.75s to
# reduce hall/vault lag), and each failure rolls the swap back.
# Failure threshold: only mark as permanently failed after 3 attempts
# to prevent retry storms. Clear on genuine case rebuild or explicit force.
_V109_MELEE_VISUAL_FAILED = {}  # (guid, equip_id) -> failure_count
_V109_MELEE_VISUAL_MAX_FAILURES = 3

_V109_COMBAT_VISUALS = {}
_V109_COMBAT_VISUAL_LIMIT = 32
_V109_WEAPON_VISUAL_TICK = [0.0]
_V109_PLAYPAL_COMBAT_TICK = [0.0]

def _v109_combat_values(backpack):
    try:
        values = getattr(backpack, 'values', None)
        return list(values())[:512] if callable(values) else []
    except Exception:
        return []

def _v109_combat_slot(backpack, guid):
    if not guid:
        return None
    try:
        query = getattr(backpack, 'QueryEquipSlot', None)
        slot = query(guid) if callable(query) else None
        if slot not in (None, ''):
            return slot
        slots = getattr(backpack, 'slots', None)
        values = slots.values() if callable(getattr(slots, 'values', None)) else slots
        if isinstance(values, dict):
            values = values.values()
        for slot in values or ():
            try:
                if slot.guid == guid:
                    return slot.slot_id
            except Exception:
                continue
    except Exception:
        pass
    return None

def _v109_combat_key(player, backpack, kind, slot):
    return (id(player), id(backpack), kind, slot if slot is not None else 0)

def _v109_combat_data(item):
    """Return stored item data only; never invent a lobby-to-combat mapping."""
    if item is None:
        return {}
    data = None
    try:
        pack = getattr(item, 'Pack', None)
        if callable(pack):
            packed = pack()
            if isinstance(packed, dict):
                data = packed
    except Exception:
        data = None
    if data is None:
        try:
            pairs = item.items()
            data = pairs if isinstance(pairs, dict) else dict(pairs)
        except Exception:
            data = {}
    if not data:
        # Some host builds expose mapping fields but not items(). Copy only
        # known stored state, never model or ownership flags.
        for field in (
                'guid', 'item_id', 'count', 'skin_item_id', 'guise_item_id',
                'skin_random', 'guise_random', 'part_slots', 'parts',
                'gun_blueprint_id', 'sight_info', 'anim_info', 'sticker',
                'hangings_info', 'ornament_item_id', 'skin_sticker',
                'part_guise_info', 'client_ammo', 'client_grenade_ammo',
                'client_left_ammo', 'server_ammo', 'left_hand_ammo',
                'spec_ammo', 'dye_owner_id', 'color_attr', 'position_attr',
                'dyn_effect_attr', 'sp_effect_attr', 'panpan_lv',
                'extra_attr', 'create_time', 'expire_time'):
            try:
                if hasattr(item, field):
                    value = getattr(item, field)
                    if not callable(value):
                        data[field] = value
            except Exception:
                continue
    try:
        import copy
        return copy.deepcopy(dict(data))
    except Exception:
        return dict(data)

def _v109_combat_clone(source, new_guid, changes, combat_item_id=0):
    """Use official factories, not a model-only facade or assumed Pack API."""
    if not new_guid:
        return None
    try:
        iitem = __import__('gshare.iitem',
                           fromlist=['CreateBackpackItemByData',
                                     'CreateBackpackItem'])
        citem = __import__('gclient.gameplay.logic_base.equips.citem',
                           fromlist=['CItem'])
        item_cls = getattr(citem, 'CItem', None)
        if item_cls is None:
            return None
        if source is not None:
            factory = getattr(iitem, 'CreateBackpackItemByData', None)
            if not callable(factory):
                return None
            data = _v109_combat_data(source)
            if not data:
                return None
            data.update(changes or {})
            data['guid'] = new_guid
            if combat_item_id:
                data['item_id'] = combat_item_id
            item = factory(item_cls, data)
        else:
            factory = getattr(iitem, 'CreateBackpackItem', None)
            if not callable(factory) or not combat_item_id:
                return None
            item = factory(item_cls, combat_item_id, 1,
                           dict(changes or {}), new_guid)
        if item is None or getattr(item, 'guid', None) != new_guid:
            return None
        return item
    except Exception as exc:
        _v109_log('combat_construct', str(exc)[:160])
        return None

def _v109_combat_restore(key, reason='', refresh=True):
    record = _V109_COMBAT_VISUALS.get(key)
    if not record:
        return True
    _V109_COMBAT_VISUALS.pop(key, None)
    try:
        player = record['player_ref']()
        backpack = record['backpack_ref']()
        old_item = record.get('old_item')
        new_guid = record['new_guid']
        old_guid = record.get('old_guid', '')
        slot = record.get('slot')
        if player is None or backpack is None:
            return True
        current_new = _v109_melee_visual_get(backpack, new_guid)
        current_old = _v109_melee_visual_get(backpack, old_guid) if old_guid else None
        slots = getattr(backpack, 'slots', None)
        occupant = slots.get(slot) if slot is not None and slots is not None else None
        if current_new is not record.get('new_item'):
            # A server rebuild, genuine equip, drop, or empty slot is newer
            # authoritative state. Never resurrect the pre-injection item.
            _v109_log('combat_restore_obsolete', reason)
            return True
        if slot is not None and occupant not in (new_guid, old_guid, '', None):
            _v109_melee_visual_remove(backpack, new_guid)
            _v109_log('combat_restore_genuine_wins', reason)
            return True
        removed = _v109_melee_visual_remove(backpack, new_guid)
        if not removed:
            _V109_COMBAT_VISUALS[key] = record
            return False
        if old_item is not None and current_old is None:
            if not backpack.Add(old_item):
                # Best-effort transaction reversal; keep the record only when
                # the injected item is whole again and can be retried safely.
                try:
                    if backpack.Add(record['new_item']):
                        if slot is not None and slots is not None:
                            slots[slot] = new_guid
                        _V109_COMBAT_VISUALS[key] = record
                except Exception:
                    pass
                if refresh:
                    _v109_melee_visual_refresh(player)
                return False
        if slot is not None and slots is not None:
            slots[slot] = old_guid if old_item is not None else ''
        if refresh:
            _v109_melee_visual_refresh(player)
        _v109_log('combat_restore', '%s removed=%s' % (reason, removed))
        return True
    except Exception as exc:
        _v109_log('combat_restore_error', str(exc)[:160])
        return False

def _v109_combat_restore_kind(kind, reason='off'):
    for key, record in list(_V109_COMBAT_VISUALS.items()):
        if record.get('kind') == kind:
            _v109_combat_restore(key, reason)

def _v109_combat_prune(current_player=None):
    """Drop dead match scopes and bound retained authentic baselines."""
    for key, record in list(_V109_COMBAT_VISUALS.items()):
        try:
            owner = record['player_ref']()
        except Exception:
            owner = None
        if owner is None or (current_player is not None and owner is not current_player):
            _V109_COMBAT_VISUALS.pop(key, None)
    while len(_V109_COMBAT_VISUALS) >= _V109_COMBAT_VISUAL_LIMIT:
        oldest = next(iter(_V109_COMBAT_VISUALS), None)
        if oldest is None:
            break
        _v109_combat_restore(oldest, 'combat-cap')

def _v109_combat_active(player, backpack, kind, slot, item_id):
    key = _v109_combat_key(player, backpack, kind, slot)
    record = _V109_COMBAT_VISUALS.get(key)
    if not record or record.get('item_id') != item_id:
        return None
    try:
        new_item = record['new_item']
        if _v109_melee_visual_get(backpack, record['new_guid']) is not new_item:
            return None
        if slot is not None and getattr(backpack, 'slots', {}).get(slot) != record['new_guid']:
            return None
        return record
    except Exception:
        return None

def _v109_combat_swap(player, kind, slot, gun_id, old_item, new_item, item_id):
    """Atomically replace one tracked item; rollback construction/slot errors."""
    backpack = getattr(player, 'backpack', None)
    if backpack is None or new_item is None:
        return False
    _v109_combat_prune(player)
    old_guid = getattr(old_item, 'guid', '') if old_item is not None else ''
    new_guid = getattr(new_item, 'guid', '')
    key = _v109_combat_key(player, backpack, kind, slot)
    removed = False
    added = False
    try:
        if old_item is not None and _v109_melee_visual_get(backpack, old_guid) is not old_item:
            return False
        if _v109_melee_visual_get(backpack, new_guid) is not None:
            return False
        slots = getattr(backpack, 'slots', None)
        if slot is not None and slots is not None:
            if slots.get(slot) not in (old_guid, '', None):
                return False
        if old_item is not None:
            removed = _v109_melee_visual_remove(backpack, old_guid)
            if not removed:
                return False
        if not backpack.Add(new_item):
            raise RuntimeError('native backpack refused combat replacement')
        added = True
        if _v109_melee_visual_get(backpack, new_guid) is not new_item:
            raise RuntimeError('combat replacement GUID readback mismatch')
        if slot is not None and slots is not None:
            slots[slot] = new_guid
        _V109_COMBAT_VISUALS[key] = {
            'kind': kind, 'gun_id': gun_id, 'slot': slot,
            'old_guid': old_guid, 'new_guid': new_guid,
            'old_item': old_item, 'new_item': new_item,
            'item_id': item_id,
            'player_ref': weakref.ref(player),
            'backpack_ref': weakref.ref(backpack),
        }
        _v109_melee_visual_refresh(player)
        _v109_log('combat_swap', '%s item=%s slot=%s' % (kind, item_id, slot))
        return True
    except Exception as exc:
        _v109_log('combat_swap_rollback', str(exc)[:160])
        _V109_COMBAT_VISUALS.pop(key, None)
        try:
            if added:
                _v109_melee_visual_remove(backpack, new_guid)
            if removed and old_item is not None and _v109_melee_visual_get(backpack, old_guid) is None:
                backpack.Add(old_item)
            if slot is not None and getattr(backpack, 'slots', None) is not None:
                backpack.slots[slot] = old_guid if old_item is not None else ''
            _v109_melee_visual_refresh(player)
        except Exception:
            pass
        return False

def _v109_combat_baseline_fields(target, baseline, changes):
    for field in ('skin_item_id', 'guise_item_id', 'skin_random', 'guise_random'):
        try:
            if baseline is not None and hasattr(baseline, field):
                changes[field] = getattr(baseline, field)
            elif hasattr(target, field):
                changes[field] = getattr(target, field)
        except Exception:
            continue

def _v109_item_record(item_id):
    """Return only a live, enabled, injected native item record."""
    try:
        item_id = _v109_int(item_id, 0)
        record = _v109_injected_record(item_id) if item_id else None
        return record if record and record[0] == item_id else None
    except Exception:
        return None

def _v109_playpal_combat_item_id(record, item_id):
    if not record:
        return 0
    try:
        skin_mod = __import__('gclient.data.gun_skin_template_data',
                              fromlist=['data'])
        native_item = record[2]
        lobby_row = getattr(native_item, 'item_proto', None) or _v109_row(item_id)
        guise_id = _v109_melee_template(native_item, lobby_row, 'guise', item_id)
        skin_id = _v109_melee_template(native_item, lobby_row, 'skin', item_id)
        template = guise_id or skin_id
        row = skin_mod.data.get(template) or {}
        combat_id = _v109_int(_v109_field(row, 'panpan_combat_item', 0), 0)
        if not combat_id:
            return 0
        data_mod = __import__('gclient.data.combat_item_data', fromlist=['data'])
        combat_row = data_mod.data.get(combat_id) or {}
        equip_id = _v109_field(combat_row, 'equip_id', combat_id) or combat_id
        weapon_util = __import__('gshare.weapon_util', fromlist=['IsPanpan'])
        return combat_id if weapon_util.IsPanpan(equip_id) else 0
    except Exception:
        return 0

def _v109_playpal_combat_apply(item_id):
    root, player = _v109_melee_visual_player()
    if player is None:
        return False
    backpack = getattr(player, 'backpack', None)
    record = _v109_item_record(item_id)
    if backpack is None or not record or record[1] != 'playpal':
        return False
    native_item = record[2]
    lobby_row = getattr(native_item, 'item_proto', None) or _v109_row(item_id)
    if _v109_subtype_name(_v109_field(lobby_row, 'sub_type', 0)) != 'PanPan':
        return False
    try:
        existing_record = None
        current = None
        for rec in _V109_COMBAT_VISUALS.values():
            if rec.get('kind') == 'playpal':
                existing_record = rec
                break
        if existing_record:
            candidate = _v109_melee_visual_get(backpack, existing_record['new_guid'])
            if candidate is existing_record.get('new_item'):
                current = candidate
        panpans = [item for item in _v109_combat_values(backpack)
                   if bool(getattr(item, 'is_panpan', False))]
        if current is None:
            if len(panpans) == 1:
                current = panpans[0]
            elif existing_record and existing_record.get('old_item') in panpans:
                current = existing_record.get('old_item')
            elif len(panpans) > 1:
                return False
        slot = (_v109_combat_slot(backpack, getattr(current, 'guid', ''))
                if current is not None else None)
        active = _v109_combat_active(player, backpack, 'playpal', slot, item_id)
        if active:
            return True
        baseline = current
        if existing_record and current is existing_record.get('new_item'):
            baseline = existing_record.get('old_item')
        changes = {}
        _v109_combat_baseline_fields(current, baseline, changes)
        skin_id = _v109_melee_template(native_item, lobby_row, 'skin', item_id)
        guise_id = _v109_melee_template(native_item, lobby_row, 'guise', item_id)
        if not skin_id and not guise_id:
            return False
        changes['skin_item_id'] = item_id if skin_id else 0
        changes['guise_item_id'] = item_id if guise_id else 0
        new_guid = getattr(native_item, 'guid', None)
        if not new_guid:
            return False
        try:
            avatar = getattr(root, 'avatar', None)
            manager = getattr(avatar, 'panpan_mgr', None)
            if manager is None:
                avatar = getattr(player, 'avatar', None)
                manager = getattr(avatar, 'panpan_mgr', None)
            info = manager.GetPanpanEnsure(new_guid)
            for field in ('color_attr', 'position_attr', 'dyn_effect_attr',
                          'sp_effect_attr', 'panpan_lv'):
                value = getattr(info, field, None)
                if value is not None:
                    changes[field] = value
        except Exception:
            pass
        if not _v109_melee_visual_dlc_ready(root, item_id, guise_id):
            return False
        combat_id = _v109_playpal_combat_item_id(record, item_id)
        if not combat_id:
            return False
        candidate = _v109_combat_clone(current, new_guid, changes, combat_id)
        if (candidate is None
                or _v109_int(getattr(candidate, 'item_id', 0), 0) != combat_id
                or not bool(getattr(candidate, 'is_panpan', False))):
            return False
        if _v109_int(getattr(candidate, 'skin_template_id', 0), 0) != skin_id:
            return False
        if _v109_int(getattr(candidate, 'guise_template_id', 0), 0) != guise_id:
            return False
        if guise_id and _v109_int(getattr(
                candidate, 'display_guise_item_id', 0), 0) != item_id:
            return False
        if existing_record:
            old_key = _v109_combat_key(player, backpack, 'playpal',
                                       existing_record.get('slot'))
            _v109_combat_restore(old_key, 'playpal_switch', refresh=False)
        old_item = baseline
        if old_item is not None and _v109_melee_visual_get(
                backpack, getattr(old_item, 'guid', '')) is not old_item:
            if current is not None and _v109_melee_visual_get(
                    backpack, getattr(current, 'guid', '')) is current:
                old_item = current
            else:
                return False
        return _v109_combat_swap(player, 'playpal', slot, 0, old_item,
                                 candidate, item_id)
    except Exception as exc:
        _v109_log('playpal_combat_error', str(exc)[:160])
        return False

def _v109_playpal_combat_tick():
    now = time.time()
    if now - _V109_PLAYPAL_COMBAT_TICK[0] < 0.5:
        return None
    _V109_PLAYPAL_COMBAT_TICK[0] = now
    if not _v109_category_enabled('playpal'):
        _v109_combat_restore_kind('playpal', 'playpal_off')
        return None
    item_id = (_v109_int(_V109_PANPAN_SAVED.get('item_id'), 0)
               or _v109_config_pick('iNativePlayPal'))
    if not item_id:
        _v109_combat_restore_kind('playpal', 'playpal_unselected')
        return None
    return _v109_playpal_combat_apply(item_id)

def _v109_emote_reader_factory(previous):
    """Reference-style saved-pick readback, restricted to injected emotes."""
    def wrapper(self, *args, **kwargs):
        current = previous(self, *args, **kwargs)
        try:
            if not _v109_category_enabled('emote'):
                return current
            hero_id = _v109_int(
                args[0] if args else kwargs.get('hero_id'), 0)
            slot = _v109_int(
                args[1] if len(args) > 1 else kwargs.get('slot'), -1)
            pick = (hero_id, slot)
            item_id = _v109_int(_V109_EMOTE_SAVED.get(pick), 0)
            if not item_id:
                return current
            current_id = _v109_int(current, 0)
            if current_id == item_id:
                return current
            if current_id:
                # A later native/genuine equip always wins over our memory.
                _V109_EMOTE_SAVED.pop(pick, None)
                _v109_persist_pick('E', hero_id, slot, 0)
                return current
            record = _v109_injected_record(item_id)
            if not record or record[0] != item_id or record[1] != 'emote':
                _V109_EMOTE_SAVED.pop(pick, None)
                _v109_persist_pick('E', hero_id, slot, 0)
                return current
            return item_id
        except Exception:
            return current
    return wrapper

def _v109_remember_melee_receiver(owner, warehouse=None):
    """Capture the loaded native ApplyMelee owner without a gc/object scan."""
    try:
        if owner is None or not callable(getattr(owner, 'ApplyMelee', None)):
            return None
        if warehouse is None:
            warehouse = getattr(owner, 'warehouse', None)
        if warehouse is None:
            helper = globals().get('_v109_method_warehouse')
            warehouse = helper(owner) if callable(helper) else None
        reference = weakref.ref(owner)
        warehouse_ref = weakref.ref(warehouse) if warehouse is not None else None
        _V109_MELEE_RECEIVER.update(
            {'ref': reference, 'warehouse': warehouse_ref})
        return owner
    except Exception:
        return None

def _v109_cached_melee_receiver(owner):
    """Return only a live member captured for this avatar's warehouse."""
    try:
        reference = _V109_MELEE_RECEIVER.get('ref')
        candidate = reference() if callable(reference) else None
        if candidate is None or candidate is owner:
            return None
        if not callable(getattr(candidate, 'ApplyMelee', None)):
            return None
        expected = getattr(owner, 'warehouse', None)
        if expected is None:
            _avatar, expected = _v109_native_avatar()
        warehouse_ref = _V109_MELEE_RECEIVER.get('warehouse')
        captured = warehouse_ref() if callable(warehouse_ref) else None
        if expected is not None and captured is not expected:
            return None
        return candidate
    except Exception:
        return None

def _v109_melee_observations(owner, receiver=None):
    """Snapshot only the RPC owner, real receiver and current native avatar."""
    objects = []
    try:
        avatar, _warehouse = _v109_native_avatar()
    except Exception:
        avatar = None
    for value in (owner, receiver, avatar):
        if value is None or any(value is old for old in objects):
            continue
        objects.append(value)
    result = []
    for value in objects:
        try:
            old_melee = getattr(value, 'arm_melee', _V109_MISSING)
            old_random = getattr(value, 'arm_melee_random', _V109_MISSING)
            if old_melee is _V109_MISSING and old_random is _V109_MISSING:
                continue
            result.append((value, old_melee, old_random))
        except Exception:
            continue
    return result

def _v109_melee_guid_present(owner, guid):
    try:
        cached = _v109_cached_melee_receiver(owner)
        for value, _old, _random in _v109_melee_observations(owner, cached):
            if getattr(value, 'arm_melee', _V109_MISSING) == guid:
                return True
    except Exception:
        pass
    return False

def _v109_melee_clear_local(owner):
    """Retire only the currently injected melee before a genuine empty RPC.

    ApplyMelee('', random) must still reach the official server.  The local
    GUID written by our RPC-only completion, however, is not server-owned and
    needs its own exact baseline restoration.  Later genuine equipment wins;
    no old baseline is restored when the current GUID is no longer ours.
    """
    try:
        receiver = _v109_cached_melee_receiver(owner)
        observations = _v109_melee_observations(owner, receiver)
        active = []
        item_ids = []
        for target, _old, _old_random in observations:
            guid = getattr(target, 'arm_melee', None)
            record = _v109_injected_record(guid)
            if not record or record[1] != 'melee':
                continue
            active.append((target, guid))
            if record[0] not in item_ids:
                item_ids.append(record[0])
        if not active:
            return False
        restored = 0
        for item_id in item_ids:
            restored += _v109_restore_item(_v109_state, item_id)
        remaining = [guid for target, guid in active
                     if getattr(target, 'arm_melee', None) == guid]
        _v109_log(('melee-local-clear', tuple(item_ids), restored,
                   bool(remaining)),
                  'native melee local empty/random cleanup items=%r '
                  'restored=%d remaining=%s'
                  % (item_ids, restored, bool(remaining)), 1)
        return bool(restored) and not remaining
    except Exception as exc:
        _v109_log(('melee-local-clear-error', repr(exc)),
                  'native melee local empty/random cleanup error=%r'
                  % (exc,), 1)
        return False

def _v109_striker_pending_pop(owner, owned_item_id):
    key = (id(owner), _v109_int(owned_item_id, 0))
    pending = _V109_STRIKER_PENDING.pop(key, None)
    if not pending:
        return None
    reference, selected, created = pending
    try:
        if reference() is not owner or time.time() - created > 2.0:
            return None
    except Exception:
        return None
    return _v109_int(selected, 0)

def _v109_striker_pending_put(owner, owned_item_id, selected_item_id):
    owned_item_id = _v109_int(owned_item_id, 0)
    selected_item_id = _v109_int(selected_item_id, 0)
    if not owned_item_id or not selected_item_id:
        return False
    try:
        reference = weakref.ref(owner)
    except Exception:
        return False
    key = (id(owner), owned_item_id)
    if len(_V109_STRIKER_PENDING) >= 32:
        _V109_STRIKER_PENDING.pop(next(iter(_V109_STRIKER_PENDING)))
    _V109_STRIKER_PENDING[key] = (reference, selected_item_id, time.time())
    return True

def _v109_striker_subtype(item_id):
    row = _v109_row(item_id)
    value = _v109_int(_v109_field(row, 'sub_type', 0), 0)
    name = _v109_subtype_name(value)
    # Official ItemSubType.Suit is 300. The dynamic enum remains preferred;
    # this recovered numeric fallback also covers a late enum load only for a
    # row independently classified as a Striker by its hero_skin_id.
    if (name is None and value == 300
            and _v109_field(row, 'hero_skin_id', None) is not None):
        name = 'Suit'
    return name, value

def _v109_striker_is_suit(item_id):
    return _v109_striker_subtype(item_id)[0] == 'Suit'

def _v109_striker_current_hero(owner):
    try:
        helper = globals().get('_hero_id_deep')
        if callable(helper):
            value = _v109_int(helper(owner), 0)
            if value:
                return value
    except Exception:
        pass
    for name in ('GetHeroId', 'GetCurHeroId'):
        try:
            getter = getattr(owner, name, None)
            value = _v109_int(getter() if callable(getter) else 0, 0)
            if value:
                return value
        except Exception:
            continue
    for name in ('hero_id', 'real_hero_id', 'cur_hero_id', 'arm_hero_id'):
        try:
            value = _v109_int(getattr(owner, name, 0), 0)
            if value:
                return value
        except Exception:
            continue
    return 0

def _v109_striker_compact(operations):
    # Multiple selected skins may update one hero's current-action scalar.
    # Keep the last official list value while retaining one genuine baseline.
    compact = {}
    for kind, key, value in operations:
        compact[(kind, key)] = (kind, key, value)
    return list(compact.values())

def _v109_striker_verify(item_id, owner, operations, rpc):
    observed = []
    matched = True
    for kind, key, expected in operations:
        ok, actual = _v109_path_get(owner, kind, key)
        observed.append(actual)
        matched = matched and ok and actual == expected
    if matched:
        _v109_log(('striker-equip-readback', rpc, item_id),
                  'Striker native RPC=%s item=%d readback=%r'
                  % (rpc, item_id, observed), 2)
        return True
    _v109_restore_item(_v109_state, item_id)
    _v109_log(('striker-equip-mismatch', rpc, item_id),
              'Striker native RPC=%s item=%d readback=%r mismatch; baseline restored'
              % (rpc, item_id, observed), 2)
    return False

def _v109_striker_delete(item_id, owner, kind, key, rpc):
    ok, old = _v109_path_get(owner, kind, key)
    if not ok:
        return False
    if old is _V109_MISSING:
        return True
    record = _v109_remember_equip(
        _v109_state, item_id, owner, kind, key, old, _V109_DELETE)
    if not _v109_path_delete(owner, kind, key):
        _v109_restore_record(record)
        return False
    ok, current = _v109_path_get(owner, kind, key)
    if ok and current is _V109_MISSING:
        return True
    _v109_restore_record(record)
    _v109_log(('striker-delete-mismatch', rpc, item_id),
              'Striker delete RPC=%s item=%d readback failed' % (rpc, item_id), 2)
    return False

def _v109_striker_low_level(owner, params, persist=True):
    """Return True when this call contains local content and is terminal."""
    if len(params) != 2:
        return any(_v109_injected_record(value) is not None
                   for value in params)
    owned = _v109_int(params[0], 0)
    selected = _v109_int(params[1], 0)
    owned_rec = _v109_injected_record(params[0])
    selected_rec = _v109_injected_record(params[1]) if selected else None
    if owned_rec is None and selected_rec is None:
        _v109_striker_pending_pop(owner, owned)
        if persist and owned > 0:
            hero_id = _v109_int(_v109_field(
                _v109_row(owned), 'hero_id', 0), 0)
            if hero_id:
                _v109_cosmetic_remember_pick(
                    'ArmLowLevelSkin', hero_id, 0)
        return False
    if owned <= 0 or selected < 0:
        _v109_log(('striker-low-level-invalid', owned, selected),
                  'Striker low-level invalid owned=%d selected=%d; withheld'
                  % (owned, selected), 2)
        return True
    if not _v109_striker_is_suit(owned) or (
            selected and not _v109_striker_is_suit(selected)):
        _v109_log(('striker-low-level-row', owned, selected),
                  'Striker low-level rejected non-suit owned=%d selected=%d'
                  % (owned, selected), 2)
        return True
    baseline_item = (owned_rec[0] if owned_rec is not None
                     else selected_rec[0])
    if selected:
        # Official callers pass (owned, selected appearance), then equip owned.
        # Both hall and combat models index this map by the equipped owned ID.
        operations = [('map', ('arm_low_level_skin', owned), selected)]
        success = _v109_apply_equip(baseline_item, owner, operations)
        success = success and _v109_striker_verify(
            baseline_item, owner, operations, 'ArmLowLevelSkin')
        pending_selected = selected
    else:
        success = _v109_striker_delete(
            baseline_item, owner, 'map', ('arm_low_level_skin', owned),
            'ArmLowLevelSkin')
        pending_selected = owned
    if success:
        if selected:
            _v109_striker_pending_put(owner, owned, pending_selected)
        else:
            # Official setting toggles use zero as a standalone reset, with no
            # following ArmHeroSkin call. Do not leave a stale two-call pending.
            _v109_striker_pending_pop(owner, owned)
        if persist:
            hero_id = _v109_int(_v109_field(
                _v109_row(owned), 'hero_id', 0), 0)
            if hero_id:
                _v109_cosmetic_remember_pick(
                    'ArmLowLevelSkin', hero_id, selected)
        _v109_log(('striker-low-level', owned, selected),
                  'Striker low-level owned=%d selected=%d map/delete readback OK'
                  % (owned, selected), 2)
    return True

def _v109_striker_level_info(item_id):
    """Return the official (base item, level) mapping when one exists."""
    try:
        cdata = sys.modules.get('gclient.util.cdata_util')
        resolver = getattr(cdata, 'ItemId2BaseLevelItem', None)
        mapping = resolver() if callable(resolver) else None
        info = mapping.get(item_id) if callable(getattr(mapping, 'get', None)) else None
        if not isinstance(info, (tuple, list)) or len(info) != 2:
            return None
        base = _v109_int(info[0], 0)
        level = _v109_int(info[1], -1)
        return (base, level) if base > 0 and level >= 0 else None
    except Exception:
        return None

def _v109_striker_evolution_family(item_id):
    """Return the official bounded ``(level, item)`` family for one suit.

    This is the same lobby_item_upgrade_data table consumed by
    IHallItems.GetUpgradeItemInfo.  The cdata family helper is only a fallback
    for a delayed table load; no numeric ID or maximum-level guess is made.
    """
    info = _v109_striker_level_info(item_id)
    if not info:
        return ()
    base, _selected_level = info
    row = _v109_row(item_id)
    expected_hero = _v109_int(_v109_field(row, 'hero_id', 0), 0)
    candidates = []
    try:
        module = sys.modules.get('gclient.data.lobby_item_upgrade_data')
        table = getattr(module, 'data', None) if module is not None else None
        proto = table.get(base) if callable(getattr(table, 'get', None)) else None
        if proto is None and callable(getattr(table, 'get', None)):
            proto = table.get(str(base))
        items = getattr(proto, 'items', None)
        if callable(items):
            for level, sub_proto in list(items())[:64]:
                candidate = _v109_int(
                    _v109_field(sub_proto, 'item_id', 0), 0)
                candidates.append((_v109_int(level, -1), candidate))
    except Exception:
        candidates = []
    if not candidates:
        try:
            cdata = sys.modules.get('gclient.util.cdata_util')
            resolver = getattr(cdata, 'BaseItemId2AllLevelItems', None)
            values = resolver(base) if callable(resolver) else ()
            for candidate in list(values or ())[:64]:
                candidate = _v109_int(candidate, 0)
                candidate_info = _v109_striker_level_info(candidate)
                if candidate_info:
                    candidates.append((candidate_info[1], candidate))
        except Exception:
            return ()
    if not candidates or len(candidates) > 32:
        _v109_log(('striker-evolution-family-bound', base, len(candidates)),
                  'Striker evolution family base=%d entries=%d exceeds safe bounds'
                  % (base, len(candidates)), 1)
        return ()
    family = []
    seen = set()
    for level, candidate in candidates:
        candidate_info = _v109_striker_level_info(candidate)
        candidate_row = _v109_row(candidate)
        candidate_hero = _v109_int(
            _v109_field(candidate_row, 'hero_id', 0), 0)
        if (level < 0 or not candidate or candidate in seen
                or not candidate_info or candidate_info[0] != base
                or candidate_row is None or not _v109_striker_is_suit(candidate)
                or (expected_hero and candidate_hero
                    and candidate_hero != expected_hero)):
            _v109_log(('striker-evolution-family-invalid', base, candidate),
                      'Striker evolution family rejected base=%d candidate=%d'
                      % (base, candidate), 1)
            return ()
        seen.add(candidate)
        family.append((level, candidate))
    if item_id not in seen:
        return ()
    family.sort()
    return tuple(family)

def _v109_striker_prepare_evolution(owner, item_id):
    """Make the authentic family visible before the official max-level query.

    Vault list injection is deliberately batched.  Without this focused step,
    clicking an already-visible base card can let the official UI query a
    partially injected family and legitimately choose a lower level.
    """
    family = _v109_striker_evolution_family(item_id)
    if not family:
        return ()
    level_info = _v109_striker_level_info(item_id)
    base = level_info[0] if level_info else family[0][1]
    try:
        warehouse = getattr(owner, 'warehouse', None)
        if warehouse is None:
            _native, warehouse = _v109_native_avatar()
        if warehouse is None:
            return ()
        state = _v109_get_state(warehouse)
        genuine_check = getattr(warehouse, '_HasItemById', None)
        ready = True
        for _level, candidate in family:
            if _v109_injected_record(candidate) is not None:
                continue
            genuine = False
            if callable(genuine_check):
                try:
                    genuine = bool(genuine_check(candidate, True))
                except Exception:
                    genuine = False
            if genuine:
                continue
            inserted = _v109_insert(warehouse, state, candidate, 'striker')
            if not inserted and _v109_injected_record(candidate) is None:
                ready = False
        _v109_log(('striker-evolution-family', base,
                   tuple(item for _level, item in family), ready),
                  'Striker evolution family base=%d items=%r synchronously_ready=%s'
                  % (base, tuple(item for _level, item in family), ready), 2)
        return family if ready else ()
    except Exception as exc:
        _v109_log(('striker-evolution-family-error', item_id, repr(exc)),
                  'Striker evolution family preparation item=%d error=%r'
                  % (item_id, exc), 1)
        return ()

def _v109_striker_evolution_item(owner, item_id):
    """Resolve the highest available level after authentic family preparation."""
    item_id = _v109_int(item_id, 0)
    info = _v109_striker_level_info(item_id)
    if not info:
        return item_id
    family = _v109_striker_prepare_evolution(owner, item_id)
    try:
        warehouse = getattr(owner, 'warehouse', None)
        resolver = getattr(warehouse, 'GetUpgradeItemInfo', None)
        if not callable(resolver):
            return item_id
        base, selected_level = info
        owned_level, owned_item_id = resolver(
            base, include_experience_item=True)
        owned_level = _v109_int(owned_level, -1)
        owned_item_id = _v109_int(owned_item_id, 0)
        if owned_item_id and owned_level >= selected_level:
            if family:
                maximum_level, maximum_item = family[-1]
                _v109_log(('striker-max-level', base, selected_level,
                           owned_level, owned_item_id),
                          'Striker maximum query base=%d requested_level=%d '
                          'resolved_level=%d item=%d official_maximum=%r'
                          % (base, selected_level, owned_level, owned_item_id,
                             (maximum_level, maximum_item)), 2)
            return owned_item_id
    except Exception:
        pass
    return item_id

def _v109_striker_hero_skin(owner, params, persist=True, retry=False):
    """Complete ordinary equips at max level; preserve explicit appearance choices."""
    if len(params) != 2:
        return any(_v109_injected_record(value) is not None
                   for value in params)
    hero_id = _v109_int(params[0], 0)
    owned = _v109_int(params[1], 0)
    owned_rec = _v109_injected_record(params[1])
    pending = _v109_striker_pending_pop(owner, owned)
    if owned_rec is None and pending is None:
        if persist and hero_id > 0:
            _v109_cosmetic_remember_pick('ArmHeroSkin', hero_id, 0)
            _v109_cosmetic_remember_pick('ArmLowLevelSkin', hero_id, 0)
        return False
    # An explicit ArmLowLevelSkin sequence equips owned and maps owned to the
    # requested appearance. Ordinary direct equips instead use the authentic
    # highest available evolution; they must not inherit a stale lower override.
    selected = owned if pending is not None else _v109_striker_evolution_item(
        owner, owned)
    appearance = pending if pending is not None else selected
    # An official low-level call can carry either the automatic maximum or an
    # explicit lower/twin appearance.  Only the former activates max features.
    maximum = (selected if pending is None
               else _v109_striker_evolution_item(owner, owned))
    kind, sub_type = _v109_striker_subtype(owned)
    selected_kind, selected_sub_type = _v109_striker_subtype(selected)
    appearance_kind, _appearance_sub_type = _v109_striker_subtype(appearance)
    valid = hero_id > 0 and owned > 0 and selected > 0 and appearance > 0
    if pending is not None:
        valid = valid and kind == 'Suit' and appearance_kind == 'Suit'
    if kind == 'Suit':
        valid = valid and selected_kind == 'Suit'
    else:
        valid = valid and pending is None and kind in (
            'Head', 'Body', 'Hair', 'Mask', 'Mustache', 'Watch')
        selected = appearance = owned
        selected_sub_type = sub_type
    for item_id in (owned, selected, appearance):
        row_hero = _v109_int(_v109_field(_v109_row(item_id), 'hero_id', 0), 0)
        if row_hero and row_hero != hero_id:
            valid = False
    if not valid:
        _v109_log(('striker-skin-invalid', hero_id, owned, selected, appearance),
                  'Striker skin invalid hero=%d owned=%d equipped=%d appearance=%d kind=%r; withheld'
                  % (hero_id, owned, selected, appearance, kind), 2)
        return True
    pending_rec = _v109_injected_record(pending) if pending is not None else None
    baseline_item = (owned_rec[0] if owned_rec is not None
                     else pending_rec[0] if pending_rec is not None
                     else _v109_int(selected, 0))
    operations = []
    if kind == 'Suit':
        operations.append(('hero_info', ('hero_infos', hero_id, 'skin_item_id'), selected))
        if pending is not None:
            operations.append(('map', ('arm_low_level_skin', owned), pending))
        else:
            ok, lower = _v109_path_get(
                owner, 'map', ('arm_low_level_skin', selected))
            if ok and lower:
                operations.append(('map', ('arm_low_level_skin', selected), 0))
    operations.append(('map', ('arm_clothes', selected_sub_type), selected))
    operations = _v109_striker_compact(operations)
    if _v109_apply_equip(baseline_item, owner, operations):
        verified = _v109_striker_verify(
            baseline_item, owner, operations, 'ArmHeroSkin')
        if verified:
            # v10.12.3 FIX R1: bounded, data-only completion of the ACTUALLY
            # equipped EVO appearance (also a non-maximum level) before the
            # native equipment UI reads the mirrored family row.  Fail-open,
            # no hard-coded appearance ID, no button, no entitlement write.
            try:
                formfix = globals().get('_fixr1_striker_form_data')
                if callable(formfix):
                    formfix(owner, hero_id, selected, appearance)
            except Exception:
                pass
            # v2.100 port: every verified striker equip rebuilds the FPS
            # hands through the arm-clothes dispatch.  Lobby equips no-op on
            # the scene gate; the ZLSKIN doll path owns the lobby.
            try:
                fpsrefresh = globals().get('_v2100_fps_refresh')
                if callable(fpsrefresh):
                    fpsrefresh(owner, hero_id, selected)
            except Exception:
                pass
            if persist and kind == 'Suit':
                _v109_cosmetic_remember_pick(
                    'ArmHeroSkin', hero_id, selected)
                _v109_cosmetic_remember_pick(
                    'ArmLowLevelSkin', hero_id,
                    appearance if appearance != selected else 0)
            if appearance == maximum:
                _v109_striker_enable_max_features(
                    owner, hero_id, selected, appearance, persist=persist)
            # ArmHeroSkin can complete after the native hero broadcast.  Queue
            # a fresh official body+hands reload for this still-current hero.
            _v109_striker_request_combat_refresh(owner, hero_id)
        if selected != owned:
            _v109_log(('striker-evolution-equip', hero_id, owned, selected),
                      'Striker native evolution hero=%d requested=%d equipped=%d '
                      'using official highest-owned level'
                      % (hero_id, owned, selected), 2)
    else:
        _v109_log(('striker-skin-apply', hero_id, owned),
                  'Striker skin hero=%d owned=%d native fields unavailable in '
                  'this native state; transaction rolled back, nothing written'
                  % (hero_id, owned), 2)
        if not retry:
            # Not a rejection: the official hero detail channel may simply not
            # exist yet (startup restore races the native row creation).
            _v109_striker_retry(owner, hero_id, owned, pending, persist)
    return True

_V109_STRIKER_PENDING = {}

def _v109_striker_retry(owner, hero_id, owned, pending, persist, delay=None):
    """Re-run a striker equip after the official hero detail data arrives.

    Device evidence (levi_debug-8.txt line 1025, r4 build): the startup
    restore applied saved picks in the same batch that created their native
    rows, and the write was refused with "native fields unavailable; withheld"
    before `native list=detail:623 complete` had run.  `_v109_path_get` cannot
    read a `hero_infos[hero_id]` entry that does not exist yet, so the whole
    transaction was abandoned even though the pick was perfectly valid and
    applied a few seconds later by the next event.

    The readback gate is correct and stays: nothing is written speculatively.
    We only stop throwing the request away.  A bounded, deduplicated retry is
    armed on the native timer and re-validates everything from scratch.
    """
    if hero_id <= 0:
        return False
    key = (hero_id, owned, pending)
    record = _V109_STRIKER_PENDING.get(key)
    attempts = int(record.get('attempts', 0)) if record else 0
    if attempts >= _V109_STRIKER_RETRY_LIMIT:
        _V109_STRIKER_PENDING.pop(key, None)
        _v109_log(('striker-retry-exhausted', hero_id, owned),
                  'Striker skin hero=%d owned=%d still unavailable after %d '
                  'native retries; withheld' % (hero_id, owned, attempts), 2)
        return False
    if record and record.get('timer'):
        return True
    try:
        timer = sys.modules.get('Timer')
        if timer is None:
            timer = __import__('Timer')
        add = getattr(timer, 'addTimer', None)
        if not callable(add):
            raise RuntimeError('Timer.addTimer unavailable')
    except Exception:
        # No native scheduler: leave it to the next native event/read.
        return False
    try:
        owner_ref = weakref.ref(owner)
    except Exception:
        owner_ref = lambda: owner
    entry = {'attempts': attempts + 1, 'timer': True}
    _V109_STRIKER_PENDING[key] = entry

    def _retry():
        try:
            entry['timer'] = False
            _V109_STRIKER_PENDING.pop(key, None)
            live = owner_ref()
            if live is None:
                return
            if not _v109_category_enabled('striker'):
                return
            _v109_striker_apply(live, hero_id, owned, pending=pending,
                                persist=persist, retry=True)
        except Exception as exc:
            _v109_log(('striker-retry-error', hero_id, repr(exc)),
                      'Striker retry hero=%d failed: %r' % (hero_id, exc), 2)

    try:
        add(_V109_STRIKER_RETRY_DELAY if delay is None else delay, _retry)
        _v109_log(('striker-defer', hero_id, owned, attempts + 1),
                  'Striker skin hero=%d owned=%d deferred for native hero '
                  'detail readiness (attempt %d/%d); nothing written'
                  % (hero_id, owned, attempts + 1,
                     _V109_STRIKER_RETRY_LIMIT), 2)
        return True
    except Exception:
        entry['timer'] = False
        _V109_STRIKER_PENDING.pop(key, None)
        return False

def _v109_striker_info_item(avatar, hero_id, field='skin_item_id'):
    """Read the official CHeroInfo item channel before its attr fallback."""
    try:
        info = getattr(avatar, 'hero_infos').get(hero_id)
        if info is None:
            return None
        try:
            value = info[field]
        except Exception:
            value = getattr(info, field)
        return _v109_int(value, 0)
    except Exception:
        return None

def _v109_striker_window_context(window):
    """Authenticate one explicit HeroSkinWindow.UseSkinImp selection."""
    try:
        if not _v109_category_enabled('striker'):
            return None
        getter = getattr(window, 'GetCurSelectNode', None)
        node = getter() if callable(getter) else None
        data = getattr(node, 'data', None)
        item_id = _v109_int(_v109_field(data, 'skin_item_id', 0), 0)
        record = _v109_injected_record(item_id)
        if (not record or record[1] != 'striker'
                or not _v109_striker_is_suit(item_id)):
            return None
        avatar, _warehouse = _v109_native_avatar()
        hero_id = _v109_int(getattr(window, 'hero_id', 0), 0) or _v109_int(
            _v109_field(_v109_row(item_id), 'hero_id', 0), 0)
        row_hero = _v109_int(_v109_field(_v109_row(item_id), 'hero_id', 0), 0)
        if (avatar is None or hero_id <= 0
                or (row_hero and row_hero != hero_id)):
            return None
        before = _v109_striker_info_item(avatar, hero_id)
        if before is None:
            return None
        expected = _v109_striker_evolution_item(avatar, item_id)
        return avatar, hero_id, item_id, expected, before
    except Exception:
        return None

def _v109_striker_refresh_ui(window, hero_id, old_item_id, new_item_id):
    """Use the native skin-event/UI refresh methods after local completion."""
    refreshed = False
    try:
        handler = getattr(window, 'OnArmHeroSkinItemId', None)
        if callable(handler):
            handler(hero_id, old_item_id, new_item_id)
            refreshed = True
    except Exception:
        pass
    if not refreshed:
        try:
            refresh = getattr(window, 'RefreshSpecifySkinNode', None)
            if callable(refresh):
                for item_id in (old_item_id, new_item_id):
                    refresh(hero_id, item_id)
                refreshed = True
        except Exception:
            pass
        try:
            refresh = getattr(window, 'RefreshPanelBuy', None)
            if callable(refresh):
                refresh()
                refreshed = True
        except Exception:
            pass
    try:
        refresh = getattr(window, 'RefreshEquipState', None)
        if callable(refresh):
            refresh(True)
            refreshed = True
    except Exception:
        pass
    return refreshed

def _v109_striker_model_state(model, sub_type):
    """Read the official suit -> actual body -> DLC -> model resolution."""
    slot = body = dlc_id = need_download = model_id = real_model_id = None
    try:
        clothes = getattr(model, 'arm_clothes', None)
        if callable(getattr(clothes, 'get', None)):
            slot = clothes.get(sub_type)
    except Exception:
        pass
    try:
        getter = getattr(model, 'GetCurBodyItem', None)
        if callable(getter):
            body = getter()
    except Exception:
        pass
    try:
        getter = getattr(model, '_GetClothesDownloadInfo', None)
        if callable(getter):
            _body, dlc_id, need_download = getter()
    except Exception:
        pass
    try:
        getter = getattr(model, 'GetModelUnitID', None)
        if callable(getter):
            model_id = getter()
    except Exception:
        pass
    try:
        real_model_id = getattr(model, 'real_model_id', None)
    except Exception:
        pass
    return slot, body, dlc_id, need_download, model_id, real_model_id

def _v109_striker_refresh_model(window, avatar, hero_id, item_id):
    """Run the official hall-model consumer and authentic DLC download path.

    A Wi-Fi-only UI request is insufficient on a cellular device. Queue the
    real item/DLC through the established downloader, then leave a bounded
    weak-reference pending entry. Only the official readiness gate can trigger
    the later model refresh; no model or DLC result is forced here.
    """
    refreshed = False
    requested = []
    download_results = []
    before = after = None
    pending_key = (id(avatar), hero_id, item_id)
    try:
        if not _v109_category_enabled('striker'):
            return False
        if _v109_striker_info_item(avatar, hero_id) != item_id:
            return False                 # a genuine/later selection wins
        _kind, sub_type = _v109_striker_subtype(item_id)
        ok, current = _v109_path_get(
            avatar, 'map', ('arm_clothes', sub_type))
        if not ok or current != item_id:
            return False
        try:
            helper = globals().get('_game_genv')
            root = helper() if callable(helper) else globals().get('genv')
        except Exception:
            root = globals().get('genv')
        manager = getattr(root, 'hall_model_mgr', None)
        model = getattr(manager, 'main_npc', None)
        handler = getattr(manager, 'OnAvatarArmClothesChanged', None)
        if model is None or not callable(handler):
            _v109_log(('striker-model-consumer-unavailable', hero_id, item_id),
                      'Striker native model consumer unavailable hero=%d item=%d'
                      % (hero_id, item_id), 2)
            return False
        before = _v109_striker_model_state(model, sub_type)
        handler(sub_type)                # official SetArmClothes + ShowModel
        refreshed = True
        after = _v109_striker_model_state(model, sub_type)
        if after[3]:
            download = globals().get('_v816_try_dlc_download')
            for selected in (item_id, after[1]):
                selected = _v109_int(selected, 0)
                if not selected or selected in requested:
                    continue
                requested.append(selected)
                dlc_ids = ([after[2]] if selected == _v109_int(after[1], 0)
                           and after[2] else [])
                try:
                    result = (download(selected, dlc_ids)
                              if callable(download) else ['unavailable'])
                except Exception as exc:
                    result = ['guarded', repr(exc)]
                download_results.append((selected, result))
            try:
                avatar_ref = weakref.ref(avatar)
            except Exception:
                avatar_ref = None
            if avatar_ref is not None:
                if (len(_V109_STRIKER_MODEL_PENDING) >= 8
                        and pending_key not in _V109_STRIKER_MODEL_PENDING):
                    oldest = next(iter(_V109_STRIKER_MODEL_PENDING))
                    _V109_STRIKER_MODEL_PENDING.pop(oldest, None)
                old_pending = _V109_STRIKER_MODEL_PENDING.get(pending_key)
                created = old_pending[4] if old_pending else time.time()
                _V109_STRIKER_MODEL_PENDING[pending_key] = (
                    avatar_ref, hero_id, item_id,
                    _v109_int(after[1], 0), created)
        else:
            _V109_STRIKER_MODEL_PENDING.pop(pending_key, None)
        actual_item = after[1] or item_id
        expected_model = _v109_field(
            _v109_row(actual_item), 'model_id', None)
        _v109_log(('striker-model-local-rpc-refresh', hero_id, item_id),
                  'Striker native model local-RPC refresh hero=%d item=%d '
                  'before(slot/body/dlc/need/model/real)=%r after=%r '
                  'expected_model=%r dlc_requested=%r dlc_result=%r '
                  'pending=%s refreshed=%s'
                  % (hero_id, item_id, before, after, expected_model,
                     requested, download_results,
                     pending_key in _V109_STRIKER_MODEL_PENDING, refreshed), 4)
    except Exception as exc:
        _v109_log(('striker-model-refresh-error', hero_id, item_id, repr(exc)),
                  'Striker native model refresh guarded error=%r' % (exc,), 2)
    return refreshed

def _v109_striker_model_tick():
    """Refresh only after the authentic gate clears for the same selection."""
    if not _V109_STRIKER_MODEL_PENDING:
        return False
    if not _v109_category_enabled('striker'):
        _V109_STRIKER_MODEL_PENDING.clear()
        return False
    now = time.time()
    refreshed = False
    for key, record in list(_V109_STRIKER_MODEL_PENDING.items())[:8]:
        avatar_ref, hero_id, item_id, pending_body, created = record
        if now - created > _V109_STRIKER_MODEL_PENDING_SECONDS:
            _V109_STRIKER_MODEL_PENDING.pop(key, None)
            _v109_log(('striker-model-dlc-timeout', hero_id, item_id),
                      'Striker native model DLC wait expired hero=%d item=%d; '
                      'authentic gate unchanged' % (hero_id, item_id), 1)
            continue
        avatar = avatar_ref()
        if avatar is None or _v109_striker_info_item(avatar, hero_id) != item_id:
            _V109_STRIKER_MODEL_PENDING.pop(key, None)
            continue
        _kind, sub_type = _v109_striker_subtype(item_id)
        ok, current = _v109_path_get(
            avatar, 'map', ('arm_clothes', sub_type))
        if not ok or current != item_id:
            _V109_STRIKER_MODEL_PENDING.pop(key, None)
            continue
        try:
            helper = globals().get('_game_genv')
            root = helper() if callable(helper) else globals().get('genv')
        except Exception:
            root = globals().get('genv')
        manager = getattr(root, 'hall_model_mgr', None)
        model = getattr(manager, 'main_npc', None)
        if model is None:
            continue
        before = _v109_striker_model_state(model, sub_type)
        if before[3] is not False:
            continue                     # missing or unknown readiness waits
        if not _v109_striker_refresh_model(None, avatar, hero_id, item_id):
            continue
        after = _v109_striker_model_state(model, sub_type)
        if after[3] is False:
            refreshed = True
            _v109_log(('striker-model-dlc-ready', hero_id, item_id),
                      'Striker native model DLC-ready refresh hero=%d item=%d '
                      'pending_body=%d before=%r after=%r'
                      % (hero_id, item_id, pending_body, before, after), 2)
    return refreshed

def _v109_striker_apply_window(window, context):
    """Refresh the authentic evolved equip after the original UI call runs.

    A changed answer other than the official evolution result is genuine-later
    state and wins. Only the selected row's expected local result, or unchanged
    state, may be completed/refreshed here.
    """
    avatar, hero_id, item_id, expected, before = context
    try:
        if not _v109_category_enabled('striker'):
            return False
        record = _v109_injected_record(item_id)
        if not record or record[1] != 'striker':
            return False
        getter = getattr(window, 'GetCurSelectNode', None)
        node = getter() if callable(getter) else None
        current_item = _v109_int(_v109_field(
            getattr(node, 'data', None), 'skin_item_id', 0), 0)
        if current_item != item_id:
            return False
        after = _v109_striker_info_item(avatar, hero_id)
        if after is None:
            return False
        if after == expected:
            if before == expected:
                return False
            # The original UI call can reach our local ArmHeroSkin handler.
            # Unlike a genuine server RPC, that path has no server response to
            # refresh the window. Refresh the actual evolved item, not merely
            # the clicked base row.
            _kind, sub_type = _v109_striker_subtype(expected)
            ok, clothes = _v109_path_get(
                avatar, 'map', ('arm_clothes', sub_type))
            if not ok or clothes != expected:
                return False
            refreshed = _v109_striker_refresh_ui(
                window, hero_id, before, expected)
            _v109_striker_refresh_model(window, avatar, hero_id, expected)
            _v109_log(('striker-ui-local-rpc-refresh', hero_id, item_id, expected),
                      'Striker native UI local-RPC refresh hero=%d requested=%d '
                      'equipped=%d old=%d refreshed=%s'
                      % (hero_id, item_id, expected, before, refreshed), 4)
            return True
        if after != before:
            _v109_log(('striker-ui-genuine-later', hero_id, before, after),
                      'Striker native UI genuine-later hero=%d before=%d after=%d; local fallback skipped'
                      % (hero_id, before, after), 2)
            return False
        # This fallback is an explicit direct suit selection, not a pending
        # low-level sequence. Do not let stale pending state substitute a row.
        _v109_striker_pending_pop(avatar, item_id)
        _v109_striker_hero_skin(avatar, (hero_id, item_id))
        current = _v109_striker_info_item(avatar, hero_id)
        _kind, sub_type = _v109_striker_subtype(expected)
        ok, clothes = _v109_path_get(
            avatar, 'map', ('arm_clothes', sub_type))
        if current != expected or not ok or clothes != expected:
            _v109_restore_item(_v109_state, item_id)
            _v109_log(('striker-ui-readback-failed', hero_id, item_id, expected),
                      'Striker native UI hero=%d requested=%d expected=%d '
                      'official readback failed; baseline restored'
                      % (hero_id, item_id, expected), 2)
            return False
        refreshed = _v109_striker_refresh_ui(
            window, hero_id, before, expected)
        _v109_striker_refresh_model(window, avatar, hero_id, expected)
        _v109_log(('striker-ui-equip', hero_id, item_id, expected),
                  'Striker native UI equip hero=%d requested=%d equipped=%d '
                  'old=%d readback=OK refreshed=%s'
                  % (hero_id, item_id, expected, before, refreshed), 4)
        return True
    except Exception as exc:
        _v109_log(('striker-ui-equip-error', repr(exc)),
                  'Striker native UI equip guarded error=%r' % (exc,), 2)
        return False

def _v109_striker_skin_ui_factory(previous):
    def wrapper(self, *args, **kwargs):
        try:
            context = _v109_striker_window_context(self)
        except Exception:
            context = None
        result = previous(self, *args, **kwargs)
        if context is not None:
            try:
                _v109_striker_apply_window(self, context)
            except Exception:
                pass
        return result
    return wrapper

def _v109_striker_transform_binding(item_id):
    try:
        module = sys.modules.get('gclient.util.hero_transform_util')
        resolver = getattr(module, 'GetHeroTransformBoundSkin', None)
        if not callable(resolver):
            return None
        binding = resolver(item_id)
        if not isinstance(binding, (tuple, list)) or len(binding) != 2:
            return None
        hero_id = _v109_int(binding[0], 0)
        skin_id = _v109_int(binding[1], 0)
        return (hero_id, skin_id) if hero_id > 0 and skin_id > 0 else None
    except Exception:
        return None

def _v109_striker_feature_trace(owner, hero_id, equipped, appearance,
                                transform_item=0):
    """Bounded authentic maximum-feature evidence for the next device log."""
    try:
        row = _v109_row(appearance)
        skin_id = _v109_int(_v109_field(row, 'hero_skin_id', 0), 0)
        skin_module = sys.modules.get('gclient.data.hero_skin_data')
        skin_table = getattr(skin_module, 'data', None) if skin_module else None
        group = skin_table.get(hero_id) if callable(
            getattr(skin_table, 'get', None)) else None
        proto = group.get(skin_id) if callable(
            getattr(group, 'get', None)) else None
        feature_module = sys.modules.get('gclient.data.item_feature_data')
        feature_table = getattr(feature_module, 'data', None) if feature_module else None
        feature = feature_table.get(appearance) if callable(
            getattr(feature_table, 'get', None)) else None
        slide = _v109_field(feature, 'exclusive_slide_effect', ()) or ()
        if isinstance(slide, (int, str)) and not isinstance(slide, bool):
            slide = (slide,)
        slide = tuple(_v109_int(value, 0) for value in list(slide)[:4])
        effect_fields = {}
        for name in ('hero_effect_lobby', 'hero_effect_Ingame_self',
                     'hero_effect_Ingame', 'hero_effect_Ingame_can_hide'):
            value = _v109_field(proto, name, None)
            if value:
                effect_fields[name] = value if isinstance(value, bool) else str(value)[:80]
        twin_id = _v109_int(_v109_field(proto, 'twin_skin_item_id', 0), 0)
        level = _v109_striker_level_info(appearance)
        _v109_log(('striker-max-feature-trace', hero_id, equipped, appearance,
                   transform_item, slide, twin_id),
                  'Striker maximum features hero=%d equipped=%d appearance=%d '
                  'level=%r transform=%d twin=%d slide=%r hero_effects=%r'
                  % (hero_id, equipped, appearance, level, transform_item,
                     twin_id, slide, effect_fields), 2)
    except Exception as exc:
        _v109_log(('striker-max-feature-trace-error', hero_id, repr(exc)),
                  'Striker maximum feature trace hero=%d error=%r'
                  % (hero_id, exc), 1)

def _v109_striker_enable_max_features(owner, hero_id, equipped, appearance,
                                      persist=True):
    """Activate the official linked form switch for one actual maximum suit.

    Model, hero effects and exclusive slide effects remain data-driven from
    the authentic maximum appearance.  Only the separate transform map needs
    local completion here.  Existing genuine values (including zero/off) win.
    """
    transform_id = 0
    try:
        family = _v109_striker_evolution_family(appearance)
        if family and appearance != family[-1][1]:
            _v109_log(('striker-max-transform-not-maximum', hero_id, appearance,
                       family[-1][1]),
                      'Striker form autoactivation skipped nonmaximum hero=%d '
                      'appearance=%d official_maximum=%d'
                      % (hero_id, appearance, family[-1][1]), 1)
            return False
        module = sys.modules.get('gclient.util.hero_transform_util')
        if module is None:
            importer = globals().get('_ea_import')
            module = importer('gclient.util.hero_transform_util') \
                if callable(importer) else None
        normalizer = getattr(module, 'GetCombatHeroTransformSkinItemId', None)
        resolver = getattr(module, 'GetHeroTransformItemId', None)
        if not callable(normalizer) or not callable(resolver):
            _v109_striker_feature_trace(owner, hero_id, equipped, appearance)
            return False
        normalized = _v109_int(normalizer(appearance), 0)
        transform_id = _v109_int(resolver(normalized), 0) if normalized else 0
        if not transform_id:
            _v109_striker_feature_trace(owner, hero_id, equipped, appearance)
            return False
        binding = _v109_striker_transform_binding(transform_id)
        if (binding is None or binding[0] != hero_id
                or _v109_category(transform_id) != 'striker'
                or _v109_striker_subtype(transform_id)[0] != 'SkinTransformAni'):
            _v109_log(('striker-max-transform-invalid', hero_id, appearance,
                       transform_id),
                      'Striker maximum transform rejected hero=%d appearance=%d item=%d'
                      % (hero_id, appearance, transform_id), 1)
            return False
        record = _v109_injected_record(transform_id)
        if record is None:
            warehouse = getattr(owner, 'warehouse', None)
            if warehouse is None:
                _native, warehouse = _v109_native_avatar()
            if warehouse is not None:
                _v109_queue(warehouse, (transform_id,),
                            reason='striker-max-transform', immediate=True)
            record = _v109_injected_record(transform_id)
        if record is None or record[1] != 'striker':
            # A genuine linked item is left to the genuine native UI/RPC path.
            _v109_striker_feature_trace(owner, hero_id, equipped, appearance)
            return False
        key = ('hero_infos', hero_id, 'skin_transform_item_map', binding[1])
        ok, current = _v109_path_get(owner, 'hero_map', key)
        if not ok:
            return False
        if current == transform_id:
            _v109_striker_feature_trace(
                owner, hero_id, equipped, appearance, transform_id)
            return True
        if current is not _V109_MISSING and _v109_injected_record(current) is None:
            _v109_log(('striker-max-transform-genuine', hero_id, binding[1],
                       repr(current)),
                      'Striker maximum transform preserved genuine hero=%d skin=%d value=%r'
                      % (hero_id, binding[1], current), 1)
            _v109_striker_feature_trace(owner, hero_id, equipped, appearance)
            return False
        operations = [('hero_map', key, transform_id)]
        if not (_v109_apply_equip(transform_id, owner, operations)
                and _v109_striker_verify(
                    transform_id, owner, operations, 'ArmHeroTransform:max')):
            return False
        if persist:
            _v109_cosmetic_remember_pick(
                'ArmHeroTransform', hero_id, transform_id)
        try:
            download = globals().get('_v816_try_dlc_download')
            result = download(transform_id, []) if callable(download) else ['unavailable']
            _v109_log(('striker-max-transform-dlc', transform_id, repr(result)),
                      'Striker maximum transform authentic DLC queued item=%d result=%r'
                      % (transform_id, result), 1)
        except Exception as exc:
            _v109_log(('striker-max-transform-dlc-error', transform_id, repr(exc)),
                      'Striker maximum transform DLC item=%d guarded error=%r'
                      % (transform_id, exc), 1)
        _v109_log(('striker-max-transform', hero_id, equipped, appearance,
                   normalized, binding[1], transform_id),
                  'Striker maximum form link hero=%d equipped=%d appearance=%d '
                  'normalized=%d bound_skin=%d transform=%d readback=OK'
                  % (hero_id, equipped, appearance, normalized,
                     binding[1], transform_id), 2)
        _v109_striker_feature_trace(
            owner, hero_id, equipped, appearance, transform_id)
        return True
    except Exception as exc:
        _v109_log(('striker-max-transform-error', hero_id, appearance, repr(exc)),
                  'Striker maximum form link hero=%d appearance=%d error=%r'
                  % (hero_id, appearance, exc), 1)
        return False

def _v109_striker_transform_zero(owner, params):
    """Clear local injected entries, but preserve the official genuine zero RPC."""
    if len(params) != 2 or _v109_int(params[1], -1) != 0:
        return 0
    hero_id = _v109_int(params[0], 0)
    cleared = 0
    try:
        info = getattr(owner, 'hero_infos').get(hero_id)
        mapping = getattr(info, 'skin_transform_item_map')
        for skin_id, item_id in list(mapping.items())[:256]:
            record = _v109_injected_record(item_id)
            if record is None or record[1] != 'striker':
                continue
            key = ('hero_infos', hero_id, 'skin_transform_item_map', skin_id)
            if _v109_path_set(owner, 'hero_map', key, 0):
                cleared += 1
    except Exception:
        pass
    if cleared:
        _v109_log(('striker-transform-zero', hero_id, cleared),
                  'Striker transform zero hero=%d cleared local entries=%d; genuine RPC preserved'
                  % (hero_id, cleared), 2)
    return cleared

def _v109_striker_nested_injected(value, depth=0, budget=None):
    if budget is None:
        budget = [128]
    # Nonofficial shapes/depths fail closed rather than risking a partial
    # forward which a shallow scalar scan could mistake for genuine input.
    if budget[0] <= 0 or depth > 3:
        return True
    budget[0] -= 1
    if _v109_injected_record(value) is not None:
        return True
    if isinstance(value, dict):
        children = list(value.values())[:128]
    elif isinstance(value, (list, tuple)):
        children = list(value[:128])
    else:
        children = ()
    for child in children:
        if _v109_striker_nested_injected(child, depth + 1, budget):
            return True
    return False

def _v109_striker_action_rpc(owner, rpc, params, persist=True):
    """Return (engaged, genuine_entries); local entries never reach the server."""
    if len(params) != 1 or not isinstance(params[0], (list, tuple)):
        if _v109_striker_nested_injected(params):
            _v109_log(('striker-action-shape', rpc),
                      'Striker action RPC=%s malformed local input; withheld' % rpc, 2)
            return True, []
        return False, None
    entries = params[0]
    if len(entries) > 128:
        _v109_log(('striker-action-bound', rpc),
                  'Striker action RPC=%s exceeded safe local list bound; withheld' % rpc, 2)
        return True, []
    map_name = ('skin_execute_item_map' if rpc == 'ArmSkinExecuteItem'
                else 'skin_display_item_map')
    scalar_name = ('execute_item_id' if rpc == 'ArmSkinExecuteItem'
                   else 'display_item_id')
    engaged = False
    genuine = []
    plans = {}
    scalars = {}
    local_count = 0
    warehouse = None
    if _v109_category_enabled('striker'):
        try:
            warehouse = _v109_method_warehouse(owner)
            if warehouse is None:
                _avatar, warehouse = _v109_native_avatar()
        except Exception:
            warehouse = None
    for entry in entries:
        valid_shape = isinstance(entry, (list, tuple)) and len(entry) == 3
        if not valid_shape:
            if _v109_striker_nested_injected(entry):
                engaged = True
                _v109_log(('striker-action-entry-shape', rpc),
                          'Striker action RPC=%s malformed local entry; withheld' % rpc, 2)
            else:
                genuine.append(entry)
            continue
        hero_id = _v109_int(entry[0], -1)
        skin_id = _v109_int(entry[1], 0)
        action_id = _v109_int(entry[2], 0)
        skin_rec = _v109_injected_record(entry[1])
        action_rec = _v109_injected_record(entry[2])
        saved_action = _V109_COSMETIC_SAVED.get((rpc, hero_id), 0)
        saved_skin = _V109_COSMETIC_SAVED.get(('ArmHeroSkin', hero_id), 0)
        local_evidence = (skin_rec is not None or action_rec is not None
                          or saved_action == action_id or saved_skin == skin_id)
        if warehouse is not None and local_evidence:
            # Complete only this evidenced local triple.  Blindly materializing
            # every official-looking triple would reclassify independent
            # genuine entries in the same RPC list as injected local entries.
            for candidate in (skin_id, action_id):
                if candidate and _v109_category(candidate) == 'striker':
                    _v109_ensure_item(warehouse, candidate, mode='single')
            skin_rec = _v109_injected_record(entry[1])
            action_rec = _v109_injected_record(entry[2])
        if skin_rec is None and action_rec is None:
            genuine.append(entry)
            if persist and hero_id > 0:
                _v109_cosmetic_remember_pick(rpc, hero_id, 0)
            continue
        engaged = True
        if hero_id < 0 or skin_id <= 0 or action_id <= 0:
            _v109_log(('striker-action-entry-invalid', rpc),
                      'Striker action RPC=%s invalid local triple; withheld' % rpc, 2)
            continue
        baseline_item = action_rec[0] if action_rec is not None else skin_rec[0]
        plans.setdefault(baseline_item, []).append((
            'hero_map', ('hero_infos', hero_id, map_name, skin_id), action_id))
        scalars[(baseline_item, hero_id)] = action_id
        local_count += 1
    if not engaged:
        return False, None
    succeeded = 0
    for baseline_item, operations in plans.items():
        for (item_id, hero_id), action_id in scalars.items():
            if item_id == baseline_item:
                operations.append(('hero_info', ('hero_infos', hero_id, scalar_name), action_id))
        operations = _v109_striker_compact(operations)
        if (_v109_apply_equip(baseline_item, owner, operations)
                and _v109_striker_verify(baseline_item, owner, operations, rpc)):
            succeeded += 1
            if persist:
                for (planned_item, planned_hero), action_id in scalars.items():
                    if planned_item == baseline_item and planned_hero > 0:
                        _v109_cosmetic_remember_pick(
                            rpc, planned_hero, action_id)
            if rpc == 'ArmDisplayItem':
                download = globals().get('_v816_try_dlc_download')
                for (planned_item, _planned_hero), action_id in scalars.items():
                    if planned_item != baseline_item:
                        continue
                    try:
                        result = (download(action_id, [])
                                  if callable(download) else ['unavailable'])
                    except Exception as exc:
                        result = ['guarded', repr(exc)]
                    _v109_log(('striker-action-dlc', baseline_item, action_id),
                              'Striker Join Team Action authentic DLC queued '
                              'item=%d result=%r; official playback gate unchanged'
                              % (action_id, result), 2)
        else:
            _v109_log(('striker-action-apply', rpc, baseline_item),
                      'Striker action RPC=%s item=%d local completion failed; entry withheld'
                      % (rpc, baseline_item), 2)
    _v109_log(('striker-action-partition', rpc, local_count, len(genuine)),
              'Striker action RPC=%s local entries=%d groups=%d/%d genuine forwarded=%d'
              % (rpc, local_count, succeeded, len(plans), len(genuine)), 2)
    return True, genuine

def _v109_striker_selected_skin(avatar, hero_id):
    try:
        info = getattr(avatar, 'hero_infos').get(hero_id)
        selected = _v109_int(getattr(info, 'skin_item_id', 0), 0)
        if not selected:
            return 0
        if _v109_injected_record(selected) is not None:
            return selected
        mapping = getattr(avatar, 'arm_low_level_skin', {}) or {}
        owned = _v109_int(mapping.get(selected, selected), 0) or selected
        if _v109_injected_record(owned) is not None:
            return selected
    except Exception:
        pass
    return 0

def _v109_striker_actual_skin(avatar, hero_id):
    """Apply the native equipped -> selected-appearance mapping exactly once."""
    equipped = _v109_striker_selected_skin(avatar, hero_id)
    if not equipped:
        return 0
    try:
        mapping = getattr(avatar, 'arm_low_level_skin', {}) or {}
        actual = _v109_int(mapping.get(equipped, equipped), 0) or equipped
        if actual == equipped:
            return equipped
        if not _v109_striker_is_suit(actual):
            return equipped
        row_hero = _v109_int(_v109_field(_v109_row(actual), 'hero_id', 0), 0)
        if row_hero and row_hero != hero_id:
            return equipped
        return actual
    except Exception:
        return equipped

def _v109_striker_legacy_skin(hero_id):
    """Native actual item shared with older hall/emote/combat consumers.

    Returning zero means genuine/default/unresolved and lets every legacy
    caller retain its original answer.  No family injection or model refresh
    is performed inside these rendering getters.
    """
    try:
        hero_id = _v109_int(hero_id, 0)
        if not hero_id or not _v109_category_enabled('striker'):
            return 0
        avatar, _warehouse = _v109_native_avatar()
        if avatar is None:
            return 0
        # The requested hero is the key into hero_infos.  A match may use a
        # different operator from the lobby's current hero; requiring those
        # two IDs to match incorrectly hid valid FPS-hand/effect/legacy state.
        appearance = _v109_striker_actual_skin(avatar, hero_id)
        if not appearance:
            _saved = _v109_int((globals().get('_V109_COSMETIC_SAVED') or {}).get(
                ('ArmHeroSkin', hero_id), 0), 0)
            if _saved and _v109_injected_record(_saved) is not None:
                appearance = _saved
        if not appearance or not _v109_striker_is_suit(appearance):
            return 0
        row_hero = _v109_int(_v109_field(
            _v109_row(appearance), 'hero_id', 0), 0)
        if row_hero and row_hero != hero_id:
            return 0
        return appearance
    except Exception:
        return 0

def _v109_striker_selected_execution(avatar, hero_id):
    try:
        info = getattr(avatar, 'hero_infos').get(hero_id)
        selected = _v109_int(getattr(info, 'skin_item_id', 0), 0)
        low_level = getattr(avatar, 'arm_low_level_skin', {}) or {}
        owned = _v109_int(low_level.get(selected, selected), 0) or selected
        mapping = getattr(info, 'skin_execute_item_map', {}) or {}
        mapped = _v109_int(mapping.get(selected, 0), 0) or _v109_int(
            mapping.get(owned, 0), 0)
        skin_local = (_v109_injected_record(selected) is not None
                      or _v109_injected_record(owned) is not None)
        if mapped and (skin_local or _v109_injected_record(mapped) is not None):
            return mapped
        current = _v109_int(getattr(info, 'execute_item_id', 0), 0)
        if current and _v109_injected_record(current) is not None:
            return current
    except Exception:
        pass
    return 0

def _v109_striker_selected_display(avatar, hero_id):
    try:
        info = getattr(avatar, 'hero_infos').get(hero_id)
        current = _v109_int(getattr(info, 'display_item_id', 0), 0)
        if not current:
            return 0
        if _v109_injected_record(current) is not None:
            return current
        selected = _v109_int(getattr(info, 'skin_item_id', 0), 0)
        low_level = getattr(avatar, 'arm_low_level_skin', {}) or {}
        owned = _v109_int(low_level.get(selected, selected), 0) or selected
        if (_v109_injected_record(selected) is None
                and _v109_injected_record(owned) is None):
            return 0
        mapping = getattr(info, 'skin_display_item_map', {}) or {}
        if current in (_v109_int(mapping.get(selected, 0), 0),
                       _v109_int(mapping.get(owned, 0), 0)):
            return current
    except Exception:
        pass
    return 0

def _v109_striker_team_display(avatar, hero_id):
    """Return (item, skin_linked, default) for the official self-join consumer.

    Explicit native selections remain first. Only an empty/default selection on
    an injected suit can fall back to the official skin-linked start-action
    resolver. The caller still uses PlayMainNpcDisplay and its real DLC gate.
    """
    default_item = 0
    try:
        consts = sys.modules.get('gshare.consts')
        item_ids = getattr(consts, 'ItemID', None) if consts else None
        default_item = _v109_int(getattr(
            item_ids, 'DEFAULT_DISPLAY_ITEM_ID', 0), 0)
    except Exception:
        default_item = 0
    explicit = _v109_striker_selected_display(avatar, hero_id)
    if explicit and explicit != default_item:
        return explicit, False, default_item
    try:
        info = getattr(avatar, 'hero_infos').get(hero_id)
        if info is None:
            return 0, False, default_item
        selected = _v109_int(getattr(info, 'skin_item_id', 0), 0)
        low_level = getattr(avatar, 'arm_low_level_skin', {}) or {}
        owned = _v109_int(low_level.get(selected, selected), 0) or selected
        skin_local = (_v109_injected_record(selected) is not None
                      or _v109_injected_record(owned) is not None)
        if not skin_local:
            return 0, False, default_item
        current = _v109_int(getattr(info, 'display_item_id', 0), 0)
        if current and current != default_item:
            # An unrelated genuine current action always stands down.
            return 0, False, default_item
        mapping = getattr(info, 'skin_display_item_map', {}) or {}
        selected_mapped = _v109_int(mapping.get(selected, 0), 0)
        owned_mapped = _v109_int(mapping.get(owned, 0), 0)
        if default_item and default_item in (selected_mapped, owned_mapped):
            # An explicit native default/random selection is not an invitation
            # to substitute a linked action.
            return 0, False, default_item
        mapped = selected_mapped or owned_mapped
        if mapped and mapped != default_item:
            return mapped, False, default_item

        util = sys.modules.get('gclient.util.hero_data_util')
        resolver = getattr(util, 'GetDisplayActionBySkinItemId', None)
        if not callable(resolver):
            _v109_log(('striker-team-linked-unavailable', selected, owned),
                      'Striker Join Team Action official skin-link unavailable '
                      'selected=%d actual=%d' % (selected, owned), 2)
            return 0, False, default_item
        candidates = [selected, owned]
        level_info = (_v109_striker_level_info(selected)
                      or _v109_striker_level_info(owned))
        if level_info:
            cdata = sys.modules.get('gclient.util.cdata_util')
            all_levels = getattr(cdata, 'BaseItemId2AllLevelItems', None)
            try:
                family = all_levels(level_info[0]) if callable(all_levels) else ()
                if isinstance(family, (list, tuple)):
                    # Prefer the highest authentic level nearest the equip.
                    candidates.extend(reversed(family[-16:]))
            except Exception:
                pass
            candidates.append(level_info[0])
        attempted = []
        for skin_id in candidates:
            skin_id = _v109_int(skin_id, 0)
            if not skin_id or skin_id in attempted:
                continue
            attempted.append(skin_id)
            resolved = []
            eligible = []
            try:
                protos = resolver(skin_id) or ()
            except Exception:
                continue
            count = 0
            for proto in protos:
                count += 1
                if count > 16:
                    break
                if not _v109_field(proto, 'is_skin_start_anim', False):
                    continue
                item_id = _v109_int(_v109_field(
                    proto, 'display_item_id', 0), 0)
                if not item_id:
                    continue
                if item_id not in resolved:
                    resolved.append(item_id)
                record = _v109_injected_record(item_id)
                if (record is not None and record[1] == 'striker'
                        and _v109_striker_subtype(item_id)[1] == 302
                        and item_id not in eligible):
                    eligible.append(item_id)
            _v109_log(('striker-team-linked', selected, owned, skin_id,
                       tuple(resolved), tuple(eligible)),
                      'Striker Join Team Action official skin-link selected=%d '
                      'actual=%d candidate=%d resolved=%r eligible=%r'
                      % (selected, owned, skin_id, resolved, eligible), 2)
            if len(eligible) == 1:
                return eligible[0], True, default_item
            if len(eligible) > 1:
                break               # ambiguity on the best row fails closed
    except Exception as exc:
        _v109_log(('striker-team-linked-error', hero_id, repr(exc)),
                  'Striker Join Team Action skin-link error=%r' % (exc,), 2)
    return 0, False, default_item

def _v109_striker_local_combat(owner):
    try:
        for name in ('_striker_is_local', '_striker_is_local_avatarish'):
            helper = globals().get(name)
            if callable(helper) and helper(owner):
                return True
        getter = globals().get('_local_combat_avatar')
        local = getter() if callable(getter) else None
        if owner is local and local is not None:
            return True
        for name in ('owner', 'parent', 'master', 'source_avatar'):
            if getattr(owner, name, None) is local and local is not None:
                return True
    except Exception:
        pass
    return False

def _v109_striker_request_combat_refresh(owner, hero_id):
    """Queue the latest official ShowModel for one current local selection."""
    try:
        hero_id = _v109_int(hero_id, 0)
        if (not hero_id or not _v109_category_enabled('striker')
                or _v109_striker_current_hero(owner) != hero_id):
            return False
        expected = _v109_striker_actual_skin(owner, hero_id)
        if not expected:
            return False                 # genuine/default heroes stay native
        native, _warehouse = _v109_native_avatar()
        if native is not None and owner is not native:
            return False                 # never repaint another player
        getter = globals().get('_local_combat_avatar')
        combat = getter() if callable(getter) else None
        if (combat is None or getattr(combat, 'is_destroyed', False)
                or not _v109_striker_local_combat(combat)):
            return False
        _sp = getattr(combat, 'space', None)
        if _sp is not None and type(_sp).__name__ == 'HallSpace':
            return False
        reference = weakref.ref(owner)
    except Exception:
        return False
    key = id(owner)
    _V109_STRIKER_COMBAT_GENERATION[0] += 1
    generation = _V109_STRIKER_COMBAT_GENERATION[0]
    if (len(_V109_STRIKER_COMBAT_PENDING) >= 8
            and key not in _V109_STRIKER_COMBAT_PENDING):
        _V109_STRIKER_COMBAT_PENDING.pop(
            next(iter(_V109_STRIKER_COMBAT_PENDING)), None)
    _V109_STRIKER_COMBAT_PENDING[key] = (
        reference, hero_id, expected, generation)
    poster = globals().get('_game_post')
    if callable(poster):
        try:
            posted = poster('striker-combat-refresh',
                            _v109_striker_refresh_combat, key, generation)
        except Exception:
            posted = False
        if not posted:
            current = _V109_STRIKER_COMBAT_PENDING.get(key)
            if current and current[3] == generation:
                _V109_STRIKER_COMBAT_PENDING.pop(key, None)
        return bool(posted)
    # Host-contract fallback; the installed payload always uses _game_post.
    return _v109_striker_refresh_combat(key, generation)

def _v109_striker_invalidate_combat_cache(combat):
    """Clear only the local avatar's cached official hero proto.

    ``CombatAvatarMember.hero_skin_proto`` is a cached_property whose official
    getter delegates to GetHeroSkinProto.  A previous skin's cached row would
    otherwise survive an A->B equip and feed stale effect/component data after
    the body has reloaded.  No heap walk, model substitution, or other-player
    object is involved.
    """
    try:
        values = getattr(combat, '__dict__', None)
        if values is not None and 'hero_skin_proto' in values:
            del values['hero_skin_proto']
            return 1
    except Exception:
        pass
    return 0

def _v109_striker_post_show_hands(reference, hero_id, expected, generation):
    """One queued attempt; never rebuild a stale or non-local selection."""
    try:
        owner = reference()
        if (owner is None or generation != _V109_STRIKER_COMBAT_GENERATION[0]
                or not _v109_category_enabled('striker')
                or _v109_striker_current_hero(owner) != hero_id
                or _v109_striker_actual_skin(owner, hero_id) != expected):
            return False
        native, _warehouse = _v109_native_avatar()
        if native is not None and native is not owner:
            return False
        getter = globals().get('_local_combat_avatar')
        combat = getter() if callable(getter) else None
        if (combat is None or getattr(combat, 'is_destroyed', False)
                or not _v109_striker_local_combat(combat)):
            return False
        combat_hero = _v109_striker_current_hero(combat)
        if combat_hero and combat_hero != hero_id:
            return False
        refresh = globals().get('_v2100_fps_refresh')
        return bool(refresh(owner, hero_id, expected)) if callable(refresh) else False
    except Exception:
        return False

def _v109_striker_refresh_combat(key, generation):
    """Run native body+hands reload only if this request is still current."""
    record = _V109_STRIKER_COMBAT_PENDING.get(key)
    if not record or record[3] != generation:
        return False                     # a newer request owns this avatar
    _V109_STRIKER_COMBAT_PENDING.pop(key, None)
    reference, hero_id, expected, _generation = record
    try:
        owner = reference()
        if (owner is None or not _v109_category_enabled('striker')
                or _v109_striker_current_hero(owner) != hero_id
                or _v109_striker_actual_skin(owner, hero_id) != expected):
            return False
        native, _warehouse = _v109_native_avatar()
        if native is not None and owner is not native:
            return False
        getter = globals().get('_local_combat_avatar')
        combat = getter() if callable(getter) else None
        if combat is None or not _v109_striker_local_combat(combat):
            return False
        combat_hero = _v109_striker_current_hero(combat)
        if combat_hero and combat_hero != hero_id:
            _v109_log(('striker-combat-stale-hero', hero_id, combat_hero),
                      'Striker combat refresh cancelled: requested hero=%d '
                      'but native combat hero=%d' % (hero_id, combat_hero), 1)
            return False
        show = getattr(combat, 'ShowModel', None)
        _sp = getattr(combat, 'space', None)
        if (not callable(show) or getattr(combat, 'is_destroyed', False)
                or (_sp is not None and type(_sp).__name__ == 'HallSpace')):
            return False
        cache_cleared = _v109_striker_invalidate_combat_cache(combat)
        show()                           # official Reload + OnReloadModel path
        # The equip-time hand refresh may have run before the local combat
        # model existed. Try once on the game queue, still subject to the
        # existing local-hero, suit and rebuild-safety gates.
        poster = globals().get('_game_post')
        if callable(poster):
            try:
                poster('striker-post-show-hands',
                       _v109_striker_post_show_hands, reference, hero_id,
                       expected, generation)
            except Exception:
                pass
        _v109_log(('striker-combat-show', hero_id, expected),
                  'Striker native combat ShowModel hero=%d selected=%d '
                  'generation=%d local_proto_cache_cleared=%d'
                  % (hero_id, expected, generation, cache_cleared), 2)
        return True
    except Exception as exc:
        _v109_log(('striker-combat-show-error', hero_id, repr(exc)),
                  'Striker native combat ShowModel hero=%d guarded error=%r'
                  % (hero_id, exc), 1)
        return False

def _v109_striker_native_proto(previous, item_id):
    """Use the official combat resolver and authentic hero/hero-skin tables."""
    try:
        module = sys.modules.get(
            'gclient.gameplay.logic_base.entities.combatavatarmembers.cimp_model')
        namespace = getattr(previous, '__globals__', {})
        util = (getattr(module, 'hero_data_util', None)
                or namespace.get('hero_data_util')
                or sys.modules.get('gclient.util.hero_data_util'))
        resolver = getattr(util, 'GetHeroIdAndSkinId', None)
        if not callable(resolver):
            return None
        hero_id, skin_id = resolver(item_id)
        if not hero_id:
            return None
        if skin_id is not None:
            table = (getattr(module, 'hero_skin_data', None)
                     or namespace.get('hero_skin_data')
                     or sys.modules.get('gclient.data.hero_skin_data'))
            return getattr(table, 'data')[hero_id][skin_id]
        table = (getattr(module, 'hero_data', None)
                 or namespace.get('hero_data')
                 or sys.modules.get('gclient.data.hero_data'))
        return getattr(table, 'data')[hero_id]
    except Exception:
        return None

def _v109_striker_dsid_factory(previous):
    def wrapper(self, *args, **kwargs):
        genuine = previous(self, *args, **kwargs)
        try:
            specific = kwargs.get('skin_item_id', args[0] if args else None)
            if _v109_int(specific, 0) or not _v109_striker_local_combat(self):
                return genuine
            avatar, _warehouse = _v109_native_avatar()
            hero_id = _v109_striker_current_hero(self) or _v109_striker_current_hero(avatar)
            selected = _v109_striker_actual_skin(avatar, hero_id)
            if selected:
                return selected
        except Exception:
            pass
        return genuine
    return wrapper

def _v109_striker_bind_game_logic(owner):
    """Bind the actual runtime game-logic class before official model build."""
    try:
        space = getattr(owner, 'space', None)
        game_logic = getattr(space, 'game_logic', None)
        if game_logic is None:
            game_logic = getattr(owner, 'game_logic', None)
        if game_logic is None:
            return False
        cls = type(game_logic)
        key = (id(cls), 'striker-consumer:GetDisplayHeroSkinItemId')
        if key in _v109_install_seen:
            return True
        wrapped = _v109_wrap_method(
            cls, 'GetDisplayHeroSkinItemId',
            _v109_striker_game_logic_dsid_factory)
        already = getattr(getattr(
            cls, 'GetDisplayHeroSkinItemId', None), '_v109_wrap', False)
        if not wrapped and not already:
            _v109_log(('striker-game-logic-bind-missing',
                       cls.__module__, cls.__name__),
                      'Striker combat game-logic bind unavailable cls=%s.%s'
                      % (cls.__module__, cls.__name__), 1)
            return False
        _v109_install_seen.add(key)
        if wrapped:
            _v109_log(('striker-game-logic-bind',
                       cls.__module__, cls.__name__),
                      'Striker combat game-logic bound actual cls=%s.%s'
                      % (cls.__module__, cls.__name__), 2)
        return True
    except Exception as exc:
        _v109_log(('striker-game-logic-bind-error', repr(exc)),
                  'Striker combat game-logic bind guarded error=%r' % (exc,), 1)
        return False

def _v109_striker_bind_combat_owner(owner):
    """Late-bind the actual mode/replay avatar's official skin consumers.

    Base-class hooks cover ordinary combat, but a late-loaded mode can override
    the getters on its own class.  inspect.getattr_static in _v109_wrap_method
    prevents double-wrapping inherited native hooks.  Local/other-player and
    explicit-skin decisions remain inside the resolver, not in this binder.
    """
    if owner is None:
        return False
    bound = False
    try:
        cls = type(owner)
        for method, factory in (
                ('GetDisplayHeroSkinItemId', _v109_striker_dsid_factory),
                ('GetHeroSkinProto', _v109_striker_proto_factory)):
            key = (id(cls), 'striker-consumer:' + method)
            if key in _v109_install_seen:
                bound = True
                continue
            wrapped = _v109_wrap_method(cls, method, factory)
            already = getattr(getattr(cls, method, None), '_v109_wrap', False)
            if wrapped or already:
                _v109_install_seen.add(key)
                bound = True
                if wrapped:
                    _v109_log(('striker-combat-owner-bind', cls.__module__,
                               cls.__name__, method),
                              'Striker combat owner bound actual cls=%s.%s method=%s'
                              % (cls.__module__, cls.__name__, method), 2)
    except Exception as exc:
        _v109_log(('striker-combat-owner-bind-error', repr(exc)),
                  'Striker combat owner bind guarded error=%r' % (exc,), 1)
    return bound

def _v109_striker_owner_consumer_factory(previous):
    """Bind an official hand/replay owner's class, then run it unchanged."""
    def wrapper(self, *args, **kwargs):
        try:
            if _v109_category_enabled('striker'):
                _v109_striker_bind_combat_owner(getattr(self, 'owner', None))
        except Exception:
            pass
        return previous(self, *args, **kwargs)
    return wrapper

def _v109_striker_model_factory(previous):
    """Late-bind real game-logic/owner consumers, then preserve model execution."""
    def wrapper(self, *args, **kwargs):
        _v109_striker_bind_game_logic(self)
        _v109_striker_bind_combat_owner(self)
        return previous(self, *args, **kwargs)
    return wrapper

def _v109_striker_game_logic_dsid_factory(previous):
    """Cover the direct game-logic model path for the local combat avatar only."""
    def wrapper(self, *args, **kwargs):
        genuine = previous(self, *args, **kwargs)
        try:
            avatar_id = kwargs.get('avatar_id', args[0] if args else None)
            specific = kwargs.get('skin_item_id', args[1] if len(args) > 1 else None)
            if specific is not None:  # explicit skins and transform IDs are native
                return genuine
            space = getattr(self, 'space', None)
            combat_avatars = getattr(space, 'combat_avatars', None)
            combat = (combat_avatars.get(avatar_id)
                      if callable(getattr(combat_avatars, 'get', None)) else None)
            if combat is None:
                getter = getattr(space, 'GetEntityByID', None)
                entity = getter(avatar_id) if callable(getter) else None
                if entity is not None and getattr(entity, 'IsCombatAvatar', False):
                    combat = entity
            if combat is None or not _v109_striker_local_combat(combat):
                return genuine
            avatar, _warehouse = _v109_native_avatar()
            hero_id = _v109_striker_current_hero(combat)
            if not hero_id:
                return genuine       # never reuse a stale lobby hero in combat
            selected = _v109_striker_actual_skin(avatar, hero_id)
            if not selected or not _v109_striker_is_suit(selected):
                return genuine
            row_hero = _v109_int(_v109_field(
                _v109_row(selected), 'hero_id', 0), 0)
            if row_hero and row_hero != hero_id:
                return genuine
            _v109_log(('striker-combat-display', avatar_id, hero_id, selected),
                      'Striker combat display avatar=%r hero=%d item=%d '
                      'genuine=%r source=game-logic'
                      % (avatar_id, hero_id, selected, genuine), 2)
            return selected
        except Exception:
            pass
        return genuine
    return wrapper

def _v109_striker_proto_factory(previous):
    def wrapper(self, *args, **kwargs):
        genuine = previous(self, *args, **kwargs)
        try:
            if args or kwargs or not _v109_striker_local_combat(self):
                return genuine
            avatar, _warehouse = _v109_native_avatar()
            hero_id = _v109_striker_current_hero(self) or _v109_striker_current_hero(avatar)
            selected = _v109_striker_actual_skin(avatar, hero_id)
            if selected:
                proto = _v109_striker_native_proto(previous, selected)
                if proto is not None:
                    return proto
        except Exception:
            pass
        return genuine
    return wrapper

def _v109_striker_combat_transform_selection(owner):
    """Return the authenticated injected suit for this local combat hero."""
    try:
        if not _v109_striker_local_combat(owner):
            return 0, 0
        avatar, _warehouse = _v109_native_avatar()
        hero_id = (_v109_striker_current_hero(owner)
                   or _v109_striker_current_hero(avatar))
        if not hero_id:
            return 0, 0
        info = getattr(avatar, 'hero_infos').get(hero_id)
        equipped = _v109_int(getattr(info, 'skin_item_id', 0), 0)
        appearance = _v109_striker_actual_skin(avatar, hero_id)
        low_level = getattr(avatar, 'arm_low_level_skin', {}) or {}
        owned = _v109_int(low_level.get(equipped, equipped), 0) or equipped
        if not any(_v109_injected_record(value) is not None
                   for value in (equipped, owned, appearance) if value):
            return 0, 0
        if not appearance or not _v109_striker_is_suit(appearance):
            return 0, 0
        row_hero = _v109_int(_v109_field(
            _v109_row(appearance), 'hero_id', 0), 0)
        if row_hero and row_hero != hero_id:
            return 0, 0
        return hero_id, appearance
    except Exception:
        return 0, 0

def _v109_striker_combat_transform_predicates(owner, item_id, namespace):
    """Evaluate the official Switch Form contract for one substituted suit.

    The official Request reads self.arm_clothes[Suit].  Writing that native
    property would itself reload the model, so this scoped path instead calls
    the same live gates with the injected suit and then uses the original
    TryPlayNovaTwinSkinTransform request.  Nothing is forced on failure.
    """
    details = {'item': item_id}
    try:
        if not item_id or not _v109_striker_local_combat(owner):
            return False, 0, details
        consts = namespace.get('consts') or sys.modules.get('gshare.consts')
        cconst = namespace.get('cconst') or sys.modules.get('gshare.cconst')
        alive = getattr(getattr(consts, 'CombatState', None), 'ALIVE', None)
        emote = getattr(getattr(cconst, 'StateRelationship', None), 'Emote', None)
        destroyed = getattr(owner, 'is_destroyed', None)
        state_check = getattr(owner, 'IsStateInRelationshipSet', None)
        emote_check = getattr(owner, 'CheckCanUseEmote', None)
        model = getattr(owner, 'model', None)
        transforming = getattr(model, 'IsNovaTwinSkinTransforming', None) if model else None
        if (alive is None or emote is None or model is None
                or not callable(destroyed) or not callable(state_check)
                or not callable(emote_check) or not callable(transforming)):
            details['reason'] = 'native-gate-unavailable'
            return False, 0, details
        hand_refresh = getattr(model, 'nova_twin_skin_hand_refresh_item_id', None)
        checks = {
            'alive': (not destroyed() and not getattr(owner, 'is_replaying', False)
                      and getattr(owner, 'combat_state', None) == alive),
            'model': not transforming() and hand_refresh is None,
            'emote': (not state_check(emote) and bool(emote_check())),
        }
        details.update(checks)
        if not all(checks.values()):
            details['reason'] = 'combat-state'
            return False, 0, details

        module = sys.modules.get(
            'gclient.gameplay.logic_base.models.nova_twin_skin_model_component')
        if module is None:
            importer = globals().get('_ea_import')
            module = importer(
                'gclient.gameplay.logic_base.models.nova_twin_skin_model_component'
            ) if callable(importer) else None
        twin_resolver = getattr(module, 'GetNovaTwinSkinItemId', None)
        util = sys.modules.get('gclient.util.hero_transform_util')
        equipped_resolver = (namespace.get('IsCombatHeroTransformEquipped')
                             or getattr(util, 'IsCombatHeroTransformEquipped', None))
        anim_resolver = (namespace.get('GetCombatHeroTransformAnim')
                         or getattr(util, 'GetCombatHeroTransformAnim', None))
        graph_resolver = (namespace.get('GetCombatHeroTransformGraph')
                          or getattr(util, 'GetCombatHeroTransformGraph', None))
        if not all(callable(value) for value in (
                twin_resolver, equipped_resolver, anim_resolver, graph_resolver)):
            details['reason'] = 'transform-resolver-unavailable'
            return False, 0, details
        twin_id = _v109_int(twin_resolver(item_id), 0)
        transform_ok = bool(twin_id and equipped_resolver(item_id)
                            and anim_resolver(item_id)
                            and graph_resolver(item_id))
        details['twin'] = twin_id
        details['transform'] = transform_ok
        if not transform_ok:
            details['reason'] = 'official-transform-gate'
            return False, twin_id, details
        return True, twin_id, details
    except Exception as exc:
        details['reason'] = 'guarded:' + repr(exc)[:100]
        return False, 0, details

def _v109_striker_transform_gate_factory(previous):
    def wrapper(self, *args, **kwargs):
        genuine = previous(self, *args, **kwargs)
        # v2.101: some clients call the official HUD gate WITH arguments; the
        # old short-circuit meant our authenticated EVO pick was never even
        # evaluated, so no custom Switch Form button could ever appear.
        # Evaluate it on every call (the selection does not use args).
        hero_id, item_id = _v109_striker_combat_transform_selection(self)
        if not item_id:
            return genuine
        ok, twin_id, details = _v109_striker_combat_transform_predicates(
            self, item_id, getattr(previous, '__globals__', {}))
        _v109_log(('striker-combat-transform-gate', hero_id, item_id,
                   bool(ok), details.get('reason')),
                  'Striker Switch Form native gate hero=%d suit=%d twin=%d allowed=%s details=%r genuine_default=%r'
                  % (hero_id, item_id, twin_id, ok, details, genuine), 2)
        # v2.101: ADDITIVE ONLY.  Never turn a genuine official True into
        # False merely because our mirrored pick is not authenticated.
        return bool(ok) or bool(genuine)
    return wrapper

def _v109_striker_transform_request_factory(previous):
    def wrapper(self, *args, **kwargs):
        if args or kwargs:
            return previous(self, *args, **kwargs)
        hero_id, item_id = _v109_striker_combat_transform_selection(self)
        if not item_id:
            return previous(self, *args, **kwargs)
        namespace = getattr(previous, '__globals__', {})
        ok, twin_id, details = _v109_striker_combat_transform_predicates(
            self, item_id, namespace)
        if not ok:
            _v109_log(('striker-combat-transform-request-denied', hero_id,
                       item_id, details.get('reason')),
                      'Striker Switch Form request withheld hero=%d suit=%d details=%r'
                      % (hero_id, item_id, details), 2)
            return False
        enum = _v109_enum()
        suit = getattr(enum, 'Suit', None) if enum is not None else None
        request = getattr(self, 'TryPlayNovaTwinSkinTransform', None)
        if suit is None or not callable(request):
            return False
        # This is the official RequestNovaTwinSkinTransform terminal call,
        # with only its arm_clothes[Suit] argument authenticated to our pick.
        result = request(suit, item_id, twin_id, True)
        _v109_log(('striker-combat-transform-request', hero_id, item_id,
                   twin_id, repr(result)),
                  'Striker Switch Form official request hero=%d suit=%d twin=%d result=%r'
                  % (hero_id, item_id, twin_id, result), 2)
        return result
    return wrapper

_V109_STRIKER_PREFLIGHT_CAP = 384

def _v109_striker_preflight_native(warehouse, item_ids):
    """Synchronously materialize a bounded official candidate set.

    Generic ownership hooks deliberately defer list-building work.  These
    Striker builders filter in the same call, so their candidates must instead
    be complete before the original builder/collection function is entered.
    """
    state = _v109_prepare(warehouse, defer=True)
    if state is None or state.get('busy'):
        return 0, len(item_ids)
    ready = 0
    missing = 0
    seen = set()
    for raw in item_ids:
        item_id = _v109_int(raw, 0)
        if not item_id or item_id in seen:
            continue
        seen.add(item_id)
        if len(seen) > _V109_STRIKER_PREFLIGHT_CAP:
            missing += 1
            continue
        _v109_ensure_item(warehouse, item_id, mode='single')
        if (item_id in state.get('by_item', {})
                or item_id in state.get('owned', set())):
            ready += 1
        else:
            # Genuine rows not represented in the cheap cache still remain the
            # original builder's decision; never fabricate a successful count.
            try:
                getter = getattr(warehouse, 'HasItemByItemId', None)
                if callable(getter) and getter(item_id, True):
                    ready += 1
                    continue
            except Exception:
                pass
            missing += 1
    return ready, missing

def _v109_striker_list_preflight(window, kind, previous, action_data=None):
    if not _v109_category_enabled('striker'):
        return False
    avatar, warehouse = _v109_native_avatar()
    if avatar is None or warehouse is None:
        return False
    namespace = getattr(previous, '__globals__', {}) or {}
    util = (namespace.get('hero_data_util')
            or sys.modules.get('gclient.util.hero_data_util'))
    cdata = (namespace.get('cdata_util')
             or sys.modules.get('gclient.util.cdata_util'))
    if util is None:
        return False
    hero_id = _v109_int(getattr(window, 'hero_id', 0), 0)
    action = action_data
    if action is None:
        action = getattr(window, 'action_data', None)
    execution_ids = []
    skin_ids = []
    display_ids = []

    def add_skin(value):
        value = _v109_int(value, 0)
        if value:
            skin_ids.append(value)

    def add_execution(value):
        value = _v109_int(value, 0)
        if value:
            execution_ids.append(value)
            resolver = getattr(util, 'GetSkinItemIdsByExecutionItemId', None)
            if callable(resolver):
                try:
                    for skin_id in list(resolver(value) or ())[:48]:
                        add_skin(skin_id)
                except Exception:
                    pass

    try:
        if kind in ('execution', 'execution-show'):
            add_execution(_v109_field(action, 'execution_item_id', 0))
            if kind == 'execution':
                getter = getattr(util, 'GetAllHeroExecutionProtos', None)
                if not callable(getter) or not hero_id:
                    return False
                rows = getter(hero_id, include_expired=True) or ()
                for row in list(rows)[:192]:
                    add_execution(_v109_field(row, 'execution_item_id', 0))
        elif kind in ('display', 'popup', 'popup-show'):
            action_display = _v109_int(_v109_field(
                action, 'display_item_id', 0), 0)
            if action_display:
                display_ids.append(action_display)
            if kind == 'display':
                getter = getattr(util, 'GetAllHeroAppearanceAniItemIds', None)
                if not callable(getter) or not hero_id:
                    return False
                rows = getter(hero_id, include_expired=True) or ()
                for row in list(rows)[:192]:
                    display_ids.append(_v109_int(_v109_field(
                        row, 'display_item_id', 0), 0))
        else:
            return False

        effective = 0
        resolver = getattr(util, 'GetEffectiveSkinItemId', None)
        if callable(resolver) and hero_id:
            try:
                effective = resolver(hero_id)
            except Exception:
                effective = 0
        add_skin(effective)
        add_skin(_v109_striker_info_item(avatar, hero_id))
        add_skin(_v109_striker_actual_skin(avatar, hero_id))

        if kind in ('popup', 'popup-show'):
            exclusive = _v109_int(_v109_field(
                action, 'exclusive_aa_skin_id', 0), 0)
            if exclusive:
                add_skin(exclusive)
                level = _v109_striker_level_info(exclusive)
                all_levels = getattr(cdata, 'BaseItemId2AllLevelItems', None)
                if level and callable(all_levels):
                    try:
                        for skin_id in list(all_levels(level[0]) or ())[:48]:
                            add_skin(skin_id)
                    except Exception:
                        pass
            else:
                action_id = _v109_field(action, 'id', '') or ''
                try:
                    action_hero = int(str(action_id).split('.')[0])
                except Exception:
                    action_hero = 0
                common = _v109_int(getattr(util, 'COMMON_HERO_ID', 0), 0)
                if not action_hero:
                    action_hero = common
                if action_hero and action_hero != common:
                    hero_ids = [action_hero]
                else:
                    chooser = getattr(cdata, 'GetAllHeroChooseList', None)
                    hero_ids = (list(chooser() or ())[:64]
                                if callable(chooser) else [])
                skin_getter = getattr(util, 'GetAllHeroSkinItemIds', None)
                origin_getter = getattr(util, 'GetHeroOriginSkin', None)
                if not callable(skin_getter):
                    return False
                for hid in hero_ids:
                    hid = _v109_int(hid, 0)
                    if not hid:
                        continue
                    try:
                        rows = skin_getter(hid, include_expired=True) or ()
                    except Exception:
                        continue
                    for row in list(rows)[:192]:
                        add_skin(_v109_field(row, 'skin_item_id', 0))
                    if callable(origin_getter):
                        try:
                            add_skin(origin_getter(hid))
                        except Exception:
                            pass

        # Execution/display ownership is required first; linked/effective skins
        # then satisfy the pair and popup predicates in the same original call.
        ordered = execution_ids + display_ids + skin_ids
        ready, missing = _v109_striker_preflight_native(warehouse, ordered)
        _v109_log(('striker-sync-preflight', kind, hero_id, ready, missing),
                  'Striker synchronous list preflight kind=%s hero=%d ready=%d unresolved=%d candidates=%d'
                  % (kind, hero_id, ready, missing, len(ordered)), 2)
        return missing == 0
    except Exception as exc:
        _v109_log(('striker-sync-preflight-error', kind, repr(exc)),
                  'Striker synchronous list preflight kind=%s guarded error=%r'
                  % (kind, exc), 1)
        return False

def _v109_striker_list_factory(previous, kind):
    def wrapper(self, *args, **kwargs):
        data = kwargs.get('data')
        if data is None and len(args) >= 3:
            data = args[2]
        try:
            _v109_striker_list_preflight(self, kind, previous, data)
        except Exception:
            pass
        return previous(self, *args, **kwargs)
    return wrapper

def _v109_striker_execution_factory(previous):
    def wrapper(self, *args, **kwargs):
        genuine = previous(self, *args, **kwargs)
        try:
            if not _v109_striker_local_combat(self):
                return genuine
            avatar, _warehouse = _v109_native_avatar()
            hero_id = _v109_striker_current_hero(self) or _v109_striker_current_hero(avatar)
            item_id = _v109_striker_selected_execution(avatar, hero_id)
            if not item_id:
                return genuine
            module = sys.modules.get(
                'gclient.gameplay.logic_base.entities.combatavatarmembers.cimp_execute')
            namespace = getattr(previous, '__globals__', {})
            replace = (namespace.get('GetReplaceExecuteItemId')
                       or getattr(module, 'GetReplaceExecuteItemId', None))
            if callable(replace):
                return replace(item_id)
        except Exception:
            pass
        return genuine
    return wrapper

def _v109_striker_team_factory(previous):
    def wrapper(self, *args, **kwargs):
        avatar = None
        member = None
        old = _V109_MISSING
        try:
            if getattr(self, 'is_self_join', False):
                avatar, _warehouse = _v109_native_avatar()
                hero_id = _v109_striker_current_hero(avatar)
                item_id, linked, default_item = _v109_striker_team_display(
                    avatar, hero_id)
                player_id = getattr(avatar, 'id', None)
                members = getattr(getattr(avatar, 'team', None), 'member_dict', None)
                current_member = (members.get(player_id)
                                  if player_id is not None and members is not None
                                  else None)
                current = (current_member.get('display_item_id', _V109_MISSING)
                           if current_member is not None else _V109_MISSING)
                event_type = args[0] if args else kwargs.get('event_type')
                _v109_log(('striker-team-event', repr(event_type), hero_id,
                           item_id, repr(current)),
                          'Striker Join Team event=%r self_join=True hero=%d '
                          'selected=%d linked=%s current=%r'
                          % (event_type, hero_id, item_id, linked, current), 2)
                member = current_member if item_id else None
                if member is not None:
                    old = member.get('display_item_id', _V109_MISSING)
                    genuine_old = (old is not _V109_MISSING and old
                                   and old != default_item and old != item_id
                                   and not _v109_injected_record(old))
                    if linked and genuine_old:
                        # Genuine server/team state beats an inferred linked
                        # action. Explicit native selections keep the existing
                        # local completion behavior.
                        _v109_log(('striker-team-genuine', hero_id, old, item_id),
                                  'Striker Join Team Action preserved genuine '
                                  'team item=%r hero=%d' % (old, hero_id), 2)
                        member = None
                        old = _V109_MISSING
                    else:
                        member['display_item_id'] = item_id
                        download = globals().get('_v816_try_dlc_download')
                        try:
                            result = (download(item_id, [])
                                      if callable(download) else ['unavailable'])
                        except Exception as exc:
                            result = ['guarded', repr(exc)]
                        _v109_log(('striker-team-display', hero_id, item_id),
                                  'Striker Join Team Action hero=%d item=%d '
                                  'source=%s supplied to official self-join consumer; '
                                  'authentic DLC result=%r gate unchanged'
                                  % (hero_id, item_id,
                                     'skin-linked' if linked else 'selected', result), 2)
        except Exception:
            member = None
            old = _V109_MISSING
        try:
            return previous(self, *args, **kwargs)
        finally:
            if member is not None:
                try:
                    if old is _V109_MISSING:
                        del member['display_item_id']
                    else:
                        member['display_item_id'] = old
                except Exception:
                    pass
    return wrapper

def _v109_striker_postmatch_factory(previous):
    def wrapper(self, *args, **kwargs):
        data = None
        old = _V109_MISSING
        try:
            avatar, _warehouse = _v109_native_avatar()
            hero_id = _v109_striker_current_hero(avatar)
            item_id = _v109_striker_selected_display(avatar, hero_id)
            getter = getattr(self, '_GetMvpCombatData', None)
            candidate = getter() if item_id and callable(getter) else None
            player_id = getattr(avatar, 'id', None)
            mvp_id = candidate.get('id') if candidate is not None else None
            same_player = (player_id is not None and mvp_id is not None
                           and (mvp_id == player_id or _v109_int(mvp_id, 0) == _v109_int(player_id, -1)))
            if candidate is not None and same_player:
                data = candidate
                old = data.get('display_item_id', _V109_MISSING)
                data['display_item_id'] = item_id
                _v109_log(('striker-postmatch-display', hero_id, item_id),
                          'Striker post-match action hero=%d item=%d supplied with official DLC gate intact'
                          % (hero_id, item_id), 2)
        except Exception:
            data = None
            old = _V109_MISSING
        try:
            return previous(self, *args, **kwargs)
        finally:
            if data is not None:
                try:
                    if old is _V109_MISSING:
                        del data['display_item_id']
                    else:
                        data['display_item_id'] = old
                except Exception:
                    pass
    return wrapper

def _v109_local_equip(owner, rpc, params, persist=True):
    """Complete one injected item's native equip locally; never genuine rows."""
    rec = None
    item_index = -1
    for index, value in enumerate(params):
        rec = _v109_injected_record(value)
        if rec is not None:
            item_index = index
            break
    if rec is None:
        return False
    item_id, category, item = rec
    row = getattr(item, 'item_proto', None) or _v109_row(item_id)
    guid = getattr(item, 'guid', None)
    panpan_before_guid = (getattr(owner, 'arm_panpan', '')
                          if rpc == 'ApplyPanpan' else '')
    # v10.12.2 unlock-trim: the ApplyMelee branch is gone with the Melee
    # section. No melee item can be injected any more, so this local-equip path
    # only serves the PlayPal / emote / Striker RPCs that remain.
    operations = []

    def one_attr(name, value):
        operations.append(('attr', name, value))

    def one_map(name, key, value):
        operations.append(('map', (name, key), value))

    def one_obj(name, key, field, value):
        operations.append(('obj', (name, key, field), value))

    if rpc == 'ArmVehicleSkin' and len(params) >= 2:
        one_map('vehicle_skins', params[1], item_id)
    elif rpc in ('ArmGunSkin', 'ArmGunGuise') and len(params) >= 2:
        gun_id = params[0]
        # Official IGunInfo skin/guise template IDs are getter-only computed
        # properties.  Mutate only the stored item/random fields; attempting to
        # assign the derived properties aborts native equip on getter-only
        # implementations and can never be a substitute for visual readback.
        if rpc == 'ArmGunSkin':
            one_obj('gun_infos', gun_id, 'skin_item_id', item_id)
            if len(params) > 3:
                one_obj('gun_infos', gun_id, 'skin_random', params[3])
        else:
            one_obj('gun_infos', gun_id, 'guise_item_id', item_id)
            if len(params) > 3:
                one_obj('gun_infos', gun_id, 'guise_random', params[3])
    elif rpc in ('ArmHeroSkin', 'ArmLowLevelSkin',
                 'ArmSkinExecuteItem', 'ArmDisplayItem'):
        # These have dedicated sequence/nested-list handlers in the RPC gate.
        return False
    elif rpc == 'ArmHeroTransform' and len(params) == 2:
        if item_index != 1 or _v109_int(params[1], 0) != item_id:
            return False
        binding = _v109_striker_transform_binding(item_id)
        if binding is None or binding[0] != _v109_int(params[0], 0):
            _v109_log(('striker-transform-binding', item_id),
                      'Striker transform item=%d has no matching official binding; withheld'
                      % item_id, 2)
            return False
        operations.append(('hero_map', (
            'hero_infos', binding[0], 'skin_transform_item_map', binding[1]), item_id))
    elif rpc in ('SetHeroSkinEffectShow',
                 'SetHeroSkinSlideEffectVisibility') and len(params) == 2:
        if item_index != 0:
            return False
        map_name = ('hero_skin_effect_show' if rpc == 'SetHeroSkinEffectShow'
                    else 'hero_skin_slide_effect_visibility')
        one_map(map_name, item_id, params[1])
    elif rpc == 'ArmHeroEmo':
        operations = _v109_emote_equip_plan(
            owner, params, item_index, item_id)
        if not operations:
            _v109_emote_probe(owner, params, 'unrecognized-equip')
            _v109_log(('emote-unrecognized', item_id, len(params)),
                      'EMOTE item=%d equip shape unrecognized; original RPC preserved'
                      % item_id, 1)
            return False
    elif rpc == 'ArmSkyBox':
        slot = None
        for index, value in enumerate(params):
            if index == item_index:
                continue
            number = _v109_int(value, -1)
            if 0 <= number <= 64:
                slot = number
                break
        if slot is None:
            return False
        one_map('skybox_info', slot, item_id)
    elif rpc == 'ApplyPanpan':
        # Official direct selection is CallServer('ApplyPanpan', guid).
        # Never confuse it with the separate random-favorite RPC/flow.
        if item_index != 0 or len(params) != 1:
            return False
        one_attr('arm_panpan', guid)
        if getattr(owner, 'arm_panpan_random', _V109_MISSING) \
                is not _V109_MISSING:
            one_attr('arm_panpan_random', False)
    elif rpc in ('ArmBombSkin', 'ArmMedicineSkin') and len(params) >= 2:
        one_map('bomb_skins' if rpc == 'ArmBombSkin' else 'medicine_skins',
                params[1], item_id)
    elif rpc == 'ApplyDeathBoxSkin':
        one_attr('death_box_skin_id', item_id)
    elif rpc == 'SetAircraftSkin':
        one_attr('aircraft_skin', item_id)
    elif rpc == 'SetParachuteSkin':
        # Official order: clear the aircraft slot, then set parachute.
        if not _v109_sky_clear_aircraft(owner, rpc):
            return False
        one_attr('parachute_skin', item_id)
    elif rpc == 'SetSkydiveSkin':
        if not _v109_sky_clear_aircraft(owner, rpc):
            return False
        one_attr('skydive_skin', item_id)
    elif rpc == 'ApplyTrailingSkin':
        if not _v109_sky_clear_aircraft(owner, rpc):
            return False
        one_attr('trailing_skin_item_id', item_id)
    elif rpc == 'SetAirDropItem':
        one_attr('airdrop_skin', item_id)
    elif rpc == 'SetVoicePackage':
        one_attr('voice_package', item_id)
    elif rpc == 'ArmBanner':
        one_attr('banner_item_id', item_id)
    elif rpc == 'ArmHallBackground':
        one_attr('hall_background_item_id', item_id)
    elif rpc == 'ArmHallMusic':
        one_attr('hall_music', item_id)
    elif rpc == 'SetNameFrame':
        one_attr('name_frame', item_id)
    elif rpc == 'ChangeHeadFrame':
        one_attr('head_frame', item_id)
    elif rpc == 'ChangeCardBackground':
        one_attr('card_background', item_id)
    elif rpc == 'ChangeHomepageBackground':
        one_attr('homepage_background', item_id)
    elif rpc == 'UseChatBubbles':
        one_attr('chat_bubbles_item_id', item_id)
    else:
        return False
    cosmetic_slot = (_v109_cosmetic_slot(rpc, params)
                     if rpc in _V109_COSMETIC_RPC_CODES else None)
    if rpc in _V109_COSMETIC_RPC_CODES and cosmetic_slot is None:
        return False
    if not _v109_apply_equip(item_id, owner, operations):
        return False
    if rpc == 'ApplyPanpan':
        verified, observed = _v109_panpan_readback(owner, item_id, guid)
        if not verified:
            _v109_restore_item(_v109_state, item_id)
            _v109_panpan_notify(owner, guid)
            _v109_log(('playpal-equip-readback-mismatch', item_id),
                      'native PlayPal item=%d armed/direct/resolved/random=%r mismatch; genuine baseline restored'
                      % (item_id, observed), 2)
            return False
        notified = _v109_panpan_notify(owner, panpan_before_guid)
        _v109_log(('playpal-equip-readback', item_id, notified),
                  'native PlayPal equipped item=%d armed/direct/resolved/random=%r notify=%s'
                  % (item_id, observed, notified), 1)
    if rpc in ('ArmGunSkin', 'ArmGunGuise'):
        # A native CGunInfo setter is not acceptance evidence.  Read back every
        # stored field, then independently verify the official computed template
        # getter against the authentic nested lobby row.  Never write or restore
        # that derived property directly.  Any mismatch restores the genuine
        # baseline; the gun RPC gate below also withholds the injected GUID.
        observed = []
        matched = True
        for kind, key, expected in operations:
            ok, actual = _v109_path_get(owner, kind, key)
            observed.append(actual)
            matched = matched and ok and actual == expected
        template_kind = 'skin' if rpc == 'ArmGunSkin' else 'guise'
        template_field = template_kind + '_template_id'
        template_row = _v109_field(row, template_kind, {}) or {}
        expected_template = _v109_int(
            _v109_field(template_row, 'template_id', 0), 0)
        ok, actual_template = _v109_path_get(
            owner, 'obj', ('gun_infos', params[0], template_field))
        observed.append(actual_template)
        matched = (matched and ok and expected_template > 0
                   and actual_template == expected_template)
        if not matched:
            _v109_restore_item(_v109_state, item_id)
            _v109_log(('gun-equip-readback-mismatch', rpc, item_id),
                      'native gun equip RPC=%s item=%d readback=%r mismatch; genuine baseline restored'
                      % (rpc, item_id, observed), 2)
            return False
        _v109_log(('gun-equip-readback', rpc, item_id),
                  'native gun equip RPC=%s item=%d readback=%r'
                  % (rpc, item_id, observed), 2)
    if rpc in ('ArmHeroTransform', 'SetHeroSkinEffectShow',
               'SetHeroSkinSlideEffectVisibility'):
        if not _v109_striker_verify(item_id, owner, operations, rpc):
            return False
    if rpc == 'ArmHeroEmo':
        _v109_emote_remember_pick(item_id, operations, persist=persist)
    elif rpc == 'ApplyPanpan':
        _v109_panpan_remember_pick(item_id, persist=persist)
    elif rpc in _V109_COSMETIC_RPC_CODES and persist:
        _v109_cosmetic_remember_pick(
            rpc, cosmetic_slot, item_id, persist=True)
    _v109_log(('local-equip', rpc, item_id),
              'local equip RPC=%s item=%d category=%s' % (rpc, item_id, category), 1)
    if category in ('vehicle', 'other'):
        # These families have no model readback of their own (unlike guns and
        # hero skins); the official setters are plain avatar fields, so the
        # stored value IS the acceptance evidence.  Print it so the next device
        # log shows exactly what landed per slot.
        observed = []
        for kind, key, expected in operations:
            ok, actual = _v109_path_get(owner, kind, key)
            observed.append((key, actual, ok and actual == expected))
        _v109_log(('slot-readback', rpc, item_id),
                  'native slot readback RPC=%s item=%d category=%s values=%r'
                  % (rpc, item_id, category, observed), 2)
    # v10.12.2-lagfix-r1: "equipped but did not work" on device.
    #
    # Writing the slot is only half of an equip.  The other half is what the
    # game's own consumers READ back out of that slot when they build the
    # visual - GetAircraftItemList / GetAirDropItemList / GetTrailingItemList /
    # GetDeathBoxItemList in WarehouseItemWindow (warehouse_item_methods.txt),
    # and the matching Arm*/Apply* state in a match.  If the write lands in a
    # field the consumer does not read, the RPC still reports success while
    # nothing changes on screen - exactly the report.
    #
    # So resolve the SAME slot through the official getter (when one exists)
    # and log stored-vs-consumed.  No guessing, no rewriting: this is a probe
    # that makes the next log decisive.
    try:
        getter_name = _V109_COSMETIC_READBACK_GETTERS.get(rpc)
        if getter_name and owner is not None:
            getter = getattr(owner, getter_name, None)
            if callable(getter):
                consumed = None
                try:
                    consumed = getter()
                except Exception as exc:
                    consumed = 'err=%r' % (exc,)
                _v109_log(('slot-consumer', rpc, item_id),
                          'native slot consumer RPC=%s item=%d getter=%s '
                          'consumed=%r stored=%r'
                          % (rpc, item_id, getter_name,
                             consumed,
                             [entry[1] for entry in observed]), 2)
            else:
                _v109_log(('slot-consumer-missing', rpc, item_id),
                          'native slot consumer RPC=%s item=%d getter=%s '
                          'absent on %s'
                          % (rpc, item_id, getter_name,
                             type(owner).__name__), 2)
    except Exception:
        pass
    return True

# Exact official PlayerAvatarMember entry points.  The item/GUID position is
# method-specific: intercepting every integer would break gun/equip/slot IDs.
# ArmPartGuise is deliberately absent; its nested dictionary is not this RPC's
# flat item contract and must retain the original implementation.
# v10.12.2-lagfix-r1: official READ side of each cosmetic slot. Used only by
# the consumer probe above; nothing is written from this table.
_V109_COSMETIC_READBACK_GETTERS = {
    'SetSkydiveSkin': 'GetSkydiveSkinItemId',
    'SetParachuteSkin': 'GetParachuteSkinItemId',
    'SetAircraftSkin': 'GetAircraftSkinItemId',
    'ApplyTrailingSkin': 'GetTrailingSkinItemId',
    'SetAirDropItem': 'GetAirDropItemId',
    'ApplyDeathBoxSkin': 'GetDeathBoxSkinItemId',
    'ArmVehicleSkin': 'GetVehicleSkinItemId',
    'ArmBombSkin': 'GetBombSkinItemId',
    'ArmMedicineSkin': 'GetMedicineSkinItemId',
}

_V109_MEMBER_METHODS = {
    # v10.12.2 unlock-trim: ArmGunSkin / ArmGunGuise are retired with the
    # weapon unlock section, so the member hook map no longer declares them.
    'ArmVehicleSkin': ('ArmVehicleSkin', 0, ('item_id', 'vehicle_type')),
    'ArmBombSkin': ('ArmBombSkin', 0, ('item_id', 'equip_id')),
    'ArmMedicineSkin': ('ArmMedicineSkin', 0, ('item_id', 'equip_id')),
    'ApplyDeathBoxSkin': ('ApplyDeathBoxSkin', 0, ('guid',)),
    'ArmHeroSkin': ('ArmHeroSkin', 1, ('hero_id', 'skin_item_id')),
    'SetNameFrame': ('SetNameFrame', 0, ('item_id',)),
    'SetAvatarHallMusic': ('ArmHallMusic', 0, ('item_id',)),
    'SetAvatarHallBackground': ('ArmHallBackground', 0, ('item_id',)),
    'ChangeHeadFrame': ('ChangeHeadFrame', 0, ('head_frame_item_id',)),
    'ChangeCardBg': ('ChangeCardBackground', 0, ('card_bg_item_id',)),
    'ChangeHomepageBackground': (
        'ChangeHomepageBackground', 0, ('homepage_background_item_id',)),
    'ChangeChatBubble': ('UseChatBubbles', 0, ('chat_bubbles_item_id',)),
}

def _v109_member_factory(previous, method):
    rpc, item_index, names = _V109_MEMBER_METHODS[method]

    def wrapper(*args, **kwargs):
        if not args:
            return previous(*args, **kwargs)
        owner = args[0]
        injected_any = None
        for value in tuple(args[1:]) + tuple(kwargs.values()):
            try:
                injected_any = _v109_injected_record(value)
            except Exception:
                injected_any = None
            if injected_any is not None:
                break
        params = []
        for index, name in enumerate(names):
            if index + 1 < len(args):
                value = args[index + 1]
            elif name in kwargs:
                value = kwargs[name]
            else:
                break
            params.append(value)
        if len(params) <= item_index:
            if injected_any is not None:
                _v109_log(('member-malformed-withheld', method, injected_any[0]),
                          'native member=%s item=%d malformed local-only call withheld'
                          % (method, injected_any[0]), 2)
                return None
            return previous(*args, **kwargs)
        record = _v109_injected_record(params[item_index])
        try:
            if record is None and injected_any is None and _v109_any_enabled():
                warehouse = _v109_method_warehouse(owner)
                state = _v109_prepare(warehouse, defer=True)
                if state is not None and not state.get('busy'):
                    _v109_ensure_item(
                        warehouse, params[item_index], mode='single')
                record = _v109_injected_record(params[item_index])
        except Exception as exc:
            _v109_log(('member-ensure', method, repr(exc)),
                      'native member=%s injected-item preflight error=%r'
                      % (method, exc), 1)
        if record is None:
            if injected_any is not None:
                _v109_log(('member-position-withheld', method, injected_any[0]),
                          'native member=%s item=%d appeared outside the official item position; call withheld'
                          % (method, injected_any[0]), 2)
                return None
            return previous(*args, **kwargs)
        # Once a local-only record is identified, every outcome is terminal.
        # In particular, a malformed call must not leak its GUID upstream.
        unsupported = (len(args) - 1 > len(names)
                       or any(key not in names for key in kwargs))
        completed = False
        try:
            if not unsupported:
                if rpc == 'ArmHeroSkin':
                    completed = _v109_striker_hero_skin(
                        owner, tuple(params), persist=True)
                else:
                    completed = _v109_local_equip(
                        owner, rpc, tuple(params), persist=True)
        except Exception as exc:
            _v109_log(('member-equip-error', method, repr(exc)),
                      'native member=%s local completion error=%r'
                      % (method, exc), 1)
        if not completed:
            _v109_log(('member-equip-withheld', method, record[0], unsupported),
                      'native member=%s item=%d local completion failed unsupported=%s; injected value withheld'
                      % (method, record[0], unsupported), 2)
        return None
    return wrapper

def _v109_call_server_factory(previous):
    def wrapper(*args, **kwargs):
        if len(args) >= 2:
            owner, rpc, params = args[0], args[1], args[2:]
            if isinstance(rpc, str):
                if rpc in ('PlayEmote', 'TeamShowEmote'):
                    # Official local playback already owns these broadcasts.
                    # Observe exactly one original call; never repeat it or
                    # mistake a return value for teammate/second-client proof.
                    try:
                        result = previous(*args, **kwargs)
                    except Exception as exc:
                        _v109_log(('emote-broadcast-exception', rpc,
                                   type(exc).__name__),
                                  'native emote broadcast RPC=%s params=%r raised=%r; visibility unverified'
                                  % (rpc, params, exc), 2)
                        raise
                    _v109_log(('emote-broadcast-result', rpc,
                               tuple(repr(value) for value in params),
                               repr(result)),
                              'native emote broadcast RPC=%s params=%r original_result=%r; one official call, second-client visibility unverified'
                              % (rpc, params, result), 2)
                    return result
                if rpc == 'ArmHeroEmo':
                    _v109_emote_probe(owner, params, 'PlayerAvatar.CallServer')
                if rpc not in _V109_ACTIVE_LOCAL_RPCS:
                    # Sequential equip repairs: genuine RPCs always pass through,
                    # but a not-yet-mapped injected GUID must never reach the
                    # server.  Its native list row remains local and removable.
                    if any(_v109_injected_record(value) is not None
                           for value in params):
                        _v109_log(('deferred-local-rpc', rpc),
                                  'local equip RPC=%s is pending scoped consumer repair; injected GUID withheld'
                                  % rpc, 1)
                        return None
                    return previous(*args, **kwargs)
                if rpc == 'PanpanHallPlaying':
                    try:
                        if _v109_panpan_hall_playing(owner, params):
                            return None
                    except Exception as exc:
                        _v109_log(('playpal-wheel-rpc-error', repr(exc)),
                                  'native PlayPal wheel RPC guarded error=%r'
                                  % (exc,), 1)
                        if any(_v109_injected_record(value) is not None
                               for value in params):
                            return None
                if rpc == 'ArmHeroTransform':
                    # Official zero unequip is genuine and must still reach the
                    # server; only matching local entries are cleared locally.
                    _v109_striker_transform_zero(owner, params)
                if rpc == 'ArmLowLevelSkin':
                    if _v109_striker_low_level(owner, params):
                        return None
                if rpc == 'ArmHeroSkin':
                    if _v109_striker_hero_skin(owner, params):
                        return None
                if rpc in ('ArmSkinExecuteItem', 'ArmDisplayItem'):
                    engaged, genuine_entries = _v109_striker_action_rpc(
                        owner, rpc, params)
                    if engaged:
                        if genuine_entries:
                            forward_args = ((owner, rpc, genuine_entries)
                                            + tuple(args[3:]))
                            return previous(*forward_args, **kwargs)
                        return None
                if (rpc in ('ArmGunSkin', 'ArmGunGuise')
                        and any(_v109_injected_record(value) is not None
                                for value in params)):
                    # Gun success and failure are both local terminal outcomes.
                    # Never fall through to a server RPC with a local-only GUID.
                    if not _v109_local_equip(owner, rpc, params):
                        _v109_log(('gun-equip-withheld', rpc),
                                  'native gun equip RPC=%s failed local validation; injected GUID withheld'
                                  % rpc, 2)
                    return None
                if (rpc in ('ArmHeroTransform', 'SetHeroSkinEffectShow',
                            'SetHeroSkinSlideEffectVisibility')
                        and any(_v109_injected_record(value) is not None
                                for value in params)):
                    # Positive Striker transform/settings outcomes are local
                    # terminal too: validation failure must never leak the ID.
                    if not _v109_local_equip(owner, rpc, params):
                        _v109_log(('striker-equip-withheld', rpc),
                                  'Striker RPC=%s failed local validation; injected item withheld'
                                  % rpc, 2)
                    return None
                if (rpc == 'ApplyPanpan' and len(params) == 1
                        and any(_v109_injected_record(value) is not None
                                for value in params)):
                    # A field write is not PlayPal acceptance.  The local
                    # completion above verifies the official resolved item;
                    # failure is terminal and must not leak our GUID upstream.
                    try:
                        completed = _v109_local_equip(owner, rpc, params)
                    except Exception as exc:
                        completed = False
                        _v109_log(('local-equip-error', rpc, repr(exc)),
                                  'local equip RPC=%s guarded error=%r'
                                  % (rpc, exc), 1)
                    if not completed:
                        _v109_log(('playpal-equip-withheld',),
                                  'native PlayPal local validation failed; injected GUID withheld', 2)
                    return None
                if rpc in _V109_LOCAL_RPCS:
                    try:
                        if _v109_local_equip(owner, rpc, params):
                            return None
                    except Exception as exc:
                        _v109_log(('local-equip-error', rpc, repr(exc)),
                                  'local equip RPC=%s guarded error=%r' % (rpc, exc), 1)
                else:
                    try:
                        if any(_v109_injected_record(value) is not None
                               for value in params):
                            _v109_log(('unmapped-local-rpc', rpc),
                                      'injected item reached unmapped RPC=%s argc=%d; original preserved'
                                      % (rpc, len(params)), 1)
                    except Exception:
                        pass
                if (rpc in _V109_COSMETIC_RPC_CODES
                        and (rpc not in _V109_STRIKER_PERSIST_RPCS
                             or rpc == 'ArmHeroTransform')
                        and not any(_v109_injected_record(value) is not None
                                    for value in params)):
                    cosmetic_slot = _v109_cosmetic_slot(rpc, params)
                    if cosmetic_slot is not None:
                        _v109_cosmetic_remember_pick(
                            rpc, cosmetic_slot, 0)
                        _v109_cosmetic_forget_baselines(
                            owner, rpc, cosmetic_slot)
                if rpc == 'ApplyMelee':
                    # Empty/random is a genuine server request.  Retire only
                    # our current local GUID first; a later genuine GUID wins.
                    if params and not params[0]:
                        _v109_melee_clear_local(owner)
                    # Reaching the genuine handler retires our saved local pick.
                    _v109_melee_remember_pick(0)
                elif rpc == 'ApplyPanpan' and not any(
                        _v109_injected_record(value) is not None
                        for value in params):
                    # A genuine direct pick/unequip retires the injected baseline.
                    _v109_panpan_remember_pick(0)
        return previous(*args, **kwargs)
    return wrapper

def _v109_native_arm_takeover(category):
    """Native Vault selection wins over the older menu-forced preview paint."""
    try:
        if not _v109_category_enabled(category):
            return False
        if category == 'melee':
            item_id = _v109_int(_V109_MELEE_SAVED.get('item_id'), 0) or \
                _v109_config_pick('iNativeMelee')
            record = _v109_injected_record(item_id) if item_id else None
            if record and record[1] == 'melee':
                return True
        return not bool(_hero_in_match())
    except Exception:
        return False

def _v109_native_equip_takeover(equip_id):
    try:
        melee = equip_id in (globals().get('WEP_MELEE_IDS') or {})
        return _v109_native_arm_takeover('melee' if melee else 'weapon')
    except Exception:
        return False

def _v109_remove_guid(warehouse, state, guid):
    tracked = state.get('injected', {}).get(guid)
    if not tracked:
        return False
    item_id, category, expected = tracked
    _v109_restore_item(state, item_id)
    removed = False
    try:
        current = warehouse.get(guid)
        # Never delete a server item which may have replaced our local GUID.
        if current is expected:
            del warehouse[guid]
            _v109_invalidate_item_index(warehouse)
            removed = True
    except Exception as exc:
        _v109_log(('remove-error', guid, repr(exc)),
                  'remove guid=%s item=%s failed: %r' % (guid, item_id, exc), 1)
        return None                 # keep tracking so the next read retries
    state['injected'].pop(guid, None)
    if state.get('by_item', {}).get(item_id) == guid:
        state['by_item'].pop(item_id, None)
        state.get('owned', set()).discard(item_id)
    return removed

def _v109_sync_state(warehouse, state):
    """Apply a config edge before any native read; unchanged calls are cheap."""
    signature = _v109_signature()
    if state.get('sig') == signature:
        return 0
    previous = state.get('sig')
    state['sig'] = signature
    if previous is None:
        return 0
    state['jobs'][:] = []
    state['pending'].clear()
    _V109_STRIKER_COMBAT_PENDING.clear()
    state['failed'].clear()
    state['completed'].clear()
    state['owned_at'] = 0.0
    state['warehouse'] = None
    if not _v109_category_enabled('melee'):
        visual_restore = globals().get('_v109_melee_visual_restore_all')
        if callable(visual_restore):
            visual_restore('category-off')
    removed = 0
    cleanup_failed = False
    # r89: THIS was the "die and respawn and everything reverts" bug.
    #
    # The r85 fix below only guarded _v109_clear_saved_picks (the config
    # writer).  This loop ABOVE it is a different destructive pass: it evicts
    # the injected item records out of the warehouse whenever
    # `not _v109_category_enabled(category)` - and that predicate returns False
    # for ANY exception and for any category missing from its table.
    #
    # Death/rebirth is exactly when that happens: debug-21 shows the restore
    # count 16 -> 19 -> ... -> 33 and then COLLAPSING to 24 at each respawn
    # ("[V79] respawn CombatAvatar #N -> restore re-armed (restored=24)"),
    # while "[CUNLOCK] restored 16 saved native cosmetic pick(s)" restarts the
    # climb afterwards.  The config still holds the picks (next match restores
    # 32), but the in-memory records were evicted, so the equipped items are
    # not in the warehouse the game reads and everything falls back to
    # default - which is precisely "when I die and respawn all those unlocks
    # stop working".
    #
    # Only a POSITIVE off may evict.  Same rule as the config writer, because
    # the cost of being wrong is the same: the user's equip disappears.
    _confirmed_evict = globals().get('_v109_confirmed_off')
    for guid, (item_id, category, expected) in list(
            state.get('injected', {}).items()):
        _off = False
        if callable(_confirmed_evict):
            try:
                _off = bool(_confirmed_evict(category))
            except Exception:
                _off = False
        if _off:
            result = _v109_remove_guid(warehouse, state, guid)
            cleanup_failed = cleanup_failed or result is None
            removed += int(bool(result))
    # r85: only run the destructive cleanup on a CONFIRMED off.  The old
    # `not _v109_category_enabled(...)` fired on a transient False - an
    # exception, or sync_attrs not yet populated - and wiped the saved picks,
    # which is why the restore count decayed inside a single session
    # (20 -> 23 -> 25 -> 28 -> 31 -> 33 -> 32 -> 18 on device) and why unlocks
    # reverted to default until the next match.  The helper itself re-checks;
    # this is the second lock, because the cost of being wrong is deleting a
    # choice the user made.
    _confirmed = globals().get('_v109_confirmed_off')
    if callable(_confirmed):
        for _cat in ('emote', 'melee', 'playpal', 'weapon', 'vehicle',
                     'profile', 'other', 'striker'):
            if _confirmed(_cat):
                _v109_clear_saved_picks(_cat)
        _V109_STRIKER_PENDING.clear()
        _V109_STRIKER_MODEL_PENDING.clear()
    if cleanup_failed:
        # Keep the previous signature so the next native read retries instead
        # of forgetting a still-present injected GUID.
        state['sig'] = previous
    if removed:
        _v109_log(('cleanup', state.get('token'), signature, removed),
                  'disabled categories removed=%d; genuine owned items untouched'
                  % removed, 1)
    return removed

def _v109_create_native(item_id):
    """Construct a real IHallItem with an isolated, non-expiring prototype.

    IHallItem.item_proto normally resolves the shared lobby_item_data row.
    Mutating that row would also rewrite genuine inventory objects.  Instead,
    retain the native object's documented ``(item_id, proto)`` override with a
    deep copy belonging only to this injected GUID.  Prototype/activity/season
    expiry is cleared on that copy; the authoritative catalog is never edited.
    """
    module = sys.modules.get('gshare.ihall_item')
    creator = getattr(module, 'CreateHallItems', None) if module else None
    if not callable(creator):
        raise RuntimeError('native CreateHallItems unavailable')
    created = creator(item_id, 1, {'expire_time': 0})
    if not created:
        return None
    item = list(created)[0]
    if _v109_int(getattr(item, 'item_id', 0), 0) != item_id:
        raise ValueError('native item_id mismatch')
    guid = getattr(item, 'guid', None)
    if not guid:
        raise ValueError('native item has no GUID')
    authentic = getattr(item, 'item_proto', None)
    if authentic is None:
        raise ValueError('native item lost its authentic lobby row')
    try:
        copied = __import__('copy').deepcopy(authentic)
    except Exception as exc:
        raise ValueError('native prototype cannot be isolated: %r' % (exc,))
    if copied is authentic:
        raise ValueError('native prototype copy aliases the authentic row')
    # v10.12.2-lagfix-r1: DO NOT INVENT an expiry field.
    #
        # This used to write `copied['end_time'] = 0`.  The r1/r5 device logs (see the R*_FIXES.md changelogs)
    for key in ('end_time', 'bind_activity', 'bind_qualifying',
                'expire_not_del'):
        try:
            if isinstance(copied, dict):
                if key in copied:
                    del copied[key]
            else:
                try:
                    del copied[key]
                except Exception:
                    try:
                        delattr(copied, key)
                    except Exception:
                        pass
        except Exception as exc:
            raise ValueError('native prototype expiry field=%s failed: %r'
                             % (key, exc))
    # This is IHallItem's own cached-prototype representation, not a new item
    # type or ownership spoof.  Verify the property actually retained it.
    item._item_proto = (item_id, copied)
    if getattr(item, 'item_proto', None) is not copied:
        raise ValueError('native item rejected its isolated prototype')
    # CreateHallItems owns the native expire_time setter.  If it refused the
    # requested zero value, do not hide that failure with a second forced write.
    if _v109_int(getattr(item, 'expire_time', 0), 0):
        raise ValueError('native factory refused expire_time=0')
    if bool(getattr(item, 'expired', False)):
        raise ValueError('native item is expired after isolated sanitization')
    if not bool(getattr(item, 'is_permanent', False)):
        raise ValueError('native item has no valid permanent contract')
    return item

def _v109_insert(warehouse, state, item_id, category):
    item_id = _v109_int(item_id, 0)
    if not item_id or not _v109_category_enabled(category):
        return False
    if item_id in state.get('by_item', {}):
        return False
    owned = state.get('owned')
    if owned is None:
        owned = _v109_native_item_ids(warehouse)
        state['owned'] = owned
    if item_id in owned:
        return False
    if len(state.get('injected', {})) >= _V109_MAX_TRACKED:
        _v109_log(('cap', state.get('token')),
                  'native injection cap=%d reached' % _V109_MAX_TRACKED, 1)
        return False
    item = None
    guid = None
    try:
        if category == 'melee' and not _v109_melee_equip(_v109_row(item_id)):
            raise ValueError('melee row has no native equip mapping')
        item = _v109_create_native(item_id)
        if item is None:
            raise ValueError('native constructor returned no item')
        guid = getattr(item, 'guid', None)
        if warehouse.get(guid) is not None:
            raise ValueError('native GUID collision')
        warehouse[guid] = item
        if warehouse.get(guid) is not item:
            raise ValueError('warehouse did not retain native item')
        if state.get('busy'):
            # Bulk Timer batches invalidate cheaply; the native list read after
            # the batch rebuilds once.  Do not turn N inserts into N full scans.
            _v109_invalidate_item_index(warehouse)
        elif not _v109_item_index_has(warehouse, item_id, guid):
            # A single ownership/equip read must resolve this GUID before its
            # original native method runs.  Its own read would rebuild anyway.
            raise ValueError('native item_id index did not retain GUID')
        else:
            _v109_log(('native-index', state.get('token'), item_id),
                      'native item=%d category=%s GUID ownership index verified'
                      % (item_id, category), 1)
        state['injected'][guid] = (item_id, category, item)
        state['by_item'][item_id] = guid
        state.setdefault('owned', set()).add(item_id)
        state.get('failed', {}).pop(item_id, None)
        _v109_log(('first-native-item', state.get('token'), category),
                  'native item=%d category=%s created with a real GUID'
                  % (item_id, category), 1)
        return True
    except Exception as exc:
        # If a native setter accepted the value and a later verification/event
        # failed, roll back our partial insertion instead of leaking an
        # untracked unlocked row.
        try:
            if item is not None and guid and warehouse.get(guid) is item:
                del warehouse[guid]
                _v109_invalidate_item_index(warehouse)
        except Exception:
            pass
        state.setdefault('failed', {})[item_id] = time.time()
        _v109_log(('insert', item_id, repr(exc)),
                  'native item=%d category=%s insertion failed: %r'
                  % (item_id, category, exc), 1)
        return False

def _v109_timer_callback(token):
    state = _v109_state
    if state.get('token') != token:
        return False
    state['timer'] = False
    warehouse = _v109_state_warehouse(state)
    if warehouse is None:
        state['jobs'][:] = []
        state['pending'].clear()
        return False
    try:
        _v109_sync_state(warehouse, state)
        return _v109_process(warehouse, state)
    except Exception as exc:
        _v109_log(('timer', token, repr(exc)),
                  'native timer batch failed: %r' % (exc,), 1)
        return False

def _v109_schedule(warehouse, state):
    if state.get('timer') or not state.get('jobs'):
        return False
    state['warehouse'] = warehouse
    try:
        timer = sys.modules.get('Timer')
        if timer is None:
            timer = __import__('Timer')
        add = getattr(timer, 'addTimer', None)
        if not callable(add):
            raise RuntimeError('Timer.addTimer unavailable')
        state['timer'] = True
        try:
            add(_V109_TIMER_DELAY, _v109_timer_callback, state['token'])
        except Exception:
            state['timer'] = False
            raise
        return True
    except Exception as exc:
        # A later native warehouse read continues the same bounded job.
        _v109_log(('schedule', repr(exc)),
                  'native Timer unavailable; batch will continue on vault reads: %r'
                  % (exc,), 1)
        return False

def _v109_process(warehouse, state):
    if state.get('busy'):
        return 0
    if not state.get('jobs'):
        state['warehouse'] = None
        return 0
    state['busy'] = True
    state['warehouse'] = warehouse
    # One native index refresh per batch, never once per candidate item.
    state.setdefault('owned', set()).update(_v109_native_item_ids(warehouse))
    state['owned_at'] = time.time()
    added = 0
    visited = 0
    started = time.time()
    try:
        while state.get('jobs') and visited < _V109_BATCH_SIZE:
            job = state['jobs'][0]
            entries = job.get('entries') or []
            if job.get('index', 0) >= len(entries):
                state['jobs'].pop(0)
                if job.get('cache_key') is not None:
                    state.get('completed', {})[job['cache_key']] = (
                        _v109_signature(), time.time())
                state['warehouse'] = warehouse if state['jobs'] else None
                _v109_log(('job-done', state.get('token'), job.get('serial')),
                          'native list=%s complete added=%d total=%d'
                          % (job.get('reason'), job.get('added', 0),
                             len(entries)), 1)
                continue
            item_id, category = entries[job.get('index', 0)]
            job['index'] = job.get('index', 0) + 1
            state.get('pending', set()).discard(item_id)
            visited += 1
            if category is None:
                category = _v109_category(item_id)
            if category is not None and _v109_category_enabled(category):
                inserted = _v109_insert(warehouse, state, item_id, category)
                added += int(bool(inserted))
                job['added'] = job.get('added', 0) + int(bool(inserted))
            if visited > 1 and time.time() - started >= _V109_BATCH_SECONDS:
                break
        if not state.get('jobs'):
            state['warehouse'] = None
        return added
    finally:
        state['busy'] = False
        if state.get('jobs'):
            _v109_schedule(warehouse, state)

def _v109_queue(warehouse, item_ids, reason='items', immediate=False):
    if not _v109_any_enabled():
        return 0
    state = _v109_get_state(warehouse)
    _v109_sync_state(warehouse, state)
    try:
        candidates = list(item_ids or ())
    except Exception:
        candidates = []
    now = time.time()
    if (immediate and now - state.get('owned_at', 0.0) < 0.25
            and state.get('owned')):
        owned = set(state['owned'])
    else:
        owned = _v109_native_item_ids(warehouse)
        state['owned'] = set(owned)
        state['owned_at'] = now
    entries = []
    seen = set()
    for raw in candidates:
        item_id = _v109_int(raw, 0)
        if not item_id or item_id in seen or item_id in owned:
            continue
        seen.add(item_id)
        if item_id in state.get('by_item', {}):
            continue
        # A selected/equipping item is allowed to jump ahead of its own
        # pending list job.  Other callers never duplicate queued work.
        if not immediate and item_id in state.get('pending', set()):
            continue
        failed_at = state.get('failed', {}).get(item_id)
        if failed_at and now - failed_at < _V109_RETRY_FAILED_SECONDS:
            continue
        if immediate:
            row = _v109_row(item_id)
            category = _v109_category(item_id, row)
            if category is None or not _v109_category_enabled(category):
                continue
            entries.append((item_id, category))
        else:
            # Row/category resolution happens inside the timed game-thread
            # batches, not in this potentially large native list call.
            entries.append((item_id, None))
        if not immediate and (
                len(entries) + len(state.get('pending', set()))
                >= _V109_MAX_TRACKED):
            break
    if immediate and len(entries) == 1 and not state.get('busy'):
        item_id, category = entries[0]
        state.get('pending', set()).discard(item_id)
        return int(_v109_insert(warehouse, state, item_id, category))
    if not entries:
        if state.get('jobs'):
            if reason == 'ownership-list':
                _v109_schedule(warehouse, state)
            else:
                _v109_process(warehouse, state)
        return 0
    if reason == 'ownership-list':
        # Coalesce hundreds of CheckGunSkinOwned/GetItemByItemId calls into
        # one deferred job.  Do not inject a new batch inside each native
        # list-loop iteration; Timer runs after the native list returns.
        for job in reversed(state.get('jobs') or []):
            if job.get('reason') == 'ownership-list':
                job.setdefault('entries', []).extend(entries)
                state.setdefault('pending', set()).update(
                    item_id for item_id, _cat in entries)
                state['warehouse'] = warehouse
                _v109_schedule(warehouse, state)
                return len(entries)
    if len(state.get('jobs')) >= _V109_MAX_JOBS:
        _v109_log(('jobs-cap', reason), 'too many pending native lists; retry later', 1)
        return 0
    state['job_serial'] = state.get('job_serial', 0) + 1
    job = {
        'serial': state['job_serial'], 'reason': str(reason)[:80],
        'entries': entries, 'index': 0, 'added': 0,
        'cache_key': ((reason.startswith('detail:'),
                       _v109_int(reason.split(':')[-1], 0))
                      if reason.startswith(('detail:', 'main:')) else None),
    }
    if reason == 'ownership-list':
        state['jobs'].append(job)
    else:
        state['jobs'].insert(0, job)
    state.setdefault('pending', set()).update(item_id for item_id, _cat in entries)
    state['warehouse'] = warehouse
    _v109_log(('queue', state.get('token'), job['serial']),
              'native list=%s queued=%d batch=%d'
              % (job['reason'], len(entries), _V109_BATCH_SIZE), 1)
    if reason == 'ownership-list':
        _v109_schedule(warehouse, state)
    else:
        _v109_process(warehouse, state)
    return len(entries)

def _v109_map_values(source, key):
    if source is None:
        return None
    value = None
    try:
        value = source.get(key)
        if value is None:
            value = source.get(str(key))
    except Exception:
        try:
            value = source[key]
        except Exception:
            value = None
    if value is None:
        return None
    if isinstance(value, dict):
        return list(value.keys())
    if isinstance(value, (int, str)) and not isinstance(value, bool):
        return [value]
    try:
        return list(value)
    except Exception:
        return [value]

def _v109_candidate_ids(sub_type, detail=True):
    """Use native subtype indexes; never walk the 65k lobby table here."""
    sub_type = _v109_int(sub_type, 0)
    if not sub_type:
        return []
    module = sys.modules.get('gshare.ihall_item')
    data_module = sys.modules.get('gclient.data.sub_type_to_item_ids_data')
    global_name = 'DETAIL_SUB_TYPE_TO_ITEM_IDS' if detail else 'SUB_TYPE_TO_ITEM_IDS'
    sources = [getattr(module, global_name, None) if module else None]
    if data_module is not None:
        sources.append(getattr(data_module, global_name, None))
        sources.append(getattr(data_module, 'data', None))
    for source in sources:
        values = _v109_map_values(source, sub_type)
        if values is not None:
            return values
    _v109_log(('index-missing', detail, sub_type),
              'native subtype index unavailable detail=%r subtype=%d'
              % (detail, sub_type), 1)
    return []

def _v109_call_mode():
    """Known native list/refresh loops defer; explicit equip calls win."""
    list_caller = False
    try:
        frame = sys._getframe(1)
        for _depth in range(10):
            if frame is None:
                break
            name = frame.f_code.co_name
            frame = frame.f_back
            if name.startswith('_v109_') or name == 'wrapper':
                continue
            if name in ('UseSkinImp', 'OnBtnEquip', 'OnEquip', 'EquipItem',
                        'ArmHeroSkin',
                        'ArmVehicleSkin', 'ArmBombSkin', 'ArmMedicineSkin',
                        'ArmPartGuise', 'SetNameFrame', 'OnBtnUse'):
                return 'equip'
            if (name.startswith(('Get', 'Refresh', 'Build', 'Iter', 'Show'))
                    or 'List' in name):
                list_caller = True
    except Exception:
        return 'single'
    return 'list' if list_caller else 'single'

def _v109_ensure_item(warehouse, item_id, mode=None):
    if warehouse is None or not _v109_any_enabled():
        return 0
    item_id = _v109_int(item_id, 0)
    if not item_id:
        return 0
    state = _v109_get_state(warehouse)
    if item_id in state.get('by_item', {}):
        return 0                       # already native; no extra index walk
    now = time.time()
    if (now - state.get('owned_at', 0.0) < 0.25
            and item_id in state.get('owned', set())):
        return 0                       # genuine/already native, original answers
    row = _v109_row(item_id)
    category = _v109_category(item_id, row)
    if category is None or not _v109_category_enabled(category):
        return 0                       # cheap fail-closed non-cosmetic path
    if mode is None:
        mode = _v109_call_mode()
    if mode == 'list':
        return _v109_queue(warehouse, [item_id], 'ownership-list',
                           immediate=False)
    return _v109_queue(warehouse, [item_id],
                       'item:%s' % item_id, immediate=True)

def _v109_ensure_subtype(warehouse, sub_type, detail=True):
    if warehouse is None or not _v109_any_enabled():
        return 0
    sub_type = _v109_int(sub_type, 0)
    if not detail and not _v109_main_supported(sub_type):
        return 0
    if not detail:
        main_name = _v109_main_name(sub_type)
        main_category = {
            'GunSkin': 'weapon', 'GunGuise': 'weapon',
            'MeleeWeapon': 'melee', 'Vehicle': 'vehicle',
            'Clothes': 'striker', 'Panpan': 'other',
        }.get(main_name)
        if main_category and not _v109_category_enabled(main_category):
            return 0
    state = _v109_get_state(warehouse)
    cache_key = (bool(detail), sub_type)
    now = time.time()
    cached = state.get('completed', {}).get(cache_key)
    if (cached and cached[0] == _v109_signature()
            and now - cached[1] < 1.0):
        return 0
    if detail:
        name = _v109_subtype_name(sub_type)
        category = _V109_SUBTYPE_CATEGORIES.get(name)
        # Suit/Body/Heirloom can contain a different special row category;
        # every unambiguous disabled detail type can skip queuing entirely.
        if (category and name not in ('Suit', 'Body', 'Heirloom')
                and not _v109_category_enabled(category)):
            return 0
    ids = _v109_candidate_ids(sub_type, detail)
    queued = _v109_queue(warehouse, ids, '%s:%d' % (
        'detail' if detail else 'main', sub_type))
    return queued

def _v109_prepare(warehouse, defer=False):
    if warehouse is None:
        return None
    state = _v109_get_state(warehouse)
    _v109_sync_state(warehouse, state)
    if state.get('jobs') and not state.get('busy') and not defer:
        _v109_process(warehouse, state)
    return state

def _v109_method_warehouse(owner):
    try:
        warehouse = getattr(owner, 'warehouse', None)
        if warehouse is not None:
            return warehouse
    except Exception:
        pass
    try:
        avatar_ref = globals().get('_avatar_seen_ref')
        avatar = avatar_ref() if callable(avatar_ref) else None
        return getattr(avatar, 'warehouse', None) if avatar is not None else None
    except Exception:
        return None

def _v109_arg(args, kwargs, name):
    if len(args) > 1:
        return args[1]
    return kwargs.get(name)

def _v109_item_factory(previous, direct=False):
    def wrapper(*args, **kwargs):
        owner = args[0] if args else None
        warehouse = owner if direct else _v109_method_warehouse(owner)
        if not direct:
            _v109_remember_melee_receiver(owner, warehouse)
        item_id = _v109_arg(args, kwargs, 'item_id')
        try:
            if warehouse is not None and _v109_any_enabled():
                # Never spend an equip/ownership read draining an older bulk
                # job.  The selected item may jump that job immediately;
                # Timer and subtype list reads advance bulk work instead.
                state = _v109_prepare(warehouse, defer=True)
                if state is not None and not state.get('busy'):
                    _v109_ensure_item(warehouse, item_id)
            elif warehouse is not None:
                _v109_prepare(warehouse)       # lazy OFF cleanup
        except Exception as exc:
            _v109_log(('item-wrapper', repr(exc)),
                      'item ensure guarded error=%r' % (exc,), 1)
        # No pending-row bool/count override: native ownership and getters
        # always agree on the same actual warehouse object.
        return previous(*args, **kwargs)
    return wrapper

def _v109_subtype_factory(previous, detail=True):
    def wrapper(*args, **kwargs):
        try:
            warehouse = args[0] if args else None
            state = _v109_prepare(warehouse, defer=True)
            if (state is not None and not state.get('busy')
                    and _v109_any_enabled()):
                _v109_ensure_subtype(
                    warehouse, _v109_arg(args, kwargs, 'sub_type'), detail)
        except Exception as exc:
            _v109_log(('subtype-wrapper', detail, repr(exc)),
                      'subtype ensure guarded error=%r' % (exc,), 1)
        return previous(*args, **kwargs)
    return wrapper

def _v109_subtype_list_factory(previous):
    def wrapper(*args, **kwargs):
        try:
            warehouse = args[0] if args else None
            state = _v109_prepare(warehouse, defer=True)
            if (state is not None and not state.get('busy')
                    and _v109_any_enabled()):
                values = _v109_arg(args, kwargs, 'sub_type_list') or ()
                for sub_type in list(values)[:128]:
                    _v109_ensure_subtype(warehouse, sub_type, True)
        except Exception as exc:
            _v109_log(('subtype-list-wrapper', repr(exc)),
                      'subtype-list ensure guarded error=%r' % (exc,), 1)
        return previous(*args, **kwargs)
    return wrapper

def _v109_wrap_method(cls, method, factory):
    guard = '_orig_v109_' + method
    try:
        static = inspect.getattr_static(cls, method)
        if getattr(static, '_v109_wrap', False):
            return False
        previous = (static.__func__ if isinstance(
            static, (staticmethod, classmethod)) else static)
        if not callable(previous):
            return False
        wrapper = factory(previous)
        wrapper._v109_wrap = True
        setattr(cls, guard, previous)
        try:
            if isinstance(static, staticmethod):
                setattr(cls, method, staticmethod(wrapper))
            elif isinstance(static, classmethod):
                setattr(cls, method, classmethod(wrapper))
            else:
                setattr(cls, method, wrapper)
        except Exception:
            try:
                delattr(cls, guard)
            except Exception:
                pass
            return False
        return True
    except Exception:
        return False

def _v109_bind_avatar_calls(avatar):
    """Repair official instance-bound RPCs when hooks install after avatar init.

    PlayerAvatar.init_from_dict stores bound CallServerOld/Offline objects on
    CallServer (and sometimes CallServerNew).  Rebinding only those known
    implementations is safe; an external area.call_server_new is left native.
    Already wrapped bound methods are idempotently preserved.
    """
    added = 0
    try:
        cls = type(avatar)
        for public in ('CallServer', 'CallServerNew'):
            try:
                current = getattr(avatar, public, None)
                function = getattr(current, '__func__', None)
                if getattr(function, '_v109_wrap', False):
                    continue
                source = getattr(function, '__name__', '')
                if source not in ('CallServerOld', 'CallServerOffline'):
                    continue
                wrapped = inspect.getattr_static(cls, source)
                if not callable(wrapped) or not getattr(
                        wrapped, '_v109_wrap', False):
                    continue
                setattr(avatar, public, wrapped.__get__(avatar, cls))
                added += 1
            except Exception:
                continue
        if added:
            _v109_log(('avatar-instance-rpc-bind', added),
                      'native avatar instance RPC bindings repaired=%d' % added, 2)
    except Exception:
        pass
    return added

# HasExtraEmote is a real Battle Pass entitlement query.  Do not rewrite its
# answer globally: only the recovered native emote consumers may use the
# disclosed local 12-slot UI capability.  Other callers keep the genuine bit.
_V109_EXTRA_EMOTE_CALLERS = frozenset((
    ('gclient.gamesystem.uihall.hall_main_window', 'OnEmote'),
    ('gclient.gameplay.logic_base.entities.combatavatarmembers.cimp_emote',
     'GetEmoteWheelUI'),
    ('gclient.gamesystem.entities.avatarmembers.cimp_combat', 'HasEquip'),
    ('gclient.gamesystem.uiwarehouse.warehouse_item_window',
     'RefreshSelectItemUI'),
    ('gclient.gamesystem.uiwarehouse.warehouse_item_window',
     'LoadOrReplaceEmote'),
    ('gclient.gamesystem.uiwarehouse.warehouse_item_window',
     'AutoSelectValidSlotForEmote'),
))

def _v109_extra_emote_factory(previous):
    """Enable native VIP emote UI locally, never a Battle Pass entitlement."""
    def wrapper(self, *args, **kwargs):
        genuine = previous(self, *args, **kwargs)
        if genuine or not _v109_category_enabled('emote'):
            return genuine
        try:
            caller = sys._getframe(1)
            source = (caller.f_globals.get('__name__', ''),
                      caller.f_code.co_name)
            if source in _V109_EXTRA_EMOTE_CALLERS:
                _v109_log(('extra-emote-ui', source[0], source[1]),
                          'EMOTE native 12-slot UI source=%s.%s; genuine entitlement unchanged'
                          % source, 2)
                return True
        except Exception:
            pass
        return genuine
    return wrapper

def _v109_emote_apply_window(window):
    """Apply the official nested emote contract after the native UI call.

    LoadOrReplaceEmote uses genv.avatar, HasExtraEmote, GetSelectSlot,
    GetEquipSlot and ArmHeroEmo(item_id, slot).  The original method always
    runs first.  If an injected item is still unequipped, complete only its
    local native slot map and refresh with RefreshEmoteSlots(item_id).
    """
    try:
        if window is None or not _v109_category_enabled('emote'):
            return False
        getter = getattr(window, 'GetCurSelectWarehouseItem', None)
        if not callable(getter):
            return False
        item = getter()
        item_id = _v109_int(getattr(item, 'item_id', 0), 0)
        if not item_id:
            return False
        guid = getattr(item, 'guid', None)
        record = _v109_injected_record(guid or item_id)
        if not record or record[0] != item_id or record[1] != 'emote':
            return False
        injected = record[2]
        if injected is not item and guid != getattr(injected, 'guid', None):
            return False

        root = None
        try:
            helper = globals().get('_game_genv')
            root = helper() if callable(helper) else globals().get('genv')
        except Exception:
            root = globals().get('genv')
        avatar = getattr(root, 'avatar', None)
        if avatar is None:
            warehouse = getattr(root, 'warehouse', None)
            avatar = getattr(warehouse, 'avatar', None)
        if avatar is None:
            try:
                reference = globals().get('_avatar_seen_ref')
                avatar = reference() if callable(reference) else None
            except Exception:
                avatar = None
        if avatar is None:
            return False
        has_extra = getattr(avatar, 'HasExtraEmote', None)
        if not callable(has_extra):
            return False
        # This payload helper is not one of the native allowlisted callers.
        # Its direct query therefore returns the genuine bit; local emotes
        # explicitly select the same extra panel used by the wrapped native
        # LoadOrReplaceEmote call immediately before this fallback.
        use_extra = bool(has_extra()) or _v109_category_enabled('emote')
        panel = getattr(window, 'panel_emote_extra' if use_extra
                        else 'panel_emote', None)
        select_slot = getattr(panel, 'GetSelectSlot', None) \
            if panel is not None else None
        if not callable(select_slot):
            return False
        slot = _v109_int(select_slot(), -1)
        if not 0 <= slot < 12:
            return False
        info = getattr(avatar, 'emote_info', None)
        get_equip_slot = getattr(info, 'GetEquipSlot', None) \
            if info is not None else None
        if not callable(get_equip_slot):
            return False
        if _v109_int(get_equip_slot(item_id), -1) == slot:
            return False               # native/original path already equipped
        operations = _v109_emote_equip_plan(
            avatar, (item_id, slot), 0, item_id)
        if not operations or not _v109_apply_equip(
                item_id, avatar, operations):
            return False
        _v109_emote_remember_pick(item_id, operations)
        refreshed = False
        try:
            refresh = getattr(panel, 'RefreshEmoteSlots', None)
            if callable(refresh):
                refresh(item_id)
                refreshed = True
        except Exception:
            pass
        hero_key = operations[-1][1][1]
        _v109_log('emote-ui-equip',
                  'EMOTE native UI equip item=%d hero=%s slot=%d refreshed=%s'
                  % (item_id, hero_key, slot, refreshed), 4)
        return True
    except Exception as exc:
        _v109_log(('emote-ui-equip-error', repr(exc)),
                  'EMOTE native UI equip guarded error=%r' % (exc,), 2)
        return False

def _v109_emote_ui_factory(previous, label, bound=True):
    def wrapper(*args, **kwargs):
        owner = args[0] if bound and args else None
        before = ''
        try:
            params = (args[1:] if bound else args) + tuple(kwargs.values())
            _v109_emote_code_contract(previous, label)
            _v109_emote_probe(owner, params, label, kind='ui')
            if _V109_EMOTE_VERBOSE_TRACE and _v109_category_enabled('emote'):
                before = _v109_emote_window_state(owner)
        except Exception:
            pass
        result = previous(*args, **kwargs)
        try:
            if bound and label.endswith(
                    'WarehouseItemWindow.LoadOrReplaceEmote'):
                _v109_emote_apply_window(owner)
        except Exception:
            pass                 # original native result is always preserved
        try:
            state = _v109_emote_probe_state
            count = state.get('after', 0)
            if _V109_EMOTE_VERBOSE_TRACE and _v109_category_enabled('emote') \
                    and count < 6:
                state['after'] = count + 1
                _plog('[CUNLOCK] EMOTE UI result=%d source=%s value=%s before=%s after=%s'
                      % (count + 1, label, _v109_emote_compact(result),
                         before or 'fields=not-captured',
                         _v109_emote_window_state(owner)))
        except Exception:
            pass
        return result
    return wrapper

def _v109_install_emote_observers():
    """Observe exact loaded emote UI entry points; never import/scan for them."""
    added = 0
    module_names = (
        'gclient.gamesystem.uiwarehouse.warehouse_item_window',
        'gclient.gamesystem.uiwarehouse.extra_warehouse_item_window',
        'gclient.gamesystem.uihall.warehouse_item_window',
        'warehouse_item_window',
    )
    methods = ('LoadOrReplaceEmote', 'AutoSelectValidSlotForEmote')
    for module_name in module_names:
        module = sys.modules.get(module_name)
        if module is None:
            continue
        short_name = module_name.rsplit('.', 1)[-1]
        for method in methods:
            key = (id(module), 'emote-module:' + method)
            if key in _v109_install_seen:
                continue
            try:
                previous = inspect.getattr_static(module, method)
                if not callable(previous) or getattr(
                        previous, '_v109_emote_observer', False):
                    continue
                wrapper = _v109_emote_ui_factory(
                    previous, short_name + '.' + method, bound=False)
                wrapper._v109_emote_observer = True
                setattr(module, method, wrapper)
                _v109_install_seen.add(key)
                added += 1
            except Exception:
                continue
        for class_name in ('WarehouseItemWindow', 'ExtraWarehouseItemWindow',
                           'WarehouseExtraItemWindow'):
            cls = getattr(module, class_name, None)
            if not isinstance(cls, type):
                continue
            for method in methods:
                key = (id(cls), 'emote-ui:' + method)
                if key in _v109_install_seen:
                    continue
                label = '%s.%s.%s' % (short_name, class_name, method)
                factory = lambda prev, label=label: _v109_emote_ui_factory(
                    prev, label, bound=True)
                if _v109_wrap_method(cls, method, factory):
                    _v109_install_seen.add(key)
                    added += 1
                elif getattr(getattr(cls, method, None), '_v109_wrap', False):
                    _v109_install_seen.add(key)
    return added

_V109_GUN_LIST_LIMIT = 512
