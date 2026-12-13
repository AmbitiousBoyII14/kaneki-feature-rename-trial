# v8.41: SELECTED-SKIN KILL HUD CONFIG / FRONT-SIGHT RECOVERY
# Runtime evidence distinguishes the kill RECORD from the local front-sight
# kill animation.  v8.40 enriched only the record and overrode one config
# lookup.  This layer covers both config entry points, keeps the real game
# config/result as fallback, and never forces DLC readiness.
# Scope: bSkinHack + the current selected skin + an active local kill-HUD call.

_v841_log_seen = {}
_v841_front_state = {'ids': (), 'depth': 0}

def _v841_log(key, msg, limit=3):
    try:
        n = _v841_log_seen.get(key, 0)
        if n >= limit:
            return
        if len(_v841_log_seen) >= 160 and key not in _v841_log_seen:
            return
        _v841_log_seen[key] = n + 1
        _plog('[V841] %s' % (msg,))
    except Exception:
        pass

def _v841_unique_ids(values):
    out = []
    try:
        for value in values:
            if isinstance(value, bool):
                continue
            try:
                value = int(value or 0)
            except Exception:
                continue
            if value > 0 and value not in out:
                out.append(value)
    except Exception:
        pass
    return out

def _v841_skin_ids(skin_id):
    """Both real namespaces for one selected skin, preferred item first."""
    try:
        template_id = ITEM_TO_SKIN.get(skin_id, skin_id)
        info = WEP_SKIN_INFO.get(template_id) or {}
        item_id = (SKIN_TO_ITEM.get(template_id)
                   or info.get('lobby_item_id') or template_id)
        return _v841_unique_ids((item_id, template_id))
    except Exception:
        return []

def _v841_current_skin_ids():
    """Resolve only the CURRENT weapon's menu pick; never every menu pick."""
    if not sync_attrs.get('bSkinHack', False):
        return []
    skin_id = 0
    try:
        ca = None
        get_local = globals().get('_local_combat_avatar')
        if callable(get_local):
            ca = get_local()
        if ca is None:
            sp = getattr(Space, '_instance', None)
            owner = getattr(sp, 'owner', None) if sp else None
            ca = getattr(owner, 'combat_avatar', None) if owner else None
        weapon = ca.GetCurWeapon() if ca is not None else None
        wid = (getattr(weapon, 'weapon_id', 0)
               or getattr(weapon, 'equip_id', 0)) if weapon else 0
        if wid:
            skin_id = _get_selected_skin_for_weapon(wid)
    except Exception:
        skin_id = 0
    if not skin_id:
        try:
            skin_id, _wc = _get_kill_skin(None)
        except Exception:
            skin_id = 0
    return _v841_skin_ids(skin_id) if skin_id else []

def _v841_context_ids():
    values = []
    try:
        forced = globals().get('_force_kill_hud_skin', [None])[0]
        if forced:
            values.extend(_v841_skin_ids(forced))
            values.append(forced)
    except Exception:
        pass
    try:
        values.extend(_v841_front_state.get('ids') or ())
    except Exception:
        pass
    return _v841_unique_ids(values)

def _v841_empty_config(value):
    if value is None or value is False:
        return True
    try:
        if isinstance(value, (dict, list, tuple, set, str, bytes)):
            return len(value) == 0
    except Exception:
        pass
    return False

def _v841_config_brief(value):
    try:
        if isinstance(value, dict):
            return 'dict keys=%r' % (list(value.keys())[:18],)
        if isinstance(value, (tuple, list)):
            return '%s %r' % (type(value).__name__, list(value)[:4])
        keys = _proto_keys(value, 18)
        if keys:
            return '%s keys=%r' % (type(value).__name__, keys)
        return '%s %r' % (type(value).__name__, value)
    except Exception:
        return type(value).__name__

def _v841_config_variants(prev, args, kwargs, candidates, label):
    """Try selected IDs, then the exact original call; first REAL config wins."""
    if not args or not candidates:
        return prev(*args, **kwargs)
    original_id = args[0]
    # Do not coerce the original ID (or its type). Keep its selected priority
    # when already present; otherwise append it as the final fallback.
    ordered = _v841_unique_ids(candidates)
    original_index = -1
    for index, candidate in enumerate(ordered):
        try:
            same = type(candidate) is type(original_id) and candidate == original_id
        except Exception:
            same = False
        if same:
            ordered[index] = original_id  # retain exact type/object and priority
            original_index = index
            break
    if original_index < 0:
        ordered.append(original_id)
        original_index = len(ordered) - 1
    last_empty = None
    for index, candidate in enumerate(ordered):
        is_original = index == original_index
        call_args = (candidate,) + tuple(args[1:])
        try:
            result = prev(*call_args, **kwargs)
        except Exception as exc:
            _v841_log((label, 'error', candidate, repr(exc)),
                      '%s id=%s error=%r' % (label, candidate, exc), 1)
            if is_original:
                raise
            continue
        _v841_log((label, candidate, _v841_config_brief(result)),
                  '%s id=%s -> %s' % (label, candidate,
                                      _v841_config_brief(result)), 1)
        if not _v841_empty_config(result):
            return result
        last_empty = result
    return last_empty

def _v841_log_code_contract(prev, label):
    """Opt-in diagnostic metadata; never wraps or alters original code."""
    # optimized1: this diagnostic used to disassemble/log even while the global
    # automatic-diagnostics switch was False. Keep manual debug dumps elsewhere,
    # but do no bytecode rendering or file I/O in the normal runtime configuration.
    if not _V841PERF_AUTO_DIAGNOSTICS:
        return
    try:
        code = getattr(prev, '__code__', None)
        if code is None:
            return
        names = tuple(code.co_names)[:48]
        variables = tuple(code.co_varnames)[:32]
        strings = tuple(value[:100] for value in code.co_consts
                        if isinstance(value, str))[:32]
        _v841_log(('code-contract', label),
                  '%s code names=%r vars=%r strings=%r'
                  % (label, names, variables, strings), 1)
        # Log 10 proves record enrichment but not which original branch emits
        # only the normal feed.  Preserve behavior and capture the REAL game
        # bytecode once; no decompiler guesses or renderer-hook assumptions.
        try:
            import dis as _dis
            instructions = list(_dis.get_instructions(prev))
            rendered = '\n'.join(
                '%04d %-32s %s' % (ins.offset, ins.opname, ins.argrepr)
                for ins in instructions[:1600])
            if len(instructions) > 1600:
                rendered += '\n... truncated %d instructions ...' % (
                    len(instructions) - 1600)
            _v841_log(('code-bytecode', label),
                      '%s BYTECODE instructions=%d\n%s'
                      % (label, len(instructions), rendered), 1)
        except Exception as exc:
            _v841_log(('code-bytecode-error', label, repr(exc)),
                      '%s bytecode unavailable: %r' % (label, exc), 1)
    except Exception:
        pass

def _v841_kill_record_trace(info, skin_id, stage):
    """Bounded before/after evidence; never changes the record or config."""
    try:
        fields = ('item_id', 'weapon_id', 'guise_id', 'guise_item_id',
                  'hud_kill_ui', 'kill_effect', 'kill_fx', 'kill_mat',
                  'kill_tip_icon_replace', 'kill_avatar_effect',
                  'kill_hud_id', 'kill_hud_csb_path', 'kill_num_cam')
        values = {key: _mapping_get(info, key, None) for key in fields}
        _v841_log(('record-stage', stage, skin_id),
                  'record %s skin=%s identity=%s values=%r'
                  % (stage, skin_id, id(info), values), 1)
        if stage != 'after-seed':
            return
        feature_mod = sys.modules.get('gclient.data.item_feature_data')
        feature_data = getattr(feature_mod, 'data', None) if feature_mod else None
        # _v841_skin_ids returns integer IDs, not (namespace, id) pairs.
        # Keep every real namespace visible without aborting the dump.
        for namespace, row_id in enumerate(_v841_skin_ids(skin_id)):
            row = _data_get(feature_data, row_id, None)
            brief = {}
            for key, value in _data_items(row):
                lower = str(key).lower()
                if ('kill' in lower or lower in
                        ('id', 'dlc_id', 'dlc_pack_ids', 'guise')):
                    brief[str(key)] = value
            _v841_log(('record-feature-row', skin_id, namespace, row_id),
                      'record authentic item_feature skin=%s namespace=%s '
                      'id=%s values=%r'
                      % (skin_id, namespace, row_id, brief), 1)
    except Exception as exc:
        _v841_log(('record-stage-error', stage, skin_id, repr(exc)),
                  'record %s trace skipped skin=%s: %r'
                  % (stage, skin_id, exc), 1)

def _v841_config_factory(prev, label):
    _v841_log_code_contract(prev, label)
    def wrapper(*args, **kwargs):
        candidates = _v841_context_ids()
        if not candidates or not sync_attrs.get('bSkinHack', False):
            return prev(*args, **kwargs)
        return _v841_config_variants(prev, args, kwargs, candidates, label)
    wrapper._v841_wrap = True
    return wrapper

def _v841_install_module(mod, name, factory, original=None):
    guard = '_orig_v841_' + name
    try:
        if mod is None or guard in vars(mod):
            return False
        current = getattr(mod, name, None)
        prev = original if callable(original) else current
        if not callable(prev):
            return False
        wrapper = factory(prev)
        setattr(mod, guard, prev)
        setattr(mod, name, wrapper)
        return True
    except Exception:
        return False

def _v841_front_factory(prev, label):
    _v841_log_code_contract(prev, label)
    def wrapper(self, *args, **kwargs):
        if not sync_attrs.get('bSkinHack', False):
            return prev(self, *args, **kwargs)
        ids = _v841_current_skin_ids()
        if not ids:
            return prev(self, *args, **kwargs)
        old_ids = _v841_front_state.get('ids', ())
        _v841_front_state['ids'] = ids
        _v841_front_state['depth'] += 1
        _v841_log((label, 'call', tuple(ids)),
                  '%s selected ids=%r args=%r kwargs=%r'
                  % (label, ids, args[:5], list(kwargs.keys())), 2)
        try:
            return prev(self, *args, **kwargs)
        finally:
            _v841_front_state['depth'] -= 1
            _v841_front_state['ids'] = old_ids
    return wrapper

def _v841_dlc_probe_factory(prev):
    _v841_log_code_contract(prev, 'dlc-probe')
    def wrapper(*args, **kwargs):
        result = prev(*args, **kwargs)
        try:
            ids = _v841_context_ids()
            brief = []
            for value in args[:4]:
                if isinstance(value, dict):
                    brief.append({key: value.get(key) for key in
                                  ('id', 'item_id', 'guise_id', 'template_path',
                                   'is_dlc_ready') if key in value})
                elif isinstance(value, (int, str, bool)) or value is None:
                    brief.append(value)
                else:
                    brief.append(type(value).__name__)
            if ids or sync_attrs.get('bSkinHack', False):
                _v841_log(('dlc-result', repr(brief), repr(result)),
                          'kill HUD DLC probe ids=%r args=%r kwargs=%r -> %r'
                          % (ids, brief, list(kwargs.keys()), result), 2)
            if ids and not result:
                # The item's native downloader resolves its own real packs.
                # Keep the false answer; a later call may succeed after download.
                _v816_try_dlc_download(ids[0], [])
                _v841_log(('dlc-wait', tuple(ids)),
                          'kill HUD DLC not ready for ids=%r; real item '
                          'download queued, result preserved' % (ids,), 2)
        except Exception:
            pass
        return result
    wrapper._v841_wrap = True
    return wrapper

def _v841_seed_info_from_config(info, config):
    """Seed only real kill_hud_* values returned by the game config."""
    if info is None or _v841_empty_config(config):
        return 0
    copied = 0
    try:
        for key, value in _data_items(config):
            if (str(key).startswith('kill_hud_') and value is not None
                    and _mapping_set(info, key, value)):
                copied += 1
    except Exception:
        pass
    # Some game builds return (kill_hud_id, kill_hud_csb_path) instead of a
    # mapping.  Accept only the unambiguous int/string pair; never invent data.
    if not copied and isinstance(config, (tuple, list)) and len(config) >= 2:
        first, second = config[0], config[1]
        hid = first if isinstance(first, int) and not isinstance(first, bool) else None
        path = second if isinstance(second, str) and second else None
        if hid is None and isinstance(second, int) and not isinstance(second, bool):
            hid = second
            path = first if isinstance(first, str) and first else None
        if hid is not None:
            copied += int(_mapping_set(info, 'kill_hud_id', hid))
        if path:
            copied += int(_mapping_set(info, 'kill_hud_csb_path', path))
    return copied

def _v841_enrich_kill_config(info, skin_id):
    """Called by the existing record hook after its normal skin enrichment."""
    try:
        ids = _v841_skin_ids(skin_id)
        if not ids:
            return 0
        mod = sys.modules.get('gclient.gameplay.uicomponents.hud_killrecord_comp')
        prev = (getattr(mod, '_orig_v841_GetKillHudConfigForGameplay', None)
                or getattr(mod, '_orig_GetKillHudConfigForGameplay', None)
                or getattr(mod, 'GetKillHudConfigForGameplay', None)) if mod else None
        if not callable(prev):
            return 0
        config = _v841_config_variants(prev, (ids[0],), {}, ids,
                                       'record-seed')
        copied = _v841_seed_info_from_config(info, config)
        if copied:
            _v841_log(('record-seeded', tuple(ids), copied),
                      'kill record seeded with %d real HUD fields for ids=%r'
                      % (copied, ids), 2)
        return copied
    except Exception as exc:
        _v841_log(('record-seed-error', repr(exc)),
                  'record HUD config seed skipped: %r' % (exc,), 1)
        return 0

def _v841_install_kill_hud():
    stats = {'gameplay_config': 0, 'hall_config': 0,
             'front': 0, 'dlc_probe': 0}
    hkrc = sys.modules.get('gclient.gameplay.uicomponents.hud_killrecord_comp')
    if hkrc is not None:
        original = (getattr(hkrc, '_orig_GetKillHudConfigForGameplay', None)
                    or getattr(hkrc, 'GetKillHudConfigForGameplay', None))
        stats['gameplay_config'] += bool(_v841_install_module(
            hkrc, 'GetKillHudConfigForGameplay',
            lambda prev: _v841_config_factory(prev, 'gameplay-config'),
            original=original))
        # PushKillRecord is installed by the earlier established feed hook.
        # Log its ORIGINAL code here, after this late diagnostic helper exists.
        seen_push_code = set()
        for class_name in ('HudKillRecordComp', 'HudKillRecordCompPC',
                           'HudKillRecordCompV2'):
            cls = getattr(hkrc, class_name, None)
            original_push = getattr(
                cls, '_actual_skin_original_push_kill_record', None)
            code = getattr(original_push, '__code__', None)
            if callable(original_push) and id(code) not in seen_push_code:
                seen_push_code.add(id(code))
                _v841_log_code_contract(
                    original_push, 'push-record:' + class_name)

    hall = sys.modules.get('gclient.gamesystem.uihall.hall_ui_util')
    if hall is not None:
        stats['hall_config'] += bool(_v841_install_module(
            hall, 'GetKillHudConfig',
            lambda prev: _v841_config_factory(prev, 'hall-config')))
        stats['dlc_probe'] += bool(_v841_install_module(
            hall, '_is_kill_hud_dlc_ready', _v841_dlc_probe_factory))

    front_mod = sys.modules.get('gclient.gameplay.uicomponents.hud_frontsight_comp')
    front_cls = getattr(front_mod, 'HudFrontsightComp', None) if front_mod else None
    if front_cls is not None:
        for meth in ('OnShowKillHudAnim', 'PlayKillAnim'):
            stats['front'] += bool(_v839_wrap_method(
                front_cls, meth,
                lambda prev, meth=meth: _v841_front_factory(prev, meth)))
    if any(stats.values()):
        _v841_log('installed', 'kill HUD hooks %r' % (stats,), 1)
    return stats

# Reuse the established v8.39 retry watcher.  No new thread, game import, RPC,
# server call, blanket feature answer, or DLC-ready override is introduced.
try:
    _v841_install_kill_hud()
except Exception as _v841_boot_error:
    _v841_log('boot-error', 'initial kill HUD install failed: %r'
              % (_v841_boot_error,), 1)
