# v2.18-fxfix: device-log guided tracer + kill-HUD repair
# Evidence: selected upgrade skins had no lobby-item mapping, and the racer
# shield absorbed missing WeaponCase state without completing the refresh.
# Use only real game mappings and cases already marked by the local skin hack.

_v842r_log_seen = {}
_v842r_mapping_seen = set()
_v842r_lookup_retry = {}

def _v842r_log(key, message, limit=3):
    try:
        count = _v842r_log_seen.get(key, 0)
        if count >= limit:
            return
        if len(_v842r_log_seen) >= 100 and key not in _v842r_log_seen:
            return
        _v842r_log_seen[key] = count + 1
        _plog('[V218FX] %s' % message)
    except Exception:
        pass

def _v842r_item_id(skin_id):
    """Resolve a template's REAL lobby/base item; never fabricate an ID."""
    try:
        skin_id = _safe_int(skin_id, 0)
        if not skin_id:
            return 0
        info = WEP_SKIN_INFO.get(skin_id) or {}
        item_id = _safe_int(SKIN_TO_ITEM.get(skin_id)
                            or info.get('lobby_item_id'), 0)
        if item_id and item_id != skin_id:
            return item_id
        now = time.time()
        if now - _v842r_lookup_retry.get(skin_id, 0.0) >= 1.0:
            _v842r_lookup_retry[skin_id] = now
            _v842r_refresh_mappings()
        info = WEP_SKIN_INFO.get(skin_id) or {}
        return _safe_int(SKIN_TO_ITEM.get(skin_id)
                         or info.get('lobby_item_id'), 0) or item_id or skin_id
    except Exception:
        return skin_id

def _v842r_refresh_mappings():
    """Read the game's upgrade mapping table, including late-loaded skins."""
    changed = 0
    try:
        module = sys.modules.get(
            'gclient.data.lobby_item_upgrade_extra_data')
        table = getattr(module, 'GUISE_ID_TO_ITEM_ID', None) if module else None
        for guise_id, item_id in list(_data_items(table)):
            skin_id = _safe_int(guise_id, 0)
            item_id = _safe_int(item_id, 0)
            if (not skin_id or not item_id
                    or skin_id not in WEP_SKIN_INFO):
                continue
            info = WEP_SKIN_INFO.get(skin_id) or {}
            old_item = _safe_int(SKIN_TO_ITEM.get(skin_id)
                                 or info.get('lobby_item_id'), 0)
            pair = (skin_id, item_id)
            if old_item == item_id and pair in _v842r_mapping_seen:
                continue
            _v842r_mapping_seen.add(pair)
            if old_item == item_id:
                continue
            SKIN_TO_ITEM[skin_id] = item_id
            # Several upgrade templates may share one base item.  Never let a
            # later row silently redirect an existing reverse mapping.
            if item_id not in ITEM_TO_SKIN:
                ITEM_TO_SKIN[item_id] = skin_id
            info['lobby_item_id'] = item_id
            WEP_SKIN_INFO[skin_id] = info
            changed += 1
            _v842r_log(('map', pair),
                       'real upgrade mapping template=%d -> item=%d'
                       % (skin_id, item_id), 2)
        if changed:
            try:
                _v842g_selected_cache['at'] = 0.0
                _v839_sel_cache['at'] = 0.0
                _v839_base_cache.clear()
            except Exception:
                pass
    except Exception as exc:
        _v842r_log(('map-error', repr(exc)),
                   'upgrade mapping scan skipped: %r' % (exc,), 1)
    return changed

def _v842r_marked_case(value):
    """Only a case explicitly marked by our local apply path qualifies."""
    try:
        if getattr(value, '_treacky_skin_template_id', None):
            return value
    except Exception:
        pass
    for attr in ('weapon_case', 'case'):
        try:
            candidate = getattr(value, attr, None)
            if (candidate is not None
                    and getattr(candidate, '_treacky_skin_template_id', None)):
                return candidate
        except Exception:
            continue
    return None

def _v842r_prepare_case(value):
    """Complete known half-born case state BEFORE the native racer refresh."""
    if not sync_attrs.get('bSkinHack', False):
        return 0
    case = _v842r_marked_case(value)
    if case is None:
        return 0
    filled = []
    try:
        if not hasattr(case, 'play_other_effect_tick'):
            case.play_other_effect_tick = lambda *args, **kwargs: (None, None)
            filled.append('play_other_effect_tick')
    except Exception:
        pass
    try:
        if not hasattr(case, 'is_show_simple_part_model'):
            case.is_show_simple_part_model = False
            filled.append('is_show_simple_part_model')
    except Exception:
        pass
    try:
        synthetic = bool(getattr(
            case, '_treacky_case_state_default', False))
        if synthetic or not hasattr(case, 'is_in_combat'):
            try:
                in_match = bool(_hero_in_match())
            except Exception:
                in_match = False
            case.is_in_combat = in_match
            case._treacky_case_state_default = False
            filled.append('is_in_combat=%r' % in_match)
    except Exception:
        pass
    if filled:
        _v842r_log(('racer-prepare', id(case), tuple(filled)),
                   'prepared racer case skin=%r %r'
                   % (getattr(case, '_treacky_skin_template_id', None),
                      filled), 2)
    return len(filled)

def _v842r_wrap_racer_method(cls, method):
    guard = '_orig_v218fx_' + method
    try:
        if cls is None or guard in vars(cls):
            return False
        previous = cls.__dict__.get(method)
        if not callable(previous):
            return False

        def wrapper(self, *args, **kwargs):
            if sync_attrs.get('bSkinHack', False):
                try:
                    _v842r_prepare_case(self)
                except Exception:
                    pass
            return previous(self, *args, **kwargs)

        wrapper._v218fx_racer = True
        setattr(cls, guard, previous)
        setattr(cls, method, wrapper)
        return True
    except Exception:
        return False

def _v842r_wrap_racer_module(module, method):
    guard = '_orig_v218fx_' + method
    try:
        if module is None or guard in vars(module):
            return False
        previous = getattr(module, method, None)
        if not callable(previous):
            return False

        def wrapper(*args, **kwargs):
            if args and sync_attrs.get('bSkinHack', False):
                try:
                    _v842r_prepare_case(args[0])
                except Exception:
                    pass
            return previous(*args, **kwargs)

        wrapper._v218fx_racer = True
        setattr(module, guard, previous)
        setattr(module, method, wrapper)
        return True
    except Exception:
        return False

def _v842r_install_racer():
    installed = 0
    methods = ('RefreshRacerForChangeGuise', 'UnLoadRacerEffect',
               '__refresh_racer_component__')
    for module_name in (
            'gclient.gameplay.logic_base.equips.weapon_case_components',
            'gclient.gameplay.logic_base.equips.weapon_case'):
        module = sys.modules.get(module_name)
        if module is None:
            continue
        for method in methods:
            installed += int(_v842r_wrap_racer_module(module, method))
        for cls in list(vars(module).values()):
            if not isinstance(cls, type):
                continue
            for method in methods:
                installed += int(_v842r_wrap_racer_method(cls, method))
    if installed:
        _v842r_log(('racer-installed', installed),
                   'racer preflight hooks installed=%d' % installed, 2)
    return installed

def _v842r_empty_config(value):
    """A dict of default/empty values is not a REAL kill-HUD configuration."""
    if value is None or value is False:
        return True
    if isinstance(value, dict):
        if not value:
            return True
        for key, item in value.items():
            name = str(key)
            # Readiness alone does not supply an animation/configuration.
            if name == 'is_dlc_ready':
                continue
            if name in ('use_new_template', 'use_new_icon'):
                if bool(item):
                    return False
                continue
            if item is None or item is False:
                continue
            if isinstance(item, (int, float)) and item == 0:
                continue
            if isinstance(item, (str, bytes, list, tuple, set, dict)) \
                    and not item:
                continue
            return False
        return True
    return _v842r_previous_empty_config(value)

def _v842r_config_brief(value):
    if isinstance(value, dict):
        try:
            brief = []
            for key, item in list(value.items())[:12]:
                text = repr(item)
                if len(text) > 100:
                    text = text[:97] + '...'
                brief.append('%s=%s' % (key, text))
            return 'dict {%s}' % ', '.join(brief)
        except Exception:
            pass
    return _v842r_previous_config_brief(value)

# Resolve the real item before the established apply/kill paths read their
# mappings.  Idempotent wrappers preserve all original calls and results.
if not getattr(_apply_weapon_case_skin_core, '_v218fx_mapping', False):
    _v842r_previous_apply_core = _apply_weapon_case_skin_core

    def _v842r_apply_core(case, equip_id, forced_skin, reason='apply', force=False):
        _v842r_item_id(forced_skin)
        return _v842r_previous_apply_core(case, equip_id, forced_skin,
                                          reason=reason, force=force)

    _v842r_apply_core._v218fx_mapping = True
    _apply_weapon_case_skin_core = _v842r_apply_core

if not getattr(_v841_skin_ids, '_v218fx_mapping', False):
    _v842r_previous_skin_ids = _v841_skin_ids

    def _v842r_skin_ids(skin_id):
        _v842r_item_id(skin_id)
        return _v842r_previous_skin_ids(skin_id)

    _v842r_skin_ids._v218fx_mapping = True
    _v841_skin_ids = _v842r_skin_ids

if not getattr(_v841_empty_config, '_v218fx_empty', False):
    _v842r_previous_empty_config = _v841_empty_config
    _v842r_empty_config._v218fx_empty = True
    _v841_empty_config = _v842r_empty_config
if not getattr(_v841_config_brief, '_v218fx_brief', False):
    _v842r_previous_config_brief = _v841_config_brief
    _v842r_config_brief._v218fx_brief = True
    _v841_config_brief = _v842r_config_brief

if not getattr(_v842g_install, '_v218fx_install', False):
    _v842r_previous_install = _v842g_install

    def _v842r_install():
        stats = _v842r_previous_install()
        try:
            stats['upgrade_mappings'] = _v842r_refresh_mappings()
        except Exception:
            pass
        try:
            stats['racer'] = _v842r_install_racer()
        except Exception:
            pass
        return stats

    _v842r_install._v218fx_install = True
    _v842g_install = _v842r_install

try:
    _v842g_install()
except Exception as _v842r_boot_error:
    _v842r_log('boot-error', 'initial FX repair install failed: %r'
               % (_v842r_boot_error,), 1)
