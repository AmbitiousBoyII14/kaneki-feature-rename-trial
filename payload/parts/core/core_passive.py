# v7.30R18 SHARED PASSIVE HELPERS (emote / diag / FX only)
# v8.0: the section above is OUR OWN striker core (clean-room). The
# helpers below (scene detection, proto readers, live-object scan)
# are shared infrastructure for the payload's systems.

_HERO_IN_DEEP = [0]

def _hero_id_deep(obj, _depth=0):
    if _depth > 3:
        return None
    _HERO_IN_DEEP[0] += 1
    try:
        return _hero_id_deep_inner(obj, _depth)
    finally:
        _HERO_IN_DEEP[0] -= 1

def _hero_id_deep_inner(obj, _depth=0):
    """Hero id from wherever this object actually keeps it (v7.30 impl
    verbatim: getters, owner chain, id attrs, then the proto's hero_id).
    v7.30R23: the hero hint our Load/Reload wrap stashes on hall models
    (the home lobby doll has no getter of its own)."""
    if obj is None:
        return None
    try:
        _hint = getattr(obj, '_treacky_hero_hint', None)
        if _hint:
            return _hint
    except Exception:
        pass
    for getter in ('GetHeroId', 'GetCurHeroId'):
        try:
            fn = getattr(obj, getter, None)
            if callable(fn):
                v = fn()
                if v:
                    return v
        except Exception:
            pass
    owner = getattr(obj, 'owner', None)
    if owner is not None and owner is not obj:
        v = _hero_id_deep_inner(owner, _depth + 1)
        if v:
            return v
    for attr in ('hero_id', 'real_hero_id', 'heroId', 'cur_hero_id',
                 'arm_hero_id'):
        try:
            v = getattr(obj, attr, None)
            if isinstance(v, int) and v > 0:
                return v
        except Exception:
            pass
    if _HERO_IN_DEEP[0] > 1 or _depth > 0:
        return None
    for meth in ('GetCurArmHeroSkinProto', 'GetActualArmHeroSkinProto',
                 'GetHeroSkinProto', 'GetCurArmHeroSkinItemId'):
        try:
            fn = getattr(obj, meth, None)
            if not callable(fn):
                continue
            v = fn()
            hid = _hero_proto_get(v, 'hero_id')
            if isinstance(hid, int) and hid > 0:
                return hid
        except Exception:
            continue
    # v7.30R24: LAST resort, HALL only - the home lobby doll has no id
    # of its own anywhere, but the hall space's owner is the local
    # player (the striker standing in the lobby IS the equipped hero).
    # Never in a match (every avatar there has its own id) and never
    # deeper in a chain (only the top-level object may inherit the
    # local hero).
    try:
        if _hero_scene_stable() == 'hall':
            sp = getattr(Space, '_instance', None)
            sp_owner = getattr(sp, 'owner', None)
            if sp_owner is not None and sp_owner is not obj:
                return _hero_id_deep_inner(sp_owner, _depth + 1)
    except Exception:
        pass
    return None

def _hero_proto_get(proto, key, dflt=None):
    """taggeddict-safe get: the game's protos are NOT dicts."""
    if proto is None:
        return dflt
    try:
        v = proto.get(key, dflt)
        if v is not None:
            return v
    except Exception:
        pass
    try:
        return getattr(proto, key, dflt)
    except Exception:
        return dflt

def _hero_skin_data_row(lobby_proto):
    """Resolve the authentic hero_skin_data row for a lobby skin item.

    lobby_item_data and hero_skin_data are different contracts: the former
    drives ShowHeroSkinModel/model resources, while the latter drives body
    attachments, effects and native animation state.  Never substitute one
    for the other.  This resolver deliberately fails closed with None.
    """
    try:
        if lobby_proto is None:
            return None
        hero_id = _safe_int(_hero_proto_get(lobby_proto, 'hero_id', None), 0)
        skin_raw = _hero_proto_get(lobby_proto, 'hero_skin_id', None)
        if not hero_id or skin_raw is None:
            return None
        skin_id = _safe_int(skin_raw, -1)
        if skin_id < 0:
            return None
        mod = sys.modules.get('gclient.data.hero_skin_data')
        data = getattr(mod, 'data', None) if mod is not None else None
        if not callable(getattr(data, 'get', None)):
            return None
        group = data.get(hero_id, None)
        if group is None:
            group = data.get(str(hero_id), None)
        if not callable(getattr(group, 'get', None)):
            return None
        row = group.get(skin_id, None)
        if row is None:
            row = group.get(str(skin_id), None)
        if row is None:
            return None
        # If both rows carry the item id, reject an accidental cross-skin
        # mapping instead of rendering a plausible but wrong hero row.
        lobby_item = _hero_proto_get(lobby_proto, 'skin_item_id', None)
        if lobby_item is None:
            lobby_item = _hero_proto_get(lobby_proto, 'id', None)
        row_item = _hero_proto_get(row, 'skin_item_id', None)
        if (lobby_item is not None and row_item is not None
                and _safe_int(lobby_item, 0) != _safe_int(row_item, -1)):
            return None
        return row
    except Exception:
        return None

def _get_forced_hero_skin_proto(hero_id):
    """Selected lobby item -> authentic hero_skin_data row (never lobby)."""
    try:
        lobby_get = globals().get('_get_forced_skin_proto')
        if not callable(lobby_get):
            return None
        return _hero_skin_data_row(lobby_get(hero_id))
    except Exception:
        return None

def _hero_proto_keys(proto, limit=12):
    try:
        return list(proto.keys())[:limit]
    except Exception:
        pass
    try:
        return [a for a in dir(proto) if not a.startswith('_')][:limit]
    except Exception:
        return []

def _hero_kind(obj):
    """'hall' or 'match' for one object - module first, then class name."""
    name = type(obj).__name__
    mod = type(obj).__module__ or ''
    if 'combat_avatar' in mod or 'ShootingRange' in name or 'shootingrange' in mod:
        return 'match'
    if 'avatar' in mod:
        return 'match'
    if 'Doll' in name or 'Hall' in name or 'Mall' in name or 'hall_' in mod:
        return 'hall'
    return None

_scene_space_logged = [None]
_scene_last = [None]
_scene_at = [0.0]
_unlock_try_at = [0.0]

_scene_cls_cache = {'at': 0.0, 'scene': None}

def _scene_from_space():
    """'hall' | 'match' | None, straight from the live Space (v7.30 impl).
    v7.30R19: CACHED - the scene-gated striker flag calls this per hook
    hit, so the imports/isinstance/string work now happen at most twice
    a second instead of on every call (that per-call cost was part of
    the R18 lag)."""
    now = time.time()
    if now - _scene_cls_cache['at'] < 0.5:
        return _scene_cls_cache['scene']
    _scene_cls_cache['at'] = now
    scene = _scene_from_space_uncached()
    _scene_cls_cache['scene'] = scene
    return scene

def _scene_from_space_uncached():
    """'hall' | 'match' | None, straight from the live Space (v7.30 impl)."""
    sp = None
    for name in ('_esp_space', '_game_space'):
        fn = globals().get(name)
        if not callable(fn):
            continue
        try:
            sp = fn()
        except Exception:
            sp = None
        if sp is not None:
            break
    if sp is None:
        return None
    cls = type(sp)
    n = (cls.__name__ or '').lower()
    m = (cls.__module__ or '').lower()
    label = '%s (%s) mro=%s' % (
        cls.__name__, cls.__module__,
        ','.join(c.__name__ for c in getattr(cls, '__mro__', ())[:4]))
    if label != _scene_space_logged[0]:
        _scene_space_logged[0] = label
        _plog('[HERO] space class=%s' % (label,))
    try:
        from gclient.framework.entities.hall_space import HallSpace as _HS
        if isinstance(sp, _HS):
            return 'hall'
    except Exception:
        _HS = None
    try:
        from gclient.framework.entities.space import Space as _SP
        if isinstance(sp, _SP):
            return 'match'
    except Exception:
        pass
    if 'hall' in n or 'mall' in n or 'lobby' in n or 'vault' in n:
        return 'hall'
    if ('range' in n or 'battle' in n or 'fight' in n or 'pve' in n
            or 'shooting' in n or 'game' in n):
        return 'match'
    if 'hall' in m or 'lobby' in m:
        return 'hall'
    if 'range' in m or 'battle' in m or 'gameplay' in m:
        return 'match'
    return None

def _hero_scene():
    """'hall' | 'match' | 'unknown' - the live Space decides (v6.7+)."""
    try:
        by_space = _scene_from_space()
        if by_space:
            return by_space
    except Exception:
        pass
    return 'unknown'

def _hero_scene_stable():
    """The scene we act on: a gap in detection never flips it.
    v7.30R17: simplified - the v7.30 block used this to re-push the
    striker on hall entry; with the ORIGINAL BSB block the hooks apply
    on the game's own show/load, so this only tracks + logs the scene."""
    scene = _hero_scene()
    if scene == 'unknown':
        return _scene_last[0] or 'hall'
    if scene != _scene_last[0]:
        _scene_last[0] = scene
        _scene_at[0] = time.time()
        # v7.30R20: a new space means new entities - cached visibility
        # answers from the old space are stale, drop them all.
        try:
            _vis_cache_clear()
        except Exception:
            pass
        _plog('[HERO] scene %s' % (scene,))
    return scene

def _hero_in_match():
    """True when a match / training ground is live."""
    try:
        return _hero_scene_stable() == 'match'
    except Exception:
        return False

def _hero_scene_ok(obj):
    """Only act on objects that belong to the scene we are in."""
    scene = _hero_scene_stable()
    kind = _hero_kind(obj)
    if kind is None or scene == 'unknown':
        return True
    return kind == scene

def _hero_forced_pick():
    """True when at least one hero has a striker index selected."""
    try:
        for hid in list(HERO.keys()):
            if _safe_int(sync_attrs.get('iHeroSkin_%d' % hid, 0), 0) > 0:
                return True
    except Exception:
        pass
    return False

_fx_seed_logged = {}     # weapon-FX seed log counter per skin id (shared)

_hero_gc_cache = {'at': 0.0, 'objs': []}

def _hero_live_objects():
    """Live dolls/models, found by a bounded heap walk.

    The v7.30 block recorded these for free from its descriptor hooks;
    the ORIGINAL BSB block has no instrumentation, so this scans the
    heap instead - throttled to one walk per 5 s (the v6.1 lesson: an
    unthrottled gc walk blocked the game thread ~1 s). Consumers: the
    emote replay (which adds its own gc pass on top), the IDS dump,
    the menu Equip nudge and the apply loop's change detector."""
    import gc as _gc
    now = time.time()
    if now - _hero_gc_cache['at'] < 5.0:
        return list(_hero_gc_cache['objs'])
    out = []
    seen = set()
    try:
        for obj in _gc.get_objects():
            t = type(obj)
            if t in seen:
                continue
            seen.add(t)
            if _hero_kind(obj) is None:
                continue
            out.append(obj)
    except Exception:
        pass
    _hero_gc_cache['at'] = now
    _hero_gc_cache['objs'] = out
    return list(out)
