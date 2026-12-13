# v2.18-maxbroadcast: authentic max-level row + final panel repair
# Log 11 proved that the enriched HudKillRecordComp record can match the old
# working M4 record while panel_kill still renders the normal feed.  The
# record hook is therefore not the final consumer.  Resolve the selected
# item's REAL max-level row, merge only its own legacy broadcast fields into
# the real template row, and repeat the established FXFIX enrichment at the
# actual panel_kill.Push boundary.  No donor rows, cross-skin values, derived
# paths, new-HUD propagation, DLC/readiness overrides, or fabricated IDs.

_V218M_LEGACY_BROADCAST_FIELDS = frozenset((
    'kill_tip_icon_replace', 'kill_tip_icon_2_replace',
    'kill_avatar_effect', 'kill_avatar_effect_id',
    'kill_avatar_effect_id_replace', 'kill_mat', 'Team_kill_mat',
    'team_kill_mat', 'kill_mat_start_time', 'team_kill_mat_start_time',
    'kill_team_extra_model_id', 'kill_fx', 'kill_fx_id',
    'kill_effect', 'kill_effect_id', 'kill_effect_type',
    'kill_num_cam', 'kill_hud_id', 'kill_hud_csb_path',
    'kill_hud_vx_node',
))
_v218m_log_seen = {}
_v218m_id_cache = {}
_v218m_merge_logged = set()
_v218m_panel_logged = set()

def _v218m_log(key, message, limit=2):
    try:
        count = _v218m_log_seen.get(key, 0)
        if count >= limit:
            return
        if len(_v218m_log_seen) >= 140 and key not in _v218m_log_seen:
            return
        _v218m_log_seen[key] = count + 1
        _plog('[V218M] %s' % message)
    except Exception:
        pass

def _v218m_positive_id(value):
    if isinstance(value, bool):
        return 0
    try:
        value = int(value or 0)
    except Exception:
        return 0
    return value if value > 0 else 0

def _v218m_query(owner, name, *args):
    """Read a pure game upgrade query, including unbound class variants."""
    try:
        function = getattr(owner, name, None)
        if not callable(function):
            return None
        try:
            return function(*args)
        except TypeError:
            # Some game builds expose these as plain functions on a manager
            # class rather than staticmethods.  Do not instantiate a manager.
            if not isinstance(owner, type):
                return None
            try:
                return function(owner, *args)
            except Exception:
                return None
    except Exception:
        return None

def _v218m_upgrade_owners():
    owners = []
    try:
        module = sys.modules.get('gclient.util.gun_upgrade_util')
        cls = getattr(module, 'GunUpgradeDataMgr', None) if module else None
        instance = getattr(cls, '_instance', None) if cls is not None else None
        for owner in (instance, cls,
                      sys.modules.get('gclient.util.cdata_util')):
            if owner is not None and not any(owner is old for old in owners):
                owners.append(owner)
    except Exception:
        pass
    return owners

def _v218m_upgrade_ids(skin_id):
    """(max item, base/item, template) using only real game level mappings."""
    template_id = _v218m_positive_id(ITEM_TO_SKIN.get(skin_id, skin_id))
    if not template_id:
        return ()
    try:
        item_id = _v218m_positive_id(_v842r_item_id(template_id))
    except Exception:
        item_id = _v218m_positive_id(SKIN_TO_ITEM.get(template_id))
    if not item_id:
        item_id = template_id
    cache_key = (template_id, item_id)
    now = time.time()
    cached = _v218m_id_cache.get(cache_key)
    if cached and now - cached[0] < 10.0:
        return cached[1]

    owners = _v218m_upgrade_owners()
    base_id = 0
    maximum = 0
    max_item_id = 0
    for owner in owners:
        if not base_id:
            base_id = _v218m_positive_id(_v218m_query(
                owner, 'ItemId2BaseLevelItem', item_id))
        if not maximum:
            maximum = _v218m_positive_id(_v218m_query(
                owner, 'GetMaxLevel', item_id))
    if not base_id:
        base_id = item_id
    if maximum:
        for owner in owners:
            max_item_id = _v218m_positive_id(_v218m_query(
                owner, 'GetItemIdByBaseItemIdAndLevel', base_id, maximum))
            if max_item_id:
                break
    if max_item_id:
        # A malformed/custom table must not redirect one skin to another
        # family.  Validate against the game's own base-level mapping.
        for owner in owners:
            mapped_base = _v218m_positive_id(_v218m_query(
                owner, 'ItemId2BaseLevelItem', max_item_id))
            if mapped_base:
                if mapped_base != base_id:
                    _v218m_log(('reject-max', template_id, max_item_id,
                                mapped_base, base_id),
                               'rejected cross-family max item skin=%d item=%d '
                               'candidate=%d base=%d/%d'
                               % (template_id, item_id, max_item_id,
                                  mapped_base, base_id), 1)
                    max_item_id = 0
                break

    ordered = []
    # Preserve the established item/template candidate contract.  The base
    # item is used to resolve the real max row, not inserted as an extra HUD
    # candidate that could change legacy config selection.
    for value in (max_item_id, item_id, template_id):
        if value and value not in ordered:
            ordered.append(value)
    result = tuple(ordered)
    # Negative answers may simply mean the upgrade module loaded late.
    _v218m_id_cache[cache_key] = (now, result)
    if max_item_id:
        _v218m_log(('max-item', template_id, item_id, max_item_id, maximum),
                   'real upgrade IDs skin=%d item=%d max_item=%d level=%d'
                   % (template_id, item_id, max_item_id, maximum), 1)
    return result

def _v218m_feature_rows(skin_id):
    """Same-family rows, low priority first and real max item last."""
    rows = []
    ids = _v218m_upgrade_ids(skin_id)
    modules = []
    for module_name in ('gclient.data.item_feature_data',
                        'gclient.data.lobby_item_upgrade_extra_data'):
        try:
            module = sys.modules.get(module_name) or _import_module(module_name)
            data = getattr(module, 'data', None) if module else None
            if data is not None:
                modules.append((module_name, data))
        except Exception:
            continue
    for row_id in reversed(ids):
        for module_name, data in modules:
            try:
                row = _data_get(data, row_id, None)
                if row is not None:
                    rows.append((module_name, row_id, row))
            except Exception:
                continue
    return rows

def _v218m_merge_skin(skin_id):
    """Merge one selected skin's authentic legacy fields; never create a row."""
    template_id = _v218m_positive_id(ITEM_TO_SKIN.get(skin_id, skin_id))
    if not template_id:
        return []
    row = None
    for module_name in FX_SOURCE_MODULES:
        row = _fx_row(module_name, template_id)
        if row is not None:
            break
    if row is None:
        return []

    changes = {}
    values = {}
    try:
        sources = _v218m_feature_rows(template_id)
    except Exception as exc:
        _v218m_log(('sources-error', template_id, repr(exc)),
                   'same-skin feature lookup skipped for %d: %r'
                   % (template_id, exc), 1)
        return []
    for module_name, row_id, source in sources:
        for field in _V218M_LEGACY_BROADCAST_FIELDS:
            try:
                value = _proto_get(source, field, None)
                valid = (value is True if field == 'kill_effect'
                         else _fx_value_ok(value))
                if not valid:
                    continue
                old_value = _proto_get(row, field, None)
                if old_value == value:
                    continue
                if _mapping_set(row, field, value):
                    changes[field] = (module_name.rsplit('.', 1)[-1], row_id)
                    values[field] = value
            except Exception:
                continue

    if changes:
        # Keep the existing feature-activation predicate informed by the same
        # authentic values.  Do not touch raw hit/tracer/muzzle mirrors.
        try:
            info = WEP_SKIN_INFO.get(template_id)
            if isinstance(info, dict):
                for field, value in values.items():
                    info[field] = value
                WEP_SKIN_INFO[template_id] = info
        except Exception:
            pass
        signature = (template_id, tuple(sorted(
            (field, source[0], source[1], repr(values[field])[:100])
            for field, source in changes.items())))
        if signature not in _v218m_merge_logged:
            if len(_v218m_merge_logged) < 180:
                _v218m_merge_logged.add(signature)
            _v218m_log(('merge', signature),
                       'authentic max broadcast skin=%d ids=%r fields=%r '
                       'sources=%r' % (template_id, _v218m_upgrade_ids(template_id),
                                      sorted(changes), changes), 1)
    return sorted(changes)

# Include the real max-level item in native config probes.  The original item
# and template remain fallbacks, and the original call is always preserved by
# _v841_config_variants.
_v218m_previous_skin_ids = _v841_skin_ids

def _v218m_skin_ids(skin_id):
    try:
        original = tuple(_v218m_previous_skin_ids(skin_id))
        return _v841_unique_ids(_v218m_upgrade_ids(skin_id) + original)
    except Exception:
        return list(_v218m_previous_skin_ids(skin_id))

_v841_skin_ids = _v218m_skin_ids

# Accept the game's bare KILL_UI / DYNAMIC_KULL_UI spellings as well as its
# UPGRADE_FEATURE_* constants.  Numeric IDs still come only from loaded enums.
_v218m_previous_feature_kinds = _v842g_feature_kinds

def _v218m_feature_kinds(name):
    kinds = _v218m_previous_feature_kinds(name)
    if kinds:
        return kinds
    upper = str(name).upper()
    result = []
    if (('KILL' in upper or 'KULL' in upper)
            and any(token in upper for token in
                    ('UI', 'BROADCAST', 'FEED', 'RECORD'))
            and 'COUNTER' not in upper and 'NUM' not in upper):
        result.append('broadcast')
    if any(token in upper for token in
           ('TRACER', 'BULLET_TRACE', 'BULLET_RACER', 'RACER')):
        result.append('tracer')
    return tuple(result)

_v842g_feature_kinds = _v218m_feature_kinds
_v218m_previous_feature_number = _v842g_feature_number

def _v218m_feature_number(value):
    number = _v218m_previous_feature_number(value)
    if number or not isinstance(value, str):
        return number
    target = value.strip().upper()
    if not target:
        return 0
    try:
        for owner in _v842g_enum_owners():
            for name in dir(owner):
                upper = str(name).upper()
                if upper != target and not upper.endswith('_' + target):
                    continue
                if not _v842g_feature_kinds(name):
                    continue
                number = _v218m_previous_feature_number(
                    getattr(owner, name, None))
                if number:
                    return number
    except Exception:
        pass
    return 0

_v842g_feature_number = _v218m_feature_number

# Repair at the actual renderer boundary.  This is a behavior fix, not just a
# probe: if PushKillRecord rebuilt or stripped the mapping, panel_kill.Push
# receives the same authentic max-level legacy record immediately before the
# original renderer consumes it.
def _v218m_forced_template():
    try:
        forced = globals().get('_force_kill_hud_skin', [None])[0]
        if forced:
            template_id = _v218m_positive_id(ITEM_TO_SKIN.get(forced, forced))
            if template_id in WEP_SKIN_INFO:
                return template_id
            if forced in WEP_SKIN_INFO:
                return forced
    except Exception:
        pass
    try:
        skin_id, _case = _get_kill_skin(None)
        return _v218m_positive_id(ITEM_TO_SKIN.get(skin_id, skin_id))
    except Exception:
        return 0

def _v218m_panel_brief(info):
    values = {}
    for field in ('guise_id', 'guise_item_id', 'hud_kill_ui', 'kill_effect',
                  'kill_fx', 'kill_mat', 'kill_avatar_effect',
                  'kill_tip_icon_replace', 'kill_hud_id',
                  'kill_hud_csb_path', 'kill_num_cam'):
        try:
            values[field] = _mapping_get(info, field, None)
        except Exception:
            values[field] = None
    return values

def _v218m_before_panel(info):
    if not sync_attrs.get('bSkinHack', False) or info is None:
        return 0
    template_id = _v218m_forced_template()
    if not template_id:
        return 0
    _v218m_merge_skin(template_id)
    if callable(_v218m_previous_copy):
        _v218m_previous_copy(info, template_id)
    try:
        _v841_enrich_kill_config(info, template_id)
    except Exception:
        pass
    _v218m_log(('panel-record', template_id,
                repr(_v218m_panel_brief(info))),
               'panel authentic record skin=%d values=%r'
               % (template_id, _v218m_panel_brief(info)), 1)
    return template_id

def _v218m_panel_invoke(previous, args, kwargs, has_subject):
    info = kwargs.get('info')
    if info is None:
        index = 1 if has_subject else 0
        if len(args) > index:
            info = args[index]
    template_id = 0
    try:
        template_id = _v218m_before_panel(info)
    except Exception as exc:
        _v218m_log(('panel-error', repr(exc)),
                   'panel enrichment skipped: %r' % (exc,), 1)
    try:
        result = previous(*args, **kwargs)
    except Exception:
        raise
    if template_id:
        _v218m_log(('panel-return', template_id, type(result).__name__),
                   'panel original Push returned skin=%d type=%s value=%s'
                   % (template_id, type(result).__name__,
                      repr(result)[:160]), 1)
    return result

def _v218m_wrap_panel_class(cls):
    guard = '_orig_v218m_panel_push'
    try:
        if cls is None or guard in vars(cls):
            return int(cls is not None and guard in vars(cls))
        static = inspect.getattr_static(cls, 'Push')
        previous = (static.__func__ if isinstance(
            static, (staticmethod, classmethod)) else static)
        if not callable(previous):
            return 0
        has_subject = not isinstance(static, staticmethod)

        def wrapper(*args, **kwargs):
            return _v218m_panel_invoke(previous, args, kwargs, has_subject)

        setattr(cls, guard, previous)
        if isinstance(static, staticmethod):
            setattr(cls, 'Push', staticmethod(wrapper))
        elif isinstance(static, classmethod):
            setattr(cls, 'Push', classmethod(wrapper))
        else:
            setattr(cls, 'Push', wrapper)
        try:
            _v841_log_code_contract(previous, 'panel-push')
        except Exception:
            pass
        return 1
    except Exception:
        return 0

def _v218m_install_panel():
    try:
        if not sync_attrs.get('bSkinHack', False):
            return 0
        game_genv = _game_genv()
        player = getattr(game_genv, 'player', None) if game_genv else None
        panel = getattr(player, 'panel_kill', None) if player else None
        if panel is None:
            return 0
        cls = panel if isinstance(panel, type) else type(panel)
        installed = _v218m_wrap_panel_class(cls)
        if installed and cls not in _v218m_panel_logged:
            _v218m_panel_logged.add(cls)
            try:
                apis = [name for name in dir(panel)
                        if any(token in name.lower() for token in
                               ('kill', 'push', 'show', 'anim', 'vx',
                                'broadcast', 'refresh'))]
            except Exception:
                apis = []
            _v218m_log(('panel-installed', cls),
                       'panel_kill.Push hooked class=%s apis=%r'
                       % (cls.__name__, apis[:48]), 1)
        return installed
    except Exception as exc:
        _v218m_log(('panel-install-error', repr(exc)),
                   'panel hook install skipped: %r' % (exc,), 1)
        return 0

_v218m_previous_copy = globals().get('_copy_skin_kill_broadcast_data')

def _v218m_copy_with_max(info, skin_id):
    try:
        _v218m_merge_skin(skin_id)
        _v218m_install_panel()
    except Exception as exc:
        _v218m_log(('copy-error', skin_id, repr(exc)),
                   'max broadcast preflight skipped skin=%s: %r'
                   % (skin_id, exc), 1)
    if callable(_v218m_previous_copy):
        return _v218m_previous_copy(info, skin_id)
    return None

if callable(_v218m_previous_copy):
    _copy_skin_kill_broadcast_data = _v218m_copy_with_max

def _v218m_seed_row(skin_id):
    original = _v218p_real_row_only(skin_id)
    try:
        merged = _v218m_merge_skin(skin_id)
        return list(original or []) + list(merged)
    except Exception as exc:
        _v218m_log(('seed-error', skin_id, repr(exc)),
                   'max broadcast seed skipped skin=%s: %r'
                   % (skin_id, exc), 1)
        return original

_fx_seed_row = _v218m_seed_row
_plog('[V218M] authentic max-level broadcast row + panel repair ready')
