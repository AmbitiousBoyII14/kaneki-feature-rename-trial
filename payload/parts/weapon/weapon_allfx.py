# v2.18-allfx: authentic max-level FX across every native consumer
# This layer is deliberately additive.  It does not rewrite the confirmed
# tracer or muzzle/fire pipelines.  It completes the other native paths with
# values from the SAME selected skin and its REAL same-family max item:
#   * item_feature_data storage read directly by gun_skin_util/WeaponCase;
#   * WeaponCase._RefreshFeatureCache and inspection/death/optic refreshes;
#   * skin_hit_object_effect_dict / dual_skin_hit_object_effect_dict;
#   * weapon-case context at the final PlayHitEffect call;
#   * authentic death fields at PlaySkinDeadEffect;
#   * an instance fallback when panel_kill.Push is not a class attribute.
# No donor rows, global scans, derived paths, fabricated effect IDs, DLC
# readiness overrides, new-HUD propagation, or base-item HUD candidates.

_V218A_MAX_FX_FIELDS = frozenset((
    # Native dye effects (tracer and fire/muzzle fields intentionally omitted).
    'skin_hit_object_effect_id', 'skin_hit_object_effect_id_replace',
    'team_dead_fx', 'guise_anim_effect_dict', 'dlc_effects',
    'optic_b_fx', 'skin_optic_effect', 'skin_part_optic_effect',
    'gun_skin_permanent_sfx', 'gun_skin_permanent_show_sfx',
    'sub_gun_skin_permanent_sfx', 'sub_gun_skin_permanent_show_sfx',
    'gun_skin_permanent_sfx_3p', 'sub_gun_skin_permanent_sfx_3p',
    'gun_skin_permanent_warehouse_sfx', 'gun_skin_icon_show_effect',
    'gun_skin_part_cannon_off_base_sfx_list', 'gun_skin_ads_sfx',
    'twin_skin_change_color_dict',
    # Inspection / raise / active idle animation data.
    'SkinInspectAnimName', 'CanInspectionPlayActive',
    'SpecialInspectionThreshold', 'SkinRaiseNewAnimName',
    'SkinIdleActivePoseAnimName', 'SkinLobbyIdleActivePoseAnimName',
    # Death and team-death effects / animation data.
    'SpecialDieActionPose', 'TeamDieActionPose',
    'die_action_attach_model_id', 'die_action_attach_model_time',
    'die_action_disappear_time', 'team_die_action_attach_model_id',
    'team_die_action_attach_model_time', 'team_die_action_disappear_time',
    'kill_team_extra_model_id', 'kill_team_extra_hexie_model_id',
    'ExtraModelKillTeamAnimName',
))
_V218A_TRUE_FIELDS = frozenset((
    'CanInspectionPlayActive', 'show_hit_effect', 'show_guise_hit_effect',
))
_V218A_DEATH_FIELDS = tuple(sorted(
    set(_V218A_MAX_FX_FIELDS).intersection((
        'team_dead_fx', 'guise_anim_effect_dict',
        'SpecialDieActionPose', 'TeamDieActionPose',
        'die_action_attach_model_id', 'die_action_attach_model_time',
        'die_action_disappear_time', 'team_die_action_attach_model_id',
        'team_die_action_attach_model_time', 'team_die_action_disappear_time',
        'kill_team_extra_model_id', 'kill_team_extra_hexie_model_id',
        'ExtraModelKillTeamAnimName',
    ))))
_V218A_FEATURE_FIELDS = {
    'hit': (
        'skin_hit_object_effect_id', 'skin_hit_object_effect_id_replace',
        'hit_effect_id', 'hit_fx_id', 'show_hit_effect',
        'show_guise_hit_effect',
    ),
    'inspection': (
        'SkinInspectAnimName', 'CanInspectionPlayActive',
        'SpecialInspectionThreshold', 'SkinIdleActivePoseAnimName',
        'SkinLobbyIdleActivePoseAnimName', 'guise_anim_effect_dict',
    ),
    'raise': (
        'SkinRaiseNewAnimName', 'SkinIdleActivePoseAnimName',
        'SkinLobbyIdleActivePoseAnimName', 'v8_skin_id', 'twin_skin_list',
    ),
    'death': _V218A_DEATH_FIELDS + ('kill_fx', 'kill_mat'),
    'optic': (
        'optic_b_fx', 'skin_optic_effect', 'skin_part_optic_effect',
        'skin_optic_id',
    ),
    'color': (
        'twin_skin_change_color_dict', 'gun_skin_set_fx_color_config',
        'skin_effect_color', 'skin_fx_color', 'cur_sfx_hsv', 'cur_sfx_color',
    ),
}
_V218A_LOG_SEEN = {}
_V218A_UPGRADE_CACHE = {}
_V218A_REFRESH_STATE = {}
_V218A_REFRESH_LOG_COUNTS = {}
_V218A_HIT_LOG_COUNTS = {}
_V218A_AUDIT_SEEN = set()
_V218A_HIT_MERGE_AT = {}

def _v218a_log(key, message, limit=2):
    try:
        count = _V218A_LOG_SEEN.get(key, 0)
        if count >= limit:
            return
        if len(_V218A_LOG_SEEN) >= 180 and key not in _V218A_LOG_SEEN:
            return
        _V218A_LOG_SEEN[key] = count + 1
        _plog('[V218A] %s' % message)
    except Exception:
        pass

_V67_TPL_ROW_CACHE = {}
_V67_HIT_MAP_CACHE = {}

def _v218a_template_row(skin_id):
    cached = _V67_TPL_ROW_CACHE.get(skin_id)
    if cached is not None:
        return cached
    template_id = _v218m_positive_id(ITEM_TO_SKIN.get(skin_id, skin_id))
    if not template_id:
        return 0, None
    for module_name in FX_SOURCE_MODULES:
        row = _fx_row(module_name, template_id)
        if row is not None:
            if len(_V67_TPL_ROW_CACHE) >= 512:
                _V67_TPL_ROW_CACHE.clear()
            _V67_TPL_ROW_CACHE[skin_id] = (template_id, row)
            return template_id, row
    return template_id, None

def _v218a_upgrade_state(skin_id):
    """(item, base, real max item, real max level), same family only."""
    template_id = _v218m_positive_id(ITEM_TO_SKIN.get(skin_id, skin_id))
    if not template_id:
        return (0, 0, 0, 0)
    try:
        item_id = _v218m_positive_id(_v842r_item_id(template_id))
    except Exception:
        item_id = _v218m_positive_id(SKIN_TO_ITEM.get(template_id))
    if not item_id:
        item_id = template_id
    now = time.time()
    cached = _V218A_UPGRADE_CACHE.get((template_id, item_id))
    if cached and now - cached[0] < 10.0:
        return cached[1]
    owners = _v218m_upgrade_owners()
    base_id = 0
    max_level = 0
    max_item = 0
    for owner in owners:
        if not base_id:
            base_id = _v218m_positive_id(_v218m_query(
                owner, 'ItemId2BaseLevelItem', item_id))
        if not max_level:
            max_level = _v218m_positive_id(_v218m_query(
                owner, 'GetMaxLevel', item_id))
    if not base_id:
        base_id = item_id
    if max_level:
        for owner in owners:
            max_item = _v218m_positive_id(_v218m_query(
                owner, 'GetItemIdByBaseItemIdAndLevel', base_id, max_level))
            if max_item:
                break
    if max_item:
        valid = False
        for owner in owners:
            mapped = _v218m_positive_id(_v218m_query(
                owner, 'ItemId2BaseLevelItem', max_item))
            if mapped:
                valid = mapped == base_id
                break
        if not valid:
            max_item = 0
    result = (item_id, base_id, max_item, max_level)
    _V218A_UPGRADE_CACHE[(template_id, item_id)] = (now, result)
    return result

def _v218a_feature_key(key):
    if isinstance(key, int) and not isinstance(key, bool):
        return True
    if not isinstance(key, str):
        return False
    lower = key.strip().lower()
    if lower.lstrip('-').isdigit():
        return True
    exact = {
        'feature', 'features', 'feature_list', 'feature_ids',
        'feature_mask', 'feature_bits', 'feature_flags', 'feature_data',
        'features_data', 'item_feature', 'item_features',
        'item_feature_list', 'item_feature_mask', 'upgrade_feature',
        'upgrade_features', 'upgrade_feature_list', 'upgrade_feature_mask',
        'gun_upgrade_feature', 'gun_upgrade_features',
    }
    if lower in exact:
        return True
    return ('feature' in lower and any(token in lower for token in
            ('mask', 'bits', 'flags', 'list', 'ids', 'data')))

def _v218a_scalar_feature_row(value):
    if isinstance(value, bool) or value is None:
        return False
    if isinstance(value, int):
        return True
    if isinstance(value, (list, tuple, set, frozenset)):
        return all(isinstance(item, (int, str)) and
                   not isinstance(item, bool) for item in value)
    return False

def _v218a_copy_feature_storage(data, target_id, max_row):
    """Copy only authentic feature storage, preserving target identity rows."""
    if target_id is None or max_row is None:
        return 0, 'empty'
    target_row = _data_get(data, target_id, None)
    if _v218a_scalar_feature_row(max_row):
        if target_row is not None and (
                _v218a_scalar_feature_row(target_row) is False):
            return 0, 'feature-row-shape-mismatch'
        if target_row == max_row:
            return 0, type(max_row).__name__
        if _mapping_set(data, target_id, max_row):
            verified = _data_get(data, target_id, None) == max_row
            return (1 if verified else 0), type(max_row).__name__
        return 0, 'scalar-set-failed'
    if isinstance(max_row, (list, tuple, set, frozenset)):
        return 0, 'unsupported-sequence'
    entries = [(key, value) for key, value in _data_items(max_row)
               if _v218a_feature_key(key)]
    if not entries:
        return 0, 'mapping-no-feature-storage'
    if target_row is None:
        target_row = {}
        if not _mapping_set(data, target_id, target_row):
            return 0, 'mapping-create-failed'
    changed = 0
    for key, value in entries:
        try:
            if _proto_get(target_row, key, None) == value:
                continue
            if _mapping_set(target_row, key, value) and \
                    _proto_get(target_row, key, None) == value:
                changed += 1
        except Exception:
            continue
    return changed, 'mapping:%s' % sorted(str(key) for key, _v in entries)[:24]

def _v218a_propagate_native_features(skin_id):
    """Make direct item_feature_data checks see the REAL max feature row.

    gun_skin_util.IsV8ColorSetUnlocked and UpdateV8RaiseGraphVariable read
    item_feature_data directly; a GunUpgradeDataMgr hook cannot reach them.
    Only feature masks/lists/numeric feature entries are copied.  Identity,
    level, DLC/readiness and new-HUD fields are never copied here.
    """
    item_id, base_id, max_item, max_level = _v218a_upgrade_state(skin_id)
    if not max_item:
        return 0
    try:
        module = sys.modules.get('gclient.data.item_feature_data') or \
            _import_module('gclient.data.item_feature_data')
        data = getattr(module, 'data', None) if module else None
        if data is None:
            return 0
        max_row = _data_get(data, max_item, None)
        if max_row is None:
            return 0
    except Exception:
        return 0
    total = 0
    details = {}
    for target in (item_id, base_id):
        if not target or target == max_item or target in details:
            continue
        try:
            changed, shape = _v218a_copy_feature_storage(data, target, max_row)
            total += changed
            details[target] = (changed, shape)
        except Exception as exc:
            details[target] = (0, 'error:%r' % (exc,))
    signature = (skin_id, item_id, base_id, max_item, max_level,
                 repr(details), repr(max_row)[:240])
    _v218a_log(('native-feature-storage', signature),
               'native max features skin=%d item=%d base=%d max=%d level=%d '
               'changed=%d targets=%r max_type=%s max_brief=%s'
               % (skin_id, item_id, base_id, max_item, max_level, total,
                  details, type(max_row).__name__, repr(max_row)[:420]), 1)
    return total

# Extend the previous broadcast merge without altering its protected source.
_v218a_previous_merge = _v218m_merge_skin

def _v218a_merge_skin(skin_id):
    try:
        changed = list(_v218a_previous_merge(skin_id) or [])
    except Exception as exc:
        changed = []
        _v218a_log(('previous-merge-error', skin_id, repr(exc)),
                   'previous merge skipped skin=%s: %r' % (skin_id, exc), 1)
    try:
        _v218a_propagate_native_features(skin_id)
    except Exception as exc:
        _v218a_log(('native-feature-error', skin_id, repr(exc)),
                   'native feature propagation skipped skin=%s: %r'
                   % (skin_id, exc), 1)
    template_id, row = _v218a_template_row(skin_id)
    if row is None:
        return sorted(set(changed))
    values = {}
    sources = {}
    try:
        feature_rows = _v218m_feature_rows(template_id)
    except Exception:
        feature_rows = []
    for module_name, row_id, source in feature_rows:
        for field in _V218A_MAX_FX_FIELDS:
            try:
                value = _proto_get(source, field, None)
                valid = (value is True if field in _V218A_TRUE_FIELDS
                         else _fx_value_ok(value))
                if not valid or _proto_get(row, field, None) == value:
                    continue
                if _mapping_set(row, field, value):
                    values[field] = value
                    sources[field] = (module_name.rsplit('.', 1)[-1], row_id)
                    if field not in changed:
                        changed.append(field)
            except Exception:
                continue
    if values:
        try:
            info = WEP_SKIN_INFO.get(template_id)
            if isinstance(info, dict):
                info.update(values)
                WEP_SKIN_INFO[template_id] = info
        except Exception:
            pass
        _v218a_log(('max-allfx-merge', template_id,
                    tuple(sorted(values)), repr(values)[:240]),
                   'authentic max FX skin=%d fields=%r sources=%r values=%r'
                   % (template_id, sorted(values), sources,
                      {key: repr(value)[:160]
                       for key, value in values.items()}), 1)
    return sorted(set(changed))

_v218m_merge_skin = _v218a_merge_skin

def _v218a_merge_for_hit(skin_id):
    # r67: 30s TTL instead of 2s so template merges never run mid-gunfight.
    now = time.time()
    if now - _V218A_HIT_MERGE_AT.get(skin_id, 0.0) < 30.0:
        return []
    _V218A_HIT_MERGE_AT[skin_id] = now
    return _v218m_merge_skin(skin_id)

# The existing mirror now carries the complete authentic non-fire dye,
# inspection and death field set.  Its tracer/muzzle fields are unchanged.
FX_ALWAYS_MIRROR = tuple(dict.fromkeys(
    list(FX_ALWAYS_MIRROR) + sorted(_V218A_MAX_FX_FIELDS)))

def _v218a_hit_map(skin_id):
    cached = _V67_HIT_MAP_CACHE.get(skin_id, -1)
    if cached != -1:
        return cached
    _template_id, row = _v218a_template_row(skin_id)
    value = _proto_get(row, 'skin_hit_object_effect_id', None) \
        if row is not None else None
    entries = _data_items(value)
    if not entries:
        info = WEP_SKIN_INFO.get(skin_id) or {}
        value = info.get('skin_hit_object_effect_id') or \
            _skin_raw_field(info, 'skin_hit_object_effect_id')
        entries = _data_items(value)
    res = dict(entries) if entries else None
    if res is not None or row is not None:
        if len(_V67_HIT_MAP_CACHE) >= 512:
            _V67_HIT_MAP_CACHE.clear()
        _V67_HIT_MAP_CACHE[skin_id] = res
    return res

def _v218a_repair_hit_case(case, skin_id):
    if case is None or not skin_id:
        return []
    if (getattr(case, '_v65_hit_skin', None) == skin_id
            and getattr(case, 'skin_hit_object_effect_dict', None)):
        return []
    hit_map = _v218a_hit_map(skin_id)
    _template_id, row = _v218a_template_row(skin_id)
    changed = []
    if hit_map:
        for attr in ('skin_hit_object_effect_dict',
                     'dual_skin_hit_object_effect_dict'):
            if attr.startswith('dual_') and not hasattr(case, attr):
                continue
            if _set_case_attr(case, attr, dict(hit_map)):
                changed.append(attr)
        _set_case_attr(case, 'show_guise_hit_effect', True)
        _set_case_attr(case, 'show_hit_effect', True)
    if row is not None:
        _set_case_attr(case, 'guise_template_data', row)
        if hasattr(case, 'dual_guise_template_data'):
            _set_case_attr(case, 'dual_guise_template_data', row)
        replacement = _proto_get(row, 'skin_hit_object_effect_id_replace', None)
        if _fx_value_ok(replacement):
            _set_case_attr(case, 'skin_hit_object_effect_id_replace', replacement)
        for field in _V218A_TRUE_FIELDS:
            value = _proto_get(row, field, None)
            if value is True:
                _set_case_attr(case, field, True)
    if hit_map:
        _set_case_attr(case, '_v65_hit_skin', skin_id)
        count = _V218A_HIT_LOG_COUNTS.get(skin_id, 0) + 1
        _V218A_HIT_LOG_COUNTS[skin_id] = count
        if count <= 2 or count % 25 == 0:
            _v218a_log(('hit-case', skin_id, count),
                       'hit caches skin=%d cases=%d case=%d materials=%r '
                       'dual=%s values=%r'
                       % (skin_id, count, id(case),
                          sorted(hit_map, key=str),
                          'dual_skin_hit_object_effect_dict' in changed,
                          repr(hit_map)[:420]), 1)
    return changed

_v218a_previous_mirror = _fx_mirror_case

def _v218a_mirror_case(case, skin_id):
    mirrored = list(_v218a_previous_mirror(case, skin_id) or [])
    try:
        # v2.130: skip gun skin hit repair for melee cases
        is_melee_case = False
        try:
            is_melee_case = bool(_v109_melee_visual_case_supported(case))
        except Exception:
            pass
        if not is_melee_case:
            for field in _v218a_repair_hit_case(case, skin_id):
                if field not in mirrored:
                    mirrored.append(field)
    except Exception as exc:
        _v218a_log(('hit-mirror-error', skin_id, repr(exc)),
                   'hit-cache mirror skipped skin=%s: %r' % (skin_id, exc), 1)
    return mirrored

_fx_mirror_case = _v218a_mirror_case

def _v218a_case_for_caster(caster, skin_id=0):
    owner = caster
    try:
        if owner is None or not callable(getattr(owner, 'GetCurWeapon', None)):
            get_local = globals().get('_local_combat_avatar')
            owner = get_local() if callable(get_local) else owner
        weapon = owner.GetCurWeapon() if owner is not None else None
        guid = getattr(weapon, 'guid', None) if weapon is not None else None
        get_case = getattr(owner, 'GetWeaponCase', None) \
            if owner is not None else None
        if guid and callable(get_case):
            case = get_case(guid)
            if case is not None:
                return case
        cases = _current_weapon_cases(owner)
        for case in cases:
            if skin_id and skin_id in (
                    getattr(case, '_treacky_skin_template_id', None),
                    getattr(case, 'guise_id', None),
                    getattr(case, 'skin_id', None)):
                return case
        return cases[0] if cases else None
    except Exception:
        return None

def _v218a_prepare_hit(caster, hit_effect):
    if not sync_attrs.get('bSkinHack', False) or hit_effect is None:
        return 0, 0
    skin_id = _selected_skin_for_caster(caster)
    if not skin_id:
        return 0, 0
    _v218a_merge_for_hit(skin_id)
    case = _mapping_get(hit_effect, 'weapon_case', None)
    if case is None:
        case = _v218a_case_for_caster(caster, skin_id)
    if case is not None:
        # v2.130: skip gun skin hit repair for melee cases - they use
        # ChangeWeaponGuise for visual data, not gun skin hit effect dicts.
        is_melee_case = False
        try:
            is_melee_case = bool(_v109_melee_visual_case_supported(case))
        except Exception:
            pass
        if not is_melee_case:
            _v218a_repair_hit_case(case, skin_id)
        _mapping_set(hit_effect, 'weapon_case', case)
    material = _mapping_get(hit_effect, 'hit_material_type', None)
    hit_id = _selected_hit_effect_id(skin_id, material)
    if hit_id:
        if not _mapping_get(hit_effect, 'hit_effect_id', None):
            _mapping_set(hit_effect, 'hit_effect_id', hit_id)
        if not _mapping_get(hit_effect, 'extra_effect_id', None):
            _mapping_set(hit_effect, 'extra_effect_id', hit_id)
        _mapping_set(hit_effect, 'show_hit_effect', True)
        _mapping_set(hit_effect, 'show_guise_hit_effect', True)
    item_id = SKIN_TO_ITEM.get(skin_id) or \
        (WEP_SKIN_INFO.get(skin_id) or {}).get('lobby_item_id') or skin_id
    for field, value in (
            ('guise_id', skin_id), ('guise_template_id', skin_id),
            ('skin_id', skin_id), ('guise_item_id', item_id),
            ('skin_item_id', item_id)):
        if not _mapping_get(hit_effect, field, None):
            _mapping_set(hit_effect, field, value)
    hit_map = _v218a_hit_map(skin_id)
    if hit_map:
        _mapping_set(hit_effect, 'skin_hit_object_effect_dict', hit_map)
    _template_id, row = _v218a_template_row(skin_id)
    replacement = _proto_get(row, 'skin_hit_object_effect_id_replace', None) \
        if row is not None else None
    if _fx_value_ok(replacement):
        _mapping_set(hit_effect, 'skin_hit_object_effect_id_replace', replacement)
    _lk = ('hit-final', skin_id, _safe_int(material, -1))
    if _V218A_LOG_SEEN.get(_lk, 0) < 1:
        _mk = _mapping_keys(hit_effect)
        _v218a_log(_lk,
                   'final hit skin=%d material=%r id=%r primary=%r extra=%r '
                   'case=%s cache=%s flags=%r/%r keys=%r'
                   % (skin_id, material, hit_id,
                      _mapping_get(hit_effect, 'hit_effect_id', None),
                      _mapping_get(hit_effect, 'extra_effect_id', None),
                      case is not None, bool(hit_map),
                      _mapping_get(hit_effect, 'show_hit_effect', None),
                      _mapping_get(hit_effect, 'show_guise_hit_effect', None),
                      _mk), 1)
    return skin_id, hit_id

def _v218a_wrap_hit_module(module, name):
    guard = '_orig_v218a_' + name
    try:
        if module is None or guard in vars(module):
            return 0
        previous = getattr(module, name, None)
        if not callable(previous):
            return 0
        if name == 'PlayHitEffect':
            def wrapper(caster, spell_id, hit_effect, is_immune=False,
                        heirloom_color=None, *args, **kwargs):
                # r67: zero-overhead fast-path for non-local enemy bullets.
                if not sync_attrs.get('bSkinHack', False) or hit_effect is None:
                    return previous(caster, spell_id, hit_effect, is_immune,
                                    heirloom_color, *args, **kwargs)
                if caster is not None:
                    _gl = globals().get('_local_combat_avatar')
                    _la = _gl() if callable(_gl) else None
                    if _la is not None and caster is not _la:
                        _lid = getattr(_la, 'id', None)
                        if _lid is None or getattr(caster, 'id', None) != _lid:
                            return previous(caster, spell_id, hit_effect, is_immune,
                                            heirloom_color, *args, **kwargs)
                original_case = None
                original_case_key = False
                transient_case = None
                try:
                    if isinstance(hit_effect, dict):
                        original_case_key = 'weapon_case' in hit_effect
                        original_case = hit_effect.get('weapon_case')
                    else:
                        original_case = _mapping_get(
                            hit_effect, 'weapon_case', None)
                        original_case_key = (
                            'weapon_case' in _mapping_keys(hit_effect))
                    _v218a_prepare_hit(caster, hit_effect)
                    if original_case is None:
                        transient_case = _mapping_get(
                            hit_effect, 'weapon_case', None)
                except Exception as exc:
                    _v218a_log(('hit-final-error', repr(exc)),
                               'final hit preparation skipped: %r' % (exc,), 1)
                try:
                    return previous(caster, spell_id, hit_effect, is_immune,
                                    heirloom_color, *args, **kwargs)
                finally:
                    # PlayHitEffect shares its dictionary with the later
                    # spell-result RPC. A live WeaponCase is valid while the
                    # native visual routine runs, but AsioServerProxy cannot
                    # serialize it. v10.1-v10.6 device logs show the repeated
                    # TickDealSpellResultRpc failure after this wrapper.
                    # Restore the caller's original key/value immediately;
                    # never suppress the RPC exception or rewrite the RPC.
                    try:
                        if (original_case is None
                                and transient_case is not None
                                and _mapping_get(hit_effect, 'weapon_case', None)
                                is transient_case):
                            restored = False
                            if original_case_key:
                                restored = _mapping_set(
                                    hit_effect, 'weapon_case', original_case)
                            else:
                                try:
                                    del hit_effect['weapon_case']
                                    restored = True
                                except Exception:
                                    pass
                                if not restored:
                                    try:
                                        hit_effect.pop('weapon_case')
                                        restored = True
                                    except Exception:
                                        pass
                                if not restored:
                                    try:
                                        delattr(hit_effect, 'weapon_case')
                                        restored = True
                                    except Exception:
                                        pass
                            if restored:
                                _v218a_log(
                                    'hit-transient-case-restored',
                                    'transient hit WeaponCase restored after '
                                    'native visual; RPC payload preserved', 1)
                    except Exception:
                        pass
        else:
            def wrapper(target, hit_pos, hit_normal, hit_material_type,
                        hit_dir, caster, weapon_id, effect_id=0,
                        extra_effect_id=None, heirloom_color=None,
                        *args, **kwargs):
                try:
                    if sync_attrs.get('bSkinHack', False):
                        skin_id = _selected_skin_for_caster(caster)
                        if skin_id:
                            _v218a_merge_for_hit(skin_id)
                            case = _v218a_case_for_caster(caster, skin_id)
                            # v2.130: skip gun skin hit repair for melee cases
                            is_melee_case = False
                            try:
                                is_melee_case = bool(_v109_melee_visual_case_supported(case))
                            except Exception:
                                pass
                            if not is_melee_case:
                                _v218a_repair_hit_case(case, skin_id)
                            hit_id = _selected_hit_effect_id(
                                skin_id, hit_material_type)
                            if hit_id and not extra_effect_id:
                                extra_effect_id = hit_id
                except Exception as exc:
                    _v218a_log(('hit-wrapper-error', repr(exc)),
                               'hit wrapper preparation skipped: %r' % (exc,), 1)
                return previous(target, hit_pos, hit_normal, hit_material_type,
                                hit_dir, caster, weapon_id, effect_id,
                                extra_effect_id, heirloom_color, *args, **kwargs)
        wrapper._v218a_hit_hook = True
        setattr(module, guard, previous)
        setattr(module, name, wrapper)
        patched = 1
        # Patch aliases imported before this layer, preserving the original
        # call chain in every combat/effect/spell/weapon module.
        for mod_name, other in list(sys.modules.items()):
            if other is None or other is module:
                continue
            if not any(token in str(mod_name).lower() for token in
                       ('combat', 'effect', 'spell', 'weapon')):
                continue
            try:
                if getattr(other, name, None) is previous:
                    setattr(other, name, wrapper)
                    patched += 1
            except Exception:
                pass
        raw = getattr(module, '_treacky_orig_' + name, None)
        if callable(raw):
            _v841_log_code_contract(raw, 'allfx-' + name)
        _v218a_log(('hit-hook', name, patched),
                   '%s final hook installed aliases=%d' % (name, patched), 1)
        return patched
    except Exception as exc:
        _v218a_log(('hit-hook-error', name, repr(exc)),
                   '%s hook skipped: %r' % (name, exc), 1)
        return 0

def _v218a_install_hit_hooks():
    if not _weaponfx_effect_hooks_installed[0]:
        return 0
    try:
        module = _import_module('gshare.effect_util')
    except Exception:
        return 0
    installed = 0
    for name in ('WrapperHitEffectResult', 'PlayHitEffect'):
        installed += int(bool(_v218a_wrap_hit_module(module, name)))
    return installed

_v218a_previous_effect_install = _install_effect_util_hooks

def _v218a_install_effect_util_hooks():
    result = _v218a_previous_effect_install()
    if result:
        _v218a_install_hit_hooks()
    return result

_install_effect_util_hooks = _v218a_install_effect_util_hooks

def _v218a_refresh_case(case, skin_id):
    if case is None or not skin_id or not sync_attrs.get('bSkinHack', False):
        return []
    _v218m_merge_skin(skin_id)
    _v218a_repair_hit_case(case, skin_id)
    item_id, base_id, max_item, max_level = _v218a_upgrade_state(skin_id)
    if max_level:
        _set_case_attr(case, 'upgrade_level', max_level)
    if max_item:
        # Derived from the game's real level mapping, not a fabricated asset.
        _set_case_attr(case, 'is_best_skin', True)
    signature = (skin_id, item_id, base_id, max_item, max_level)
    now = time.time()
    previous = _V218A_REFRESH_STATE.get(id(case))
    if previous and previous[0] == signature and now - previous[1] < 2.0:
        return []
    _V218A_REFRESH_STATE[id(case)] = (signature, now)
    called = []
    errors = []
    # This is the real native cache used by direct WeaponCase feature gates.
    _call_case_method(case, '_RefreshFeatureCache', called=called, errors=errors)
    try:
        static = inspect.getattr_static(type(case), '_RefreshFeatureCache')
        function = static.__func__ if isinstance(
            static, (staticmethod, classmethod)) else static
        if callable(function):
            _v841_log_code_contract(function, 'case-refresh-feature-cache')
    except Exception:
        pass
    # pairicon2: the core apply path has already run RefreshGuiseEffect,
    # RefreshGuise3PEffectInCombat, and ShowWeaponBodyEffectVisible.  Do not
    # repeat those three native calls in this post-apply layer.  Additional
    # feature/inspection/animation/optic consumers retain their contracts;
    # confirmed tracer and muzzle paths are not re-triggered here.
    for method in (
            'RefreshInspectExtraModel', '_ApplyGuiseSkinAnimNameVariables',
            'RefreshGuiseSkinAnimPoseForWeapon',
            'RefreshSkinInspectPlaybackSpeedForWeapon', 'RefreshOpticEffect'):
        _call_case_method(case, method, called=called, errors=errors)
    if getattr(case, 'dual_guise_id', None):
        _call_case_method(case, 'RefreshGuiseSkinAnimPoseForDualWeapon',
                          called=called, errors=errors)
    # Bounded compact evidence: _plog performs synchronous file I/O, so a new
    # case must not produce a large cache/error dump on every weapon event.
    refresh_count = _V218A_REFRESH_LOG_COUNTS.get(skin_id, 0) + 1
    _V218A_REFRESH_LOG_COUNTS[skin_id] = refresh_count
    if refresh_count <= 2 or refresh_count % 25 == 0:
        _v218a_log(('case-refresh', skin_id, refresh_count),
                   'native case refresh skin=%d cases=%d called=%r errors=%r '
                   'best=%r'
                   % (skin_id, refresh_count, called,
                      [item.split('=', 1)[0] for item in errors[:4]],
                      getattr(case, 'is_best_skin', None)), 1)
    _v218a_audit_skin(skin_id, case)
    return called

_v218a_previous_apply = _apply_weapon_case_skin

def _v218a_apply_weapon_case_skin(case, equip_id, forced_skin,
                                  reason='apply', force=False):
    # pairicon2: a True result can mean the core declined duplicate work because
    # this exact case/equip/skin was already applied.  Only a changed apply map
    # (or an explicit force) represents work that needs the post-apply refresh.
    before = _weaponfx_applied.get(id(case))
    result = _v218a_previous_apply(case, equip_id, forced_skin, reason, force)
    try:
        if result and sync_attrs.get('bSkinHack', False):
            after = _weaponfx_applied.get(id(case))
            if force or before != after:
                _v218a_refresh_case(case, forced_skin)
    except Exception as exc:
        _v218a_log(('case-refresh-error', forced_skin, repr(exc)),
                   'native case refresh skipped skin=%s: %r'
                   % (forced_skin, exc), 1)
    return result

_apply_weapon_case_skin = _v218a_apply_weapon_case_skin

# Broaden ONLY feature classification/predicates.  Numeric feature IDs still
# come from loaded game enums, and activation still requires an authentic
# selected-skin field.  Direct item_feature_data gates were repaired above.
_v218a_previous_feature_kinds = _v842g_feature_kinds

def _v218a_feature_kinds(name):
    kinds = list(_v218a_previous_feature_kinds(name))
    upper = str(name).upper()

    def add(kind):
        if kind not in kinds:
            kinds.append(kind)

    if 'HIT' in upper and any(token in upper for token in
                              ('EFFECT', 'FX', 'OBJECT')):
        add('hit')
    if 'INSPECT' in upper:
        add('inspection')
    if 'RAISE' in upper:
        add('raise')
    if (any(token in upper for token in ('DEATH', 'DEAD', 'DIE'))
            and any(token in upper for token in
                    ('EFFECT', 'FX', 'ANIM', 'ACTION', 'POSE'))):
        add('death')
    if 'OPTIC' in upper and any(token in upper for token in ('EFFECT', 'FX')):
        add('optic')
    if 'COLOR_SET' in upper or 'COLOUR_SET' in upper:
        add('color')
    return tuple(kinds)

_v842g_feature_kinds = _v218a_feature_kinds
_v218a_previous_record_supports = _v842g_record_supports

def _v218a_record_supports(record, kind):
    if kind in ('tracer', 'broadcast'):
        return _v218a_previous_record_supports(record, kind)
    fields = _V218A_FEATURE_FIELDS.get(kind, ())
    info = record[3]
    return any(_v842g_info_value(info, field) is not None for field in fields)

_v842g_record_supports = _v218a_record_supports
try:
    _v842g_feature_cache.update({'sig': None, 'features': {}})
except Exception:
    pass

# Complete authentic death data at the established final death-info copy.
_v218a_previous_copy = globals().get('_copy_skin_kill_broadcast_data')

def _v218a_copy_all_fx(info, skin_id):
    result = (_v218a_previous_copy(info, skin_id)
              if callable(_v218a_previous_copy) else None)
    try:
        if info is not None and any(_mapping_get(info, key, None) is not None
                for key in ('bullet_data_id', 'hit_pos', 'target_pos',
                            'hit_part', 'damage')):
            _template_id, row = _v218a_template_row(skin_id)
            copied = []
            for field in _V218A_DEATH_FIELDS:
                value = _proto_get(row, field, None) if row is not None else None
                if _fx_value_ok(value) and _mapping_set(info, field, value):
                    copied.append(field)
            if copied:
                _v218a_log(('death-final', skin_id, tuple(copied)),
                           'final death FX skin=%d fields=%r values=%r'
                           % (skin_id, copied,
                              {field: repr(_mapping_get(info, field, None))[:160]
                               for field in copied}), 1)
    except Exception as exc:
        _v218a_log(('death-final-error', skin_id, repr(exc)),
                   'final death FX copy skipped skin=%s: %r' % (skin_id, exc), 1)
    return result

_copy_skin_kill_broadcast_data = _v218a_copy_all_fx

# Some game builds expose panel_kill.Push as an instance attribute rather
# than a class function.  Keep the class hook, but add an authentic bound-
# method fallback instead of silently returning zero in that shape.
_v218a_previous_panel_install = _v218m_install_panel

def _v218a_wrap_panel_instance(panel):
    if panel is None or isinstance(panel, type):
        return 0
    try:
        storage = vars(panel)
    except Exception:
        storage = {}
    guard = '_orig_v218a_panel_push'
    if guard in storage:
        return 1
    previous = getattr(panel, 'Push', None)
    if not callable(previous):
        return 0

    def wrapper(*args, **kwargs):
        # previous is already bound; args[0] is the kill info mapping.
        return _v218m_panel_invoke(previous, args, kwargs, False)

    try:
        setattr(panel, guard, previous)
        setattr(panel, 'Push', wrapper)
    except Exception:
        return 0
    try:
        _v841_log_code_contract(previous, 'panel-push-instance')
    except Exception:
        pass
    _v218a_log(('panel-instance', type(panel)),
               'panel_kill instance Push hooked class=%s'
               % type(panel).__name__, 1)
    return 1

def _v218a_install_panel():
    if not sync_attrs.get('bSkinHack', False):
        return 0
    installed = _v218a_previous_panel_install()
    try:
        game_genv = _game_genv()
        player = getattr(game_genv, 'player', None) if game_genv else None
        panel = getattr(player, 'panel_kill', None) if player else None
        # An instance-owned Push shadows an already-hooked class method.
        if panel is not None and 'Push' in vars(panel):
            return _v218a_wrap_panel_instance(panel)
        if installed:
            return installed
        return _v218a_wrap_panel_instance(panel)
    except Exception:
        return 0

_v218m_install_panel = _v218a_install_panel

def _v218a_brief(value, limit=260):
    try:
        text = repr(value)
    except Exception:
        text = '<unrepresentable>'
    return text if len(text) <= limit else text[:limit - 3] + '...'

def _v218a_effect_audit(skin_id, row):
    """Bounded config evidence for the selected skin's own hit/death IDs."""
    ids = []
    for field in ('skin_hit_object_effect_id', 'skin_hit_object_effect_id_replace',
                  'kill_fx', 'team_dead_fx', 'dlc_effects'):
        value = _proto_get(row, field, None)
        candidates = [item for _key, item in _data_items(value)]
        if isinstance(value, (list, tuple, set, frozenset)):
            candidates.extend(value)
        elif isinstance(value, int) and not isinstance(value, bool):
            candidates.append(value)
        for candidate in candidates:
            number = _v218m_positive_id(candidate)
            if number and number not in ids:
                ids.append(number)
    if not ids:
        return
    try:
        module = sys.modules.get('gclient.data.effect_data') or \
            _import_module('gclient.data.effect_data')
        data = getattr(module, 'data', None) if module else None
    except Exception:
        data = None
    brief = []
    for effect_id in ids[:16]:
        effect_row = _data_get(data, effect_id, None) if data is not None else None
        if effect_row is None:
            brief.append((effect_id, 'NO effect_data ROW'))
            continue
        values = {}
        for key, value in _data_items(effect_row):
            lower = str(key).lower()
            if (lower == 'id' or any(token in lower for token in
                    ('path', 'effect', 'resource', 'dlc'))) and \
                    isinstance(value, (str, int, float, bool, tuple, list)):
                values[str(key)] = _v218a_brief(value, 120)
            if len(values) >= 16:
                break
        brief.append((effect_id, type(effect_row).__name__, values,
                      _mapping_keys(effect_row, 28)))
    _v218a_log(('effect-config-audit', skin_id, tuple(ids[:16]), repr(brief)),
               'effect config skin=%d ids=%r rows=%r'
               % (skin_id, ids[:16], brief), 1)

def _v218a_audit_skin(skin_id, case=None):
    """One bounded, full-FX audit per skin/case; never a visual success claim."""
    # optimized1: auditing must not add table walks and large synchronous writes
    # to every native case refresh. Real refresh/merge calls above are unchanged.
    if not _V841PERF_AUTO_DIAGNOSTICS or not _debug_log_on():
        return
    template_id, row = _v218a_template_row(skin_id)
    if row is None:
        return
    key = (template_id, id(case) if case is not None else 0)
    if key in _V218A_AUDIT_SEEN:
        return
    _V218A_AUDIT_SEEN.add(key)
    state = _v218a_upgrade_state(template_id)
    audit_fields = tuple(dict.fromkeys(
        list(_V218M_LEGACY_BROADCAST_FIELDS) +
        sorted(_V218A_MAX_FX_FIELDS) + [
            'fps_tracer_bullet_id', 'fps_adstracer_bullet_id',
            'fps_simple_tracer_bullet_id', 'fps_simple_adstracer_bullet_id',
            'tps_tracer_bullet_id', 'tps_simple_tracer_bullet_id',
            'extra_ballistic_tracer_bullet_id', 'skin_fire_sfx_id_replace',
            'skin_fire_ads_sfx_id_replace',
        ]))
    values = {}
    for field in audit_fields:
        value = _proto_get(row, field, None)
        if value is not None:
            values[field] = _v218a_brief(value)
    feature_brief = []
    try:
        module = sys.modules.get('gclient.data.item_feature_data')
        data = getattr(module, 'data', None) if module else None
        for row_id in tuple(dict.fromkeys(
                value for value in state[:3] if value)):
            feature_row = _data_get(data, row_id, None) \
                if data is not None else None
            feature_brief.append((row_id, type(feature_row).__name__,
                                  _v218a_brief(feature_row, 520)))
    except Exception as exc:
        feature_brief.append(('error', repr(exc)))
    try:
        features = _v842g_feature_map()
    except Exception:
        features = {}
    case_brief = None
    if case is not None:
        case_brief = {
            'guise_id': getattr(case, 'guise_id', None),
            'guise_item_id': getattr(case, 'guise_item_id', None),
            'upgrade_level': getattr(case, 'upgrade_level', None),
            'is_best_skin': getattr(case, 'is_best_skin', None),
            'show_hit_effect': getattr(case, 'show_hit_effect', None),
            'show_guise_hit_effect': getattr(case, 'show_guise_hit_effect', None),
            'hit_cache': _v218a_brief(
                getattr(case, 'skin_hit_object_effect_dict', None), 360),
            'dual_hit_cache': _v218a_brief(
                getattr(case, 'dual_skin_hit_object_effect_dict', None), 360),
            'is_v8_raise_unlocked': getattr(case, 'is_v8_raise_unlocked', None),
            'is_v8_raise': getattr(case, 'is_v8_raise', None),
        }
    _v218a_log(('full-audit', key, repr(values), repr(feature_brief)),
               'FULL FX AUDIT skin=%d item/base/max/level=%r\n'
               'template=%r\nitem_feature=%r\nfeature_enum=%r\ncase=%r'
               % (template_id, state, values, feature_brief, features, case_brief), 1)
    try:
        _v218a_effect_audit(template_id, row)
    except Exception as exc:
        _v218a_log(('effect-audit-error', template_id, repr(exc)),
                   'effect config audit skipped skin=%d: %r'
                   % (template_id, exc), 1)

# Install on the already-active effect hooks now; the wrapped installer above
# repeats this safely if gshare.effect_util loads later.
try:
    _v218a_install_hit_hooks()
except Exception:
    pass

_plog('[V218A] full authentic max-FX layer ready: native features + hit caches/context + panel + death + inspection/optic')
