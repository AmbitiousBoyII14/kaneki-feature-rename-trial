# Slim payload: weapon upgrade-level support only.
# Generic melee vault ownership, fake-item, favorite-animation, and equip
# hooks are intentionally absent; weapon and Striker fragments remain loaded.
_v839_log_seen = {}

_v839_base_cache = {}

_v839_level_busy = set()
_v839_sel_cache = {'at': 0.0, 'ids': set()}

_v841all_level_cache = {'sig': None, 'ids': set(), 'unmapped': 0}

def _v839_skin_hack_active():
    try:
        return bool(sync_attrs.get('bSkinHack', False))
    except Exception:
        return False

def _v839_log(key, msg, limit=3):
    """Bounded, distinct evidence lines; never per-frame spam."""
    try:
        n = _v839_log_seen.get(key, 0)
        if n >= limit:
            return
        if len(_v839_log_seen) >= 180 and key not in _v839_log_seen:
            return
        _v839_log_seen[key] = n + 1
        _plog('[V839] %s' % (msg,))
    except Exception:
        pass

def _v839_wrap_method(cls, meth, factory):
    """Install one descriptor-preserving, idempotent method wrapper."""
    guard = '_orig_v839_' + meth
    try:
        static = inspect.getattr_static(cls, meth)
        # r61: the bound method must still BE our wrapper to skip.  The old
        # `guard in vars(cls)` short-circuit is gone: a module or class
        # re-execution keeps the guard attribute while rebinding the live
        # function pristine, which locked every retry out (the r60
        # real=(0,0) UIICON fingerprint - see _v218ui_wrap_target).
        bound = (static.__func__ if isinstance(
            static, (staticmethod, classmethod)) else static)
        if getattr(bound, '_v839_wrap', False):
            return False
        prev = (static.__func__ if isinstance(
            static, (staticmethod, classmethod)) else static)
        if not callable(prev):
            return False
        wrapper = factory(prev)
        wrapper._v839_wrap = True
        setattr(cls, guard, prev)
        try:
            if isinstance(static, staticmethod):
                setattr(cls, meth, staticmethod(wrapper))
            elif isinstance(static, classmethod):
                setattr(cls, meth, classmethod(wrapper))
            else:
                setattr(cls, meth, wrapper)
        except Exception:
            try:
                delattr(cls, guard)
            except Exception:
                pass
            return False
        return True
    except Exception:
        return False

def _v839_item_arg(a, k):
    """First real lobby/template-sized int, ignoring self and enums."""
    try:
        for x in tuple(a) + tuple(k.values()):
            if (isinstance(x, int) and not isinstance(x, bool)
                    and 1000000 <= x <= 9999999999):
                return x
    except Exception:
        pass
    return None

def _v839_call_sig(a):
    out = []
    try:
        for x in tuple(a)[:5]:
            if isinstance(x, bool):
                out.append('bool')
            elif isinstance(x, int):
                out.append(str(x))
            elif isinstance(x, str):
                # Feature names are real runtime values; logging only "str"
                # hid which kill/tracer gate the game actually queried.
                out.append(repr(x if len(x) <= 80 else x[:77] + '...'))
            else:
                out.append(type(x).__name__)
    except Exception:
        pass
    return ','.join(out)

def _v839_selected_gun_items():
    """Current selected real lobby item ids for included gun equips only."""
    try:
        if not _v839_skin_hack_active():
            return set()
        now = time.time()
        if now - _v839_sel_cache['at'] < 0.20:
            return set(_v839_sel_cache['ids'])
        gun_equips = globals().get('WEP_GUN_IDS') or {}
        found = set()
        rows = list(WEP.items())
        rows += list((globals().get('WEP_MERGED_DISPLAY') or {}).items())
        for equip_id, row in rows:
            if equip_id not in gun_equips:
                continue
            try:
                skins = list(row[1:])
                idx = _safe_int(sync_attrs.get('iSkin_%s' % equip_id, 0), 0)
                if not (0 < idx <= len(skins)):
                    continue
                template_id = skins[idx - 1]
                item_id = SKIN_TO_ITEM.get(template_id)
                if isinstance(item_id, int) and item_id > 0:
                    found.add(item_id)
            except Exception:
                continue
        _v839_sel_cache['at'] = now
        _v839_sel_cache['ids'] = set(found)
        return found
    except Exception:
        return set()

def _v839_is_selected_gun_upgrade_item(manager, item_id):
    try:
        selected = _v839_selected_gun_items()
        if item_id in selected:
            return True
        base = _v839_base_item(manager, item_id)
        if not base:
            return False
        for selected_id in selected:
            if base == selected_id or base == _v839_base_item(manager, selected_id):
                return True
    except Exception:
        pass
    return False

def _v839_manager_for_call(cls, a):
    try:
        for x in tuple(a):
            if callable(getattr(x, 'GetMaxLevel', None)):
                return x
        instance = getattr(cls, '_instance', None)
        if instance is not None:
            return instance
    except Exception:
        pass
    return cls

def _v839_base_item(manager, item_id):
    key = (id(manager), item_id)
    try:
        if key in _v839_base_cache:
            return _v839_base_cache[key]
        fn = getattr(manager, 'ItemId2BaseLevelItem', None)
        if not callable(fn):
            return None
        base = fn(item_id)
        if isinstance(base, int) and not isinstance(base, bool) and base > 0:
            if len(_v839_base_cache) < 512:
                _v839_base_cache[key] = base
            return base
    except Exception:
        pass
    return None

def _v839_real_max_level(manager, item_id):
    key = (id(manager), item_id)
    if key in _v839_level_busy:
        return None
    fn = getattr(manager, 'GetMaxLevel', None)
    if not callable(fn):
        return None
    _v839_level_busy.add(key)
    try:
        value = fn(item_id)
        if (isinstance(value, int) and not isinstance(value, bool)
                and value > 0):
            return value
    except Exception as e:
        _v839_log(('max-error', item_id, repr(e)),
                  'GetMaxLevel item=%d failed: %r' % (item_id, e), 1)
    finally:
        _v839_level_busy.discard(key)
    return None

def _v841all_gun_upgrade_items():
    """Every included GUN skin with a real lobby-item mapping; never melee."""
    try:
        gun_equips = globals().get('WEP_GUN_IDS') or {}
        melee_equips = globals().get('WEP_MELEE_IDS') or {}
        signature = (len(WEP), sum(len(row) for row in WEP.values()),
                     len(SKIN_TO_ITEM), len(gun_equips))
        if _v841all_level_cache['sig'] == signature:
            return _v841all_level_cache['ids']
        found = set()
        unmapped = 0
        for equip_id, row in WEP.items():
            if equip_id not in gun_equips or equip_id in melee_equips:
                continue
            for template_id in list(row)[1:]:
                item_id = SKIN_TO_ITEM.get(template_id)
                if item_id is None:
                    item_id = (WEP_SKIN_INFO.get(template_id) or {}).get(
                        'lobby_item_id')
                if (isinstance(item_id, int)
                        and not isinstance(item_id, bool) and item_id > 0):
                    found.add(item_id)
                else:
                    unmapped += 1
        _v841all_level_cache.update({
            'sig': signature, 'ids': found, 'unmapped': unmapped})
        _v839_log('all-gun-max-scope',
                  'all-gun max scope mapped=%d unmapped=%d'
                  % (len(found), unmapped), 1)
        return found
    except Exception:
        return set()

def _v841all_is_gun_upgrade_item(manager, item_id):
    try:
        included = _v841all_gun_upgrade_items()
        if item_id in included:
            return True
        base = _v839_base_item(manager, item_id)
        return bool(base and base in included)
    except Exception:
        return False

def _v841all_is_upgrade_item(manager, item_id):
    return _v841all_is_gun_upgrade_item(manager, item_id)

def _v839_cur_level_factory(prev):
    def wrapper(*a, **k):
        original = prev(*a, **k)
        try:
            if not _v839_skin_hack_active():
                return original
            item_id = _v839_item_arg(a, k)
            if item_id is None:
                return original
            manager = _v839_manager_for_call(wrapper._v839_cls, a)
            if not _v841all_is_upgrade_item(manager, item_id):
                return original
            maximum = _v839_real_max_level(manager, item_id)
            if maximum is not None:
                _v839_log(('max-level', item_id, original, maximum),
                          'included gun item=%d level %r -> game max %d'
                          % (item_id, original, maximum), 1)
                return maximum
        except Exception as e:
            _v839_log(('cur-level-error', repr(e)),
                      'current-level wrapper absorbed: %r' % (e,), 2)
        return original
    return wrapper

def _v839_feature_probe_factory(prev, label):
    """Evidence only: the game's real feature configuration decides."""
    def wrapper(*a, **k):
        result = prev(*a, **k)
        try:
            if _v839_skin_hack_active():
                item_id = _v839_item_arg(a, k)
                if item_id is not None:
                    manager = _v839_manager_for_call(wrapper._v839_cls, a)
                    if _v839_is_selected_gun_upgrade_item(manager, item_id):
                        sig = _v839_call_sig(a)
                        _v839_log(('feature', label, sig, repr(result)),
                                  '%s(%s) -> %r (configuration preserved)'
                                  % (label, sig, result), 1)
        except Exception:
            pass
        return result
    return wrapper

def _v839_install_upgrade_level():
    mod = sys.modules.get('gclient.util.gun_upgrade_util')
    cls = getattr(mod, 'GunUpgradeDataMgr', None) if mod is not None else None
    if cls is None:
        return 0

    def cur_factory(prev):
        wrapper = _v839_cur_level_factory(prev)
        wrapper._v839_cls = cls
        return wrapper

    def feature_factory(prev, label):
        wrapper = _v839_feature_probe_factory(prev, label)
        wrapper._v839_cls = cls
        return wrapper

    done = bool(_v839_wrap_method(cls, 'GetCurItemLevel', cur_factory))
    for meth in ('HasFeatureByItemId', 'CanShowFeature'):
        done += bool(_v839_wrap_method(
            cls, meth,
            lambda prev, meth=meth: feature_factory(prev, meth)))
    if done:
        _v839_log('max-installed',
                  'selected-skin real-max hooks=%d; kill features remain '
                  'configuration-driven' % done, 1)
    return int(done)

def _v839_install():
    """Install weapon upgrade + retained weapon addon adapters."""
    result = {'max': 0}
    try:
        result['max'] = _v839_install_upgrade_level()
    except Exception:
        pass
    for name in ('_v841_install_kill_hud', '_v841m2_install', '_v842g_install'):
        try:
            installer = globals().get(name)
            if callable(installer):
                installer()
        except Exception:
            pass
    return result

def _v839_loop():
    # Avoid the game's boot-import storm.  No game import is performed
    # here; the game must load each module before it can be wrapped.
    time.sleep(30.0)
    for _ in range(120):
        try:
            _v839_install()
        except Exception:
            pass
        time.sleep(5.0)

try:
    _v839_log('initial', 'weapon hooks %r' % (_v839_install(),), 1)
except Exception as _v839_boot_error:
    _v839_log('initial-error', 'initial weapon install failed: %r'
              % (_v839_boot_error,), 1)
try:
    if not _ALREADY_LOADED:
        threading.Thread(target=_v839_loop, daemon=True,
                         name='v839-weapon-hooks').start()
except Exception:
    pass
