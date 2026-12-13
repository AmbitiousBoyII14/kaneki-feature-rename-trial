# v8.42-gunfx: automatic gun tracer + kill broadcast activation
# Scope is deliberate: the weapon-skin master switch, selected GUN rows, real
# template data, and the game's own loaded GunUpgradeFeature constants.  No
# numeric feature-ID guess, blanket feature answer, RPC, or server call.

_v842g_log_seen = {}
_v842g_selected_cache = {'at': 0.0, 'records': ()}
_v842g_feature_cache = {'sig': None, 'features': {}}

def _v842g_log(key, message, limit=3):
    try:
        count = _v842g_log_seen.get(key, 0)
        if count >= limit:
            return
        if len(_v842g_log_seen) >= 120 and key not in _v842g_log_seen:
            return
        _v842g_log_seen[key] = count + 1
        _plog('[V842GFX] %s' % message)
    except Exception:
        pass

def _v842g_fx_forced():
    """Tracer/broadcast hooks ride the weapon-skin master, not legacy bForceFX."""
    try:
        return bool(sync_attrs.get('bSkinHack', False))
    except Exception:
        return False

_fx_forced = _v842g_fx_forced

def _v842g_selected_gun_records(force=False):
    """Selected gun picks as (equip, template, item, info), never melee rows."""
    now = time.time()
    if not force and now - _v842g_selected_cache['at'] < 0.50:
        return _v842g_selected_cache['records']
    records = []
    try:
        gun_ids = globals().get('WEP_GUN_IDS') or {}
        melee_ids = globals().get('WEP_MELEE_IDS') or {}
        for equip_id, row in list(WEP.items()):
            try:
                equip_id = _safe_int(equip_id, 0)
                if (not equip_id or equip_id in melee_ids
                        or (gun_ids and equip_id not in gun_ids)):
                    continue
                # With no gun classification yet, stay conservative rather
                # than accidentally treating an unknown melee row as a gun.
                if not gun_ids:
                    continue
                skins = list(row[1:])
                idx = _safe_int(sync_attrs.get('iSkin_%s' % equip_id, 0), 0)
                if not (0 < idx <= len(skins)):
                    continue
                template_id = skins[idx - 1]
                info = WEP_SKIN_INFO.get(template_id) or {}
                item_id = _v842r_item_id(template_id)
                item_id = _safe_int(item_id, 0)
                template_id = _safe_int(template_id, 0)
                if template_id and item_id:
                    records.append((equip_id, template_id, item_id, info))
            except Exception:
                continue
    except Exception:
        pass
    _v842g_selected_cache.update({'at': now, 'records': tuple(records)})
    return tuple(records)

def _v842g_enum_owners():
    owners = []
    for module_name in (
            'gclient.util.gun_upgrade_util', 'gclient.cconst',
            'gclient.lang.cconst', 'gclient.lang'):
        module = sys.modules.get(module_name)
        if module is None:
            continue
        candidates = [getattr(module, 'GunUpgradeFeature', None)]
        if module_name in ('gclient.cconst', 'gclient.lang.cconst'):
            candidates.append(module)
        candidates.append(getattr(module, 'cconst', None))
        for owner in candidates:
            if owner is not None and isinstance(owner, type):
                if not any(owner is old for old in owners):
                    owners.append(owner)
            elif owner is not None and hasattr(owner, '__dict__'):
                if not any(owner is old for old in owners):
                    owners.append(owner)
    return owners

def _v842g_feature_number(value):
    try:
        if isinstance(value, bool):
            return 0
        number = _safe_int(value, 0)
        if not number and hasattr(value, 'value'):
            number = _safe_int(getattr(value, 'value', 0), 0)
        return number
    except Exception:
        return 0

def _v842g_feature_kinds(name):
    name = str(name).upper()
    if not name.startswith('UPGRADE_FEATURE_'):
        return ()
    kinds = []
    # KULL is the game's historical spelling in the runtime evidence.
    if (('KILL' in name or 'KULL' in name)
            and any(token in name for token in
                    ('UI', 'BROADCAST', 'FEED', 'RECORD'))
            and 'COUNTER' not in name):
        kinds.append('broadcast')
    if any(token in name for token in
           ('TRACER', 'BULLET_TRACE', 'BULLET_RACER', 'RACER')):
        kinds.append('tracer')
    return tuple(kinds)

def _v842g_feature_map():
    owners = _v842g_enum_owners()
    if not owners:
        # Do not cache an early-boot empty answer; the enum may load later.
        return {}
    signature = tuple(id(owner) for owner in owners)
    if _v842g_feature_cache['sig'] == signature:
        return _v842g_feature_cache['features']
    features = {}
    for owner in owners:
        try:
            names = dir(owner)
        except Exception:
            continue
        for name in names:
            kinds = _v842g_feature_kinds(name)
            if not kinds:
                continue
            try:
                number = _v842g_feature_number(getattr(owner, name, None))
            except Exception:
                continue
            if number:
                features.setdefault(number, set()).update(kinds)
    _v842g_feature_cache.update({'sig': signature, 'features': features})
    if features:
        _v842g_log(('features', signature),
                   'loaded game feature IDs=%r'
                   % ({key: sorted(value) for key, value in features.items()},), 1)
    return features

_V842G_TRACER_FIELDS = (
    'fps_tracer_bullet_id', 'fps_adstracer_bullet_id',
    'fps_simple_tracer_bullet_id', 'fps_simple_adstracer_bullet_id',
    'tps_tracer_bullet_id', 'tps_simple_tracer_bullet_id',
    'extra_ballistic_tracer_bullet_id',
)
_V842G_BROADCAST_FIELDS = (
    'kill_tip_icon_replace', 'kill_tip_icon_2_replace',
    'kill_avatar_effect', 'kill_mat', 'Team_kill_mat', 'team_kill_mat',
    'kill_fx', 'kill_fx_id', 'kill_effect_id', 'hud_kill_ui',
    'kill_hud_id', 'kill_hud_csb_path',
)

def _v842g_info_value(info, field):
    try:
        value = info.get(field, None)
        if value is None:
            value = _skin_raw_field(info, field)
        if value in (None, False, 0, '', (), [], {}):
            return None
        return value
    except Exception:
        return None

def _v842g_record_supports(record, kind):
    fields = (_V842G_TRACER_FIELDS if kind == 'tracer'
              else _V842G_BROADCAST_FIELDS)
    info = record[3]
    return any(_v842g_info_value(info, field) is not None
               for field in fields)

def _v842g_matching_records(manager, item_id):
    item_id = _v842g_feature_number(item_id)
    if not item_id:
        return ()
    records = _v842g_selected_gun_records()
    direct = tuple(record for record in records
                   if item_id in (record[1], record[2]))
    if direct or manager is None:
        return direct
    try:
        query_base = _v839_base_item(manager, item_id)
    except Exception:
        query_base = None
    if not query_base:
        return ()
    matched = []
    for record in records:
        try:
            if query_base == _v839_base_item(manager, record[2]):
                matched.append(record)
        except Exception:
            continue
    return tuple(matched)

def _v842g_activate_feature(manager, item_id, feature):
    """True only for a selected gun's real data and matching game enum."""
    if not sync_attrs.get('bSkinHack', False):
        return False
    number = _v842g_feature_number(feature)
    kinds = _v842g_feature_map().get(number) or ()
    if not kinds:
        return False
    for record in _v842g_matching_records(manager, item_id):
        for kind in kinds:
            if _v842g_record_supports(record, kind):
                _v842g_log(('activate', record[2], number, kind),
                           'activate %s item=%d template=%d feature=%d'
                           % (kind, record[2], record[1], number), 2)
                return True
    return False

def _v842g_feature_factory(previous):
    def wrapper(*args, **kwargs):
        # Preserve the real configured answer and all original exceptions.
        result = previous(*args, **kwargs)
        if result:
            return result
        try:
            manager = None
            offset = 0
            if args and callable(getattr(args[0], 'ItemId2BaseLevelItem', None)):
                manager = args[0]
                offset = 1
            item_id = kwargs.get('item_id')
            feature = kwargs.get('feature')
            if len(args) > offset:
                item_id = args[offset]
            if len(args) > offset + 1:
                feature = args[offset + 1]
            if _v842g_activate_feature(manager, item_id, feature):
                return True
        except Exception as exc:
            _v842g_log(('feature-error', repr(exc)),
                       'scoped feature check skipped: %r' % (exc,), 1)
        return result
    wrapper._v842g_wrap = True
    return wrapper

def _v842g_wrap_method(cls, method, factory):
    guard = '_orig_v842g_' + method
    try:
        if cls is None or guard in vars(cls):
            return False
        static = inspect.getattr_static(cls, method)
        previous = (static.__func__ if isinstance(
            static, (staticmethod, classmethod)) else static)
        if not callable(previous):
            return False
        wrapper = factory(previous)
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

def _v842g_refresh_effect_references():
    """Patch late `from effect_util import ...` callers, not just boot callers."""
    if not _v842g_fx_forced():
        return 0
    if not _weaponfx_effect_hooks_installed[0]:
        return 0
    effect_util = sys.modules.get('gshare.effect_util')
    if effect_util is None:
        return 0
    patched = 0
    for name in ('PlayBallisticEffect', 'WrapperHitEffectResult',
                 'PlayHitEffect', 'ConfigBallisticEffect'):
        wrapper = getattr(effect_util, name, None)
        original = getattr(effect_util, '_treacky_orig_' + name, None)
        if (not callable(wrapper) or not callable(original)
                or not getattr(wrapper, '_treacky_weaponfx', False)):
            continue
        for module_name, module in list(sys.modules.items()):
            if module is None or module is effect_util:
                continue
            lower = str(module_name).lower()
            if not any(token in lower for token in
                       ('combat', 'effect', 'spell', 'weapon')):
                continue
            try:
                if getattr(module, name, None) is original:
                    setattr(module, name, wrapper)
                    patched += 1
            except Exception:
                continue
    if patched:
        _v842g_log(('late-effect', patched),
                   'late effect caller references patched=%d' % patched, 2)
    return patched

def _v842g_refresh_kill_feed():
    installer = globals().get('_install_kill_feed')
    if not callable(installer):
        return 0
    module = sys.modules.get(
        'gclient.gameplay.uicomponents.hud_killrecord_comp')
    if module is None:
        return 0
    installed = 0
    for name in ('HudKillRecordComp', 'HudKillRecordCompPC',
                 'HudKillRecordCompV2'):
        cls = getattr(module, name, None)
        if cls is None:
            continue
        try:
            existed = hasattr(cls, '_actual_skin_original_push_kill_record')
            installer(cls)
            installed += int(not existed and hasattr(
                cls, '_actual_skin_original_push_kill_record'))
        except Exception:
            continue
    return installed

def _v842g_install():
    stats = {'features': 0, 'kill_feed': 0, 'effect_refs': 0}
    try:
        module = sys.modules.get('gclient.util.gun_upgrade_util')
        cls = getattr(module, 'GunUpgradeDataMgr', None) if module else None
        for method in ('HasFeatureByItemId', 'CanShowFeature'):
            stats['features'] += int(_v842g_wrap_method(
                cls, method, _v842g_feature_factory))
    except Exception:
        pass
    try:
        stats['kill_feed'] = _v842g_refresh_kill_feed()
    except Exception:
        pass
    try:
        stats['effect_refs'] = _v842g_refresh_effect_references()
    except Exception:
        pass
    if any(stats.values()):
        _v842g_log('installed', 'gun FX hooks %r' % (stats,), 2)
    return stats

try:
    _v842g_install()
except Exception as _v842g_boot_error:
    _v842g_log('boot-error', 'initial gun FX install failed: %r'
               % (_v842g_boot_error,), 1)
