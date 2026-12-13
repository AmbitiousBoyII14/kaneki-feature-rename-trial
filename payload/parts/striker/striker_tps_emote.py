# v8.10: THE ORIGINAL v7.30 TPS-EMOTE SKIN CHANNEL, PORTED
# The v8.09 device log proved the third-person body the player SEES
# during gameplay emotes / sprays (the TPS camera view) is NOT built
# from our wrapped getters (they all fired, the body stayed default):
# CombatAvatar.hero_skin_proto and PlayerCombatAvatar.hero_skin_proto
# are cached_property descriptors and the game builds the TPS body
# from THAT. The original BSB mod hooked this property on every
# avatar/doll class (its "hero_skin_proto v2" block) - that is the
# code the user means by "go to 7.30 original and take the TPS emote
# code". Ported with harder gates: LOCAL avatar only, MATCH only, and
# only while an emote/TPS window is open - so the Nova twin skill
# (no emote, no TPS camera) and enemy avatars stay honest.

_v8_purge_at = [0.0]      # v8.11: the purge walks the whole heap -
                            # never more than one per 5 s (the v8.10
                            # device log: ~1.2 s stalls per emote press)

_v8_exec_skin_at = {}       # per-class cooldown for the exec-skin
                              # apply
_v8_exec_skin_done = set()  # skin ids WE armed via the pipeline
_v8_exec_tick_at = [0.0]    # _esp_aim_tick throttle (one try per 2 s)
_v8_exec_walk_at = [0.0]    # last-resort heap walk throttle (30 s)
_v8_exec_diag_at = [0.0]    # sampled gate diagnostics (30 s)

def _v8_exec_gate(reason):
    """Sampled (once per 30 s) note of WHY the exec-skin apply is not
    running. The v8.11 device log had ZERO [V811] lines and no way to
    tell which gate blocked - this makes the next log say it."""
    try:
        now = time.time()
        if now - _v8_exec_diag_at[0] < 30.0:
            return None
        _v8_exec_diag_at[0] = now
        _plog('[V812] exec-skin gate: %s' % (reason,))
    except Exception:
        pass
    return None

def _v8_apply_exec_skin():
    """v8.11: THE v7.30R6 'striker FPS code', ported. The game's own
    EXECUTE-SKIN pipeline (finishers run in FPS with full controls) is
    the game's FPS-safe mid-match skin swap:

        _PrepareExecuteSkinSwitch -> CueChangeExecuteHeroSkin ->
        _TryApplyExecuteSkin(skin_item_id) -> _OnExecuteSkinReloaded

    Calling the apply primitive with the picked skin's ITEM id arms the
    skin through the GAME'S OWN model state - the FPS view AND the TPS
    emote/spray body are built from it (not emote-based, exactly the
    R6 behavior the user described). All the R6/v7.20 brakes: LOCAL
    Player*CombatAvatar only, scene settled >= 10 s, never during the
    game's own skin reload, 12 s per-class cooldown, sticky skip, and
    a one-shot restore when the pick turns off."""
    try:
        if not sync_attrs.get('bHeroSkinHack', False):
            return None
        if _hero_scene_stable() != 'match':
            return None
        # Native execution selection uses GetCurArmExecutionItemId and the
        # official _Prepare/Cue/_Restore state machine.  This legacy driver
        # used _TryApplyExecuteSkin as a general FPS repaint workaround and
        # can overwrite an execution's own forced skin between native cues.
        if _striker_native_combat_owned():
            return 'native-official'
        try:
            if time.time() - _scene_at[0] < 10.0:
                return _v8_exec_gate('settling') or 'settling'
        except Exception:
            return _v8_exec_gate('scene-clock')
        av = None
        try:
            av = _local_combat_avatar()
        except Exception:
            av = None
        if av is None:
            try:
                _sp = getattr(Space, '_instance', None)
                _ow = getattr(_sp, 'owner', None) if _sp else None
                av = getattr(_ow, 'combat_avatar', None) if _ow else None
            except Exception:
                av = None
        if av is None:
            # last resort, R6's own scan: bounded heap walk for a
            # local Player*CombatAvatar. Throttled to one walk per
            # 30 s (a full walk costs ~0.4-1.2 s - never per tick).
            try:
                now2 = time.time()
                if now2 - _v8_exec_walk_at[0] >= 30.0:
                    _v8_exec_walk_at[0] = now2
                    import gc as _gc
                    for obj in _gc.get_objects():
                        cn2 = type(obj).__name__
                        if ('CombatAvatar' not in cn2 or 'Robot' in cn2
                                or 'Replay' in cn2
                                or not cn2.startswith('Player')):
                            continue
                        if _striker_is_local(obj):
                            av = obj
                            break
            except Exception:
                av = None
        if av is None:
            return _v8_exec_gate('no-local-avatar')
        cn = type(av).__name__
        if ('CombatAvatar' not in cn or 'Robot' in cn
                or 'Replay' in cn or not cn.startswith('Player')):
            return _v8_exec_gate('avatar-type:%s' % (cn,))
        if not _striker_is_local(av):
            return _v8_exec_gate('not-local')
        hid = _hero_id_deep(av)
        if not hid:
            return _v8_exec_gate('no-hero-id')
        gfs = globals().get('_get_forced_skin')
        sid = gfs(hid) if callable(gfs) else None
        if not sid:
            # pick off: restore the exec skin WE applied, once
            try:
                worn = getattr(av, '_execute_force_skin_item_id', None)
                if worn in _v8_exec_skin_done:
                    m = getattr(av, '_RestoreExecuteForceSkin', None)
                    if callable(m):
                        r = m()
                        _plog('[V812] _RestoreExecuteForceSkin -> %r'
                              % (r,))
                        _v8_exec_skin_done.discard(worn)
            except Exception:
                pass
            return None
        try:
            if getattr(av, '_execute_skin_reload_in_progress', False):
                return 'busy'
        except Exception:
            pass
        try:
            if getattr(av, '_execute_force_skin_item_id', None) == sid:
                return 'sticky'
        except Exception:
            pass
        if time.time() - _v8_exec_skin_at.get(cn, 0.0) < 12.0:
            return 'cooldown'
        m = getattr(av, '_TryApplyExecuteSkin', None)
        if not callable(m):
            _herofx_note('exec-missing',
                         '_TryApplyExecuteSkin missing on %s' % (cn,))
            return None
        _v8_exec_skin_at[cn] = time.time()
        try:
            r = m(sid)
        except Exception as e:
            _plog('[V812] _TryApplyExecuteSkin(%r) on %s RAISED %r'
                  % (sid, cn, e))
            return 'error'
        _v8_exec_skin_done.add(sid)
        _plog('[V812] _TryApplyExecuteSkin(%r) on %s -> %r'
              % (sid, cn, r))
        return 'exec-skin'
    except Exception as e:
        try:
            _plog('[V812] exec-skin error=%r' % (e,))
        except Exception:
            pass
        return None

def _v8_purge_skin_proto_cache():
    """v8.10: THE fix for the TPS emote body. The real cached_property
    caches hero_skin_proto in each instance's __dict__ on first read -
    and an instance-dict entry SHADOWS the (non-data) descriptor, so
    values read before our wrap installed (or before an emote/TPS
    window opened) stick forever and the wrapper never runs again.
    Walk the heap ourselves and pop the cached attribute from EVERY
    object that holds one (_hero_live_objects dedups by TYPE - one
    instance per class - and would miss the local avatar). Bounded,
    event-driven (emote press / TPS camera / twin build / addon
    install), never per-frame."""
    try:
        import gc as _gc
        import time as _t
        if _t.time() - _v8_purge_at[0] < 5.0:
            return
        _v8_purge_at[0] = _t.time()
        n = 0
        for obj in _gc.get_objects():
            try:
                d = getattr(obj, '__dict__', None)
                if d is None or 'hero_skin_proto' not in d:
                    continue
                del d['hero_skin_proto']
                n += 1
                if n >= 200:
                    break
            except Exception:
                continue
        if n:
            _herofx_note('hsp-purge',
                         'hero_skin_proto cache purged n=%d' % (n,))
    except Exception:
        pass

def _v810_twin_honest_required(owner):
    """Keep the legacy genuine-twin window out of native EVO form switches.

    v8.10 forced four seconds of genuine skin around every NovaTwin method.
    The recovered official methods are also the EVO Striker form-switch path;
    applying that blanket window to an authenticated injected selection hides
    its maximum model/effects and can visibly restore the default.  Genuine or
    unresolved state retains the old behavior byte-for-byte in effect.
    """
    try:
        resolver = globals().get('_v109_striker_legacy_skin')
        if not callable(resolver):
            return True
        hero_reader = globals().get('_hero_id_deep')
        hero_id = (_safe_int(hero_reader(owner), 0)
                   if callable(hero_reader) else
                   _safe_int(getattr(owner, 'hero_id', 0), 0))
        if hero_id and _safe_int(resolver(hero_id), 0):
            return False
    except Exception:
        pass
    return True

def _install_v810_twin_hook():
    """v8.10/v10.12.0: preserve genuine twin behavior, but never replace an
    authenticated native EVO form-switch appearance with the default skin."""
    installed = []
    for mod_name, cls_names in (
            ('gclient.gameplay.logic_base.entities.combat_avatar',
             ('CombatAvatar', 'PlayerCombatAvatar')),
            ('gclient.gameplay.logic_shootingrange.'
             'combat_avatar_shootingrange',
             ('PlayerCombatAvatarShootingRange',))):
        try:
            mod = _ea_import(mod_name)
            if mod is None:
                continue
            for cn in cls_names:
                cls = getattr(mod, cn, None)
                if not isinstance(cls, type):
                    continue
                for meth in ('RequestNovaTwinSkinTransform',
                             'TryPlayNovaTwinSkinTransform',
                             'PlayerInput_OnNovaTwinSkinTransform',
                             'RefreshNovaTwinSkinAppearance',
                             'EnterNovaTwinSkinEmote'):
                    fn = cls.__dict__.get(meth)
                    if fn is None:
                        fn = getattr(cls, meth, None)
                    if not callable(fn) or getattr(
                            fn, '_v810_twin', False):
                        continue

                    def _make(_f, _cn=cn, _mn=meth):
                        def wrapper(self, *a, **k):
                            try:
                                if _v810_twin_honest_required(self):
                                    _v8_twin_honest_until[0] = max(
                                        _v8_twin_honest_until[0],
                                        time.time() + 4.0)
                                    _herofx_note(
                                        'twin:%s.%s' % (_cn, _mn),
                                        'genuine nova twin build -> skin state '
                                        'honest window (+4s)')
                                else:
                                    # A previous genuine window must not leak
                                    # into this newer injected EVO transition.
                                    _v8_twin_honest_until[0] = 0.0
                                    _herofx_note(
                                        'twin:%s.%s:native-evo' % (_cn, _mn),
                                        'native EVO form switch keeps the '
                                        'authenticated actual Striker skin')
                            except Exception:
                                pass
                            return _f(self, *a, **k)
                        wrapper._v810_twin = True
                        return wrapper
                    setattr(cls, meth, _make(fn))
                    installed.append('%s.%s' % (cn, meth))
        except Exception:
            continue
    return installed

def _install_v810_anim_check_hook():
    """Observe CheckPlayHeroSkinAnim without changing its answer.

    The native CheckPlayHeroSkinAnim -> CueIntroEnd ->
    _SwitchSkinIntroEndToIdle chain owns intro/idle state.  This hook is
    diagnostics only; it must never globally return False.
    """
    installed = []
    for mod_name, cls_names in (
            ('gclient.gamesystem.entities.hall_doll',
             ('Doll', 'DollLike', 'CalculationDoll',
              'BigHeadCalculationDoll')),
            ('gclient.gamesystem.models.hall_show_model',
             ('HallShowModel', 'BigHeadCalculationShowModel'))):
        try:
            mod = _ea_import(mod_name)
            if mod is None:
                continue
            for cn in cls_names:
                cls = getattr(mod, cn, None)
                if not isinstance(cls, type):
                    continue
                fn = cls.__dict__.get('CheckPlayHeroSkinAnim')
                if fn is None:
                    fn = getattr(cls, 'CheckPlayHeroSkinAnim', None)
                if not callable(fn) or getattr(fn, '_v810_cpa', False):
                    continue

                def _make(_f, _cn=cn):
                    def wrapper(self, *a, **k):
                        res = _f(self, *a, **k)
                        try:
                            _herofx_note(
                                'cpa-native:%s' % (_cn,),
                                'CheckPlayHeroSkinAnim native res=%r '
                                'a=%r' % (res, a[:2]))
                        except Exception:
                            pass
                        return res
                    wrapper._v810_cpa = True
                    wrapper._treacky_orig = _f
                    return wrapper
                setattr(cls, 'CheckPlayHeroSkinAnim', _make(fn))
                installed.append('%s.CheckPlayHeroSkinAnim' % (cn,))
        except Exception:
            continue
    return installed

# v8.20: EMOTE VAULT UNLOCK
# The runtime dump shows the ownership gate the vault/wheel UI asks
# before an emote is listed or selectable:
#   gshare.ihall_item.IHallItems.HasItemByItemId            (bool)
#   gclient...avatarmembers.PlayerAvatarMember.
#       HasItemByItemIdIncludeTimeLimit
# The payload already knows the FULL emote catalog (EMOTE_INFO -
# the same 581-item set the menu's E| lines come from). While the
# emote hack is on, both checks answer True for every catalog
# emote id - the vault panel and the wheel then list and accept
# them all. Local-only: nothing is written to any server table,
# and every other item kind keeps the game's own answer.
_v820_owned_wrapped = set()
_v820_owned_log_n = [0]
_v820_owned_refreshed = [False]

def _v820_is_catalog_emote(value):
    try:
        iid = _safe_int(value, 0)
        if iid and iid in (globals().get('EMOTE_INFO') or {}):
            return True
    except Exception:
        pass
    return False

def _v820_legacy_emote_active():
    """Legacy bool-only ownership yields to real native emote objects."""
    try:
        # rev 27 (vc257): either key keeps the layer alive - a stale
        # false on one must not kill the emote unlocker (log 12).
        if not (sync_attrs.get('bEmoteHack', False)
                or sync_attrs.get('bUnlockEmotes', False)):
            return False
        native_gate = globals().get('_v109_category_enabled')
        if callable(native_gate) and native_gate('emote'):
            return False
        return True
    except Exception:
        return False

def _v820_wrap_owned(cls, meth, label):
    try:
        key = (id(cls), meth)
        if key in _v820_owned_wrapped:
            return False
        orig = cls.__dict__.get(meth) or getattr(cls, meth, None)
        if not callable(orig):
            return False

        def _v820_owned(self, item_id, *a, **k):
            try:
                if _v820_legacy_emote_active() \
                        and _v820_is_catalog_emote(item_id):
                    if _v820_owned_log_n[0] < 6:
                        _v820_owned_log_n[0] += 1
                        _plog('[V820] emote owned %s item=%s -> True'
                              % (label, item_id))
                    return True
            except Exception:
                pass
            return orig(self, item_id, *a, **k)
        _v820_owned._treacky_v820_owned = True
        setattr(cls, meth, _v820_owned)
        _v820_owned_wrapped.add(key)
        return True
    except Exception:
        return False

def _v820_install_emote_ownership():
    n = 0
    try:
        for _mod_name in ('gshare.ihall_item',
                          'gclient.gamesystem.entities.avatarmembers.'
                          'cimp_backpack'):
            try:
                _mod = sys.modules.get(_mod_name)
                if _mod is None:
                    _mod = __import__(_mod_name, globals(),
                                      locals(), ['IHallItems'], 0)
                _cls = getattr(_mod, 'IHallItems', None)
                if isinstance(_cls, type) \
                        and hasattr(_cls, 'HasItemByItemId'):
                    if _v820_wrap_owned(_cls, 'HasItemByItemId',
                                        'IHallItems'):
                        n += 1
            except Exception:
                pass
        try:
            _pm = sys.modules.get(
                'gclient.gamesystem.entities.avatarmembers.'
                'cimp_backpack') or sys.modules.get(
                'gclient.gamesystem.entities.avatarmembers')
            if _pm is None:
                _pm = __import__(
                    'gclient.gamesystem.entities.avatarmembers',
                    globals(), locals(),
                    ['PlayerAvatarMember'], 0)
            _pcls = getattr(_pm, 'PlayerAvatarMember', None)
            if isinstance(_pcls, type) \
                    and hasattr(_pcls,
                                'HasItemByItemIdIncludeTimeLimit'):
                if _v820_wrap_owned(
                        _pcls, 'HasItemByItemIdIncludeTimeLimit',
                        'PlayerAvatarMember'):
                    n += 1
        except Exception:
            pass
        if n:
            _plog('[V820] emote ownership hooks installed=%d '
                  'catalog=%d'
                  % (n, len(globals().get('EMOTE_INFO') or {})))
            # one refresh so an already-open vault/wheel re-queries
            try:
                if not _v820_owned_refreshed[0] \
                        and _v820_legacy_emote_active():
                    _v820_owned_refreshed[0] = True
                    threading.Thread(
                        target=_v820_refresh_emote_panels,
                        daemon=True).start()
            except Exception:
                pass
    except Exception:
        pass
    return n

def _v820_refresh_emote_panels():
    try:
        time.sleep(0.5)
        import gc as _gc
        _done = []
        _seen = 0
        for obj in _gc.get_objects():
            try:
                _cn = type(obj).__name__
                if _cn not in ('PanelEmote', 'PanelExtraEmote',
                               'EmoteWheelComp', 'EmoteWheelCompInHall'):
                    continue
                _seen += 1
                if _seen > 6:
                    break
                for _meth in ('RefreshEmoteSlots', 'RefreshAll'):
                    _fn = getattr(obj, _meth, None)
                    if callable(_fn):
                        try:
                            _fn()
                            _done.append('%s.%s' % (_cn, _meth))
                            break
                        except Exception:
                            continue
            except Exception:
                continue
        if _done:
            _plog('[V820] emote panels refreshed %r' % (_done[:6],))
    except Exception:
        pass

def _install_v810_hooks(verbose=False):
    out = []
    try:
        out.extend(_install_v810_twin_hook())
        out.extend(_install_v810_anim_check_hook())
        try:
            _v8_install_racer_shield()
        except Exception:
            pass
        if verbose and out:
            _plog('[V810] hooks installed=%d %r' % (len(out), out))
    except Exception as _e:
        try:
            _plog('[V810] hooks error=%r' % (_e,))
        except Exception:
            pass
    return out

try:
    # Keep the native twin and skin-animation observers only. Do not hook
    # the game's emote-camera switch or install the retired emote catalog.
    _install_v810_hooks(verbose=True)
except Exception as _ea_err:
    _plog("[STRIKER-TPS] init failed: %r" % (_ea_err,))


# v8.30: emote ownership unlock - install the IHallItems /
# PlayerAvatarMember ownership overrides when the legacy emote
# switch is on, so the vault/wheel list the whole catalog.
try:
    if _v820_legacy_emote_active():
        _v820_install_emote_ownership()
except Exception:
    pass
