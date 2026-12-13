# Slim payload: retain the original gun skin list/can-show adapter only.
# Generic melee catalog, ownership, guise, lobby relaxation and equip hooks
# were removed. The established melee_vault retry invokes this weapon adapter.
_v841m2_log_seen = {}
_v841g4_state = threading.local()


def _v841m2_int(value):
    try:
        if isinstance(value, bool):
            return 0
        return int(value)
    except Exception:
        return 0


def _v841m2_result_shape(result):
    if isinstance(result, (list, tuple, set, dict)):
        return '%s[%d]' % (type(result).__name__, len(result))
    return type(result).__name__

def _v841m2_log(key, msg, limit=3):
    try:
        n = _v841m2_log_seen.get(key, 0)
        if n >= limit:
            return
        if len(_v841m2_log_seen) >= 180 and key not in _v841m2_log_seen:
            return
        _v841m2_log_seen[key] = n + 1
        _plog('[V841M2] %s' % (msg,))
    except Exception:
        pass

def _v841m2_install_module(mod, name, factory):
    guard = '_orig_v841m2_' + name
    try:
        if mod is None:
            return False
        prev = getattr(mod, name, None)
        if not callable(prev):
            return False
        # r61: same re-execution recovery as _v218ui_wrap_target - the guard
        # attribute survives a module re-execution while the function is
        # rebound pristine, which locked retries out (r60 device log:
        # real=(0,0) after the space change, icons defaulted).  Any live
        # layer wrapper on the binding means the chain is intact: skip.
        for marker in ('_v841m2_wrap', '_v218ui_wrapper', '_v218li_wrap',
                       '_v839_wrap'):
            if getattr(prev, marker, False):
                return False
        wrapper = factory(prev)
        try:
            wrapper._v841m2_wrap = True
        except Exception:
            pass
        setattr(mod, guard, prev)
        try:
            setattr(mod, name, wrapper)
        except Exception:
            try:
                delattr(mod, guard)
            except Exception:
                pass
            return False
        return True
    except Exception:
        return False

def _v841m2_gun_skin_targets(mod):
    """Cover module functions and Singleton/class/static SDK variants."""
    targets = [mod] if mod is not None else []
    try:
        candidate = getattr(mod, 'GunSkinUtil', None) if mod is not None else None
        if isinstance(candidate, type):
            targets.append(candidate)
        elif candidate is not None:
            # Singleton instances may themselves be callable.
            targets.append(type(candidate))
        instance = getattr(candidate, '_instance', None)
        if instance is not None:
            targets.append(type(instance))
    except Exception:
        pass
    unique = []
    seen = set()
    for target in targets:
        if target is None or id(target) in seen:
            continue
        seen.add(id(target))
        unique.append(target)
    return unique

def _v841g4_list_depth():
    try:
        return int(getattr(_v841g4_state, 'depth', 0))
    except Exception:
        return 0

def _v841g4_can_show_factory(prev):
    def wrapper(*a, **k):
        if _v841g4_list_depth() > 0 and _v839_skin_hack_active():
            _v841m2_log('gun-list-can-show',
                        'GetAllGunSkinItemList scope: CheckGunSkinCanShow -> True', 1)
            return True
        return prev(*a, **k)
    return wrapper

def _v841g4_all_gun_list_factory(prev):
    def wrapper(*a, **k):
        old_depth = _v841g4_list_depth()
        _v841g4_state.depth = old_depth + 1
        try:
            # Arguments (including include_locked/include_mall/need_random),
            # original exceptions, and the original return object are preserved.
            result = prev(*a, **k)
        finally:
            _v841g4_state.depth = old_depth
        if _v839_skin_hack_active():
            gun_id = _v841m2_int(a[0]) if a else _v841m2_int(k.get('gun_id'))
            log_key = ('gun-list-result', gun_id)
            if _v841m2_log_seen.get(log_key, 0) < 1:
                _v841m2_log(log_key,
                            'GetAllGunSkinItemList gun=%d original result=%s; visibility scoped'
                            % (gun_id, _v841m2_result_shape(result)), 1)
        return result
    return wrapper

def _v841g4_install():
    # sys.modules only: no game import or new thread is introduced here.
    stats = {'gun_list': 0, 'gun_can_show': 0}
    gun_mod = sys.modules.get('gclient.util.gun_skin_util')
    release_mod = sys.modules.get('gshare.gun_skin_release_util')
    for target in (release_mod, gun_mod):
        stats['gun_can_show'] += bool(_v841m2_install_module(
            target, 'CheckGunSkinCanShow', _v841g4_can_show_factory))
    for target in _v841m2_gun_skin_targets(gun_mod):
        if isinstance(target, type):
            stats['gun_list'] += bool(_v839_wrap_method(
                target, 'GetAllGunSkinItemList', _v841g4_all_gun_list_factory))
        else:
            stats['gun_list'] += bool(_v841m2_install_module(
                target, 'GetAllGunSkinItemList', _v841g4_all_gun_list_factory))
    if any(stats.values()):
        _v841m2_log('gun-list-installed',
                    'scoped native gun-list visibility hooks %r' % (stats,), 1)
    return stats

def _v841m2_install():
    """Compatibility entrypoint; installs weapon list hooks only."""
    return _v841g4_install()
