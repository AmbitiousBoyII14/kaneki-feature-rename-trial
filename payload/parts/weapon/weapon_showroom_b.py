# v8.22: THE SHOWROOM / PROFILE WEAPON CHANNELS
# The v8.20 session-1 device log PROVED the profile/showroom builds
# its display weapon through HeroSelectModelCtrl.AddWeaponByEquipId
# (a=(33, 0, 101) - equip, skin_id=0, guise: the REAL equip state,
# which has no skin) - a class the R26 Doll hooks never covered, so
# the profile striker showed the DEFAULT weapon whatever the menu
# pick. The v8.18 answer (wrap + re-run the whole apply chain on the
# built case) caused re-apply spam and half-built cases; the v8.22
# answer is the R26 way: substitute the picked skin into the CALL
# ARGUMENTS and let the game's own builder run - plus the
# AddWeaponByEquipIdForHeroSkin sibling, which every showroom
# controller (and Doll) exposes and which is the channel a showing
# hero skin uses for its weapon.
_v822_sr_log = set()

def _v822_wrap_add_weapon(prev, cls_name, meth):
    def _add(self, *args, **kwargs):
        try:
            _striker_doll_note(self)
            _v820_ctrl_note(self)
        except Exception:
            pass
        _sub = None
        try:
            _equip = args[0] if args else kwargs.get('equip_id')
            if (sync_attrs.get('bSkinHack')
                    and _equip is not None and _v842_has_weapon_row(_equip)):
                new_skin = _get_forced_weapon_skin(_equip)
                if new_skin is not None:
                    _a = list(args)
                    if len(_a) >= 3 and _a[2] is not None:
                        _sub = 'guise'
                        _a[2] = new_skin
                    elif len(_a) >= 2:
                        _sub = 'skin'
                        _a[1] = new_skin      # v8.23: even when None
                    elif kwargs.get('guise_id') is not None:
                        _sub = 'guise-kw'
                        kwargs['guise_id'] = new_skin
                    else:
                        _sub = 'skin-kw'
                        kwargs['skin_id'] = new_skin   # v8.23: slotless
                    args = tuple(_a)
        except Exception:
            _sub = None
        try:
            _k = (cls_name, meth, args, tuple(sorted(kwargs)))
            if len(_v822_sr_log) < 12 and _k not in _v822_sr_log:
                _v822_sr_log.add(_k)
                _plog('[V822] %s.%s a=%r k=%r sub=%s'
                      % (cls_name, meth, args, kwargs, _sub))
        except Exception:
            pass
        try:
            return prev(self, *args, **kwargs)
        except AttributeError as _ae:
            # v8.16 guard semantics: the game's own adds can raise
            # AttributeError internally (the 'attached_weapon_case'
            # class of missing-attr failures seen live in the v8.20
            # log) - absorb it, never crash the caller.
            try:
                _k2 = (cls_name, meth, 'guarded')
                if len(_v822_sr_log) < 24 and _k2 not in _v822_sr_log:
                    _v822_sr_log.add(_k2)
                    _plog('[V822] %s.%s guarded: %r'
                          % (cls_name, meth, _ae))
            except Exception:
                pass
            return None
    _add._treacky_v822 = True
    _add._treacky_wrap = True       # v8.32: shared - see _is_wrapped_fn
    return _add

_v44_hmc_seen = set()

def _v44_guard_hall_add_weapon():
    """Absorb the warehouse-picker crash inside HallModelComponent.

    Device log (levi_debug.txt:2343-2350):
        common_skin_window.OnSelectGun:667
          -> warehouse_melee_skin_window.OnSelectGuise:124
            -> hall_model_component.AddWeaponByEquipId:800
        AttributeError: 'NoneType' object has no attribute 'get'

    hall_model_component.py:800 sits inside the official body, which builds
    the `attrs` / `part_guise_info` locals and calls `.get()` on them. When a
    melee guise pick arrives without part info (exactly what the melee skin
    window produces - it has no gun parts), that local is None and the picker
    dies. The melee window never needed part info; the missing piece is the
    guard, not a value to invent.

    V816 already installs an AttributeError guard in principle, but the live
    log shows no install line for this method and no guarded line at the
    crash, so it is not reliably in the chain. This wraps the method that is
    actually installed NOW (whatever wrapped it first) exactly once, marked
    with _treacky_wrap so the existing idempotency checks agree with it.
    """
    try:
        mod = sys.modules.get('gclient.gamesystem.models.hall_model_component')
        cls = getattr(mod, 'HallModelComponent', None) if mod else None
        if not isinstance(cls, type):
            return []
        prev = cls.__dict__.get('AddWeaponByEquipId')
        if not callable(prev):
            return []
        if getattr(prev, '_v44_hmc_guard', False):
            return []

        def _guarded(self, *a, **k):
            try:
                return prev(self, *a, **k)
            except AttributeError as exc:
                if 'AddWeaponByEquipId' not in _v44_hmc_seen:
                    if len(_v44_hmc_seen) < 8:
                        _v44_hmc_seen.add('AddWeaponByEquipId')
                        try:
                            _plog('[V44] HallModelComponent.AddWeaponByEquipId '
                                  'guarded: %r' % (exc,))
                        except Exception:
                            pass
                return None

        _guarded._v44_hmc_guard = True
        _guarded._treacky_wrap = True
        _guarded._treacky_orig = prev
        setattr(cls, 'AddWeaponByEquipId', _guarded)
        return ['HallModelComponent.AddWeaponByEquipId']
    except Exception:
        return []

def _v822_install_showroom_weapon(cls, found):
    """Wrap AddWeaponByEquipId / AddWeaponByEquipIdForHeroSkin on a
    showroom controller with the R26 argument gate. Idempotent (the
    _treacky_v822 marker); inherited methods are wrapped at the class
    that defines them, never shadow-duplicated."""
    n0 = len(found)
    try:
        if not isinstance(cls, type):
            return found[n0:]
        for meth in ('AddWeaponByEquipId',
                     'AddWeaponByEquipIdForHeroSkin'):
            try:
                prev = cls.__dict__.get(meth)
                if not callable(prev):
                    continue
                if _is_wrapped_fn(prev):
                    continue
                # NOTE: if the v8.16 error guard already wrapped this
                # method, `prev` IS the guard - we wrap AROUND it, so
                # its AttributeError absorption stays in the chain
                # under our substitution.
                setattr(cls, meth,
                        _v822_wrap_add_weapon(prev,
                                              cls.__name__, meth))
                found.append('%s.%s' % (cls.__name__, meth))
            except Exception:
                continue
    except Exception:
        pass
    return found[n0:]

# v8.37: HeroSkin.cpp contribution by @Zelewin, dump-audited and
# folded into the existing striker core (not executed as a second
# payload). Only channels missing from v8.36 are added here:
#   * ModelHeroAttachComp body-attach proto; idle/intro stay native;
#   * AvatarModel.LoadById, using the PROVEN real->forced model map;
#   * HeroSkinModelComponent primitive/effect reload resources.
# No extra thread, FIFO, catalog or transport. Every lookup uses
# sys.modules (the v8.31 boot-storm law), every wrapper is idempotent
# and signature-transparent, match forcing is LOCAL-only, and the
# Nova twin honesty window stays authoritative.
_V837_BODY_SPECS = (
    ('gclient.gameplay.logic_base.comps.model_hero_attach_comp',
     'ModelHeroAttachComp'),
    ('gclient.gameplay.logic_base.models.avatar_model',
     'ModelHeroAttachComp'),
)
_V837_LOADER_SPECS = (
    ('gclient.gameplay.logic_base.models.avatar_model', 'AvatarModel'),
    ('gclient.gameplay.logic_base.entities.combatavatarmembers.cimp_model',
     'AvatarModel'),
)
_V837_HALL_SPECS = (
    ('gclient.gamesystem.models.hall_hero_skin_model_component',
     'HeroSkinModelComponent'),
    ('gclient.gamesystem.models.hall_show_model',
     'HeroSkinModelComponent'),
)
_v837_note_seen = set()

def _v837_note(tag, text):
    try:
        key = (tag, text)
        if key in _v837_note_seen or len(_v837_note_seen) >= 32:
            return
        _v837_note_seen.add(key)
        _plog('[V837] %s %s' % (tag, text))
    except Exception:
        pass

def _v837_local_avatar(obj):
    """Bounded owner/member walk; never a gc walk. Return the object in
    that chain which the existing local-player predicate accepts."""
    try:
        queue = [obj]
        seen = set()
        steps = 0
        while queue and steps < 16:
            cur = queue.pop(0)
            steps += 1
            if cur is None or id(cur) in seen:
                continue
            seen.add(id(cur))
            if _striker_is_local(cur):
                return cur
            for attr in ('owner', 'entity', 'combat_avatar', 'avatar',
                         'parent', 'master', 'follow_entity', 'ctrl_entity',
                         'bind_entity', 'source_avatar'):
                try:
                    nxt = getattr(cur, attr, None)
                except Exception:
                    continue
                if nxt is not None and id(nxt) not in seen:
                    queue.append(nxt)
    except Exception:
        pass
    return None

def _v837_match_pick(obj):
    """(local avatar, hero, skin id, authentic hero_skin_data row) or None. The
    contribution's ungated combat hooks are deliberately not used."""
    try:
        if not sync_attrs.get('bHeroSkinHack', False):
            return None
        # Native execution/Nova/model state is authoritative.  This older
        # real->forced resource mapper must not replace those stage resources.
        if _striker_native_combat_owned():
            return None
        if _hero_scene_stable() != 'match':
            return None
        if time.time() < _v8_twin_honest_until[0]:
            return None
        av = _v837_local_avatar(obj)
        if av is None:
            return None
        hid = _hero_id_deep(av)
        if not hid:
            return None
        sid = _get_forced_skin(hid)
        proto = _get_forced_hero_skin_proto(hid)
        if sid and proto is not None:
            return av, hid, sid, proto
    except Exception:
        pass
    return None

def _v837_hall_pick(obj):
    try:
        if not sync_attrs.get('bHeroSkinHack', False):
            return None
        if (_striker_native_combat_owned()
                and not _striker_native_local_display(obj)):
            return None
        if _hero_scene_stable() != 'hall':
            return None
        hid = _hero_id_deep(obj)
        if not hid:
            for attr in ('owner', 'model_owner', 'ctrl'):
                try:
                    hid = _hero_id_deep(getattr(obj, attr, None))
                except Exception:
                    hid = None
                if hid:
                    break
        if not hid:
            return None
        sid = _get_forced_skin(hid)
        proto = _get_forced_skin_proto(hid)
        if sid and proto is not None:
            return hid, sid, proto
    except Exception:
        pass
    return None

def _v837_wrap_body_getter(cls, meth, kind, found):
    try:
        prev = cls.__dict__.get(meth)
        if not callable(prev) or getattr(prev, '_treacky_v837', False):
            return

        def wrapper(self, *args, **kwargs):
            # Native animation selection is cue-driven.  In particular the
            # authentic fields are jetpack_skin_idleanim and
            # jetpack_skin_intro_idleanim; substituting lobby-item fields
            # here breaks CueIntroEnd -> _SwitchSkinIntroEndToIdle.
            result = prev(self, *args, **kwargs)
            if kind != 'proto':
                return result
            try:
                pick = _v837_match_pick(self)
                if pick is not None:
                    _av, _hid, sid, proto = pick
                    _v837_note('body-proto',
                               '%s -> authentic hero row %s (match, local)'
                               % (meth, sid))
                    return proto
            except Exception:
                pass
            return result
        wrapper._treacky_v837 = True
        wrapper._treacky_wrap = True
        wrapper._treacky_orig = prev
        setattr(cls, meth, wrapper)
        found.append('%s.%s' % (cls.__name__, meth))
    except Exception:
        pass

def _v837_wrap_model_loadbyid(cls, found):
    try:
        # LoadById is inherited from SimpleModel on the dump's AvatarModel;
        # getattr is intentional here. The marker prevents double wraps when
        # the same class is exported through cimp_model and avatar_model.
        prev = getattr(cls, 'LoadById', None)
        if not callable(prev) or getattr(prev, '_treacky_v837', False):
            return

        def wrapper(self, *args, **kwargs):
            try:
                old = args[0] if args else kwargs.get('model_id', None)
                if isinstance(old, int):
                    pick = _v837_match_pick(self)
                    if pick is not None:
                        # Never invent a replacement for an unmapped id: that
                        # was the v8.09 Nova-twin bug. Only the existing,
                        # cached real-skin -> forced-skin mapping is used.
                        mapping = _striker_model_map(pick[0])
                        new = mapping.get(old) if mapping else None
                        if new and new != old:
                            if args:
                                args = (new,) + args[1:]
                            else:
                                kwargs['model_id'] = new
                            _v837_note('LoadById', '%s -> %s (match, local)'
                                       % (old, new))
            except Exception:
                pass
            return prev(self, *args, **kwargs)
        wrapper._treacky_v837 = True
        wrapper._treacky_wrap = True
        wrapper._treacky_orig = prev
        setattr(cls, 'LoadById', wrapper)
        found.append('%s.LoadById' % cls.__name__)
    except Exception:
        pass

def _v837_wrap_hall_reload(cls, found):
    meth = 'ReloadHeroSkinPrimitivesAndEffects'
    try:
        prev = cls.__dict__.get(meth)
        if not callable(prev) or getattr(prev, '_treacky_v837', False):
            return

        def wrapper(self, *args, **kwargs):
            try:
                pick = _v837_hall_pick(self)
                if pick is not None:
                    _hid, sid, proto = pick
                    mid = _hero_proto_get(proto, 'model_id', None)
                    paths = _hero_proto_get(proto, 'model_resource_paths',
                                            None)
                    # Model id and resource paths are one atomic contract.
                    # Substitute both from the SAME lobby row, or leave the
                    # native call completely untouched.  Never combine a new
                    # model id with stale companion paths.
                    if mid and paths:
                        args = list(args)
                        if len(args) >= 2:
                            args[0] = mid
                            args[1] = paths
                        elif len(args) == 1:
                            args[0] = mid
                            kwargs['model_resource_paths'] = paths
                        else:
                            kwargs['model_unit_id'] = mid
                            kwargs['model_resource_paths'] = paths
                        args = tuple(args)
                        _v837_note(
                            'hall-reload',
                            'skin=%s atomic model/resources=%s'
                            % (sid, mid))
            except Exception:
                pass
            return prev(self, *args, **kwargs)
        wrapper._treacky_v837 = True
        wrapper._treacky_wrap = True
        wrapper._treacky_orig = prev
        setattr(cls, meth, wrapper)
        found.append('%s.%s' % (cls.__name__, meth))
    except Exception:
        pass

def _v837_install_hero_skin_contribution():
    """Called by the EXISTING 10 s idempotent striker watcher. No game
    imports and no additional worker are introduced by this contribution."""
    found = []
    for mod_name, cls_name in _V837_BODY_SPECS:
        try:
            mod = sys.modules.get(mod_name)
            cls = getattr(mod, cls_name, None) if mod is not None else None
            if not isinstance(cls, type):
                continue
            for meth, kind in (
                    ('GetBodyAttachModelHeroSkinProto', 'proto'),
                    ('GetBodyAttachModelSkinIdleAnim', 'idle'),
                    ('GetBodyAttachModelSkinIntroIdleAnim', 'intro')):
                _v837_wrap_body_getter(cls, meth, kind, found)
        except Exception:
            continue
    for mod_name, cls_name in _V837_LOADER_SPECS:
        try:
            mod = sys.modules.get(mod_name)
            cls = getattr(mod, cls_name, None) if mod is not None else None
            if isinstance(cls, type):
                _v837_wrap_model_loadbyid(cls, found)
        except Exception:
            continue
    for mod_name, cls_name in _V837_HALL_SPECS:
        try:
            mod = sys.modules.get(mod_name)
            cls = getattr(mod, cls_name, None) if mod is not None else None
            if isinstance(cls, type):
                _v837_wrap_hall_reload(cls, found)
        except Exception:
            continue
    if found:
        _v837_note('install', 'wrapped %r' % (found,))
    return found
