# v7.30R20: STRIKER IN-MATCH SKIN + EFFECTS (the DSID layer)

def _striker_native_combat_owned():
    """True when the native Striker state/consumer layer owns combat.

    The pre-native combat wrappers below were best-effort visual workarounds.
    Once native equip/readback is enabled they must not replace execution,
    Nova-form, low-level, or hand-model state a second time.  Lookup is dynamic
    because the native installer is defined later in this payload.
    """
    try:
        gate = globals().get('_v109_category_enabled')
        return bool(callable(gate) and gate('striker'))
    except Exception:
        return False
# Device rounds R11-R13 proved this one getter's forced answer is what
# raises the striker skin AND its effects in a match (R12 passive = no
# effects, v7.7 raw = effects). R18 shipped it as a test button; R19
# removed the whole layer and the device test came back "effects only
# in lobby, nothing in gameplay". R20 restores it with NO button: it is
# armed whenever the striker master switch says the current scene may
# force (in a match that is the bStrikerMatch button via the gated
# flag), and it only ever answers when the game asks about NO specific
# item - specific-item queries stay honest. The BSB block itself stays
# byte-verbatim; this is an add-on layer around Player-prefixed
# avatars, exactly as it was in R18.
_HEROFX_SPECS = (
    ('gclient.framework.entities.avatar', 'PlayerAvatar'),
    ('gclient.gameplay.logic_base.entities.combat_avatar', 'CombatAvatar'),
    ('gclient.gameplay.logic_base.entities.combat_avatar',
     'PlayerCombatAvatar'),
    ('gclient.gameplay.logic_shootingrange.combat_avatar_shootingrange',
     'PlayerCombatAvatarShootingRange'),
    ('gclient.gameplay.logic_shootingrange.combat_avatar_shootingrange',
     'RobotCombatAvatarShootingRange'),
)
_herofx_notes = {}

def _herofx_note(tag, text):
    try:
        n = _herofx_notes.get(tag, 0) + 1
        _herofx_notes[tag] = n
        if n <= 3 or n % 50 == 0:
            _plog('[HERO-FX] %s (#%d)' % (text, n))
    except Exception:
        pass

def _install_striker_effects_class(cls, found=None):
    """Wrap GetDisplayHeroSkinItemId (the DSID getter) on ONE class."""
    try:
        cls_name = cls.__name__
    except Exception:
        return
    prev = cls.__dict__.get('GetDisplayHeroSkinItemId')
    if not callable(prev) or getattr(prev, '_treacky_dsid', False):
        return
    label = '%s.GetDisplayHeroSkinItemId' % cls_name

    def _make_dsid(_prev, _label):
        # v7.30R27: signature-transparent (same crash class the R26 log
        # caught on ghsp - never pad positional args on passthrough).
        def wrapper(self, *a, **k):
            try:
                skin_item_id = k.get('skin_item_id', None)
                if len(a) > 0 and skin_item_id is None:
                    skin_item_id = a[0]
                if (sync_attrs.get('bHeroSkinHack', False)
                        and not _striker_native_combat_owned()
                        and _hero_scene_stable() == 'match'
                        and type(self).__name__.startswith('Player')):
                    gf = globals().get('_get_forced_skin')
                    hid = _hero_id_deep(self)
                    forced = gf(hid) if (hid and callable(gf)) else None
                    if forced and not _safe_int(skin_item_id, 0):
                        _herofx_note(_label,
                                     '%s -> %s (match)' % (_label, forced))
                        return forced
            except Exception:
                pass
            return _prev(self, *a, **k)
        wrapper._treacky_dsid = True
        return wrapper

    try:
        setattr(cls, 'GetDisplayHeroSkinItemId',
                _make_dsid(prev, label))
        if found is not None:
            found.append(label)
    except Exception:
        pass

def _install_striker_effects():
    found = []
    for mod_name, cls_name in _HEROFX_SPECS:
        mod = sys.modules.get(mod_name)
        if mod is None:
            try:
                mod = __import__(mod_name, globals(), locals(), ['x'], 0)
            except Exception:
                mod = None
        cls = getattr(mod, cls_name, None) if mod is not None else None
        if isinstance(cls, type):
            _install_striker_effects_class(cls, found)
    return found

_herofx_tries = [0]

def _striker_effects_watcher():
    """Avatar classes load at different times - retry (cheap, idempotent)
    until the getter is wrapped on at least two of them."""
    while True:
        try:
            found = _install_striker_effects()
            _herofx_tries[0] += 1
            if found:
                _herofx_note('install',
                             'striker in-match layer wrapped %r (try %d)'
                             % (found, _herofx_tries[0]))
                if len(found) >= 2:
                    return
            if _herofx_tries[0] >= 360:   # ~1 h of 10 s retries
                return
        except Exception:
            pass
        try:
            time.sleep(10.0)
        except Exception:
            return

try:
    threading.Thread(target=_striker_effects_watcher, daemon=True).start()
except Exception:
    pass

_v8_twin_honest_until = [0.0]   # v8.10: Nova twin build window -
                                # hero_skin_proto answers honest

# v7.30R21: IN-MATCH SKIN CHANNEL (cached_property hero_skin_proto)
# The original block only hooks hero_skin_proto when it is a plain
# property. On the current game the match avatar's hero_skin_proto is
# a cached_property - the block's own installer skips it (by design of
# the zip it came from), so in a match the game kept reading the REAL
# skin: effects arrived (the DSID layer) but the model never changed.
# This add-on wraps the cached_property's function the same way the
# block wraps plain properties: gate on (the scene-gated flag), resolve
# the hero, return the forced proto. The block stays byte-verbatim.
# r68: shared wrapper registry + chain-walker. Prevents ping-pong wrapper
# stacking between independent installers (_treacky_mdlf <-> _v2199rs on
# PlayerCombatAvatar.OnReloadPlayerModel caused 4x RecursionError in r67).
_WRAP_REGISTRY = set()
_WRAP_LINK_ATTRS = (
    '_treacky_orig', '_v2199rs_orig', '_v2200_orig', '_v2197_orig',
    '_v2198_orig', '_prev', '_orig', '__wrapped__',
)

def _wrap_chain_has(fn, attr, depth=24):
    """True when `attr` is set on `fn` or anywhere inside its wrapper chain."""
    seen = set()
    stack = [fn]
    steps = 0
    while stack and steps < depth:
        cur = stack.pop()
        if cur is None:
            continue
        cid = id(cur)
        if cid in seen:
            continue
        seen.add(cid)
        steps += 1
        try:
            if getattr(cur, attr, False):
                return True
        except Exception:
            pass
        for link in _WRAP_LINK_ATTRS:
            try:
                nxt = getattr(cur, link, None)
                if callable(nxt) and id(nxt) not in seen:
                    stack.append(nxt)
            except Exception:
                pass
        try:
            cells = getattr(cur, '__closure__', None)
            if cells:
                for c in cells:
                    try:
                        val = c.cell_contents
                    except Exception:
                        continue
                    if callable(val) and id(val) not in seen:
                        stack.append(val)
        except Exception:
            pass
    return False

def _wrap_already(tag, cls, meth, fn):
    """O(1) registry check + chain-walk fallback (never double-wraps)."""
    key = (tag, id(cls), meth)
    if key in _WRAP_REGISTRY:
        return True
    if _wrap_chain_has(fn, tag):
        _WRAP_REGISTRY.add(key)
        return True
    return False

def _wrap_mark(tag, cls, meth, wrapped, orig=None):
    _WRAP_REGISTRY.add((tag, id(cls), meth))
    try:
        setattr(wrapped, tag, True)
        if orig is not None and not hasattr(wrapped, '_treacky_orig'):
            wrapped._treacky_orig = orig
    except Exception:
        pass

def _install_hsp_force(cls, found=None, local_only=False):
    try:
        cp = cls.__dict__.get('hero_skin_proto')
        if cp is None or isinstance(cp, property):
            return False                # absent, or block already handles
        f = getattr(cp, 'func', None) or getattr(cp, 'fget', None)
        if not callable(f) or getattr(f, '_treacky_hspf', False):
            return False
        if getattr(cp, '_treacky_hspf', False):
            return False

        def _forced(self, _f=f, _lo=local_only):
            result = _f(self)
            try:
                # Native GetHeroSkinProto is the single combat resolver.  The
                # official cached_property delegates there; forcing the cached
                # result here would bypass execution/form transitions.
                if (_lo and _striker_native_combat_owned()
                        and _hero_scene_stable() == 'match'):
                    return result
                if (not _lo and _striker_native_combat_owned()
                        and not _striker_native_local_display(self)):
                    return result
                if sync_attrs.get('bHeroSkinHack', False):
                    # v7.30R22: in a match, combat avatars force ONLY for
                    # the local player - enemy avatars that share a hero
                    # with one of our picks keep their real skin. In the
                    # hall there are no combat avatars, so hero-id
                    # forcing stays fine there.
                    if (_lo and _hero_scene_stable() == 'match'
                            and not _striker_is_local(self)):
                        return result
                    # v8.10: the Nova twin skill builds its model from
                    # the avatar's skin state - keep the property
                    # HONEST during the twin build (the striker skill
                    # must stay the skill visual, not the skin).
                    try:
                        if _lo and time.time() < _v8_twin_honest_until[0]:
                            return result
                    except Exception:
                        pass
                    hid = None
                    if hasattr(self, 'GetHeroId'):
                        hid = self.GetHeroId()
                    elif hasattr(self, 'hero_id'):
                        hid = self.hero_id
                    if hid:
                        resolver = globals().get(
                            '_get_forced_hero_skin_proto')
                        if callable(resolver):
                            fp = resolver(hid)
                            if fp is not None:
                                _herofx_note(
                                    'hero_skin_proto',
                                    'hero_skin_proto -> authentic hero row')
                                return fp
            except Exception:
                pass
            return result
        _forced.__name__ = getattr(f, '__name__', 'hero_skin_proto')
        _forced._treacky_hspf = True
        CP = type(cp)
        new_cp = CP(_forced)
        try:
            new_cp._treacky_hspf = True
        except Exception:
            pass
        setattr(cls, 'hero_skin_proto', new_cp)
        if found is not None:
            found.append(cls.__name__)
        return True
    except Exception:
        return False

def _install_ghsp_class(cls, found=None):
    """v7.30R22: wrap GetHeroSkinProto on the COMBAT avatar classes.
    The original block hooks it on PlayerAvatar only - on the current
    game the match avatar is a PlayerCombatAvatar, so the match model
    channel the block was built for never fires. Same semantics as the
    block's hook, but LOCAL-ONLY in a match (enemies keep their real
    skins) and only when the game asks about no specific item."""
    try:
        cls_name = cls.__name__
    except Exception:
        return
    prev = cls.__dict__.get('GetHeroSkinProto')
    if not callable(prev) or getattr(prev, '_treacky_ghsp', False):
        return
    label = '%s.GetHeroSkinProto' % cls_name

    def _make_ghsp(_prev, _label):
        # v7.30R27: SIGNATURE-TRANSPARENT. The R26 device log caught the
        # real crash: the game calls GetHeroSkinProto() with ZERO args
        # (cimp_model._on_set_arm_clothes), and this wrapper used to
        # repack the call as _prev(self, None, None) - 3 positional args
        # into 1-arg CombatAvatarMember.GetHeroSkinProto -> TypeError
        # inside the game's on_setattr -> the vault / avatar-card CRASH
        # (64 hits in one log, also the lag). Passthrough now forwards
        # the EXACT args, always.
        def wrapper(self, *a, **k):
            try:
                # v7.30R27: any live PlayerAvatar passing through here
                # is the equip-by-game trigger (the R26 trigger methods
                # were never called by this game).
                try:
                    if callable(getattr(self, 'ArmHeroSkin', None)):
                        _avatar_note_seen(self)
                except Exception:
                    pass
                hero_id = k.get('hero_id', None)
                skin_item_id = k.get('skin_item_id', None)
                if len(a) > 0 and hero_id is None:
                    hero_id = a[0]
                if len(a) > 1 and skin_item_id is None:
                    skin_item_id = a[1]
                if (sync_attrs.get('bHeroSkinHack', False)
                        and not _striker_native_combat_owned()
                        and not _safe_int(skin_item_id, 0)
                        and _hero_scene_stable() == 'match'
                        and _striker_is_local(self)):
                    if not hero_id:
                        if hasattr(self, 'GetHeroId'):
                            hero_id = self.GetHeroId()
                        elif hasattr(self, 'hero_id'):
                            hero_id = self.hero_id
                    if hero_id:
                        resolver = globals().get(
                            '_get_forced_hero_skin_proto')
                        if callable(resolver):
                            fp = resolver(hero_id)
                            if fp is not None:
                                _herofx_note(
                                    _label,
                                    '%s -> authentic hero row (match, local)'
                                    % _label)
                                return fp
            except Exception:
                pass
            return _prev(self, *a, **k)
        wrapper._treacky_ghsp = True
        return wrapper

    try:
        setattr(cls, 'GetHeroSkinProto', _make_ghsp(prev, label))
        if found is not None:
            found.append(label)
    except Exception:
        pass

# v7.30R23: the classic per-hero equip getters - the original block's
# PlayerAvatar channel never fires on this game version (R22 device
# log: block hook counters all zero for a whole session), and
# GetHeroSkinProto on the combat avatar fires only ~3x per match, so
# it is not the model driver either. These are the remaining known
# per-hero channels the match model can be built from.
_ARM_SPECS = (
    ('GetCurArmSkinItemId', 'id'),
    ('GetActualArmSkinItemId', 'id'),
    ('GetCurArmHeroSkinProto', 'proto'),
    ('GetActualArmHeroSkinProto', 'proto'),
    ('GetModelUnitID', 'unit'),
)

def _install_arm_force(cls, found=None):
    """v7.30R23: wrap the equip/model getters on ONE combat class.
    Match + LOCAL avatar only (enemies, robots and the hall stay on
    their real answers)."""
    try:
        cls_name = cls.__name__
    except Exception:
        return
    for meth, kind in _ARM_SPECS:
        try:
            prev = cls.__dict__.get(meth)
            if not callable(prev) or _wrap_already('_treacky_armf', cls, meth, prev) \
                    or _wrap_chain_has(prev, '_skhk'):
                continue
            label = '%s.%s' % (cls_name, meth)

            def _make_arm(_prev, _label, _kind):
                def wrapper(self, *a, **k):
                    try:
                        if (sync_attrs.get('bHeroSkinHack', False)
                                and not _striker_native_combat_owned()
                                and _hero_scene_stable() == 'match'
                                and _striker_is_local(self)):
                            gf = globals().get('_get_forced_skin')
                            gfp = globals().get('_get_forced_skin_proto')
                            ghp = globals().get(
                                '_get_forced_hero_skin_proto')
                            hid = None
                            if a:
                                try:
                                    hid = _safe_int(a[0], 0) or None
                                except Exception:
                                    hid = None
                            if not hid:
                                hid = _hero_id_deep(self)
                            forced = gf(hid) if (hid and callable(gf)) \
                                else None
                            if forced:
                                if _kind == 'id':
                                    _herofx_note(_label,
                                                 '%s -> %s (match, local)'
                                                 % (_label, forced))
                                    return forced
                                if _kind == 'proto':
                                    fp = ghp(hid) if callable(ghp) else None
                                    if fp is not None:
                                        _herofx_note(
                                            _label,
                                            '%s -> authentic hero row '
                                            '(match, local)' % (_label,))
                                        return fp
                                fp = gfp(hid) if callable(gfp) else None
                                if _kind == 'unit':
                                    mid = _hero_proto_get(
                                        fp, 'model_id', None) \
                                        if fp is not None else None
                                    if mid:
                                        _herofx_note(_label,
                                                     '%s -> %s (match, '
                                                     'local)'
                                                     % (_label, mid))
                                        return mid
                    except Exception:
                        pass
                    return _prev(self, *a, **k)
                wrapper._treacky_armf = True
                wrapper._treacky_orig = _prev
                return wrapper

            _w_arm = _make_arm(prev, label, kind)
            _wrap_mark('_treacky_armf', cls, meth, _w_arm, prev)
            setattr(cls, meth, _w_arm)
            if found is not None:
                found.append(label)
        except Exception:
            continue

# v7.30R24: the R23 device log's match probe named the combat avatar's
# REAL model pipeline: InitAvatarModel / OnLoadModel / OnReloadModel /
# OnReloadPlayerModel / CacheModel / ShowModel / GetModelData /
# GetReplaceModelID (RobotCombatAvatarShootingRange exposes exactly
# InitAvatarModel -> OnLoadModel -> ShowModel). Map the equipped skin's
# model fields onto our pick's fields everywhere in that pipeline -
# match + LOCAL avatar only.
_MDL_SPECS = ('InitAvatarModel', 'OnLoadModel', 'OnReloadModel',
              'OnReloadPlayerModel', 'CacheModel', 'ShowModel',
              'GetModelData', 'GetReplaceModelID')
_MDL_FIELDS = ('model_id', 'fps_model_id', 'model_id_alb')
# v8.06: the v8.05 log recomputed the map on EVERY pipeline call
# (the getters hit #50/#100) - the resolution chain reads data tables
# and the avatar, which during match loading stalled the game thread
# for up to 76s. Cache per (hero, pick sig, real skin, avatar).
_v8_mdlmap_cache = {}

def _striker_model_map(self):
    """real-skin model field -> forced model field for this avatar."""
    try:
        gfp = globals().get('_get_forced_skin_proto')
        if not callable(gfp):
            return None
        hid = _hero_id_deep(self)
        if not hid:
            return None
        forced = gfp(hid)
        if forced is None:
            return None
        real_id = None
        for meth in ('GetActualSkinItemId', '_GetActualHeroSkinItemId',
                     'GetCurArmSkinItemId'):
            try:
                fn = getattr(self, meth, None)
                if callable(fn):
                    # our own wraps answer the FORCED id - read through
                    # to the ORIGINAL so the map stays real -> forced
                    orig = getattr(fn, '_treacky_orig', None)
                    if callable(orig):
                        v = orig(self)
                    elif any(getattr(fn, _mk, False) for _mk in
                             ('_treacky_armf', '_treacky_ghsp',
                              '_treacky_avsk')):
                        continue
                    else:
                        v = fn()
                    if v:
                        real_id = v
                        break
            except Exception:
                continue
        _ck = (hid, _hero_apply_sig[0], real_id, id(self))
        _ce = _v8_mdlmap_cache.get(_ck)
        if _ce is not None and time.time() - _ce[0] < 10.0:
            return _ce[1]
        mapping = {}
        if real_id:
            try:
                import gclient.data.lobby_item_data as _lid
                real = _lid.data.get(real_id)
            except Exception:
                real = None
            if real is not None:
                for f in _MDL_FIELDS:
                    rv = _hero_proto_get(real, f, None)
                    fv = _hero_proto_get(forced, f, None)
                    if rv and fv and rv != fv:
                        mapping[rv] = fv
        if not mapping:
            # v8.05: NO real skin armed - the server can revert the
            # equip between sessions (the v8.04 device log proved it:
            # every Load came back model_id=None, the local match
            # avatar built the DEFAULT model and the R24 base lookup
            # found nothing because the hero tables carry no model
            # fields). Resolve the hero's DEFAULT model from every
            # source we have and map each to the pick's counterpart.
            base_by_field = {}
            # (a) the hero's default item proto (hero_item_id)
            try:
                mod = sys.modules.get('gclient.data.hero_data')
                data = getattr(mod, 'data', None)
                hp2 = data.get(hid) if hasattr(data, 'get') else None
                hitem = _hero_proto_get(hp2, 'hero_item_id', None)
                if hitem:
                    import gclient.data.lobby_item_data as _lid2
                    dp = _lid2.data.get(hitem)
                    for f in _MDL_FIELDS:
                        v = _hero_proto_get(dp, f, None)
                        if v:
                            base_by_field.setdefault(f, set()).add(v)
            except Exception:
                pass
            # (b) the avatar's own current model (what it actually
            # loaded while the arm state was empty). NOTE: in a match
            # these properties may already answer the FORCED model
            # (v8.06 unit-model force) - same-value maps are filtered.
            try:
                v = _safe_int(getattr(self, 'unit_model_id', None), 0)
                if v:
                    base_by_field.setdefault('model_id',
                                             set()).add(v)
            except Exception:
                pass
            try:
                v = _safe_int(getattr(self, 'hand_model_id', None), 0)
                if v:
                    base_by_field.setdefault('fps_model_id',
                                             set()).add(v)
            except Exception:
                pass
            # (c) the avatar's default skin proto (read through the
            # wrapper to the ORIGINAL - our wraps answer the pick)
            try:
                fn = getattr(self, 'GetHeroSkinProto', None)
                orig = getattr(fn, '_treacky_orig', None) \
                    if callable(fn) else None
                if callable(orig):
                    dp = orig(self)
                    for f in _MDL_FIELDS:
                        v = _hero_proto_get(dp, f, None)
                        if v:
                            base_by_field.setdefault(f, set()).add(v)
            except Exception:
                pass
            # (d) the R24 hero-table lookup (kept - harmless)
            base = _striker_hero_base_model(hid)
            if base:
                base_by_field.setdefault('model_id', set()).add(base)
            # field-to-field: default.model_id -> pick.model_id,
            # default.fps -> pick.fps (never cross-field).
            for f, bvs in base_by_field.items():
                fv = _hero_proto_get(forced, f, None)
                for bv in bvs:
                    if bv and fv and bv != fv:
                        mapping[bv] = fv
        try:
            if len(_v8_mdlmap_cache) > 8:
                _v8_mdlmap_cache.clear()
            _v8_mdlmap_cache[_ck] = (time.time(), mapping or None)
        except Exception:
            pass
        return mapping or None
    except Exception:
        return None

def _striker_hero_base_model(hero_id):
    """The hero's default model id from the hero data tables."""
    try:
        for mod_name in ('gclient.data.hero_data',
                         'gclient.data.hero_skin_data'):
            mod = sys.modules.get(mod_name)
            if mod is None:
                continue
            data = getattr(mod, 'data', None)
            if not hasattr(data, 'get'):
                continue
            hp = data.get(hero_id)
            for f in ('model_id', 'base_model_id', 'hero_model_id'):
                v = _hero_proto_get(hp, f, None)
                if v:
                    return v
    except Exception:
        pass
    return None

def _install_model_force(cls, found=None):
    """v7.30R24: wrap the avatar model pipeline on ONE combat class.
    Any model-id argument (or dict field) that belongs to the avatar's
    REAL equipped skin is swapped for our pick's counterpart."""
    try:
        cls_name = cls.__name__
    except Exception:
        return
    for meth in _MDL_SPECS:
        try:
            prev = cls.__dict__.get(meth)
            if not callable(prev) or _wrap_already('_treacky_mdlf', cls, meth, prev):
                continue
            label = '%s.%s' % (cls_name, meth)
            is_get = meth in ('GetModelData', 'GetReplaceModelID')

            def _make_mdl(_prev, _label, _get):
                def wrapper(self, *a, **k):
                    try:
                        # v7.30R27: bStrikerTPS extends the model force
                        # past the match into the emote window (emote =
                        # TPS camera; the third-person model the user
                        # actually SEES is built there).
                        _tps = False
                        if sync_attrs.get('bStrikerTPS', False):
                            try:
                                _tps = time.time() < _striker_emote_until[0]
                            except Exception:
                                _tps = False
                        if (sync_attrs.get('bHeroSkinHack', False)
                                and not _striker_native_combat_owned()
                                and (_hero_scene_stable() == 'match'
                                     or _tps)
                                and _striker_is_local(self)):
                            mapping = _striker_model_map(self)
                            # v8.05: visibility - which pipeline
                            # methods fire for the LOCAL avatar in a
                            # match and what map they got (capped per
                            # label). If the skin still fails to show
                            # in match, this line names the channel.
                            _herofx_note(
                                _label + ':pipe', '%s (match, local) %s'
                                % (_label,
                                   ('map=%r' % (sorted(
                                       mapping.items())[:3],))
                                   if mapping else 'nomap'))
                            if mapping:
                                if _get:
                                    res = _prev(self, *a, **k)
                                    rv = res if isinstance(res, int) \
                                        else None
                                    if rv is None and hasattr(res, 'get'):
                                        rv = _hero_proto_get(res,
                                                             'model_id',
                                                             None)
                                    if rv in mapping:
                                        _herofx_note(
                                            _label, '%s -> %s (match, '
                                            'local)' % (_label, mapping[rv]))
                                        if isinstance(res, int):
                                            return mapping[rv]
                                        try:
                                            res['model_id'] = mapping[rv]
                                        except Exception:
                                            pass
                                        return res
                                    if not rv and mapping:
                                        # v8.06: the game asked for a
                                        # replace/model id and has NONE
                                        # (no real skin armed) - answer
                                        # the pick's model, exactly what
                                        # a real equipped skin would do.
                                        try:
                                            _hid0 = _hero_id_deep(self)
                                            _gfp0 = globals().get(
                                                '_get_forced_skin_proto')
                                            _fp0 = _gfp0(_hid0) \
                                                if (_hid0 and callable(
                                                    _gfp0)) else None
                                            fv = _hero_proto_get(
                                                _fp0, 'model_id', None)
                                        except Exception:
                                            fv = None
                                        if fv:
                                            _herofx_note(
                                                _label, '%s empty -> %s '
                                                '(match, local fill)'
                                                % (_label, fv))
                                            if isinstance(res, int):
                                                return fv
                                            try:
                                                res['model_id'] = fv
                                            except Exception:
                                                pass
                                        return res
                                    if rv:
                                        # v8.10: the v8.09 unmapped
                                        # fill is REVERTED - it broke
                                        # the Nova twin striker skill
                                        # (the game asks GetReplace-
                                        # ModelID for the TWIN's model
                                        # too; answering the pick's
                                        # skin made the skill visual
                                        # become the skin). Unmapped
                                        # answers stay honest; the TPS
                                        # emote body is handled at the
                                        # hero_skin_proto property now
                                        # (the original mod's channel).
                                        _herofx_note(
                                            _label + ':seen',
                                            '%s res=%r unmapped' % (_label,
                                                                    rv))
                                    return res
                                na = list(a)
                                for i, av in enumerate(na):
                                    if isinstance(av, int) and av in mapping:
                                        _herofx_note(
                                            _label, '%s arg %s -> %s '
                                            '(match, local)'
                                            % (_label, av, mapping[av]))
                                        na[i] = mapping[av]
                                    elif hasattr(av, 'get') and \
                                            hasattr(av, '__setitem__'):
                                        mv = _hero_proto_get(av, 'model_id',
                                                              None)
                                        if mv in mapping:
                                            try:
                                                av['model_id'] = mapping[mv]
                                            except Exception:
                                                pass
                                a = na
                    except Exception:
                        pass
                    return _prev(self, *a, **k)
                wrapper._treacky_mdlf = True
                wrapper._treacky_orig = _prev
                return wrapper

            _w_mdl = _make_mdl(prev, label, is_get)
            _wrap_mark('_treacky_mdlf', cls, meth, _w_mdl, prev)
            setattr(cls, meth, _w_mdl)
            if found is not None:
                found.append(label)
        except Exception:
            continue

# v10.12.3 STEP 0 - DIAGNOSTICS ONLY (NO behaviour change)
#
# Ref: STRIKER_FPP_SKYDIVE_REPLAY_DIAGNOSIS.md.  The device logs prove the
# hand_model_id wrapper IS installed yet never fires, and that four avatar
# builders are unwrapped.  One device capture is needed to name the silent
# gate and record what those builders are called with.
#
# Everything here is BOUNDED LOGGING plus pass-through wrappers: no value is
# substituted, no model is built, no state is written, no per-frame work is
# registered.  Delete this whole block once the evidence has been captured.
_STEP0_DIAG = False
_STEP0_TAG = 'NEXORA-STEP0-DIAG-v10.12.3-unlock-trim'
_STEP0_EVENT_METHODS = (
    'OnReloadHandModel',
    'ReplayForHandModel',
    'OnReplayHandModelLoaded',
    'OnReplayHandModelReloaded',
    'RefreshLowerModelForPara',
    'Reload3PModelForVehicle',
)
_step0_notes = {}
_step0_probe_installed = set()
_step0_boot_logged = [False]

def _step0_note(tag, text):
    """Bounded, deduplicated line. Never raises; text may be a lazy callable."""
    try:
        if not _STEP0_DIAG:
            return
        n = _step0_notes.get(tag, 0) + 1
        _step0_notes[tag] = n
        if n <= 3 or n % 50 == 0:
            body = text() if callable(text) else text
            _plog('[STEP0] %s (#%d)' % (body, n))
    except Exception:
        pass

# r52 THE "STRIKER GOES TPS ON FPS" LATENCY.
#
        # Device log (r51), hero 105, inside a match (see the R*_FIXES.md changelogs)
_V2105_FPS_OWED = {'hero': 0, 'at': 0.0}

def _v2105_note_fps_debt(hid):
    """Remember that a local in-match striker pick was not answerable yet."""
    try:
        _V2105_FPS_OWED['hero'] = _v109_int(hid, 0)
        _V2105_FPS_OWED['at'] = time.time()
    except Exception:
        pass

def _v2105_pay_fps_debt(hid):
    """One official FPS hand rebuild, only if this hero still owes one.

    Called from the answer branch of _v109_hand_model_for: by the time it runs
    the pick HAS resolved, so the rebuild reads the correct model.  Never
    rebuilds twice for the same hero, never runs per-frame, and clears the
    debt whether or not the rebuild was accepted (a failure must not turn
    into a rebuild loop).

    r52a: this used to call _v2102_refresh_hand, which gates on
    _v2102_evo_active() -> _v2101_nova_evo_selection().  That is the NOVA
    EVOLUTION path and returns (0,0,0,0) for a plain striker suit, so the
    payment bailed on its very first gate and the device log carried no
    rebuild at all.  The channel that actually rebuilds the local FPS hands
    is _v2100_fps_refresh - it is the one that emits the working
    '[FPSARMS] arm-clothes refresh ... fps=OnReloadHandModel' line.
    """
    try:
        if _v109_int(hid, 0) != _V2105_FPS_OWED['hero']:
            return False
        _V2105_FPS_OWED['hero'] = 0
        fn = globals().get('_v2100_fps_refresh')
        if not callable(fn):
            return False
        # owner=None / item=0: _v2100_fps_refresh resolves the item itself
        # via _v2100_fps_resolve and re-applies every fail-closed gate
        # (scene, suit, row_hero, modern fps id).  The explicit hero only
        # targets the rebuild at the operator whose pick just landed.
        rebuilt = fn(None, _v109_int(hid, 0), 0)
        if rebuilt:
            _plog('[FPSOWED] striker-fps-owed hero=%s: one official hand '
                  'rebuild paid the boot-order debt' % (hid,))
        return bool(rebuilt)
    except Exception:
        return False

def _step0_gate(name, extra=''):
    """Name the exact silent exit of _v109_hand_model_for, plus its gates."""
    try:
        native = globals().get('_striker_native_combat_owned')
        owned = bool(callable(native) and native())
        hack = bool(sync_attrs.get('bHeroSkinHack', False))
        scene = _hero_scene_stable()
        # r52: a no-proto exit on a local match avatar is the boot-order race
        # described above - latch it so the resolved pick can pay it back.
        if name == 'no-proto' and scene == 'match' and hack:
            try:
                hid = int(extra.split('hid=')[1].split()[0].strip(','))
            except Exception:
                hid = 0
            if hid:
                _v2105_note_fps_debt(hid)
        _step0_note('gate:' + name, lambda: 'hand_model_id gate=%s '
                    'bHeroSkinHack=%r native_combat_owned=%r scene=%r %s'
                    % (name, hack, owned, scene, extra))
    except Exception:
        pass

def _step0_install_event_probes():
    """READ-ONLY wrappers on the four unwrapped avatar model builders.

    Deliberately does NOT read hand_model_id: reading it would trip the very
    property we are measuring and contaminate the "is it ever read" answer.
    Only plain functions are wrapped; descriptors are left untouched.
    """
    if not _STEP0_DIAG:
        return []
    if not _step0_boot_logged[0]:
        _step0_boot_logged[0] = True
        _plog('[STEP0] diagnostics active %s' % _STEP0_TAG)
    newly = []
    for mod_name, cls_name in _HEROFX_SPECS:
        try:
            mod = sys.modules.get(mod_name)
            cls = getattr(mod, cls_name, None) if mod is not None else None
            if not isinstance(cls, type):
                continue
            for meth in _STEP0_EVENT_METHODS:
                key = (mod_name, cls_name, meth)
                if key in _step0_probe_installed:
                    continue
                prev = cls.__dict__.get(meth)
                if not isinstance(prev, type(lambda: 0)) \
                        or getattr(prev, '_step0_probe', False):
                    continue
                label = '%s.%s' % (cls_name, meth)

                def _make(_prev, _label):
                    @functools.wraps(_prev)
                    def wrapper(self, *a, **k):
                        try:
                            _step0_note('event:' + _label, lambda:
                                '%s called args=%r kw=%r scene=%r local=%r '
                                'hero=%r' % (
                                    _label, [repr(x)[:48] for x in a[:4]],
                                    [repr(x)[:48] for x in list(k.items())[:4]],
                                    _hero_scene_stable(),
                                    bool(_striker_is_local(self)),
                                    _hero_id_deep(self)))
                        except Exception:
                            pass
                        return _prev(self, *a, **k)
                    wrapper._step0_probe = True
                    return wrapper

                setattr(cls, meth, _make(prev, label))
                _step0_probe_installed.add(key)
                newly.append(label)
        except Exception:
            continue
    if newly:
        _plog('[STEP0] event probes installed %r' % (newly,))
    return newly

def _v109_hand_model_vetoed():
    """True only when BOTH the retired legacy master and the live native
    striker unlock are off - then never touch the hands.

    v10.12.3 FIX R1.  Step 0 (levi_debug-14.txt) logged twelve consecutive
    veto exits with bHeroSkinHack=False but native_combat_owned=True.  Unlock
    Striker drives bCosmeticUnlockStriker, not the retired per-scene legacy
    keys, so the FPP hand channel stayed closed for the whole match.  This is
    additive: when the legacy master is on the answer is exactly as before,
    and any failure still fails closed.  The Step 0 gate name and every other
    gate/log marker are deliberately kept verbatim for the next device log.
    """
    try:
        if bool(sync_attrs.get('bHeroSkinHack', False)):
            return False
        category = globals().get('_v109_category_enabled')
        if callable(category) and category('striker'):
            return False
    except Exception:
        return True
    return True

def _v109_hand_model_for(self):
    """The authorised fps_model_id for this avatar's hands, or None.

    v10.12.2-lagfix-r1.  Why this exists:

    Every striker skin row carries TWO model ids (device log,
    HERO_SKIN_INFO count=556):

        3001130351  ZERO - Levi: Battle-Hardened
                    model_id=511300332      <- third-person body / doll
                    fps_model_id=511300331  <- FIRST-PERSON ARMS

    The hands the player sees in a match are built from fps_model_id, not
    model_id.  The old layer that forced hand_model_id
    (_install_unit_model_force) bails out on
    ``not _striker_native_combat_owned()`` - i.e. the moment the striker
    category is switched on (which is the default), the hands are left
    entirely to the native layer.  The native layer, in the r1 session, never
    ran a single body/hands refresh: the whole sky-r1 log has ZERO
    'striker-combat-show' lines, while the equip itself did happen
    ('RPC=ArmHeroSkin item=3001150050').  Net effect on device: every striker
    skin shows its body but the arms keep the default mesh - because only
    model_id was ever honoured and fps_model_id was never applied by anything.

    So: answer the pick's fps_model_id for the LOCAL avatar in a match, read
    from the same authentic tables the game uses
    (lobby_item_data -> fps_model_id).  Enemies and other players are never
    touched.
    """
    try:
        if _v109_hand_model_vetoed():
            _step0_gate('veto-bHeroSkinHack')
            return None
        if _hero_scene_stable() != 'match':
            _step0_gate('scene-not-match')
            return None
        if not _striker_is_local(self):
            _step0_gate('not-local')
            return None
        hid = _hero_id_deep(self)
        if not hid:
            _step0_gate('no-hero-id')
            return None
        # rev 28 (vc258): ONLY an injected vault pick forces the hands.
        # Base suits and genuine/server picks keep the game's honest hand
        # channel (log 13: hero 101's base suit answered fps_model_id=20356,
        # a body-scale model -> giant FPS; stale iHeroSkin keys same risk).
        fp = None
        fp_id = 0
        gfs = globals().get('_get_forced_skin')
        gfp = globals().get('_get_forced_skin_proto')
        try:
            sid = _safe_int(gfs(hid), 0) if callable(gfs) else 0
            if sid and _v109_injected_record(sid) is not None:
                fp = gfp(hid) if callable(gfp) else None
                fp_id = sid
        except Exception:
            fp = None
        if fp is None:
            own = globals().get('_fixr1_own_hand_proto')
            try:
                legacy = globals().get('_v109_striker_legacy_skin')
                own_id = _v109_int(legacy(hid), 0) if callable(legacy) else 0
            except Exception:
                own_id = 0
            if own_id and _v109_injected_record(own_id) is not None:
                candidate = own(hid) if callable(own) else None
                if candidate is not None:
                    fp = candidate
                    fp_id = own_id
        if fp is None:
            _step0_gate('no-proto', 'hid=%r pick=%r' % (hid, fp_id))
            return None
        # rev 29 (vc259): the pick must be THIS hero's own suit.  debug-14
        # forced pick=3000000130 - a base/universal suit (row hero 0, not
        # hero 113's) - onto hero 113's hands all session; it passed the
        # injected-record guard because the V2193 feed makes every vault
        # insertion an injected record.  Universal/base suits and other
        # heroes' suits keep the game's native hand channel (decline is
        # fail-closed and named for the next device log).
        row_hero = -1
        try:
            row_fn = globals().get('_v109_row')
            row = row_fn(fp_id) if callable(row_fn) and fp_id else None
            if row is not None:
                field_fn = globals().get('_v109_field')
                row_hero = (_v109_int(field_fn(row, 'hero_id', 0), 0)
                            if callable(field_fn) else -1)
        except Exception:
            row_hero = -1
        if fp_id and row_hero != hid:
            _step0_gate('answer-declined-hero',
                        'hid=%r pick=%d row_hero=%r (not this hero\'s suit)'
                        % (hid, fp_id, row_hero))
            return None
        value = _hero_proto_get(fp, 'fps_model_id', None)
        value = _safe_int(value, 0)
        # rev 29 (vc259) required a 9-digit fps_model_id because hero 113's
        # BASE suit once answered 20356 (body-scale -> giant FPS view).  The
        # r60 device log disproved the blanket rule: hero 101 ETHAN's genuine
        # suit row answers the 5-digit PAIR fps=20001 / model=20002 straight
        # from the game's own table
        #   {'id': 3001010038, 'name': 'ETHAN - Cyberhunter', 'hero_id': 101,
        #    'hero_skin_id': 35, 'fps_model_id': 20001, 'model_id': 20002}
        # which follows the exact modern convention (108: 510800181/510800182,
        # 113: 511300331/511300332 - the arms id sits one below the body id).
        # The blanket decline froze hero 101's hands out for a whole session
        # (550+ 'answer-declined-fps' lines, TPS body inside the FPS view).
        #
        # r61 rule, still behind the rev-28/29 injected-pick and row-hero
        # gates above, still fail-closed:
        #   * absent/zero fps_model_id -> decline.
        #   * modern id (>= 100000000) -> accept (unchanged).
        #   * legacy id -> accept ONLY when the row is a real per-hero SKIN
        #     (hero_skin_id > 0, so base/level suits stay out) AND the row
        #     carries a DISTINCT arms/body pair (fps != model, so a
        #     body-scale model in the fps slot stays out).  Anything
        #     unreadable declines.
        if value <= 0:
            _step0_gate('answer-declined-fps',
                        'hid=%r fps_model_id=%r pick=%d (absent)'
                        % (hid, value, fp_id))
            return None
        if value < 100000000:
            body_id = _safe_int(_hero_proto_get(fp, 'model_id', None), 0)
            skin_id = _safe_int(_hero_proto_get(fp, 'hero_skin_id', None), 0)
            if not skin_id or not body_id or value == body_id:
                _step0_gate(
                    'answer-declined-fps-legacy',
                    'hid=%r fps_model_id=%r pick=%d skin=%r body=%r '
                    '(legacy row is not a distinct per-hero arms model)'
                    % (hid, value, fp_id, skin_id, body_id))
                return None
        _step0_gate('answer', 'hid=%r fps_model_id=%r pick=%d'
                    % (hid, value, fp_id))
        # r52: the pick has now resolved - if an earlier read in this match
        # had to decline it (hero_infos not populated yet), rebuild the hands
        # once so they stop showing the TPS body model they were built from.
        _v2105_pay_fps_debt(hid)
        return value or None
    except Exception:
        _step0_gate('exception')
        return None

def _install_hand_model_native(cls, found=None):
    """Additive fps_model_id layer for the local player's hands only.

    Deliberately INDEPENDENT of _striker_native_combat_owned(): that gate
    exists so two layers never fight over the same property, and the native
    layer demonstrably does not write hand_model_id at all.  This one only
    ever ANSWERS a different value than the original would (it never stores
    anything), and it always reports itself in the log so the next device log
    can confirm the channel rather than us guessing again.
    """
    try:
        cls_name = cls.__name__
    except Exception:
        return
    attr = 'hand_model_id'
    try:
        prev = cls.__dict__.get(attr)
        if isinstance(prev, property):
            fget = getattr(prev, 'fget', None)
            if not callable(fget) or getattr(fget, '_treacky_hmn', False):
                return

            def _fg_w(self):
                forced = _v109_hand_model_for(self)
                if forced:
                    try:
                        _herofx_note('%s.%s' % (cls_name, attr),
                                     '%s -> %s (match, local hands, '
                                     'fps_model_id)' % (attr, forced))
                    except Exception:
                        pass
                    return forced
                return fget(self)
            _fg_w._treacky_hmn = True
            setattr(cls, attr, property(_fg_w, prev.fset, prev.fdel,
                                        prev.__doc__))
            if found is not None:
                found.append('%s.%s' % (cls_name, attr))
        elif prev is not None and callable(getattr(prev, 'func', None)):
            f = prev.func
            if getattr(f, '_treacky_hmn', False):
                return

            def _f_w(self):
                forced = _v109_hand_model_for(self)
                if forced:
                    try:
                        _herofx_note('%s.%s' % (cls_name, attr),
                                     '%s -> %s (match, local hands, '
                                     'fps_model_id)' % (attr, forced))
                    except Exception:
                        pass
                    return forced
                return f(self)
            _f_w._treacky_hmn = True
            try:
                ncp = type(prev)(_f_w)
            except Exception:
                return
            setattr(cls, attr, ncp)
            if found is not None:
                found.append('%s.%s' % (cls_name, attr))
    except Exception:
        return

def _install_unit_model_force(cls, found=None):
    """v8.06: the v8.05 device log proved the match model pipeline
    carries NO mappable ids - InitAvatarModel/ShowModel/GetModelData/
    GetReplaceModelID fired with a live map and ZERO swaps. The ids
    live in the avatar's unit_model_id / hand_model_id properties.
    Force those on the LOCAL avatar in a match (enemies stay real)."""
    try:
        cls_name = cls.__name__
    except Exception:
        return
    for attr, field in (('unit_model_id', 'model_id'),
                        ('hand_model_id', 'fps_model_id')):
        try:
            prev = cls.__dict__.get(attr)
            if isinstance(prev, property):
                fget = getattr(prev, 'fget', None)
                if not callable(fget) \
                        or getattr(fget, '_treacky_umf', False):
                    continue

                def _mk_prop(_prev, _fget, _label, _field):
                    def fget_w(self):
                        try:
                            if (sync_attrs.get('bHeroSkinHack', False)
                                    and not _striker_native_combat_owned()
                                    and _hero_scene_stable() == 'match'
                                    and _striker_is_local(self)):
                                hid = _hero_id_deep(self)
                                gfp = globals().get(
                                    '_get_forced_skin_proto')
                                fp = gfp(hid) if (hid and callable(gfp)) \
                                    else None
                                if fp is not None:
                                    v = _hero_proto_get(fp, _field, None)
                                    if v:
                                        _herofx_note(
                                            _label, '%s -> %s (match, '
                                            'local unit model)'
                                            % (_label, v))
                                        return v
                        except Exception:
                            pass
                        try:
                            return _fget(self)
                        except Exception:
                            return None
                    fget_w._treacky_umf = True
                    return fget_w
                _fg = _mk_prop(prev, fget, '%s.%s' % (cls_name, attr),
                               field)
                setattr(cls, attr, property(_fg, prev.fset, prev.fdel,
                                            prev.__doc__))
                if found is not None:
                    found.append('%s.%s' % (cls_name, attr))
            elif prev is not None and callable(getattr(prev, 'func',
                                                       None)):
                # cached_property variant (like hero_skin_proto)
                f = prev.func
                if getattr(f, '_treacky_umf', False):
                    continue

                def _mk_cp(_prev, _f, _label, _field):
                    def f_w(self):
                        try:
                            if (sync_attrs.get('bHeroSkinHack', False)
                                    and not _striker_native_combat_owned()
                                    and _hero_scene_stable() == 'match'
                                    and _striker_is_local(self)):
                                hid = _hero_id_deep(self)
                                gfp = globals().get(
                                    '_get_forced_skin_proto')
                                fp = gfp(hid) if (hid and callable(gfp)) \
                                    else None
                                if fp is not None:
                                    v = _hero_proto_get(fp, _field, None)
                                    if v:
                                        _herofx_note(
                                            _label, '%s -> %s (match, '
                                            'local unit model)'
                                            % (_label, v))
                                        return v
                        except Exception:
                            pass
                        return _f(self)
                    f_w._treacky_umf = True
                    return f_w
                CP = type(prev)
                _fw = _mk_cp(prev, f, '%s.%s' % (cls_name, attr), field)
                try:
                    ncp = CP(_fw)
                except Exception:
                    continue
                setattr(cls, attr, ncp)
                if found is not None:
                    found.append('%s.%s' % (cls_name, attr))
        except Exception:
            continue

# v7.30R24: game-native EQUIP. The R23 probe showed PlayerAvatar has the
# game's own Arm* methods (ArmHeroSkin, ArmGunSkin, ArmGunGuise, ...).
# When the game arms a hero/gun with the real skin, substitute our pick
# so the skin flows through the game's own arming pipeline - the
# "equip by game, not by menu" channel. Menu systems stay untouched.
def _install_armstar_force(cls, found=None):
    try:
        cls_name = cls.__name__
    except Exception:
        return
    for meth in ('ArmHeroSkin', 'ArmGunSkin', 'ArmGunGuise'):
        try:
            prev = cls.__dict__.get(meth)
            if not callable(prev) or _wrap_already('_treacky_arms', cls, meth, prev):
                continue
            label = '%s.%s' % (cls_name, meth)

            def _make_arms(_prev, _label, _meth):
                def wrapper(self, *a, **k):
                    _arm_mark = False
                    _arm_hid = None
                    _arm_forced = None
                    _arm_change_hid = None
                    try:
                        na = list(a)
                        if _meth == 'ArmHeroSkin':
                            _native_gate = globals().get('_v109_native_arm_takeover')
                            _native_block = (callable(_native_gate)
                                             and _native_gate('striker'))
                            if (sync_attrs.get('bHeroSkinHack', False)
                                    and _striker_scene_gate()
                                    and not _native_block):
                                hid = None
                                for av in na:
                                    if isinstance(av, int) and av > 100:
                                        hid = av
                                        break
                                if not hid:
                                    hid = _hero_id_deep(self)
                                # v8.13: striker SWAP detection. The
                                # sig holds every hero's pick, so it
                                # does NOT change on Ethan -> Nova.
                                # v10.8: remember the requested hero here,
                                # but invalidate/repaint only AFTER the
                                # native arm returns.  The v10.7 pre-native
                                # repaint could re-show the old operator.
                                if hid:
                                    _arm_change_hid = hid
                                gf = globals().get('_get_forced_skin')
                                forced = gf(hid) if (hid and callable(gf)) \
                                    else None
                                if forced:
                                    for i, av in enumerate(na):
                                        if isinstance(av, int) and i > 0 \
                                                and av != hid:
                                            na[i] = forced
                                            break
                                    _herofx_note(_label,
                                                 '%s -> %s (equip by game)'
                                                 % (_label, forced))
                                    # Commit only after the original native
                                    # method returns successfully below.
                                    _arm_mark = True
                                    _arm_hid = hid
                                    _arm_forced = forced
                        else:
                            _native_gate = globals().get('_v109_native_arm_takeover')
                            _native_block = (callable(_native_gate)
                                             and _native_gate('weapon'))
                            wfx = (globals().get('_weaponfx_forced_for')
                                   if not _native_block else None)
                            if callable(wfx):
                                gun = None
                                for av in na:
                                    if isinstance(av, int):
                                        gun = av
                                        break
                                if gun:
                                    forced = wfx(gun)
                                    if forced:
                                        for i, av in enumerate(na):
                                            if isinstance(av, int) and i > 0\
                                                    and av != gun:
                                                na[i] = forced
                                                break
                                        _herofx_note(
                                            _label, '%s gun %s -> %s '
                                            '(equip by game)'
                                            % (_label, gun, forced))
                        a = na
                    except Exception:
                        pass
                    _arm_result = _prev(self, *a, **k)
                    if _arm_mark and _arm_result is not False:
                        try:
                            if _hero_apply_sig[0]:
                                _avatar_equip_sig[0] = _hero_apply_sig[0]
                                _avatar_equip_aid[0] = id(self)
                                _target_state = globals().get(
                                    '_v842_hero_equip_target')
                                if _target_state is not None:
                                    _target_state[0] = _arm_forced
                        except Exception:
                            pass
                    if _arm_change_hid and _arm_result is not False:
                        try:
                            _v814_on_hero_change(
                                _arm_change_hid, 'ArmHeroSkin')
                        except Exception:
                            pass
                    return _arm_result
                wrapper._treacky_arms = True
                wrapper._treacky_orig = _prev
                return wrapper

            _w_arms = _make_arms(prev, label, meth)
            _wrap_mark('_treacky_arms', cls, meth, _w_arms, prev)
            setattr(cls, meth, _w_arms)
            if found is not None:
                found.append(label)
        except Exception:
            continue

# Keep the ordinary equipped skin id aligned with the pick.  The native
# GetSkinStartAnim* getters are deliberately NOT wrapped: they drive the
# authentic intro cue, its attachments/effects, and the completion-to-idle
# transition.  Returning 0/None here was global animation suppression.
def _install_doll_state_force(cls, found=None):
    try:
        cls_name = cls.__name__
    except Exception:
        return
    meth = 'GetActualSkinItemId'
    try:
        prev = cls.__dict__.get(meth)
        if not callable(prev) or _wrap_already('_treacky_dstate', cls, meth, prev):
            return
        label = '%s.%s' % (cls_name, meth)

        def wrapper(self, *a, **k):
            try:
                if (sync_attrs.get('bHeroSkinHack', False)
                        and not _hero_in_match()
                        and (not _striker_native_combat_owned()
                             or _striker_native_local_display(self))
                        and _striker_scene_gate()):
                    hid = None
                    try:
                        hid = self.GetHeroId()
                    except Exception:
                        hid = None
                    if not hid:
                        hid = _hero_id_deep(self)
                    gf = globals().get('_get_forced_skin')
                    forced = gf(hid) if (hid and callable(gf)) else None
                    if forced:
                        _herofx_note(label, '%s -> %s (doll state)'
                                     % (label, forced))
                        return forced
            except Exception:
                pass
            return prev(self, *a, **k)
        wrapper._treacky_dstate = True
        wrapper._treacky_orig = prev
        _wrap_mark('_treacky_dstate', cls, meth, wrapper, prev)
        setattr(cls, meth, wrapper)
        if found is not None:
            found.append(label)
    except Exception:
        pass

# v7.30R25: the combat avatar's OWN equipped-skin getter. The R23 probe
# showed CombatAvatar._GetActualHeroSkinItemId - the model build can
# read the avatar's actual skin through it. Match + LOCAL only.
def _install_avskin_force(cls, found=None):
    try:
        cls_name = cls.__name__
    except Exception:
        return
    for meth in ('_GetActualHeroSkinItemId', 'GetActualSkinItemId'):
        try:
            prev = cls.__dict__.get(meth)
            if not callable(prev) or _wrap_already('_treacky_avsk', cls, meth, prev):
                continue
            label = '%s.%s' % (cls_name, meth)

            def _make_avsk(_prev, _label):
                def wrapper(self, *a, **k):
                    try:
                        if (sync_attrs.get('bHeroSkinHack', False)
                                and not _striker_native_combat_owned()
                                and _hero_scene_stable() == 'match'
                                and _striker_is_local(self)):
                            hid = None
                            if a:
                                try:
                                    hid = _safe_int(a[0], 0) or None
                                except Exception:
                                    hid = None
                            if not hid:
                                hid = _hero_id_deep(self)
                            if hid:
                                gf = globals().get('_get_forced_skin')
                                forced = gf(hid) if (hid and callable(gf)) \
                                    else None
                                if forced:
                                    _herofx_note(
                                        _label, '%s -> %s (match, local '
                                        'skin state)' % (_label, forced))
                                    return forced
                    except Exception:
                        pass
                    return _prev(self, *a, **k)
                wrapper._treacky_avsk = True
                wrapper._treacky_orig = _prev
                return wrapper

            _w_avsk = _make_avsk(prev, label)
            _wrap_mark('_treacky_avsk', cls, meth, _w_avsk, prev)
            setattr(cls, meth, _w_avsk)
            if found is not None:
                found.append(label)
        except Exception:
            continue

# v7.30R26: EQUIP BY GAME. R25 device evidence: nothing we force on
# the READ side moves the visible model - the doll state getters were
# never even called in the lobby, and the avatar state getters
# answered our pick 3x in match with no model change. The one channel
# that demonstrably moves the model EVERYWHERE (lobby doll, match
# avatar, vault, cards) is the game's OWN equip verb -
# PlayerAvatar.ArmHeroSkin - the same call the vault / hero-window UI
# makes when the player equips a skin. We call it ourselves now:
# lobby contexts only (never mid-match), once per pick signature and
# once per avatar instance, deferred 0.5 s on its own thread so it
# can never re-enter the frame that triggered it. Signature, call
# shape and result are logged so R27 can be surgical if it fails.
_avatar_equip_sig = [None]              # last sig we equipped
_avatar_seen_log_n = [0]                # v8.02: capture diagnostics
_v8_skip_notes = set()                  # v8.02: equip skip reasons
_avatar_equip_aid = [None]              # id(avatar) we equipped on
_avatar_equip_busy = [False]
_avatar_equip_probed = [False]          # ArmHeroSkin signature logged
_avatar_show_probed = {}                # trigger method -> return logged
_avatar_seen_ref = None                 # weakref -> last PlayerAvatar seen

def _v8_skip_note(reason):
    """v8.02: one-shot log for every silent skip in the equip path -
    the v8.01 device log could not tell 'no avatar seen' from 'seen but
    skipped', which is exactly what we need to know next time."""
    try:
        if reason in _v8_skip_notes:
            return
        _v8_skip_notes.add(reason)
        _plog('[V8] equip skipped: %s' % (reason,))
    except Exception:
        pass

def _avatar_note_seen(avatar):
    """v7.30R27: the ghsp wrapper hands us every live avatar that owns
    an ArmHeroSkin verb (= PlayerAvatar, the local player). Remember it
    (weakref) and try the equip-by-game call - _avatar_try_equip gates
    itself (hall only, once per pick sig + avatar instance)."""
    global _avatar_seen_ref
    try:
        if avatar is None:
            return
        try:
            _avatar_seen_ref = weakref.ref(avatar)
        except Exception:
            _avatar_seen_ref = None
        try:
            if _avatar_seen_log_n[0] < 5:
                _avatar_seen_log_n[0] += 1
                _plog('[V8] avatar seen %s id=0x%x'
                      % (type(avatar).__name__, id(avatar)))
        except Exception:
            pass
        _avatar_try_equip(avatar)
    except Exception:
        pass

def _avatar_try_equip(avatar):
    """Arm our forced skin through the game's own equip verb."""
    try:
        if _avatar_equip_busy[0] or avatar is None:
            _v8_skip_note('avatar is None' if avatar is None
                          else 'equip busy')
            return
        if not sync_attrs.get('bHeroSkinHack', False):
            _v8_skip_note('skin hack off')
            return
        try:
            if _hero_in_match():
                _v8_skip_note('in match (lobby only)')
                return
        except Exception:
            pass
        sig = _hero_apply_sig[0]
        if not sig:
            _v8_skip_note('no pick sig yet')
            return
        aid = id(avatar)
        if (_avatar_equip_sig[0] == sig and _avatar_equip_aid[0] == aid):
            return
        gf = globals().get('_get_forced_skin')
        if not callable(gf):
            return
        hid = None
        try:
            hid = _hero_id_deep(avatar)
        except Exception:
            hid = None
        forced = gf(hid) if hid else None
        if not forced:
            _v8_skip_note('no forced skin (hero=%r)' % (hid,))
            return
        # v8: write our pick into the player's own equip fields first -
        # the same reason the weapon skin shows everywhere.
        try:
            _v8_data_write(avatar)
        except Exception:
            pass
        _avatar_equip_busy[0] = True

        def _run():
            try:
                time.sleep(0.5)
                try:
                    arm = getattr(avatar, 'ArmHeroSkin', None)
                    if not callable(arm):
                        _plog('[HERO-SCENE] ArmHeroSkin missing on %s'
                              % type(avatar).__name__)
                        return
                    if not _avatar_equip_probed[0]:
                        _avatar_equip_probed[0] = True
                        try:
                            _plog('[HERO-SCENE] ArmHeroSkin sig %s'
                                  % (inspect.signature(arm),))
                        except Exception:
                            _plog('[HERO-SCENE] ArmHeroSkin sig ?')
                    # signature unknown on device (name only in the R25
                    # api dump) - try the equip-verb shapes in order,
                    # log the one that lands. First success wins.
                    _equipped = False
                    for _shape, _args, _kw in (
                            ('(hero_id, skin_item_id)',
                             (hid, forced), {}),
                            ('(skin_item_id=)', (), {'skin_item_id': forced}),
                            ('(item_id=)', (), {'item_id': forced}),
                            ('(skin_id,)', (forced,), {})):
                        try:
                            rr = arm(*_args, **_kw)
                            _plog('[HERO-SCENE] ArmHeroSkin%s -> %r'
                                  ' [shape %s]' % (_shape, rr, _shape))
                            _equipped = True
                            break
                        except TypeError:
                            continue
                        except Exception as _ae:
                            _plog('[HERO-SCENE] ArmHeroSkin%s err %r'
                                  % (_shape, _ae,))
                            break
                    if not _equipped:
                        _plog('[HERO-SCENE] ArmHeroSkin no shape fit '
                              '(hid=%r forced=%r)' % (hid, forced))
                    else:
                        _avatar_equip_sig[0] = sig
                        _avatar_equip_aid[0] = aid
                except Exception as e:
                    _plog('[HERO-SCENE] ArmHeroSkin err %r' % (e,))
            finally:
                _avatar_equip_busy[0] = False

        threading.Thread(target=_run, daemon=True).start()
    except Exception:
        try:
            _avatar_equip_busy[0] = False
        except Exception:
            pass

def _install_avatar_equip_force(cls, found=None):
    """v7.30R26: trigger surface for the equip-by-game call. Wraps the
    PlayerAvatar read verbs the game hits when it builds the player's
    show model (cards / lobby / vault). v8.08: the armed-gun-skin
    getters are NOT wrapped - forcing them fed gun-skin ids into the
    game's hero-skin flow and the skin-choose screen said LOCKED
    (v8.07 device log: hero_choose_comp.OnChoose -> CallServerOld got
    a None proto). The wraps hand the live avatar instance to
    _avatar_try_equip and (once) log the answer shape."""
    try:
        if cls.__name__ != 'PlayerAvatar':
            return
    except Exception:
        return
    for meth in ('OnGetPlayerShowModel', 'GetAvatarModelShowInfo'):
        try:
            prev = getattr(cls, meth, None)
            if not callable(prev) or _wrap_already('_treacky_gequip', cls, meth, prev):
                continue
            label = 'PlayerAvatar.%s' % (meth,)

            def _make_gequip(_prev, _label, _meth):
                def wrapper(self, *a, **k):
                    rr = _prev(self, *a, **k)
                    try:
                        if _meth not in _avatar_show_probed:
                            _avatar_show_probed[_meth] = True
                            try:
                                _plog('[HERO-SCENE] %s -> %s'
                                      % (_label, repr(rr)[:200]))
                            except Exception:
                                pass
                        _avatar_try_equip(self)
                    except Exception:
                        pass
                    return rr
                wrapper._treacky_gequip = True
                # v8.07: _v8_probe_skin_fields reads the REAL code
                # object through _treacky_orig - without this the
                # data-write field probe found nothing (test DW1).
                wrapper._treacky_orig = _prev
                return wrapper

            _w_ge = _make_gequip(prev, label, meth)
            _wrap_mark('_treacky_gequip', cls, meth, _w_ge, prev)
            setattr(cls, meth, _w_ge)
            if found is not None:
                found.append(label)
        except Exception:
            continue

# v7.30R24: game-native EMOTE - when the user plays ANY emote (wheel in
# the lobby, wheel in match), the armed emote becomes OUR pick, through
# the game's own emote pipeline. The menu replay/feed stay untouched.
def _install_native_emote_force():
    found = []
    # hall: the proto the show model resolves for the armed emote
    try:
        _emc = sys.modules.get(
            'gclient.gamesystem.models.hall_emote_model_component')
        if _emc is None:
            _emc = __import__(
                'gclient.gamesystem.models.hall_emote_model_component',
                globals(), locals(), ['EmoteModelComponent'], 0)
        _cls = getattr(_emc, 'EmoteModelComponent', None)
        prev = _cls.__dict__.get('GetEmoteProto') \
            if isinstance(_cls, type) else None
        if callable(prev) and not getattr(prev, '_treacky_nem', False):
            def _make_nem(_prev):
                def wrapper(self, *a, **k):
                    try:
                        # v8.09: the auto-apply is REMOVED - the game
                        # asks GetEmoteProto at every hall re-entry and
                        # the forced answer was the "it auto plays emote
                        # when I get back to the lobby" report. Emotes
                        # apply through the user's own plays (the
                        # swap/anim/entry rewrites) and the menu
                        # replay. The wrap stays for the repair below.
                        pass
                    except Exception:
                        pass
                    # v8.09: the game's own GetEmoteProto raises on
                    # models without emote_item_id armed (the v8.07
                    # dump: HallDollShowModel). Fill 0 (= no emote) and
                    # retry - honest answer, no traceback.
                    try:
                        return _prev(self, *a, **k)
                    except AttributeError as _ae:
                        if 'emote_item_id' in str(_ae):
                            try:
                                self.emote_item_id = 0
                            except Exception:
                                pass
                            return _prev(self, *a, **k)
                        raise
                wrapper._treacky_nem = True
                return wrapper
            setattr(_cls, 'GetEmoteProto', _make_nem(prev))
            found.append('EmoteModelComponent.GetEmoteProto')
    except Exception:
        pass
    # match/shooting range: the emote that begins + its model info
    try:
        _cav = sys.modules.get(
            'gclient.gameplay.logic_base.entities.combat_avatar')
        if _cav is not None:
            for cls_name in ('PlayerCombatAvatar', 'CombatAvatar'):
                _cls = getattr(_cav, cls_name, None)
                if not isinstance(_cls, type):
                    continue
                for meth in ('BeginEmoteState', 'GetEmoteModelInfo'):
                    try:
                        prev = _cls.__dict__.get(meth)
                        if not callable(prev) or getattr(
                                prev, '_treacky_nem', False):
                            continue
                        label = '%s.%s' % (cls_name, meth)

                        def _make_nem2(_prev, _label):
                            def wrapper(self, *a, **k):
                                try:
                                    # v8.08: the rewrite is back for
                                    # the LOCAL avatar everywhere -
                                    # see _emote_wrap for the freeze
                                    # re-analysis (the real cause was
                                    # the game's own GetEmoteModelInfo
                                    # raise, repaired below).
                                    if (sync_attrs.get('bEmoteHack', False)
                                            and _safe_int(sync_attrs.get(
                                                'iEmoteSel', 0), 0) > 0):
                                        if _striker_is_local(self):
                                            fe = globals().get(
                                                '_get_forced_emote')
                                            item = (fe() if callable(fe)
                                                    else None)
                                            if item:
                                                na = list(a)
                                                for i, av in enumerate(na):
                                                    if isinstance(av, int):
                                                        na[i] = item
                                                        break
                                                _herofx_note(
                                                    _label,
                                                    '%s -> %s (native '
                                                    'emote)' % (_label,
                                                                item))
                                                a = na
                                        else:
                                            _ea_seen(_label,
                                                     _ea_arg_id(a, k))
                                except Exception:
                                    pass
                                # v8.08: the v8.07 emote dump PROVED
                                # the real implementation raises
                                # AttributeError (is_hall_emote) on
                                # match/range avatars - the emote state
                                # entered, the model info never came,
                                # the striker was stuck ('emote TPS
                                # not working', and the v8.03
                                # 'freeze'). Fill the missing attr and
                                # retry.
                                try:
                                    return _prev(self, *a, **k)
                                except AttributeError as _ae:
                                    if 'is_hall_emote' in str(_ae):
                                        try:
                                            self.is_hall_emote = False
                                        except Exception:
                                            pass
                                        return _prev(self, *a, **k)
                                    if '_space' in str(_ae):
                                        # v8.16: the EVA-01 refusal on
                                        # the v8.15 device -
                                        # PlayerCombatAvatarShooting-
                                        # Range has no _space at
                                        # cimp_emote.py:531. Heal it
                                        # with the live Space and
                                        # retry once.
                                        _sp16 = _v816_space_instance()
                                        if _sp16 is not None:
                                            try:
                                                self._space = _sp16
                                            except Exception:
                                                pass
                                            _plog('[V816] healed '
                                                  'missing _space '
                                                  '(%s)' % (_label,))
                                            return _prev(self, *a, **k)
                                    raise
                                except TypeError as _te15:
                                    if 'cannot unpack' in str(_te15):
                                        _plog('[V815] %s unpack '
                                              'guarded: %r'
                                              % (_label, _te15))
                                        return None
                                    raise
                            wrapper._treacky_nem = True
                            return wrapper
                        setattr(_cls, meth, _make_nem2(prev, label))
                        found.append(label)
                    except Exception:
                        continue
    except Exception:
        pass
    return found

def _install_v815_arrow_guard():
    """v8.15: arrow.LoadModelSkin raised KeyError 46x on the v8.14
    device (template rows without gun_skin_part_mat_list). The row
    heal above prevents the known key; this guard makes ANY
    missing-key or unpack failure in the arrow model-skin path
    non-fatal (log + honest skip) instead of killing the process.
    Idempotent."""
    found = []
    try:
        _mod = sys.modules.get(
            'gclient.gameplay.logic_base.entities.arrow')
        if _mod is None:
            return found

        def _make_guard(_prev, _label):
            def _guarded(*a, **k):
                try:
                    return _prev(*a, **k)
                except KeyError as _ke:
                    _plog('[V815] %s KeyError guarded: %r'
                          % (_label, _ke))
                    return None
                except TypeError as _te:
                    if 'cannot unpack' in str(_te):
                        _plog('[V815] %s unpack guarded: %r'
                              % (_label, _te))
                        return None
                    raise
            _guarded._treacky_v815 = True
            _guarded._treacky_orig = _prev
            return _guarded

        for _attr in ('LoadModelSkin', 'OnMissileModelLoad'):
            try:
                _fn = getattr(_mod, _attr, None)
                if callable(_fn) \
                        and not getattr(_fn, '_treacky_v815', False):
                    setattr(_mod, _attr,
                            _make_guard(_fn, 'arrow.%s' % (_attr,)))
                    found.append('arrow.%s' % (_attr,))
            except Exception:
                pass
        for _cname, _cls in list(vars(_mod).items()):
            if not isinstance(_cls, type):
                continue
            for _m in ('LoadModelSkin', 'OnMissileModelLoad'):
                try:
                    _prev = _cls.__dict__.get(_m)
                    if not callable(_prev) or getattr(
                            _prev, '_treacky_v815', False):
                        continue
                    setattr(_cls, _m,
                            _make_guard(_prev,
                                        'arrow.%s.%s' % (_cname, _m)))
                    found.append('arrow.%s.%s' % (_cname, _m))
                except Exception:
                    continue
    except Exception:
        pass
    return found

def _install_v815_mall_guard():
    """v8.15: the mall hero-window floor comp crashed twice on the
    v8.14 device - AttributeError(item_id) inside GetFloorProto via
    LeftSkinV6Intro. Heal item_id = 0 and retry (the pattern that
    fixed emote_item_id and is_hall_emote). Idempotent."""
    found = []
    try:
        _mod = sys.modules.get(
            'gclient.gamesystem.uihall.uihero.'
            'hero_window_model_comp')
        if _mod is None:
            return found
        for _cname, _cls in list(vars(_mod).items()):
            if not isinstance(_cls, type):
                continue
            _prev = _cls.__dict__.get('GetFloorProto')
            if not callable(_prev) or getattr(
                    _prev, '_treacky_v815', False):
                continue

            def _make_gp(_prev2, _label):
                def _gp(self, *a, **k):
                    try:
                        return _prev2(self, *a, **k)
                    except AttributeError as _ae:
                        if 'item_id' in str(_ae):
                            try:
                                self.item_id = 0
                            except Exception:
                                pass
                            try:
                                return _prev2(self, *a, **k)
                            except Exception as _e2:
                                _plog('[V815] %s guarded: %r'
                                      % (_label, _e2))
                                return None
                        raise
                _gp._treacky_v815 = True
                _gp._treacky_orig = _prev2
                return _gp

            setattr(_cls, 'GetFloorProto',
                    _make_gp(_prev,
                             '%s.GetFloorProto' % (_cname,)))
            found.append('%s.GetFloorProto' % (_cname,))
    except Exception:
        pass
    return found

_v816_hp_probed = [False]

def _is_wrapped_fn(f):
    """v8.32: TRUE for ANY of our wrapper families. The v8.31 device
    log (levi_debug-5) proved the v8.16 guard and the v8.22 weapon
    add re-wrapped each other EVERY 10 s watcher pass (each installer
    only recognised its own marker) until the call chain passed the
    recursion limit - RecursionError killed the hall weapon adds
    (striker skins gone) and every call walked hundreds of layers
    (the lag). Every wrap site must check this, not its own marker."""
    try:
        return bool(getattr(f, '_treacky_wrap', False)
                    or getattr(f, '_treacky_v816', False)
                    or getattr(f, '_treacky_v822', False))
    except Exception:
        return False

def _install_v816_profile_guard():
    """v8.16: the profile page crashed on the v8.15 device -
    WeaponModel.base_graph_id missing inside
    hall_model_component.AddWeaponByEquipId (RefreshPersonalHomepa-
    geModel -> AddWeaponByEquipId:162 -> hall:818). Guard the hall
    component AND the homepage comps so a missing attr logs +
    skips instead of killing the profile; probe the homepage comp
    APIs so the next log shows the striker-skin channel for the
    profile / post-match screens. Idempotent."""
    found = []

    def _mk_guard(_prev, _label):
        def _g(*a, **k):
            try:
                return _prev(*a, **k)
            except AttributeError as _ae:
                _plog('[V816] %s guarded: %r' % (_label, _ae))
                return None
            except TypeError as _te:
                if 'cannot unpack' in str(_te):
                    _plog('[V816] %s unpack guarded: %r'
                          % (_label, _te))
                    return None
                raise
        _g._treacky_v816 = True
        _g._treacky_wrap = True      # v8.32: shared - see _is_wrapped_fn
        _g._treacky_orig = _prev
        return _g

    try:
        _mod = sys.modules.get(
            'gclient.gamesystem.models.hall_model_component')
        if _mod is not None:
            for _attr in ('AddWeaponByEquipId',):
                try:
                    _fn = getattr(_mod, _attr, None)
                    if callable(_fn) and not _is_wrapped_fn(_fn):
                        setattr(_mod, _attr, _mk_guard(
                            _fn, 'hall_model_component.%s'
                            % (_attr,)))
                        found.append(
                            'hall_model_component.%s' % (_attr,))
                except Exception:
                    pass
            for _cname, _cls in list(vars(_mod).items()):
                if not isinstance(_cls, type):
                    continue
                _prev = _cls.__dict__.get('AddWeaponByEquipId')
                if callable(_prev) and not _is_wrapped_fn(_prev):
                    setattr(_cls, 'AddWeaponByEquipId',
                            _mk_guard(
                                _prev,
                                '%s.AddWeaponByEquipId' % (_cname,)))
                    found.append(
                        '%s.AddWeaponByEquipId' % (_cname,))
    except Exception:
        pass
    try:
        _hp = sys.modules.get(
            'gclient.gamesystem.uihall.ui_personal_homepage_v2.'
            'components.personal_homepage_model_comp')
        if _hp is not None:
            for _cname, _cls in list(vars(_hp).items()):
                if not isinstance(_cls, type):
                    continue
                for _m in ('AddWeaponByEquipId',
                           'RefreshPersonalHomepageWeapon',
                           'RefreshPersonalHomepageModel',
                           '__refresh_node_component__'):
                    try:
                        _prev = _cls.__dict__.get(_m)
                        if not callable(_prev) \
                                or _is_wrapped_fn(_prev):
                            continue
                        setattr(_cls, _m, _mk_guard(
                            _prev, 'homepage.%s.%s'
                            % (_cname, _m)))
                        found.append('homepage.%s.%s'
                                     % (_cname, _m))
                    except Exception:
                        continue
            if not _v816_hp_probed[0]:
                _v816_hp_probed[0] = True
                for _cname, _cls in list(vars(_hp).items()):
                    if isinstance(_cls, type):
                        _names = sorted(
                            _m for _m in _cls.__dict__
                            if isinstance(_m, str))
                        if _names:
                            _plog('[V816] homepage probe %s apis=%d '
                                  '%r' % (_cname, len(_names),
                                          _names[:60]))
    except Exception:
        pass
    return found
