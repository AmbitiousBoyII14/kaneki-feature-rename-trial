# v8.38: owner-supplied PlayerAvatar arm-skin getter snippet.
# The existing _treacky_armf layer owns MATCH + LOCAL forcing. This
# complementary _skhk layer covers HALL / PROFILE only, so it does not
# stack a second match force. It uses the payload's real _get_forced_skin
# (the snippet's _get_forced_hero_skin name does not exist here).
_v838_arm_log = set()

def _v838_arm_note(meth, forced):
    try:
        if meth in _v838_arm_log or len(_v838_arm_log) >= 8:
            return
        _v838_arm_log.add(meth)
        _plog('[V838] PlayerAvatar.%s -> %s (hall)' % (meth, forced))
    except Exception:
        pass

def _v838_wrap_avatar_getter(cls, nm, found):
    try:
        orig = getattr(cls, nm, None)
        if not callable(orig) or getattr(orig, '_skhk', False):
            return

        def _w(self, *args, **kwargs):
            try:
                if (sync_attrs.get('bHeroSkinHack', False)
                        and _hero_scene_stable() == 'hall'):
                    hero_id = kwargs.get('hero_id', None)
                    if args:
                        hero_id = args[0]
                    if not hero_id:
                        hero_id = _hero_id_deep(self)
                    forced = _get_forced_skin(hero_id) if hero_id else None
                    if forced:
                        _v838_arm_note(nm, forced)
                        return forced
            except Exception:
                pass
            # Exact signature passthrough: no artificial hero_id argument
            # (the R26 zero-arg crash class), including feature-off/no-pick.
            return orig(self, *args, **kwargs)
        _w._skhk = True                 # owner snippet's marker, preserved
        _w._treacky_v838 = True
        _w._treacky_wrap = True
        _w._treacky_orig = orig
        setattr(cls, nm, _w)
        found.append('%s.%s' % (cls.__name__, nm))
    except Exception:
        pass

def _v838_install_avatar_arm_getters():
    """Install through the existing watcher; no game import/new thread."""
    found = []
    try:
        mod = sys.modules.get('gclient.framework.entities.avatar')
        cls = getattr(mod, 'PlayerAvatar', None) if mod is not None else None
        if not isinstance(cls, type):
            return found
        for nm in ('GetCurArmSkinItemId', 'GetActualArmSkinItemId'):
            _v838_wrap_avatar_getter(cls, nm, found)
    except Exception:
        pass
    return found

def _install_striker_skin_addon():
    """Wrap hero_skin_proto cached_propertys + GetHeroSkinProto + the
    equip/model getters + the model pipeline + the game's own Arm*
    equips on the avatar classes the block skips. Idempotent; returns
    what was wrapped this pass."""
    found = []
    for mod_name, cls_name in _HEROFX_SPECS:
        try:
            mod = sys.modules.get(mod_name)
            if mod is None:
                continue
            cls = getattr(mod, cls_name, None)
            if isinstance(cls, type):
                _install_hsp_force(cls, found, local_only=True)
                _install_ghsp_class(cls, found)
                _install_arm_force(cls, found)
                _install_model_force(cls, found)
                _install_unit_model_force(cls, found)
                # v10.12.2-lagfix-r1: the FIRST-PERSON hands channel.
                # unit_model_id/model_id is the body; the arms in a match
                # come from fps_model_id, which nothing applied while the
                # native striker layer owned combat. Installed here so it
                # covers the same avatar classes.
                _install_hand_model_native(cls, found)
                _install_armstar_force(cls, found)
                _install_avskin_force(cls, found)
                _install_avatar_equip_force(cls, found)
        except Exception:
            continue
    for cls_name in ('Doll', 'DollLike', 'CalculationDoll',
                     'BigHeadCalculationDoll'):
        try:
            _hd = sys.modules.get('gclient.gamesystem.entities.hall_doll')
            cls = getattr(_hd, cls_name, None) if _hd is not None else None
            if isinstance(cls, type):
                _install_hsp_force(cls, found, local_only=False)
                _install_doll_state_force(cls, found)
        except Exception:
            continue
    # v8.17: the PROFILE / after-match screen renders through
    # HeroSelectModelCtrl (showroom_component) - the v8.16 probe
    # showed it reads the same hero_skin_proto the lobby dolls
    # use, plus ShowHeroSkinModel / GetModelUnitID / AddWeaponByE-
    # quipId. Wrap it exactly like the lobby dolls (always-on:
    # the profile shows the LOCAL player). The module loads when
    # the profile first opens - the 10 s watcher picks it up.
    try:
        _sr = sys.modules.get(
            'gclient.framework.commoncomps.showroom_component')
        _srcls = getattr(_sr, 'HeroSelectModelCtrl', None) \
            if _sr is not None else None
        if isinstance(_srcls, type):
            _n17 = len(found)
            _install_hsp_force(_srcls, found, local_only=False)
            _install_ghsp_class(_srcls, found)
            _install_arm_force(_srcls, found)
            _install_model_force(_srcls, found)
            _install_unit_model_force(_srcls, found)
            _install_armstar_force(_srcls, found)
            _install_avskin_force(_srcls, found)
            _install_avatar_equip_force(_srcls, found)
            _n22 = len(found)
            _v822_install_showroom_weapon(_srcls, found)
            # HallModelComponent covers every showroom controller that
            # inherits the adds (ShowRoomHeroModelCtrl,
            # BillboardShowRoomHeroModelCtrl, WarehouseHeroModelCtrl...)
            _hmc = getattr(_sr, 'HallModelComponent', None) \
                if _sr is not None else None
            if isinstance(_hmc, type):
                _v822_install_showroom_weapon(_hmc, found)
            if len(found) > _n22:
                _plog('[V822] showroom weapon wrapped: %r'
                      % (found[_n22:],))
            if len(found) > _n17:
                _plog('[V817] showroom wrapped: %r'
                      % (found[_n17:],))
    except Exception:
        pass
    # v8.22: the personal-homepage model controller (its own
    # AddWeaponByEquipId, seen live in the v8.20 log) - same R26
    # argument gate as the showroom controllers.
    try:
        _hp2 = sys.modules.get(
            'gclient.gamesystem.uihall.ui_personal_homepage_v2.'
            'components.personal_homepage_model_comp')
        if _hp2 is not None:
            for _cname in ('PersonalHomepageModelCtrl',):
                _c2 = getattr(_hp2, _cname, None)
                if isinstance(_c2, type):
                    _n22b = len(found)
                    _v822_install_showroom_weapon(_c2, found)
                    if len(found) > _n22b:
                        _plog('[V822] homepage weapon wrapped: %r'
                              % (found[_n22b:],))
    except Exception:
        pass
    try:
        found.extend(_install_native_emote_force())
    except Exception:
        pass
    # v8.15: crash guards for the arrow loader + the mall floor
    # comp (both proved fatal on the v8.14 device).
    try:
        found.extend(_install_v815_arrow_guard())
    except Exception:
        pass
    try:
        found.extend(_install_v815_mall_guard())
    except Exception:
        pass
    try:
        found.extend(_install_v816_profile_guard())
    except Exception:
        pass
    # v44: absorb the warehouse melee picker's AddWeaponByEquipId crash.
    try:
        found.extend(_v44_guard_hall_add_weapon())
    except Exception:
        pass
    # v8.37: the audited HeroSkin.cpp channels ride THIS watcher.
    try:
        found.extend(_v837_install_hero_skin_contribution())
    except Exception:
        pass
    # v8.38: complementary hall-only PlayerAvatar arm getters (_skhk).
    try:
        found.extend(_v838_install_avatar_arm_getters())
    except Exception:
        pass
    # v10.12.3 step0: bounded read-only probes on the unwrapped builders.
    # Idempotent; returns [] after the first successful pass.
    try:
        if _step0_install_event_probes():
            found.append('STEP0 event probes')
    except Exception:
        pass
    # v10.12.3 FIX R1: re-assert the four Step 0-probed FPP/skydive/replay/
    # vehicle builder classes on the SAME hand_model_id property channel.
    # Idempotent and fail-open; it wraps no builder and builds no model.
    try:
        armfix = globals().get('_fixr1_install_hand_model_builders')
        if callable(armfix):
            found.extend(armfix())
    except Exception:
        pass
    # v8.10: instances that read hero_skin_proto BEFORE this wrap
    # installed hold the honest value in their __dict__ cache - the
    # real cached_property never calls the wrapper again. Purge once
    # per pass that wrapped something, so the next read recomputes.
    try:
        if found:
            _v8_purge_skin_proto_cache()
    except Exception:
        pass
    return found

_striker_skin_addon_logged = [False]
_striker_match_probed = [False]
_striker_hall_probed = [False]

def _striker_hall_probe():
    """v7.30R24: ONE-SHOT, names only, watcher thread - the hall-side
    twin of the match probe. The home lobby model (HallDollShowModel)
    and its Doll still show no hero id and no paintable method on
    device; this line in the next log lists exactly which skin/model
    apis those classes (plus the hall space owner + the skin manager)
    actually have, so the lobby fix can target the real method."""
    try:
        import re as _re
        rx = _re.compile('skin|model|hero|guise|appear|shape|show|change',
                         _re.I)
        targets = []
        for mod_name, cls_name in (
                ('gclient.gamesystem.entities.hall_doll',
                 'HallDollShowModel'),
                ('gclient.gamesystem.entities.hall_doll', 'Doll'),
                ('gclient.gamesystem.uihall.warehouse_hero_model_ctrl',
                 'HallModelComponent'),
                ('gclient.gamesystem.uiskin.hero_skin_manager',
                 'HeroSkinManager'),
                ('gclient.gameplay.logic_base.entities.hero_avatar',
                 'HeroAvatar')):
            try:
                mod = sys.modules.get(mod_name)
                cls = getattr(mod, cls_name, None) if mod is not None \
                    else None
                if isinstance(cls, type):
                    targets.append((mod_name, cls_name, cls))
            except Exception:
                continue
        for mod_name, cls_name, cls in targets:
            try:
                names = sorted(m for m in cls.__dict__
                               if isinstance(m, str) and rx.search(m))
                if names:
                    _plog('[HERO-FX] hall-probe %s.%s apis=%d %r'
                          % (mod_name.rsplit('.', 1)[-1], cls_name,
                             len(names), names[:100]))
            except Exception:
                continue
        # v7.30R25: exact signatures of the lobby-model candidates, so
        # the next fix can CALL them instead of guessing
        try:
            _hd2 = sys.modules.get('gclient.gamesystem.entities.hall_doll')
            _doll = getattr(_hd2, 'Doll', None) if _hd2 is not None \
                else None
            if isinstance(_doll, type):
                sigs = []
                for m in ('GetActualSkinItemId',
                          'GetSkinStartAnimSkinItemId',
                          'GetSkinStartAnimSkinInfo', 'SetIsShowHeroSkin',
                          'CacheModel', 'ShowDisplayModel',
                          'ShowHeroSkinModel', 'GetModelUnitID',
                          'OnHallShowModelLoaded', 'ChangeArmClothes'):
                    try:
                        fn = _doll.__dict__.get(m)
                        if callable(fn):
                            sigs.append('%s%s' % (m, inspect.signature(fn)))
                    except Exception:
                        continue
                if sigs:
                    _plog('[HERO-FX] hall-probe Doll signatures: %r'
                          % (sigs,))
        except Exception:
            pass
        # what fields do the hero tables carry (base model ids?)
        try:
            for dn in ('gclient.data.hero_data',
                       'gclient.data.hero_skin_data'):
                dm = sys.modules.get(dn)
                if dm is None:
                    continue
                dd = getattr(dm, 'data', None)
                if hasattr(dd, 'keys') and len(dd):
                    k0 = list(dd.keys())[0]
                    row = dd.get(k0)
                    _plog('[HERO-FX] hall-probe %s keys=%r'
                          % (dn.rsplit('.', 1)[-1],
                             list(row.keys())[:40]
                             if hasattr(row, 'keys') else type(row).__name__))
        except Exception:
            pass
        try:
            sp = getattr(Space, '_instance', None)
            sp_owner = getattr(sp, 'owner', None)
            if sp_owner is not None:
                _plog('[HERO-FX] hall-probe space owner is %s.%r'
                      % (type(sp_owner).__module__.rsplit('.', 1)[-1],
                         type(sp_owner).__name__))
        except Exception:
            pass
    except Exception:
        pass

def _striker_match_probe():
    """v7.30R23: ONE-SHOT per session, NAMES ONLY, runs on our watcher
    thread (never the game thread, no object walks, no calls into the
    game - a filtered dir() of the combat classes plus the local
    avatar's type). The R22 device log proved the match model driver
    is none of the channels we hooked so far (block counters zero,
    GetHeroSkinProto 3x/match) - this line in the next log tells us
    which skin/model apis the combat avatar ACTUALLY has, so the next
    fix targets the real driver instead of guessing."""
    try:
        import re as _re
        rx = _re.compile('skin|model|hero|guise|appear|shape', _re.I)
        for mod_name, cls_name in _HEROFX_SPECS:
            try:
                mod = sys.modules.get(mod_name)
                cls = getattr(mod, cls_name, None) if mod is not None \
                    else None
                if not isinstance(cls, type):
                    continue
                names = sorted(m for m in cls.__dict__
                               if isinstance(m, str) and rx.search(m))
                if names:
                    _plog('[HERO-FX] match-probe %s.%s apis=%d %r'
                          % (mod_name.rsplit('.', 1)[-1], cls_name,
                             len(names), names[:140]))
            except Exception:
                continue
        try:
            la = globals().get('_local_combat_avatar')
            local = la() if callable(la) else None
            if local is not None:
                _plog('[HERO-FX] match-probe local avatar is %s.%r'
                      % (type(local).__module__.rsplit('.', 1)[-1],
                         type(local).__name__))
        except Exception:
            pass
    except Exception:
        pass

def _striker_skin_addon_watcher():
    """Avatar classes load at different times - retry (cheap, idempotent)
    until the wrapped property is in place, then keep checking slowly."""
    while True:
        try:
            found = _install_striker_skin_addon()
            try:
                lifecycle = globals().get('_v106_install_lifecycle')
                if callable(lifecycle):
                    found.extend(lifecycle())
            except Exception:
                pass
            try:
                zle_install = globals().get('_zle_install')
                if callable(zle_install):
                    zle_install()
            except Exception:
                pass
            if found and not _striker_skin_addon_logged[0]:
                _striker_skin_addon_logged[0] = True
                _plog('[HERO-SCENE] in-match skin channel wrapped %r'
                      % (found,))
            if not _striker_match_probed[0]:
                try:
                    if _hero_scene_stable() == 'match':
                        _striker_match_probed[0] = True
                        _striker_match_probe()
                except Exception:
                    pass
            if not _striker_hall_probed[0]:
                try:
                    if _hero_scene_stable() == 'hall':
                        _striker_hall_probed[0] = True
                        _striker_hall_probe()
                except Exception:
                    pass
        except Exception:
            pass
        try:
            time.sleep(10.0)
        except Exception:
            return

try:
    threading.Thread(target=_striker_skin_addon_watcher, daemon=True).start()
except Exception:
    pass

# v7.30R21: MENU NAME SANITIZER (the "JSON format" striker names)

# v2.100 reference port: FPSARMS - first-person striker hand rebuild
# TPS uses model_id; FPS hands come from fps_model_id and are rebuilt ONLY
# when arm_clothes changes THROUGH the entity dispatch.  Map writes mutate
# in place and plain attribute writes bypass on_setattr, so both were silent
# no-ops.  Merge slot 300 (Suit) via _zle_arm_clothes, then fire the first
# available dispatch entry and the FPS hand-model reload.  Reference:
# levi_src_v2.100_exec.zip FPSARMS v1.  Additive; local + match only.
_v2100_fps_state = {'resolve': {}, 'notes': set()}

def _v2100_fps_note(key, msg):
    """One bounded line per key; never raises."""
    try:
        if key not in _v2100_fps_state['notes']:
            _v2100_fps_state['notes'].add(key)
            _plog('[FPSARMS] ' + msg)
    except Exception:
        pass

def _v2100_fps_enabled():
    """The live native striker category OR the legacy master (fail closed)."""
    try:
        if bool(sync_attrs.get('bHeroSkinHack', False)):
            return True
        gate = globals().get('_v109_category_enabled')
        return bool(callable(gate) and gate('striker'))
    except Exception:
        return False

def _v2100_fps_resolve(hero_id):
    """(item_id, source): real game state first, then the menu pick."""
    item, source = 0, 'none'
    try:
        native = globals().get('_v109_striker_legacy_skin')
        if callable(native):
            item = _v109_int(native(hero_id), 0)
            if item:
                source = 'game-state'
        if not item:
            pick = globals().get('_get_forced_skin')
            if callable(pick):
                item = _v109_int(pick(hero_id), 0)
                if item:
                    source = 'pick'
    except Exception:
        pass
    return item, source

def _v2100_rebuild_forbidden(cav):
    """r100: fail-closed while the engine is rebuilding the local avatar.

    Device evidence (levi_debug.txt, r99 session): every '[V79] respawn ...
    restore re-armed' was immediately preceded by an '[FPSARMS] arm-clothes
    refresh', and the same log carries
    '[V218R] RemoveLoadTask KeyError absorbed' - the documented abort of
    OnHandModelLoadedForCamera -> RestoreCamera -> SetTpsModelVisible(False)
    (see the _hm64 comment below).  When that restore is skipped the camera
    stays on the death/3P placer and the avatar input is never re-bound: the
    device report "stuck TPS camera, only jump works".  So the FPS arm
    rebuild must never write arm_clothes or call OnReloadHandModel:

      * inside an OnReborn call stack (V79 reborn depth), or
      * inside the reborn settle window, or
      * while the local body is dead / dying / downed, or its hand model is
        still loading.

    CombatAvatar has NO 'model' attribute (dump/02_classes.txt CombatAvatar
    own members: is_alive, is_dying_state, is_dead_state, unit_model_id,
    handmodel_status).  The body/load proof is the hand-model loader
    (_v2199_hand_loading, which reads hand_model.load_tasks / loaded), not a
    guessed attribute - a wrong getattr here would either block every arm
    rebuild for the whole match or never block at all.

    Returns (forbidden, reason).  Read-only and cheap.
    """
    try:
        depth = globals().get('_V79_REBORN_DEPTH')
        if isinstance(depth, list) and depth and _v109_int(depth[0], 0) > 0:
            return True, 'reborn-in-progress'
        reborn = globals().get('_V79_REBORN')
        settle = 0.0
        if isinstance(reborn, dict):
            try:
                settle = float(reborn.get('settle_until', 0.0) or 0.0)
            except Exception:
                settle = 0.0
        if settle and time.time() < settle:
            return True, 'reborn-settle'
        if cav is None:
            return True, 'no-avatar'
        if getattr(cav, 'is_alive', True) is False:
            return True, 'not-alive'
        for name in ('is_dying_state', 'is_dead_state'):
            if getattr(cav, name, False):
                return True, name
        try:
            downed = globals().get('_v92_downed')
            if callable(downed) and downed(cav):
                return True, 'downed'
        except Exception:
            return True, 'downed-check-error'
        try:
            loading = globals().get('_v2199_hand_loading')
            if callable(loading) and loading(cav):
                return True, 'hand-model-loading'
        except Exception:
            return True, 'hand-model-check-error'
        return False, ''
    except Exception:
        # r101: an unreadable safety signal is not proof that the engine is
        # settled.  Fail closed rather than allow an arm/model rebuild during
        # an unknown camera-rebuild state.
        return True, 'guard-error'

def _v2100_fps_refresh(owner, hero_id, item_id):
    """Rebuild the LOCAL combat avatar's FPS hands from the equipped Suit.

    Fail-open on errors (one bounded line), fail-closed on a gate that says
    no.  No new row, no second model build, no tick and no thread.
    """
    try:
        if not item_id:
            item_id, _src = _v2100_fps_resolve(hero_id)
        if not item_id or not _v2100_fps_enabled():
            return 0
        if _hero_scene_stable() != 'match':
            _v2100_fps_note('skip-scene', 'skip scene=%r (lobby is ZLSKIN)'
                            % (_hero_scene_stable(),))
            return 0
        info = (globals().get('HERO_SKIN_INFO') or {}).get(item_id) or {}
        is_suit = _v109_int(info.get('sub_type', 0), 0) == 300
        if not is_suit:
            check = globals().get('_v109_striker_is_suit')
            is_suit = bool(callable(check) and check(item_id))
        if not is_suit:
            _v2100_fps_note('skip-suit', 'skip not a Suit item=%s' % (item_id,))
            return 0
        getter = globals().get('_local_combat_avatar')
        cav = getter() if callable(getter) else None
        if cav is None:
            _v2100_fps_note('skip-cav', 'skip no local combat avatar')
            return 0
        # r87: HONOUR THE OWNER.  This function has always taken `owner` and
        # then ignored it, re-reading _local_combat_avatar() instead - so every
        # caller wrote to the match avatar no matter what it passed.  A replay
        # avatar is a different object (ReplayCombatAvatar), so the caller has
        # to be able to aim this at it.  Accepted only when it is the local
        # player's own avatar, including the "a replay avatar standing in for
        # the local player" case that _striker_is_local already understands.
        # Everything else keeps the old behaviour exactly.
        if owner is not None and owner is not cav:
            _own_ok = False
            _is_local = globals().get('_striker_is_local')
            if callable(_is_local):
                try:
                    _own_ok = bool(_is_local(owner))
                except Exception:
                    _own_ok = False
            _v87_ok = globals().get('_v87_is_ours')
            if not _own_ok and callable(_v87_ok):
                try:
                    _own_ok = bool(_v87_ok(owner))
                except Exception:
                    _own_ok = False
            if _own_ok:
                cav = owner
        try:
            cav_hero = _v109_int(_hero_id_deep(cav), 0)
        except Exception:
            cav_hero = 0
        if cav_hero and hero_id and cav_hero != hero_id:
            _v2100_fps_note('skip-hero',
                            'skip hero mismatch cav=%s hero=%s'
                            % (cav_hero, hero_id))
            return 0
        # r100: never write while the engine owns the local model pipeline.
        _v2100_blocked, _v2100_why = _v2100_rebuild_forbidden(cav)
        if _v2100_blocked:
            _v2100_fps_note('skip-rebuild:' + _v2100_why,
                            'skip FPS arm rebuild: %s (engine owns the '
                            'local model pipeline)' % (_v2100_why,))
            return 0
        # rev 31 (vc261): only THIS hero's own modern Suit may rebuild the
        # FPS arms.  debug-16: hero 101 resolved the game's own universal
        # base suit 3000010106/3000010109 (row hero 0, fps 20315/20356) and
        # rebuilt the arms 22 times mid-match - TPS arms broke on every
        # rebuild.  Same fail-closed predicate as the rev-29 hand gate.
        _fps_row_hero = -1
        _fps_model = 0
        try:
            _fps_row_fn = globals().get('_v109_row')
            _fps_row = (_fps_row_fn(item_id)
                        if callable(_fps_row_fn) and item_id else None)
            if _fps_row is not None:
                _fps_field_fn = globals().get('_v109_field')
                if callable(_fps_field_fn):
                    _fps_row_hero = _v109_int(
                        _fps_field_fn(_fps_row, 'hero_id', 0), 0)
            _fps_info = ((globals().get('HERO_SKIN_INFO') or {})
                         .get(item_id) or {})
            _fps_model = _v109_int(_fps_info.get('fps_model_id', 0), 0)
        except Exception:
            _fps_row_hero = -1
        if _fps_row_hero != hero_id:
            _v2100_fps_note('skip-universal',
                            'skip universal/legacy suit item=%s row_hero=%s '
                            'fps=%s (not this hero\'s modern per-hero suit)'
                            % (item_id, _fps_row_hero, _fps_model))
            return 0
        _fps_legacy_ok = False
        if 0 < _fps_model < 100000000:
            try:
                _fps_body = _v109_int(
                    _fps_info.get('model_id', 0)
                    or (_v109_field(_fps_row, 'model_id', 0)
                        if _fps_row is not None else 0), 0)
                _fps_skin = _v109_int(
                    _fps_info.get('hero_skin_id', 0)
                    or (_v109_field(_fps_row, 'hero_skin_id', 0)
                        if _fps_row is not None else 0), 0)
                if _fps_skin > 0 and _fps_body > 0 and _fps_model != _fps_body:
                    _fps_legacy_ok = True
            except Exception:
                _fps_legacy_ok = False
        if _fps_model < 100000000 and not _fps_legacy_ok:
            # v10.13.3-r33 (debug-18): the user's AoT collab pick
            # (3000010109, row hero 101, fps_model_id 20356) is a legacy
            # body-scale suit - the rev-31 blanket decline left its FPS
            # arms default all match.  A legacy suit may still drive the
            # ARM-CLOTHES refresh when it IS the user's explicit vault
            # pick for this hero; the hand_model_id answer layer stays
            # declined fail-closed (forcing a body-scale id there is the
            # giant-FPS bug).  The game-state base/universal suits (the
            # debug-16 storm) still never rebuild the arms.
            _v33_pick_fn = globals().get('_get_forced_skin')
            try:
                _v33_own_pick = bool(
                    callable(_v33_pick_fn)
                    and _v109_int(_v33_pick_fn(hero_id), 0) == item_id)
            except Exception:
                _v33_own_pick = False
            if not _v33_own_pick:
                _v2100_fps_note('skip-universal',
                                'skip universal/legacy suit item=%s row_hero=%s '
                                'fps=%s (not this hero\'s modern per-hero suit)'
                                % (item_id, _fps_row_hero, _fps_model))
                return 0
            _v2100_fps_note('legacy-pick',
                            'legacy suit item=%s row_hero=%s fps=%s IS the '
                            'vault pick; arm-clothes refresh only '
                            '(hand_model_id answer stays declined)'
                            % (item_id, _fps_row_hero, _fps_model))
        # v10.13.3-r33: one arm rebuild per (hero, item) per 5 s - the
        # debug-16 failure mode was 22 rebuilds in one match.
        _v33_fk = (hero_id, item_id)
        _v33_ft = time.time()
        if (_V33_FPS_REBUILD_AT.get(_v33_fk, 0.0)
                and _v33_ft - _V33_FPS_REBUILD_AT[_v33_fk] < 5.0):
            return 0
        _V33_FPS_REBUILD_AT[_v33_fk] = _v33_ft
        # Drop stale cached_property instance-dict entries.
        try:
            cav.__dict__.pop('hero_skin_proto', None)
            cav.__dict__.pop('skin_proto', None)
        except Exception:
            pass
        old = getattr(cav, 'arm_clothes', None)
        merge = globals().get('_zle_arm_clothes')
        # r85: r84 broke this by refusing to write when it could not
        # resolve ItemSubType.Suit, so the suit never applied.  300 IS
        # the constant (scope_sync_2.py:1121) and _v2197_suit_key
        # defaults to it.  Always write.  See R84/R85_FIXES.md.
        suit_key = 300
        resolver = globals().get('_v2197_suit_key')
        if callable(resolver):
            try:
                _rk = resolver(None)
                if isinstance(_rk, int):
                    suit_key = _rk
            except Exception:
                suit_key = 300
        merge = globals().get('_zle_arm_clothes')
        _merged_pair = merge(item_id, old) if callable(merge) else None
        if _merged_pair and _merged_pair[0] is not None \
                and getattr(_merged_pair[0], 'get', None) is not None:
            merged = _merged_pair                     # correct map, verified
        else:
            _arm_map = {}
            try:
                if isinstance(old, dict):
                    _arm_map.update(old)
            except Exception:
                pass
            _arm_map[suit_key] = item_id
            merged = (_arm_map, len([k for k in _arm_map if k != suit_key]))
        if not merged or merged[0] is None:
            _v2100_fps_note('skip-ac', 'skip arm_clothes merge failed item=%s'
                            % (item_id,))
            return 0
        try:
            cav.arm_clothes = merged[0]
        except Exception:
            pass
        via = 'NOTHING'
        for name, args in (
                ('on_setattr', ('arm_clothes', old, merged[0])),
                ('_on_set_arm_clothes', (old,)),
                ('_callComponents', ('_on_set_arm_clothes', old))):
            try:
                fn = getattr(cav, name, None)
                if not callable(fn):
                    continue
                fn(*args)
                via = name
                break
            except Exception:
                continue
        fps = 'NOTHING'
        # r64: if hand_model is still mid-initial-load (model is None and
        # load_tasks non-empty or loaded is False), calling OnReloadHandModel
        # clears load_tasks while Load() is in flight -> RemoveLoadTask KeyError
        # and HandModelExtraAttachComp NoneType.Hardpoint, aborting
        # OnHandModelLoadedForCamera -> RestoreCamera -> SetTpsModelVisible(False).
        # Let initial Load finish; HandModel.OnHandModelLoad pays the deferred check.
        _hm64 = getattr(cav, 'hand_model', None)
        _hm64_loading = (
            _hm64 is not None
            and (bool(getattr(_hm64, 'load_tasks', None))
                 or (getattr(_hm64, 'model', None) is None
                     and not getattr(_hm64, 'loaded', True))))
        if _hm64_loading:
            try:
                _def_map = globals().get('_V2199_DEFERRED_HAND')
                if isinstance(_def_map, dict):
                    if len(_def_map) >= 16:
                        _def_map.clear()
                    _def_map[id(cav)] = (item_id, time.time())
            except Exception:
                pass
            fps = 'DEFERRED(hand-loading)'
        else:
            for name, args in (
                    ('OnReloadHandModel', ()),
                    ('_callComponents', ('OnReloadHandModel',))):
                try:
                    fn = getattr(cav, name, None)
                    if not callable(fn):
                        continue
                    fn(*args)
                    fps = name
                    break
                except Exception:
                    continue
        _plog('[FPSARMS] arm-clothes refresh hero=%s item=%s via=%s fps=%s '
              'kept=%s slots key=%r' % (hero_id, item_id, via, fps,
                                          merged[1], suit_key))
        return 1
    except Exception as exc:
        _plog('[FPSARMS] refresh guarded error=%r' % (exc,))
        return 0

_v33_prev_fps_refresh = _v2100_fps_refresh

def _v2100_fps_refresh(owner, hero_id, item_id):
    # v10.13.3-r33: heavy-section marker (stall attribution).
    _v33_h = _v33_heavy('fps-refresh')
    try:
        return _v33_prev_fps_refresh(owner, hero_id, item_id)
    finally:
        _v33_heavy_done(_v33_h)
# The R20 device log proved the game's skin protos are taggeddicts, not
# dict instances. The block's own feed builder falls back to
# str(skin_proto) for anything that is not a dict - which puts the
# whole dict repr into the menu's skin list ("written in JSON format").
# The block itself stays byte-verbatim; instead its builder global is
# REPLACED here with a name-safe version. The block's own 2 s sender
# loop looks the function up by name, so it serves the sanitized feed.
def _hero_feed_clean_name(raw, fallback):
    if raw is None:
        return fallback
    name = raw
    if not isinstance(name, str):
        try:
            name = str(name)
        except Exception:
            name = ''
    try:
        name = name.strip()
    except Exception:
        name = ''
    if (not name or name in ('None', 'True', 'False')
            or '{' in name or '[' in name or '}' in name
            or "='" in name or '"' in name
            or len(name) > 64):
        return fallback
    return name

def _build_hero_info_lines_r21():
    """Name-safe replacement for the block's feed builder (same rows,
    same order, same END - only the name extraction differs)."""
    try:
        HERO_G = globals().get('HERO') or {}
        HSI_G = globals().get('HERO_SKIN_INFO') or {}
        hd_mod = sys.modules.get('gclient.data.hero_data')
        hd_data = getattr(hd_mod, 'data', None) or {}
        lines = []
        for hero_id, entries in list(HERO_G.items()):
            hero_name = None
            try:
                hero_name = _hero_proto_get(hd_data.get(hero_id),
                                            'hero_name', None)
            except Exception:
                hero_name = None
            if not hero_name and entries:
                hero_name = entries[0]
            hero_name = _hero_feed_clean_name(hero_name,
                                              'Hero_%s' % hero_id)
            lines.append('H|%s|%s' % (hero_id, hero_name))
            for idx, skin_id in enumerate(entries[1:], start=1):
                skin_proto = HSI_G.get(skin_id)
                skin_name = None
                try:
                    skin_name = _hero_proto_get(skin_proto, 'name', None)
                except Exception:
                    skin_name = None
                skin_name = _hero_feed_clean_name(skin_name,
                                                  'Skin_%s' % skin_id)
                lines.append('K|%s|%s|%s' % (hero_id, idx, skin_name))
        lines.append('END')
        return '\n'.join(lines)
    except Exception as _nbe:
        try:
            _plog('[HEROFEED] sanitizer error %r' % (_nbe,))
        except Exception:
            pass
        try:
            return _bsb_build_hero_info_lines_backup()
        except Exception:
            return 'END'

try:
    _bsb_build_hero_info_lines_backup = globals().get(
        '_build_hero_info_lines')
    if callable(_bsb_build_hero_info_lines_backup):
        _build_hero_info_lines = _build_hero_info_lines_r21
        _plog('[HEROFEED] name sanitizer installed '
              '(taggeddict protos -> clean menu names)')
    else:
        _bsb_build_hero_info_lines_backup = None
except Exception:
    _bsb_build_hero_info_lines_backup = None

def _striker_collect_scene_objects(force=False):
    """v8.29: ONE guarded heap sweep per scene for halls + dolls +
    profile controllers. The v8.26-v8.28 device logs showed the three
    SEPARATE walks behind every paint pass costing 2.5-5.75 s (the
    lobby lag). Register-first: steady state never walks; an empty sweep
    retries at most every 5 s; a background thread never walks during
    the 2 s scene-settle window. Per-OBJECT dedup (id()), bounded
    12/64/32, early break when all caps are full."""
    try:
        scene_key = _scene_at[0]
    except Exception:
        scene_key = None
    now = time.time()
    try:
        hall_live = _reg_live(_striker_hall_models, 12)
        doll_live = _reg_live(_striker_doll_reg, 64)
        ctrl_live = _reg_live(_v820_ctrl_reg, 32)
    except Exception:
        hall_live, doll_live, ctrl_live = [], [], []
    try:
        same_scene = (_striker_doll_walk_scene[0] == scene_key)
        age = now - _striker_doll_walk_at[0]
        if not force and same_scene:
            if hall_live or doll_live or ctrl_live:
                return hall_live, doll_live, ctrl_live
            if age < 5.0:
                return hall_live, doll_live, ctrl_live
    except Exception:
        pass
    try:
        if (threading.current_thread() is not threading.main_thread()
                and (now - _scene_at[0]) < 2.0):
            return hall_live, doll_live, ctrl_live
    except Exception:
        pass
    try:
        # v8.33: hall machinery ONLY - never sweep the match/loading
        # heap. The v8.32 device log had paint passes of 20-46 s when
        # the walk ran during scene transitions (those heaps are the
        # biggest); in-match the registers are all we need anyway.
        try:
            if _hero_scene_stable() != 'hall':
                return hall_live, doll_live, ctrl_live
        except Exception:
            pass
        import gc as _gc
        hall_names = ('HallShowModel', 'HallDollShowModel')
        doll_names = ('Doll', 'DollLike', 'CalculationDoll',
                      'BigHeadCalculationDoll')
        ctrl_names = ('HeroSelectModelCtrl', 'PersonalHomepageModelCtrl')
        hall_classes = []
        doll_classes = []
        try:
            _hm = sys.modules.get('gclient.gamesystem.models.hall_show_model')
            if _hm is None:
                _hm = __import__('gclient.gamesystem.models.hall_show_model',
                                 globals(), locals(), ['HallShowModel'], 0)
            _c = getattr(_hm, 'HallShowModel', None)
            if isinstance(_c, type):
                hall_classes.append(_c)
        except Exception:
            pass
        try:
            _hd = sys.modules.get('gclient.gamesystem.entities.hall_doll')
            if _hd is None:
                _hd = __import__('gclient.gamesystem.entities.hall_doll',
                                 globals(), locals(),
                                 ['Doll', 'HallDollShowModel'], 0)
            _c = getattr(_hd, 'HallDollShowModel', None)
            if isinstance(_c, type):
                hall_classes.append(_c)
            for _name in doll_names:
                _c = getattr(_hd, _name, None)
                if isinstance(_c, type):
                    doll_classes.append(_c)
        except Exception:
            pass
        halls, dolls, ctrls = [], [], []
        hall_seen, doll_seen, ctrl_seen = set(), set(), set()
        # v8.34: TYPE-SET PREFILTER. The v8.33 walk hit its own 4 s
        # deadline on EVERY run (87k-290k of ~500k objects scanned) -
        # every object paid for type().__name__, id() and three tuple
        # membership scans, so it could never finish, every paint pass
        # carried a ~4 s walk (the "lil lag"), and the partial sweep
        # missed the real lobby doll. Now each object costs ONE set
        # lookup and only matches pay for id()/dedup. Exact classes
        # only - the registers, the Load/Reload wraps and the v8.34
        # ZLSKIN re-dress note cover anything the exact set misses.
        # Ctrls resolve from sys.modules ONLY (the no-import law).
        _hall_set = set(hall_classes)
        _doll_set = set(doll_classes)
        _ctrl_set = set()
        try:
            _pm = sys.modules.get(
                'gclient.gamesystem.uihall.ui_personal_homepage_v2.'
                'components.personal_homepage_model_comp')
            _c = getattr(_pm, 'PersonalHomepageModelCtrl', None)
            if isinstance(_c, type):
                _ctrl_set.add(_c)
        except Exception:
            pass
        try:
            _sm = sys.modules.get(
                'gclient.framework.commoncomps.showroom_component')
            _c = getattr(_sm, 'HeroSelectModelCtrl', None)
            if isinstance(_c, type):
                _ctrl_set.add(_c)
        except Exception:
            pass
        _walk_want = _hall_set | _doll_set | _ctrl_set
        # v8.33 (kept): SLICED (GIL released periodically) and hard
        # deadline-capped at 4 s.
        _walk_deadline = time.time() + 4.0
        _walk_t0 = time.time()
        _scanned = 0
        _capped = False
        for obj in _gc.get_objects():
            _scanned += 1
            if not (_scanned & 2047):
                try:
                    time.sleep(0.0005)
                except Exception:
                    pass
                if time.time() > _walk_deadline:
                    _capped = True
                    break
            if type(obj) not in _walk_want:
                continue
            try:
                oid = id(obj)
                _t = type(obj)
                if _t in _hall_set:
                    if oid not in hall_seen and len(halls) < 12:
                        halls.append(obj)
                        hall_seen.add(oid)
                elif _t in _doll_set:
                    if oid not in doll_seen and len(dolls) < 64:
                        dolls.append(obj)
                        doll_seen.add(oid)
                else:
                    if oid not in ctrl_seen and len(ctrls) < 32:
                        ctrls.append(obj)
                        ctrl_seen.add(oid)
                if (len(halls) >= 12 and len(dolls) >= 64
                        and len(ctrls) >= 32):
                    break
            except Exception:
                continue
        try:
            _plog('[V834] scene walk %s in %.2fs (scanned=%d objs, '
                  'halls=%d dolls=%d ctrls=%d)'
                  % ('capped' if _capped else 'done',
                     time.time() - _walk_t0, _scanned, len(halls),
                     len(dolls), len(ctrls)))
        except Exception:
            pass
        try:
            del _striker_hall_models[:]
            for obj in halls:
                try:
                    _striker_hall_models.append(weakref.ref(obj))
                except Exception:
                    pass
        except Exception:
            pass
        for obj in dolls:
            try:
                _striker_doll_note(obj)
            except Exception:
                pass
        for obj in ctrls:
            try:
                _v820_ctrl_note(obj)
            except Exception:
                pass
        try:
            _v820_ctrl_stash[0] = (time.time(), ctrls[:])
            _striker_doll_walk_at[0] = time.time()
            _striker_doll_walk_scene[0] = scene_key
        except Exception:
            pass
        return halls, dolls, ctrls
    except Exception as _walk_err:
        try:
            _plog('[V829] combined scene walk failed: %r' % (_walk_err,))
        except Exception:
            pass
        return hall_live, doll_live, ctrl_live

def _striker_live_hall_models():
    """v8.29: halls come from the shared one-sweep collector - the three
    separate ~2 s heap walks per paint pass were the lobby lag in the
    v8.26-v8.28 device logs."""
    try:
        halls, _dolls, _ctrls = _striker_collect_scene_objects()
        if halls:
            return halls
    except Exception:
        pass
    return _reg_live(_striker_hall_models, 12)

def _striker_is_local(avatar):
    """True when `avatar` IS the local player's combat avatar. Used by
    the in-match add-ons so hero-id forcing never repaints ENEMY
    avatars that share a hero with one of our picks."""
    try:
        if avatar is None:
            return False
        la = globals().get('_local_combat_avatar')
        local = la() if callable(la) else None
        if local is None:
            sp = getattr(Space, '_instance', None)
            owner = getattr(sp, 'owner', None) if sp else None
            local = getattr(owner, 'combat_avatar', None) if owner else None
        if local is None:
            return False
        if avatar is local:
            return True
        for attr in ('id', 'entity_id', 'guid', 'entityid'):
            a = getattr(avatar, attr, None)
            l = getattr(local, attr, None)
            # Empty/default entity fields are not identity evidence.  In
            # particular, two different avatars with guid/entity_id=0 must
            # not both become "local" after their real IDs differ.
            if (a is not None and a == l
                    and a not in (0, '', '0', b'')):
                return True
        # v8.07: during emotes the game can show a third-person/TPS
        # avatar separate from the main combat avatar. If it links back
        # to the local avatar it is ours - force it too (v8.06 report:
        # 'skin don't show in TPS').
        for attr in ('owner', 'parent', 'master', 'follow_entity',
                     'ctrl_entity', 'bind_entity', 'source_avatar'):
            try:
                if getattr(avatar, attr, None) is local:
                    return True
            except Exception:
                pass
        return False
    except Exception:
        return False

# v7.30R22: the R21 device log showed the owner re-show recursing
# through the game's own pipeline (Doll.ShowHeroSkinModel -> ...
# -> HallShowModel.Reload -> our post-show -> ShowHeroSkinModel -> ...)
# and dying in RecursionError ~66 times per session - each one a full
# ~1000-frame unwind, which is exactly the "extreme lag as the skin is
# about to show". Every show now goes through ONE guarded, throttled
# entry point.
_striker_show_busy = [False]          # re-entrancy guard
_striker_owner_last = {}              # id(target) -> last show time
_striker_owner_sig = {}               # id(target) -> (selection, hero)
_striker_intro_done = {}              # id(target) -> native-completed generation
_striker_intro_active = {}            # id(target) -> in-flight generation
# v7.30R26: the R25 remount (SetIsShowHeroSkin(True) after paint) is
# REMOVED - it never moved the visible model, and it fired twice on
# PersonalHomepageModelCtrl right before the vault / avatar-card
# crashes (R25 device log). Never call SetIsShowHeroSkin ourselves.

def _v818_idle_weapon_pose(doll):
    """v8.18: put the weapon back in the doll's hands after a hero
    skin show. The show resets the doll into the skin start pose and
    detaches the held weapon (the 'it does the striker skin pause
    instead of holding the weapon' report) - the game's own idle
    weapon pose refresher is exactly this lever (Doll api surface:
    _TryRefreshHeroSkinIdleWeaponPose / RefreshWeaponModelAttach).
    Safe to call extra times; every call is guarded."""
    try:
        for _meth in ('_TryRefreshHeroSkinIdleWeaponPose',
                      'RefreshWeaponModelAttach'):
            try:
                _fn = getattr(doll, _meth, None)
                if callable(_fn):
                    _fn()
                    return _meth
            except Exception:
                continue
    except Exception:
        pass
    return None

def _striker_native_flag(obj, name):
    """Read a native animation flag without inventing a default state."""
    try:
        candidates = (obj, getattr(obj, 'model', None),
                      getattr(obj, 'owner', None),
                      getattr(obj, 'model_owner', None))
    except Exception:
        candidates = (obj,)
    seen = set()
    for target in candidates:
        try:
            if target is None or id(target) in seen:
                continue
            seen.add(id(target))
            value = getattr(target, name, None)
            if value is not None and not callable(value):
                return bool(value)
        except Exception:
            continue
    return None

def _striker_native_load_state(obj):
    """True/False only when the native model exposes its real load state."""
    try:
        candidates = (getattr(obj, 'model', None), obj)
    except Exception:
        candidates = (obj,)
    seen = set()
    for model in candidates:
        try:
            if model is None or id(model) in seen:
                continue
            seen.add(id(model))
            value = getattr(model, 'is_loaded', None)
            if value is None:
                continue
            if callable(value):
                value = value()
            if value is not None:
                return bool(value)
        except Exception:
            continue
    return None

def _striker_model_ready_for_show(obj):
    """Do not add a Striker load to a partially initialized BaseModel.

    The v10.7 device trace entered native HallDollShowModel.Load without
    load_tasks/warmingup_hidden_reason.  Those fields belong to the native
    constructors; filling them here would hide the broken lifecycle.  Defer
    only our repaint and let the game's own initialization/rebuild proceed.
    """
    try:
        candidates = (obj, getattr(obj, 'model', None))
    except Exception:
        candidates = (obj,)
    seen = set()
    for model in candidates:
        try:
            if model is None or id(model) in seen:
                continue
            seen.add(id(model))
            if getattr(model, '_is_destroyed', False) is True:
                return False
            if not (callable(getattr(model, 'Load', None))
                    and callable(getattr(model, 'AddLoadTask', None))):
                continue
            missing = []
            for field in ('load_tasks', 'warmingup_hidden_reason'):
                try:
                    getattr(model, field)
                except Exception:
                    missing.append(field)
            if missing:
                try:
                    _striker_lifecycle_log(
                        'model-unready:%x' % id(model),
                        'native model initialization pending; repaint '
                        'deferred fields=%r' % (missing,))
                except Exception:
                    pass
                return False
        except Exception:
            continue
    return True

def _striker_refresh_native_weapon(obj, completed=False):
    """Request the game's own attached-weapon refresh, never a forced pose.

    `completed` is used only by a real native intro-end observer.  It allows
    that authoritative cue to win over a stale playing flag; speculative
    state/load recovery remains gated by the native flags.
    """
    try:
        if not sync_attrs.get('bHeroSkinHack', False):
            return False
    except Exception:
        return False
    try:
        candidates = (obj, getattr(obj, 'owner', None),
                      getattr(obj, 'model_owner', None),
                      getattr(obj, '_skin_start_anim_npc', None),
                      getattr(obj, 'main_npc', None))
    except Exception:
        candidates = (obj,)
    seen = set()
    for target in candidates:
        try:
            if target is None or id(target) in seen:
                continue
            seen.add(id(target))
            refresh = getattr(target, 'CheckRefreshAttachedWeapon', None)
            if not callable(refresh):
                continue
            if not completed and (
                    _striker_native_flag(
                        target, 'is_play_hero_skin_anim') is True
                    or _striker_native_flag(
                        target, 'hero_skin_first_load_pending') is True
                    or _striker_native_flag(
                        target, '_skin_intro_pending_play') is True):
                continue
            if not _striker_model_ready_for_show(target):
                continue
            if _striker_native_load_state(target) is False:
                continue
            refresh()
            _striker_lifecycle_log(
                'native-weapon:%x' % id(target),
                'native idle/load -> CheckRefreshAttachedWeapon requested')
            return True
        except Exception:
            continue
    return False

def _striker_reconcile_native_intro(obj, generation=None):
    """Reconcile from native flags when an intro ends without my observer.

    A completion cue remains authoritative.  This path covers native skins
    with no intro and interrupted/cancelled intros: loaded + not playing is
    an observed native idle state, not a timer or a fabricated completion.
    """
    try:
        if generation is None:
            generation = (_hero_apply_sig[0], _v8_paint_hero[0])
        key = id(obj)
        if (_striker_intro_active.get(key) != generation
                and _striker_intro_done.get(key) != generation
                and _striker_owner_sig.get(key) != generation):
            return False
        playing = _striker_native_flag(obj, 'is_play_hero_skin_anim')
        idle = _striker_native_flag(obj, 'is_play_hero_skin_anim_idle')
        pending = (_striker_native_flag(
            obj, 'hero_skin_first_load_pending') is True
            or _striker_native_flag(obj, '_skin_intro_pending_play') is True)
        if playing is True or pending:
            if _striker_owner_sig.get(key) == generation:
                _striker_intro_active[key] = generation
            return False
        loaded = _striker_native_load_state(obj)
        if idle is True or (playing is False and loaded is True):
            _striker_intro_done[key] = generation
            _striker_intro_active.pop(key, None)
            _striker_lifecycle_log(
                'native-state-idle:%x' % key,
                'native state is idle; intro tracking reconciled')
            return True
    except Exception:
        pass
    return False

def _striker_native_intro_cancelled(obj):
    """Drop only my bookkeeping after the game's real cancel/clear call."""
    marked = 0
    try:
        candidates = (obj, getattr(obj, 'owner', None),
                      getattr(obj, 'model_owner', None))
    except Exception:
        candidates = (obj,)
    seen = set()
    for target in candidates:
        try:
            if target is None or id(target) in seen:
                continue
            seen.add(id(target))
            key = id(target)
            existed = (key in _striker_intro_active
                       or key in _striker_intro_done
                       or key in _striker_owner_sig)
            _striker_intro_active.pop(key, None)
            _striker_intro_done.pop(key, None)
            _striker_owner_sig.pop(key, None)
            if existed:
                marked += 1
        except Exception:
            continue
    if marked:
        _striker_lifecycle_log(
            'native-cancel:%x' % id(obj),
            'native intro cancel/clear -> stale tracking dropped')
    return marked

def _striker_after_native_model_load(obj):
    """Use native load completion to reconcile idle and refresh the weapon."""
    try:
        generation = (_hero_apply_sig[0], _v8_paint_hero[0])
        key = id(obj)
        if (_striker_intro_active.get(key) != generation
                and _striker_intro_done.get(key) != generation
                and _striker_owner_sig.get(key) != generation):
            return False
        if _striker_reconcile_native_intro(obj, generation):
            return _striker_refresh_native_weapon(obj)
        if (_striker_intro_done.get(key) == generation
                and key not in _striker_intro_active):
            return _striker_refresh_native_weapon(obj)
    except Exception:
        pass
    return False

def _striker_show_on_doll(obj, proto, sticky=False):
    """Show `proto` on a doll/owner: re-entrancy guarded (a show that
    re-enters the hall pipeline is skipped instead of recursing) and
    throttled per target (max one show per 2 s).
    v7.30R24 `sticky`: maintenance refreshes pass sticky=True - a
    target already painted with the CURRENT pick signature is skipped,
    so the 10 s maintenance pass never re-triggers the model's entrance
    animation (the R23 device log showed the previewer/card dolls
    re-shown every ~6 s = "keeps playing the entrance animation again
    and again"). Game-initiated post-shows stay sticky=False so a real
    skin change still gets re-forced."""
    try:
        if _striker_show_busy[0] or obj is None or proto is None:
            return False
        # A native pick is local-only.  The old hall/profile painter otherwise
        # repaints every same-hero doll found by its scene walk, including
        # teammates and another player's result/profile model.
        if (_striker_native_combat_owned()
                and not _striker_native_local_display(obj)):
            return False
        try:
            _striker_doll_note(obj)
            _v820_ctrl_note(obj)
        except Exception:
            pass
        # v8.02: paint is OFF unless the R23-mode toggle is on. The
        # v8.01 device log crashed at plain lobby entry with NO equip
        # fired: the game's own Load/Reload met our armed forces (model
        # ids, show channels, paint) = lag + native segfault. Default
        # is total stand-down; the equip verb is the one and only
        # writer and the game builds from its own equipped state.
        try:
            if not (sync_attrs.get('bHeroSkinHack', False)
                    and (sync_attrs.get('bStrikerRepaint', False)
                         or _v8_paint_once_active[0])):
                return False
        except Exception:
            pass
        key = id(obj)
        # v8.34: id()-keyed bookkeeping is validated with a weakref.
        # The game rebuilds lobby objects and a NEW object can reuse a
        # DEAD one's id(); a stale "already painted with this sig"
        # entry then silently skipped the new doll forever.
        try:
            import weakref as _wr834
            _wref_map = globals().setdefault('_striker_owner_wref', {})
            _w834 = _wref_map.get(key)
            if _w834 is None:
                if (key in _striker_owner_sig
                        or key in _striker_owner_last
                        or key in _striker_intro_done
                        or key in _striker_intro_active):
                    _striker_owner_sig.pop(key, None)
                    _striker_owner_last.pop(key, None)
                    _striker_intro_done.pop(key, None)
                    _striker_intro_active.pop(key, None)
            elif _w834() is not obj:
                _striker_owner_sig.pop(key, None)
                _striker_owner_last.pop(key, None)
                _striker_intro_done.pop(key, None)
                _striker_intro_active.pop(key, None)
                _wref_map.pop(key, None)
        except Exception:
            pass
        if sticky:
            try:
                # v7.30R27: "Lobby repaint (R23 mode)" toggle. R23
                # re-painted every maintenance pass - that is the mode
                # in which the skin actually SHOWED on the lobby /
                # previewer dolls (with the entrance anim replaying,
                # which R24's sticky skip removed along with the show).
                # Default OFF = R24+ behavior; ON = repaint every pass.
                if (not sync_attrs.get('bStrikerRepaint', False)
                        and _striker_owner_sig.get(key)
                        == (_hero_apply_sig[0], _v8_paint_hero[0])):
                    return False
            except Exception:
                pass
        now = time.time()
        try:
            # v8.18: same pick + same hero + SAME doll object => NEVER
            # re-show. The v8.14 45 s cadence still re-showed the
            # doll once a minute - and every show is a full model
            # rebuild (weapon drop + pose reset = one visible
            # glitch). A doll the game rebuilt is a NEW object (a new
            # key), a new pick changes the sig, and a hero swap
            # changes the hero - all three still show immediately.
            if _striker_owner_sig.get(key) \
                    == (_hero_apply_sig[0], _v8_paint_hero[0]):
                return False
        except Exception:
            pass
        try:
            # v8.14 (kept): a DIFFERENT pick on the same doll still
            # needs a small settle window so a pick burst does not
            # stack rebuilds.
            if now - _striker_owner_last.get(key, 0.0) < 1.5:
                return False
        except Exception:
            pass
        if max(len(_striker_owner_last), len(_striker_owner_sig),
               len(_striker_intro_done), len(_striker_intro_active)) > 64:
            try:
                _striker_owner_last.clear()
                _striker_owner_sig.clear()
                _striker_intro_done.clear()
                _striker_intro_active.clear()
                _wref_map834 = globals().get('_striker_owner_wref')
                if _wref_map834 is not None:
                    _wref_map834.clear()
            except Exception:
                pass
        # v8.35: the "painted" sig is written only AFTER a
        # successful show (the post-show write below). The v8.34 log
        # showed the pre-write poisoning the cache: a show that raised
        # (doll mid-rebuild at boot) still recorded "painted with this
        # sig" and every later pass skipped the doll forever
        # (show-false=1 on all eight retries).
        # v10.8: do not enter native Load with a partially initialized
        # model, and do not throttle the later valid retry for this defer.
        if not _striker_model_ready_for_show(obj):
            return False
        _striker_owner_last[key] = now
        try:
            import weakref as _wr834
            globals().setdefault(
                '_striker_owner_wref', {})[key] = _wr834.ref(obj)
        except Exception:
            pass
        # v8.09: the v8.07 display-channel experiment is REVERTED -
        # the v8.08 device log proved ShowDisplayModel paints "n=1" in
        # the log but never applies the skin visibly ("skin doesn't
        # show on lobby"). Intro/idle intent is passed to the native
        # skin-show channel below; animation setup itself is never dropped.
        m = getattr(obj, 'ShowHeroSkinModel', None)
        native_show = callable(m)
        if not native_show:
            # v7.30R23: some doll classes only expose ShowDisplayModel
            # (the block substitutes the proto on BOTH channels anyway)
            m = getattr(obj, 'ShowDisplayModel', None)
        if not callable(m):
            return False
        generation = (_hero_apply_sig[0], _v8_paint_hero[0])
        # If the native intro ended without reaching one of our observers,
        # use its real flags/load state before deciding to defer forever.
        _striker_reconcile_native_intro(obj, generation)
        # A fresh target uses the native default intro. Intentional
        # non-fresh repaints (scene return/emote recovery) may ask for the
        # native idle phase only after the native intro has completed.
        # v10.6 device evidence showed an in-flight intro being interrupted
        # by is_idle=True on a later retry; that retry also fabricated an
        # intro-done record without receiving a native completion.
        intro_active = _striker_intro_active.get(key) == generation
        if intro_active and _striker_intro_done.get(key) != generation:
            _striker_lifecycle_log(
                'defer-intro:%x' % key,
                'native intro in flight; idle repaint deferred')
            # The desired native intro is already running. Count this target
            # as satisfied so bounded retries do not keep rebuilding it, but
            # leave intro_done untouched until a real native idle/end cue.
            return True
        native_idle = (bool(_v8_skip_intro[0])
                       or _striker_intro_done.get(key) == generation)
        _striker_show_busy[0] = True
        try:
            if native_show and native_idle:
                m(proto, is_idle=True)
                _striker_intro_active.pop(key, None)
            else:
                if native_show:
                    _striker_intro_active[key] = generation
                    _striker_intro_done.pop(key, None)
                m(proto)
            _striker_owner_sig[key] = generation
            # Native flags decide whether an intro actually started or has
            # already reached idle.  An is_idle request alone is not proof
            # of completion.  Weapon restoration uses the game's own attach
            # refresh once native state/load says it is safe.
            _striker_reconcile_native_intro(obj, generation)
            if _striker_intro_done.get(key) == generation:
                _striker_refresh_native_weapon(obj)
            try:
                try:
                    _shown_hero = obj.GetHeroId()
                except Exception:
                    _shown_hero = _hero_id_deep(obj)
                _shown_item = _hero_proto_get(proto, 'id', None)
                _striker_lifecycle_log(
                    'show:%x:%r:%r' % (key, _shown_hero, _shown_item),
                    'native show hero=%r item=%r idle=%r playing=%r '
                    'pending=%r loaded=%r'
                    % (_shown_hero, _shown_item, native_idle,
                       _striker_native_flag(obj, 'is_play_hero_skin_anim'),
                       _striker_native_flag(
                           obj, 'hero_skin_first_load_pending'),
                       _striker_native_load_state(obj)))
            except Exception:
                pass
            # v8.18: the show rebuilt the model - put the weapon back
            # in the doll's hands right away instead of waiting for
            # the game's slow re-attach (the gameplay-roundtrip
            # recovery the user had to do by hand).
            # v8.35: the post-show idle-pose call is REMOVED (see
            # the Load/Reload site) - it was the "skin pose" the user
            # reported; the game restores its own hold after a show.
            return True
        except Exception:
            if not native_idle:
                _striker_intro_active.pop(key, None)
            raise
        finally:
            _striker_show_busy[0] = False
    except Exception:
        return False

def _striker_show_proto(hsm, proto, sticky=False):
    """Show `proto` on one hall model through whatever channel this game
    version actually has. v7.30R21: the R20 device log proved the
    current HallShowModel has NO ShowHeroSkinModel of its own (live
    models found, hero ids resolved, showed=0 every retry) - the method
    lives on the OWNER DOLL. Try the HSM first (the original BSB path,
    older game versions), then the owner doll, then any live doll."""
    # v8.09: display-channel experiment reverted (see
    # _striker_show_on_doll) - the hsm skin show is the channel that
    # actually applies the skin.
    try:
        if (hsm is not None
                and _striker_show_on_doll(hsm, proto, sticky=sticky)):
            return 'hsm'
    except Exception:
        pass
    try:
        owner = getattr(hsm, 'owner', None)
        if owner is not None and _striker_show_on_doll(owner, proto,
                                                       sticky=sticky):
            return 'owner'
    except Exception:
        pass
    return None

def _striker_live_dolls():
    """v8.29: dolls come from the shared one-sweep collector - ONE heap
    pass per scene instead of three separate walks (halls + dolls +
    profile ctrls) that cost 2.5-5.75 s per paint pass on device."""
    try:
        _halls, dolls, _ctrls = _striker_collect_scene_objects()
        if dolls:
            return dolls
    except Exception:
        pass
    return _reg_live(_striker_doll_reg, 64)

# v8.30 REGRESSION FIX: this init block was swallowed by the v8.29
# _striker_live_dolls replacement (the module-level statements that sat
# between the old body and the next def went with it) - the v2.2 device
# log showed "[HERO-SCENE] post-show error NameError(
# '_v8_paint_once_active')" and the once-paint latch ran dead.
# Restored verbatim from v8.28:
_v8_paint_once_key = [None]
_v8_paint_once_active = [False]
_v8_skip_intro = [False]        # per-pass native is_idle intent only
_v8_last_paint_sig = [None]     # retained for existing diagnostics
_v8_last_paint_identity = [None]  # (selection signature, hero), not sig alone
_v8_emote_rearm = [False]       # v8.11: the paint after an emote
                                # teardown (Clear/Cue re-arm) is a
                                # RE-paint - no entrance anim
_v8_paint_hero = [0]            # v8.13: the hero the last paint was
                                # for. A lobby striker SWAP (Ethan ->
                                # Nova) keeps the same pick sig, so
                                # without the hero in the paint-once
                                # key the old hero's doll + anim stayed
                                # on screen.
_v8_swap_gate_until = [0.0]     # v8.14: for ~30 s after a swap only
                                # the NEW hero's doll is painted (the
                                # old striker's doll was still live and
                                # got re-shown = mixed animations)

_striker_lifecycle_notes = set()

def _striker_lifecycle_log(key, text):
    try:
        if key in _striker_lifecycle_notes:
            return
        if len(_striker_lifecycle_notes) >= 32:
            _striker_lifecycle_notes.clear()
        _striker_lifecycle_notes.add(key)
        _plog('[STRIKER] %s' % text)
    except Exception:
        pass

def _striker_cache_targets(extra=None):
    """Bounded live targets only; never walk gc on a selection event."""
    out = []
    seen = set()

    def add(obj):
        try:
            if obj is not None and id(obj) not in seen:
                seen.add(id(obj))
                out.append(obj)
        except Exception:
            pass

    try:
        if extra is not None:
            if isinstance(extra, (list, tuple, set)):
                for obj in list(extra)[:16]:
                    add(obj)
            else:
                add(extra)
        av = _avatar_seen_ref() if _avatar_seen_ref else None
        add(av)
        add(_local_combat_avatar())
        for reg, bound in ((_striker_doll_reg, 64),
                           (_v820_ctrl_reg, 32)):
            for obj in _reg_live(reg, bound):
                add(obj)
        for ref in list(_striker_hall_models)[:8]:
            try:
                obj = ref() if callable(ref) else ref
            except Exception:
                obj = None
            add(obj)
            add(getattr(obj, 'owner', None) if obj is not None else None)
    except Exception:
        pass
    return out

def _striker_invalidate_skin_caches(reason='selection', targets=None):
    """Event-driven invalidation of native cached_property/instance state.

    Selection, operator and teardown events are already rare.  Clearing only
    known live objects avoids the old periodic full-heap purge and ensures a
    newly loaded target cannot inherit the previous selection's hero row.
    """
    cleared = 0
    objects = _striker_cache_targets(targets)
    try:
        for obj in objects:
            key = id(obj)
            try:
                d = getattr(obj, '__dict__', None)
                if d is not None and 'hero_skin_proto' in d:
                    del d['hero_skin_proto']
                    cleared += 1
            except Exception:
                pass
            _striker_owner_sig.pop(key, None)
            _striker_intro_done.pop(key, None)
            _striker_intro_active.pop(key, None)
        if reason in ('selection', 'equip', 'default', 'hero-change',
                      'operator', 'teardown'):
            _v8_paint_once_key[0] = None
        _striker_lifecycle_log(
            'cache:' + reason,
            'cache invalidate reason=%s targets=%d native_rows=%d'
            % (reason, len(objects), cleared))
    except Exception:
        pass
    return cleared

def _striker_rearm_after_emote(reason='emote-end'):
    """Native completion, not a timer, releases the emote paint window."""
    try:
        if not _striker_emote_until[0]:
            return False
        _striker_emote_until[0] = 0.0
        _v8_emote_rearm[0] = True
        _v8_paint_once_key[0] = None
        _striker_refresh_tries[0] = 0
        _striker_refresh_ok[0] = False
        _striker_invalidate_skin_caches(reason)
        _striker_lifecycle_log('rearm:' + reason,
                               'native completion -> idle repaint (%s)'
                               % reason)
        return True
    except Exception:
        return False

def _striker_native_idle_observed(obj):
    """Record native _SwitchSkinIntroEndToIdle; never synthesize the cue."""
    try:
        generation = (_hero_apply_sig[0], _v8_paint_hero[0])
        marked = 0
        weapon_requests = 0
        for target in (obj, getattr(obj, 'owner', None),
                       getattr(obj, 'model_owner', None),
                       getattr(obj, '_skin_start_anim_npc', None),
                       getattr(obj, 'main_npc', None)):
            if target is None:
                continue
            key = id(target)
            if (_striker_intro_active.get(key) == generation
                    or _striker_owner_sig.get(key) == generation):
                _striker_intro_done[key] = generation
                _striker_intro_active.pop(key, None)
                marked += 1
                if _striker_refresh_native_weapon(target, completed=True):
                    weapon_requests += 1
        if marked:
            _striker_lifecycle_log(
                'native-idle:%x' % id(obj),
                'native intro completion -> idle targets=%d '
                'weapon_refresh=%d' % (marked, weapon_requests))
    except Exception:
        pass

def _v106_install_lifecycle():
    """Late, idempotent native intro/emote completion observers."""
    found = []
    specs = (
        ('gclient.gamesystem.models.hall_model_component',
         'HallModelComponent',
         (('OnPlayEmoteEnd', 'emote'),
          ('ClearPoseOnEmoteEnd', 'emote'),
          ('OnHallShowModelLoaded', 'model-load'),
          ('ClearHeroSkinPose', 'intro-cancel'))),
        ('gclient.gamesystem.entities.hall_doll', 'Doll',
         (('ClearPoseOnEmoteEnd', 'emote'),
          ('SetHeroSkinAnimIdle', 'intro'))),
        ('gclient.gamesystem.models.hall_hero_skin_model_component',
         'HeroSkinModelComponent',
         (('_SwitchSkinIntroEndToIdle', 'intro'),
          ('CancelHeroSkinAnim', 'intro-cancel'))),
        ('gclient.framework.entities.hall_space', 'HallModelManager',
         (('_OnSkinStartAnimDisplayEnd', 'intro'),)),
    )
    for mod_name, cls_name, methods in specs:
        try:
            mod = sys.modules.get(mod_name)
            cls = getattr(mod, cls_name, None) if mod is not None else None
            if not isinstance(cls, type):
                continue
            for meth, kind in methods:
                prev = cls.__dict__.get(meth)
                if (not callable(prev)
                        or getattr(prev, '_treacky_v106', False)):
                    continue

                def _make(_prev, _kind, _label):
                    def wrapper(self, *args, **kwargs):
                        result = _prev(self, *args, **kwargs)
                        try:
                            if _kind == 'intro':
                                _striker_native_idle_observed(self)
                            elif _kind == 'model-load':
                                _striker_after_native_model_load(self)
                            elif _kind == 'intro-cancel':
                                _striker_native_intro_cancelled(self)
                            else:
                                _striker_rearm_after_emote(
                                    'native:' + _label)
                        except Exception:
                            pass
                        return result
                    wrapper._treacky_v106 = True
                    wrapper._treacky_wrap = True
                    wrapper._treacky_orig = _prev
                    return wrapper

                setattr(cls, meth, _make(prev, kind,
                                         '%s.%s' % (cls_name, meth)))
                found.append('%s.%s' % (cls_name, meth))
        except Exception:
            continue
    return found

def _v814_on_hero_change(hid, source):
    """v8.14: ONE handler for a lobby striker swap, fed by BOTH verbs:
    PlayerAvatar._on_set_hero_id (the one the striker-select UI
    actually uses - the v8.13 ArmHeroSkin hook never fired on swaps)
    and ArmHeroSkin. Resets the paint, clears the intro re-arm (the
    new hero plays its entrance once), prunes the OLD hero's stale
    models so the refresh stops re-showing them, and nudges a
    refresh."""
    try:
        if not hid or hid == _v8_paint_hero[0]:
            return
        _plog('[V814] hero swap %s -> %s (%s)'
              % (_v8_paint_hero[0], hid, source))
        _v8_paint_hero[0] = hid
        _v8_paint_once_key[0] = None
        _v8_emote_rearm[0] = False
        _v8_skip_intro[0] = False
        _striker_invalidate_skin_caches('hero-change')
        _v8_swap_gate_until[0] = time.time() + 30.0
        try:
            _striker_owner_last.clear()
        except Exception:
            pass
        # stale models of the OLD hero: stop their skin anim via the
        # game's own clear and drop them from the registry.
        _pruned = 0
        try:
            for w in list(_striker_hall_models):
                hsm = None
                try:
                    hsm = w() if callable(w) else w
                except Exception:
                    hsm = None
                if hsm is None:
                    continue
                _h = None
                try:
                    _h = hsm.GetHeroId()
                except Exception:
                    _h = None
                if not _h:
                    _h = _hero_id_deep(hsm)
                if _h and _h != hid:
                    try:
                        hsm.ClearHeroSkinInfo()
                    except Exception:
                        pass
                    try:
                        _striker_hall_models.remove(w)
                    except Exception:
                        pass
                    _pruned += 1
        except Exception:
            pass
        if _pruned:
            _plog('[V814] pruned %d stale model(s) of the old hero'
                  % (_pruned,))
            # the prune's ClearHeroSkinInfo calls re-arm the intro
            # skip (the Clear wrap) - undo that: the NEW hero must
            # play its entrance animation once.
            try:
                _v8_emote_rearm[0] = False
                _v8_paint_once_key[0] = None
            except Exception:
                pass
        try:
            _lref = globals().get('_striker_lobby_refresh')
            if callable(_lref):
                _lref('hero-swap')
        except Exception:
            pass
    except Exception:
        pass
_v8_dispatch_pending = [False]  # v8.06: one deferred dispatch max
                             # (v8.18: the game-load dispatch itself is
                             # retired - the game's own Load already
                             # shows the forced pick; the flag stays
                             # for any future deferred channel)

def _striker_lobby_refresh(source='pick'):
    """v7.30R21: "show in lobby". The R20 version called
    ShowHeroSkinModel on the HallShowModel itself and the device proved
    that method does not exist there (showed=0 with live models found).
    Now every channel is tried - HSM, owner doll, gc dolls - and the
    path that worked is logged. Every attempt is logged."""
    if _hero_in_match():
        return 0
    if not sync_attrs.get('bStrikerLobby', True):
        return 0
    if not sync_attrs.get('bHeroSkinHack', False):
        return 0

    # v8.04: the R23 force mode is retired (v8.03) but the lobby paint
    # lives on as a ONE-SHOT per (skin pick, emote pick, scene entry).
    # Paint once -> the skin shows with its entrance animation once,
    # the game reloads once and re-asks GetEmoteProto (the emote
    # applies once) -> then everything stands down. No loop, no crash
    # (the v8.02 log looped because the R23 retry pass re-painted
    # forever; the v8.03 log showed nothing because the paint was
    # retired with the toggle).
    if _v8_paint_once_active[0]:
        # v8.04: a once-paint is already in flight - stand down and
        # let it finish. (Sending the concurrent caller to the body
        # here would double-paint - the exact pile-up v8.02 died of.)
        return 0
    if not sync_attrs.get('bStrikerRepaint', False):
        # v8.06: never paint over a playing emote (the v8.05 log:
        # picking an emote re-armed the paint, the instant dispatch
        # fired and killed the emote model). The key is NOT consumed;
        # the apply loop retries once the window closes.
        try:
            if time.time() < _striker_emote_until[0]:
                return 0
        except Exception:
            pass
        return _v8_paint_once(source)
    return _striker_lobby_refresh_body(source)

def _v8_paint_once(source='pick'):
    """v8.04: ONE paint pass per (skin pick, emote pick, scene entry).
    Retries (via the apply loop, every 3s while a hall is live) until
    the first successful pass, then the key is marked done - nothing
    paints again until the skin pick, the emote pick or the scene
    changes."""
    try:
        sig = _hero_apply_sig[0]
        if not sig:
            return 0
        try:
            emt = _get_forced_emote()
        except Exception:
            emt = None
        key = (sig, _scene_at[0], _v8_paint_hero[0])
        if _v8_paint_once_key[0] == key:
            return 0
        if _v8_paint_once_active[0]:
            return 0     # single flight: one pass in flight is enough
        # v8.06: the entrance animation plays only on a FRESH pick -
        # scene re-entries and post-emote re-paints skip it (the user
        # asked for exactly this: "everytime I comeback from gameplay
        # it does animation").
        identity = (sig, _v8_paint_hero[0])
        if identity != _v8_last_paint_identity[0]:
            _v8_emote_rearm[0] = False   # new selection OR hero = fresh
        fresh = (identity != _v8_last_paint_identity[0]
                 and not _v8_emote_rearm[0])
        _v8_paint_once_active[0] = True
        _v8_skip_intro[0] = not fresh
        _v820_t0 = time.time()
        try:
            n = _striker_lobby_refresh_body(source)
        finally:
            _v8_paint_once_active[0] = False
            _v8_skip_intro[0] = False
            # v8.20: swap-latency telemetry - the user reports the
            # lobby striker swap "taking forever"; this names the
            # actual cost of each paint pass.
            try:
                _dt = time.time() - _v820_t0
                if _dt > 1.0:
                    _plog('[V820] paint pass took %.2fs (n=%d) - '
                          'slow' % (_dt, n))
            except Exception:
                pass
        if n:
            _v8_paint_once_key[0] = key
            _v8_last_paint_sig[0] = sig
            _v8_last_paint_identity[0] = identity
            _v8_emote_rearm[0] = False
            _striker_emote_until[0] = 0.0
            _plog('[V8] lobby paint once (sig=%r emote=%r%s) n=%d'
                  % (sig, emt, '' if fresh else ' intro=skip', n))
        return n
    except Exception:
        return 0

def _striker_lobby_refresh_body(source):
    """The hall-object walk + paint pass (R23 body; one-shot body)."""
    gf = globals().get('_get_forced_skin_proto')
    if not callable(gf):
        return 0
    models = _striker_live_hall_models()
    n = 0
    paths = []
    owner_map = {}
    for hsm in models:
        try:
            owner = getattr(hsm, 'owner', None)
            if owner is not None:
                try:
                    _striker_doll_note(owner)
                except Exception:
                    pass
            hid = None
            if owner is not None and hasattr(owner, 'GetHeroId'):
                hid = owner.GetHeroId()
            if not hid:
                hid = _hero_id_deep(hsm)
            if not hid and _v8_paint_hero[0] and len(models) <= 2:
                # v8.33: the BOOT lobby model has no hero hint yet -
                # the game's first HallShowModel.Load fired before our
                # wrap existed (that is why the lobby only painted
                # after a match). With a small hall population the
                # unlabelled model IS the current striker.
                hid = _v8_paint_hero[0]
            if hid and owner is not None:
                # v7.30R23: dolls without their own GetHeroId can still
                # be matched to a hero through the model that owns them.
                owner_map[id(owner)] = hid
            # v10.8: apply the same swap gate to the model path that the
            # doll path below already had.  A gc sweep can rediscover the
            # old operator just after the prune; repainting it here fights
            # the native ArmHeroSkin switch and leaves the old body/intro
            # lifecycle on screen.
            try:
                if (time.time() < _v8_swap_gate_until[0]
                        and hid and _v8_paint_hero[0]
                        and hid != _v8_paint_hero[0]):
                    continue
            except Exception:
                pass
            proto = gf(hid) if hid else None
            if proto:
                how = _striker_show_proto(hsm, proto, sticky=True)
                if how:
                    n += 1
                    paths.append(how)
        except Exception:
            pass
    # v7.30R22: the doll pass ALWAYS runs now. R21 stopped after the
    # first owner-path success - and that success was usually a
    # previewer/card model, so the HOME lobby doll never got painted.
    # Never-painted dolls go FIRST (the lobby doll is one we have not
    # painted yet), and at most 3 paints per pass - each paint is a
    # real model show, and paint bursts were the R21 lag lesson. The
    # rest rotate in on later passes.
    _gc_dolls_n = 0
    try:
        # v8.07: the v8.06 device log segfaulted HERE, on the apply
        # loop's daemon thread - the gc walk hit Doll objects while the
        # MAIN thread was destroying them (hall re-entry). A gc walk on
        # the main thread is safe (same thread as the teardown); on a
        # background thread it must wait until the scene has settled -
        # the retry passes (3 s) pick it up once it has.
        try:
            _scene_age_ok = True
            if threading.current_thread() is not threading.main_thread():
                _scene_age_ok = (time.time() - _scene_at[0]) >= 2.0
        except Exception:
            _scene_age_ok = True
        dolls = _striker_live_dolls() if _scene_age_ok else []
        _gc_dolls_n = len(dolls)
        _fresh = [d for d in dolls if id(d) not in _striker_owner_last]
        _stale = [d for d in dolls if id(d) in _striker_owner_last]
        _dp = _nhid = _nproto = _nshow = 0
        for doll in _fresh + _stale:
            hid = None
            try:
                hid = doll.GetHeroId()
            except Exception:
                hid = None
            if not hid:
                hid = _hero_id_deep(doll)
            if not hid:
                # v7.30R23: hero via the model that owns this doll
                hid = owner_map.get(id(doll))
            if not hid and _v8_paint_hero[0] and len(dolls) <= 2:
                # v8.33: boot-lobby fallback - see the model loop.
                hid = _v8_paint_hero[0]
            if not hid:
                _nhid += 1
            # v8.14: right after a swap, only the NEW hero's doll
            # is painted - the old striker's doll was still live and
            # got re-shown with its own skin = the "mixed strikers"
            # animation bug. After the window, preview dolls of other
            # heroes paint again as before.
            try:
                if (time.time() < _v8_swap_gate_until[0]
                        and hid and _v8_paint_hero[0]
                        and hid != _v8_paint_hero[0]):
                    continue
            except Exception:
                pass
            proto = gf(hid) if hid else None
            if hid and not proto:
                _nproto += 1
            if proto and _striker_show_on_doll(doll, proto, sticky=True):
                n += 1
                paths.append('doll-gc')
                _dp += 1
                if _dp >= 3:
                    break
            elif proto:
                _nshow += 1
        # v8.34: when the doll pass painted NOTHING, say why - the
        # v8.33 log ended five retries at showed=0 with no clue.
        if _dp == 0 and dolls:
            try:
                _plog('[V834] doll pass painted=0: no-hid=%d '
                      'no-proto=%d show-false=%d (dolls=%d)'
                      % (_nhid, _nproto, _nshow, len(dolls)))
            except Exception:
                pass
    except Exception:
        pass
    try:
        _plog('[HERO-SCENE] lobby refresh source=%s live=%d showed=%d '
              'paths=%r registry=%d dolls=%d'
              % (source, len(models), n, paths[:4],
                 len(_striker_hall_models), _gc_dolls_n))
    except Exception:
        pass
    # v8.20: the PROFILE page's model controller paints with the
    # same ShowHeroSkinModel channel - it just was never in the
    # walk. Bounded, sticky, throttled inside _striker_show_on_doll.
    try:
        _pp = _v820_profile_paint()
        if _pp:
            n += _pp
            paths.append('profile')
    except Exception:
        pass
    return n

# EMOTES  --  port 50005, `E|idx|item_id|name` + `END`
# v6.1: EXECUTIONS ARE GONE. No catalog, no hooks, no protocol field, no
# menu row, no `iExecSel`. Nothing in this build knows what an execution is.
#
# Everything below is built on the class/method map in the BS_skin reference
# dump (dump_analysis.txt), not on guessed names:
#   gclient.gamesystem.entities.hall_doll .... Doll / DollLike /
#        CalculationDoll / BigHeadCalculationDoll
#        -> ShowEmoteModel(item_proto, emote_loop=..) , ClearEmoteModel() ,
#           PlayEmoteAnim(interrupt=True)
#   gclient.gamesystem.models.hall_show_model . HallShowModel
#        -> GetEmoteProto() , SetEmoteAnimInfo(item_id, graph_file, emote_id,
#           loop=True, ..) , ClearEmoteInfo(smooth=False) ,
#           CancelEmoteAnim(smooth=False) , CueShowEmoteModel()
#   gclient.gamesystem.models.hall_model_component . HallModelComponent
#        -> ShowEmoteModel(item_proto, emote_loop=True, ..)
#   gclient.gameplay.logic_base.entities.combat_avatar . CombatAvatar /
#        PlayerCombatAvatar -> EnterEmoteState(item_id, follow_avatar='',
#        is_hall_emote=False) , EnterHallEmoteState(item_id, follow_avatar='')
#
# WHY v6.0 STILL PLAYED THE SAME EMOTE
# The old layer only rewrote values the game reads *while it is starting* an
# emote. Once the doll is looping emote A, changing iEmoteSel changes nothing:
# nobody calls ShowEmoteModel again, so the same clip keeps playing. Swapping
# GetEmoteProto/SetEmoteAnimInfo silently did nothing because the trigger had
# already happened. v6.1 therefore does what the game does when the player
# picks a different emote: tear the current emote down on the LIVE objects and
# start the forced one again. The live objects are found by a gc scan, because
# the recorder only ever sees objects that call a wrapped method *after* the
# payload was injected - the hall doll is normally built before that, which is
# why the v6.0 log said targets=0 forever.

EMOTE = {}          # item_id -> the game's own proto (what the model wants)
EMOTE_PLAIN = {}    # item_id -> plain dict copy (menu/name lookups only)
EMOTE_INFO = {}

_EMOTE_SUBTYPES = (8, 604)

_EMOTE_CLASS_NAMES = (
    ('gclient.gamesystem.entities.hall_doll', 'Doll'),
    ('gclient.gamesystem.entities.hall_doll', 'DollLike'),
    ('gclient.gamesystem.entities.hall_doll', 'CalculationDoll'),
    ('gclient.gamesystem.entities.hall_doll', 'BigHeadCalculationDoll'),
    ('gclient.gamesystem.models.hall_model_component', 'HallModelComponent'),
    ('gclient.gamesystem.models.hall_show_model', 'HallShowModel'),
    ('gclient.gamesystem.models.hall_show_model', 'BigHeadCalculationShowModel'),
    ('gclient.gameplay.logic_base.entities.combat_avatar', 'CombatAvatar'),
    ('gclient.gameplay.logic_base.entities.combat_avatar', 'PlayerCombatAvatar'),
)

_emote_classes_cache = []
_emote_live_cache = {'at': 0.0, 'objs': []}
_emote_replay_seen = [-1]
_emote_replay_stats = {'targets': 0, 'done': [], 'errors': [], 'misses': 0}

def _ea_import(module_name):
    """importlib-free resolver, same shape as the rest of the payload."""
    mod = sys.modules.get(module_name)
    if mod is not None:
        return mod
    try:
        return __import__(module_name, globals(), locals(), ['__name__'], 0)
    except Exception:
        return None

def _emote_classes():
    out = []
    for mod_name, cls_name in _EMOTE_CLASS_NAMES:
        mod = _ea_import(mod_name)
        cls = getattr(mod, cls_name, None) if mod is not None else None
        if isinstance(cls, type) and cls not in out:
            out.append(cls)
    if out:
        _emote_classes_cache[:] = out
    return list(_emote_classes_cache)

def _emote_is_emote_name(item_proto):
    # v8.16: the user asked for the picker to keep ONLY real
    # emotes. The v8.15 device log had WEAPON SKINS in the wheel
    # (idx 216 = 'M1887 - Phantom Dance (Limited Time)' matched
    # the old 'dance' substring rule). The game names every real
    # emote item 'Emote - ...' - strict prefix, nothing else.
    name = _hero_proto_get(item_proto, 'name')
    if name is None:
        name = _hero_proto_get(item_proto, 'short_desc')
    try:
        nm = str(name or '').strip()
    except Exception:
        return False
    return nm.startswith('Emote - ')

def _ea_build_catalog():
    try:
        import gclient.data.lobby_item_data as lid
    except Exception as e:
        _plog("[EMOTE] import failed: %r" % (e,))
        return False
    EMOTE.clear(); EMOTE_INFO.clear(); EMOTE_PLAIN.clear()
    sample = []
    try:
        for item_id, item_proto in lid.data.items():
            if not _emote_is_emote_name(item_proto):
                continue
            name = (_hero_proto_get(item_proto, 'name') or
                    _hero_proto_get(item_proto, 'short_desc') or str(item_id))
            name = str(name)
            # v6.2: hand the GAME's own proto back to the model, not a copy.
            # dict(item_proto) lost the taggeddict behaviour and any lazily
            # resolved fields, which is why a few emotes (Emote - Throne and
            # friends, the ones with attach models) refused to play while the
            # plain dances worked.
            EMOTE[item_id] = item_proto
            try:
                EMOTE_PLAIN[item_id] = dict(item_proto)
            except Exception:
                EMOTE_PLAIN[item_id] = item_proto
            EMOTE_INFO[item_id] = name
            if len(sample) < 4:
                sample.append((item_id, name, _hero_proto_keys(item_proto, 8)))
    except Exception as e:
        _plog("[EMOTE] catalog error: %r" % (e,))
    _plog("[EMOTE] catalog emotes=%d lines=%d bytes=%d"
          % (len(EMOTE), len(EMOTE_INFO) + 2, len(_ea_lines())))
    return bool(EMOTE)

def _ea_lines():
    lines = ["BEGIN"]
    for idx, (item_id, name) in enumerate(EMOTE_INFO.items(), start=1):
        nm = str(name).replace("|", "/").replace("\n", " ").strip()
        lines.append("E|%d|%d|%s" % (idx, item_id, nm))
    lines.append("END")
    return "\n".join(lines) + "\n"

_ea_last_sig = [None]

def _ea_send():
    try:
        if not EMOTE_INFO:
            return
        # v7.30: the emote catalog is ~1.5 MB of UDP per send and went
        # out on every 5 s loop pass, match included. On change only,
        # never mid-match.
        if _hero_scene_stable() == 'match':
            return
        payload = _ea_lines()
        h = hash(payload)
        if h == _ea_last_sig[0]:
            return
        _ea_last_sig[0] = h
        _write_udp_chunked(_write_udp_emote, payload)
    except Exception as e:
        _plog("[EMOTE] send error=%r" % (e,))

def _ea_gate():
    """v8.29: REMOVED by user request - the Emotes tab and its force are
    gone (Zelewin's IHallItems ownership unlock replaces the whole
    idea). Hard-off: every emote-force path is a passthrough now, even
    if a stale bEmoteHack value arrives from an old config."""
    return False

def _emote_ids():
    return list(EMOTE_INFO.keys())

def _get_forced_emote():
    idx = _safe_int(sync_attrs.get('iEmoteSel', 0), 0)
    ids = _emote_ids()
    if ids and 0 < idx <= len(ids):
        return ids[idx - 1]
    return None

def _get_forced_emote_proto():
    item_id = _get_forced_emote()
    if item_id is None:
        return None
    proto = EMOTE.get(item_id)
    if proto is None:
        try:
            import gclient.data.lobby_item_data as lid
            proto = lid.data.get(item_id)
        except Exception:
            proto = None
    return proto

def _get_forced_emote_name():
    item_id = _get_forced_emote()
    if item_id is None:
        return None
    return EMOTE_INFO.get(item_id)

# ---- live objects -----------------------------------------------------------
_EMOTE_TARGET_METHODS = ('EnterHallEmoteState', 'EnterEmoteState',
                          'ShowEmoteModel', 'GetEmoteProto',
                          'SetEmoteAnimInfo', 'PlayEmoteAnim')
_emote_type_verdict = {}

_emote_live_refs = []
_emote_scan_at = [0.0]
_emote_scan_state = {'it': None, 'objs': [], 'seen': set(), 'at': 0.0,
                     'done_ok': False, 'ever_done': False}

def _emote_watch(obj):
    try:
        for ref in _emote_live_refs:
            if ref() is obj:
                return
        _emote_live_refs.append(weakref.ref(obj))
        if len(_emote_live_refs) > 128:
            del _emote_live_refs[:64]
    except Exception:
        pass

def _emote_live_objects(force=False):
    """Every live object that can play an emote.

    v6.2 walked the whole heap with gc.get_objects() to find them, and the
    device log shows what that costs:
        [STALL] game thread blocked 0.96s
    On a phone that is the app being killed. The list is built for free now:
    the emote hooks and the hero_skin_proto descriptor record every object the
    GAME touches. A heap scan is only a last resort, at most once every 20 s.
    """
    out = []
    for ref in list(_emote_live_refs):
        try:
            obj = ref()
        except Exception:
            obj = None
        if obj is None:
            _emote_live_refs.remove(ref)
        else:
            out.append(obj)
    if out:
        return out
    now = time.time()
    # v6.5: `force=True` used to run a FULL gc.get_objects() walk right here,
    # on the game thread, at the exact moment the menu applied an emote. The
    # 6.4 log dies on the line before the replay report - inside this walk.
    # A heap scan now never blocks: it runs in slices from _emote_scan_step(),
    # a few thousand objects per frame, and the answer is cached for 60 s.
    if _emote_live_cache['objs'] and now - _emote_live_cache['at'] < 60.0:
        return list(_emote_live_cache['objs'])
    _emote_scan_step(2500, force=True)
    return list(_emote_live_cache['objs'])

def _emote_scan_step(budget=2500, force=False):
    """Continue the heap scan for at most `budget` objects. Never blocks.

    Returns True while a scan is still in progress.
    """
    st = _emote_scan_state
    try:
        import gc as _gc
    except Exception:
        return False
    try:
        # v7.30R11: the scan exists to find replay targets for a SELECTED
        # emote. With the emote hack off or nothing selected it can only
        # burn game-thread slices for matches=0 - which is exactly what
        # happened on device: a 161 s scan ran straight through a training
        # ground entry, the game thread stalled 36 s behind it and the
        # client crashed. It also must DIE the moment a match starts.
        _perf_ea_gate = globals().get('_ea_gate')
        if not callable(_perf_ea_gate) or not _perf_ea_gate() \
                or _safe_int(sync_attrs.get('iEmoteSel', 0), 0) <= 0:
            if st['it'] is not None:
                st['it'] = None
                _plog('[EMOTE] heap scan aborted (no emote selected - '
                      'nothing to find)')
            return False
        if _hero_in_match():
            if st['it'] is not None:
                st['it'] = None
                _plog('[EMOTE] heap scan aborted (match started)')
            return False
    except Exception:
        pass
    if st['it'] is None:
        # v7.4: a completed scan is ENOUGH. The old 5-minute backoff re-walked
        # the whole heap over and over (15-60 s per cycle, forever) whenever it
        # ended with 0 matches - the device sat "scanning" constantly. Now the
        # scan runs once per session; only an explicit replay request may start
        # another, at most every 10 minutes.
        if _emote_live_refs and not force:
            return False
        if st['ever_done']:
            if not force or time.time() - st['at'] < 600.0:
                return False
        elif time.time() - st['at'] < 300.0 and st['done_ok']:
            return False
        st['it'] = iter(_gc.get_objects())
        st['objs'] = []
        st['seen'] = set()
        st['at'] = time.time()
        _plog('[EMOTE] heap scan started (sliced, %d objs/frame)' % (budget,))
    taken = 0
    try:
        for _ in range(budget):
            obj = next(st['it'])
            t = type(obj)
            verdict = _emote_type_verdict.get(t)
            if verdict is None:
                verdict = False
                for meth in _EMOTE_TARGET_METHODS:
                    if callable(getattr(t, meth, None)):
                        verdict = True
                        break
                _emote_type_verdict[t] = verdict
            if verdict and id(obj) not in st['seen']:
                st['seen'].add(id(obj))
                st['objs'].append(obj)
                taken += 1
    except StopIteration:
        st['it'] = None
        st['done_ok'] = True
        st['ever_done'] = True
        for obj in st['objs']:
            _emote_watch(obj)
        if st['objs']:
            _emote_live_cache['objs'] = st['objs'][:64]
            _emote_live_cache['at'] = time.time()
        _plog('[EMOTE] heap scan done in %.2fs matches=%d'
              % (time.time() - st['at'], len(st['objs'])))
        return False
    except Exception as e:
        st['it'] = None
        _plog('[EMOTE] heap scan error=%r' % (e,))
        return False
    return True

def _emote_scan_legacy(now):
    objs = []
    seen = set()

    def _take(o):
        if id(o) in seen:
            return
        seen.add(id(o))
        objs.append(o)

    for obj in _hero_live_objects():
        _take(obj)
    try:
        import gc as _gc
        for obj in _gc.get_objects():
            t = type(obj)
            verdict = _emote_type_verdict.get(t)
            if verdict is None:
                verdict = False
                for meth in _EMOTE_TARGET_METHODS:
                    if callable(getattr(t, meth, None)):
                        verdict = True
                        break
                _emote_type_verdict[t] = verdict
            if verdict:
                _take(obj)
    except Exception as e:
        _plog('[EMOTE] gc scan error=%r' % (e,))
    for obj in objs:
        _emote_watch(obj)
    if objs:
        _emote_live_cache['objs'] = objs[:64]
        _emote_live_cache['at'] = now
    return list(_emote_live_cache['objs'])

def _emote_call(obj, name, args=(), kwargs=None):
    fn = getattr(obj, name, None)
    if not callable(fn):
        return False
    try:
        fn(*args, **(kwargs or {}))
        return True
    except Exception:
        return False

# ---- hooks ------------------------------------------------------------------
# Emote-only. Each entry: (module, class, attr, mode)
_EA_SPECS = (
    ('gclient.gamesystem.models.hall_show_model', 'HallShowModel',
     'GetEmoteProto',            'proto'),
    ('gclient.gamesystem.models.hall_show_model', 'BigHeadCalculationShowModel',
     'GetEmoteProto',            'proto'),
    ('gclient.gamesystem.models.hall_show_model', 'HallShowModel',
     'SetEmoteAnimInfo',         'anim'),
    ('gclient.gamesystem.models.hall_show_model', 'BigHeadCalculationShowModel',
     'SetEmoteAnimInfo',         'anim'),
    ('gclient.gamesystem.entities.hall_doll', 'Doll',
     'ShowEmoteModel',           'swap'),
    ('gclient.gamesystem.entities.hall_doll', 'DollLike',
     'ShowEmoteModel',           'swap'),
    ('gclient.gamesystem.entities.hall_doll', 'CalculationDoll',
     'ShowEmoteModel',           'swap'),
    ('gclient.gamesystem.entities.hall_doll', 'BigHeadCalculationDoll',
     'ShowEmoteModel',           'swap'),
    ('gclient.gamesystem.models.hall_model_component', 'HallModelComponent',
     'ShowEmoteModel',           'swap'),
    ('gclient.gamesystem.entities.hall_doll', 'Doll',
     'PlayEmoteAnim',            'watch'),
    ('gclient.gamesystem.entities.hall_doll', 'CalculationDoll',
     'PlayEmoteAnim',            'watch'),
    ('gclient.gamesystem.models.hall_show_model', 'HallShowModel',
     'PlayEmoteAnim',            'watch'),
    ('gclient.gameplay.logic_base.entities.combat_avatar', 'CombatAvatar',
     'EnterEmoteState',          'entry'),
    ('gclient.gameplay.logic_base.entities.combat_avatar', 'PlayerCombatAvatar',
     'EnterEmoteState',          'entry'),
    ('gclient.gameplay.logic_base.entities.combat_avatar', 'CombatAvatar',
     'EnterHallEmoteState',      'entry'),
    ('gclient.gameplay.logic_base.entities.combat_avatar', 'PlayerCombatAvatar',
     'EnterHallEmoteState',      'entry'),
    ('gclient.gameplay.logic_base.entities.combat_avatar', 'CombatAvatar',
     'CheckCanUseEmote',         'allow'),
    ('gclient.gameplay.logic_base.entities.combat_avatar', 'PlayerCombatAvatar',
     'CheckCanUseEmote',         'allow'),
)

_EMOTE_HOOKED = []

_ea_once_key = [None]

def _ea_arg_id(args, kwargs):
    """v8.07: the emote item id the game passed (first int arg, or the
    id of a proto arg)."""
    try:
        for a in list(args) + list(kwargs.values()):
            if isinstance(a, int) and not isinstance(a, bool):
                return a
            if hasattr(a, 'get'):
                rid = _proto_get(a, 'id', None)
                if isinstance(rid, int):
                    return rid
    except Exception:
        pass
    return None

def _ea_seen(label, aid):
    """v8.07: one note per (wrapper, emote id) - the next device log
    must show what the game ACTUALLY passes when an emote is pressed
    in a match."""
    try:
        _herofx_note('ea-seen:%s:%s' % (label, aid),
                     '[EMOTE] seen %s id=%s' % (label, aid))
    except Exception:
        pass

def _ea_once_ok(label):
    """v8.03: the hall emote applies ONCE per (emote pick, scene
    entry). The v8.02 device log: every model rebuild asked
    GetEmoteProto again, we re-applied our emote each time, the lobby
    doll replayed its animation on every reload - the third replay
    segfaulted the engine. One ask forces; the rest answer honest
    until the pick changes or the scene is re-entered. The scene
    generation is _scene_at - the shared scene-change timestamp the
    background loops keep fresh, so a hall -> match -> hall round trip
    re-arms even though nobody asks GetEmoteProto while in the match.
    Any error here falls through to the wrapper's handler = honest."""
    _hero_scene_stable()
    key = (_get_forced_emote(), _scene_at[0], label)
    if _ea_once_key[0] == key:
        return False
    _ea_once_key[0] = key
    return True

def _emote_wrap(mode, original, label):
    def wrapper(self, *args, **kwargs):
        try:
            _game_mark_thread()
            _game_pump()
        except Exception:
            pass
        try:
            _emote_watch(self)
        except Exception:
            pass
        try:
            if _ea_gate():
                if mode == 'proto':
                    # v8.09: the auto-apply is REMOVED. The v8.03
                    # one-shot answered our emote proto on every model
                    # rebuild - which is exactly the "it auto plays
                    # emote when I get back to the lobby" report (the
                    # game asks GetEmoteProto at every hall re-entry).
                    # Emotes now show when the USER plays them (the
                    # swap/anim/entry rewrites + the menu replay).
                    pass
                elif mode == 'swap':
                    # v8.09: hall = rewrite (the v8.03-07 behavior -
                    # dolls have no local identity and the lobby wheel
                    # emote is forced through these writes); match =
                    # LOCAL avatar only (enemies keep their emotes).
                    if not _hero_in_match() or _striker_is_local(self):
                        forced = _get_forced_emote_proto()
                        if forced is not None:
                            if args:
                                args = (forced,) + tuple(args[1:])
                            else:
                                kwargs['item_proto'] = forced
                            _emote_note(label)
                    else:
                        _ea_seen(label, _ea_arg_id(args, kwargs))
                elif mode == 'entry':
                    if not _hero_in_match() or _striker_is_local(self):
                        forced = _get_forced_emote()
                        if forced is not None:
                            # v8.15: never inject an emote whose model
                            # info the game cannot build (the v8.14
                            # Throne crash - see the helper).
                            if _v815_emote_info_ok(self, forced):
                                if args:
                                    args = (forced,) + tuple(args[1:])
                                else:
                                    kwargs['item_id'] = forced
                                _emote_note(label)
                            else:
                                _plog('[V815] entry force skipped (no '
                                      'model info): %s' % (forced,))
                    else:
                        _ea_seen(label, _ea_arg_id(args, kwargs))
                elif mode == 'anim':
                    # A hero-skin item id on SetEmoteAnimInfo is the native
                    # skin-animation channel, not an emote.  Always preserve
                    # the native call and its result; intro freshness is
                    # decided by ShowHeroSkinModel(is_idle=...), never by
                    # dropping this animation setup.
                    try:
                        _aid = _ea_arg_id(args, kwargs)
                        if (_aid is not None and 3000000000 <= _aid
                                < 4000000000):
                            return original(self, *args, **kwargs)
                    except Exception:
                        pass
                    if not _hero_in_match() or _striker_is_local(self):
                        forced = _get_forced_emote()
                        if forced is not None and args:
                            args = (forced,) + tuple(args[1:])
                            _emote_note(label)
                    else:
                        _ea_seen(label, _ea_arg_id(args, kwargs))
                elif mode == 'allow':
                    if _hero_in_match():
                        # v8.07: in a match, bypass the permission
                        # check ONLY for our own forced emote. The
                        # v8.03- unconditional True may have been
                        # breaking the OWNED wheel emotes in gameplay
                        # ('emotes don't work in gameplay').
                        _forced_ea = _get_forced_emote()
                        if (_forced_ea is not None
                                and _ea_arg_id(args, kwargs)
                                == _forced_ea):
                            _emote_note(label)
                            _ea_seen(label, _forced_ea)
                            return True
                    else:
                        # the emote we are forcing is not owned, so
                        # the game's own permission check would refuse
                        # it
                        _emote_note(label)
                        return True
        except Exception:
            pass
        # v8.08: the game's own GetEmoteProto raises on dolls without
        # emote_item_id armed (v8.07 dump: HallDollShowModel). Fill the
        # missing attr with 0 (= no emote) and retry - the honest
        # answer for a doll with no emote, instead of a traceback.
        if mode == 'proto':
            try:
                return original(self, *args, **kwargs)
            except AttributeError as _ae:
                if 'emote_item_id' in str(_ae):
                    try:
                        self.emote_item_id = 0
                    except Exception:
                        pass
                    return original(self, *args, **kwargs)
                raise
        if mode == 'entry':
            # v8.15: EnterEmoteState with an emote whose model-info
            # row is missing (v8.14 device: Emote - Throne 9970000013,
            # two dead processes at cimp_emote.py:550) unpacks a None
            # the game itself produced. The pre-check above skips the
            # force for those; this catch keeps the process alive if
            # a guard misses (the UI caller ignores the return).
            try:
                return original(self, *args, **kwargs)
            except TypeError as _te:
                if 'cannot unpack' in str(_te):
                    _plog('[V815] %s unpack guarded: %r'
                          % (label, _te))
                    return None
                raise
        return original(self, *args, **kwargs)
    wrapper._treacky_emote = True
    wrapper._treacky_orig = original
    return wrapper

_v815_emote_info_cache = {}

def _v816_space_instance():
    """v8.16: the live Space instance for the _space heals."""
    try:
        _spc = sys.modules.get(
            'gclient.framework.entities.space')
        _Space = getattr(_spc, 'Space', None) if _spc else None
        if _Space is not None:
            inst = getattr(_Space, '_instance', None)
            if inst is not None:
                return inst
    except Exception:
        pass
    return None

def _v815_emote_info_ok(self, item):
    """v8.15: True when the game can build model info for this
    emote. The v8.14 device crashed twice on Emote - Throne
    (9970000013): EnterEmoteState unpacks the GetEmoteModelInfo
    result and the game table has no row for that emote - None -
    TypeError - dead process. The very next pick (Mythic Power
    6041000200) played clean, so it is per-emote data, not the
    flow. Probe once per (avatar class, emote id); no getter on the
    object = no evidence of trouble = allow."""
    try:
        item = _safe_int(item, 0)
        if not item:
            return True
        _key = (type(self).__name__, item)
        if _key in _v815_emote_info_cache:
            return _v815_emote_info_cache[_key]
        ok = True
        try:
            getter = getattr(self, 'GetEmoteModelInfo', None)
            if callable(getter):
                res = getter(item)
                if res is None:
                    ok = False
        except Exception:
            ok = False
        _v815_emote_info_cache[_key] = ok
        if not ok:
            _plog('[V815] emote %s has no model info - force skipped '
                  '(crash guard)' % (item,))
            # v8.16: EVA-01 on the v8.15 device - a VALID collab
            # emote whose model resources are simply not on the
            # device yet. Ask the game to download THAT item; the
            # next press after it lands has its model info.
            try:
                threading.Thread(
                    target=_v816_try_dlc_download,
                    args=(item, None), daemon=True).start()
            except Exception:
                pass
        return ok
    except Exception:
        return True

_emote_notes = set()
_emote_hook_sig = [None]

def _emote_note(what):
    if what in _emote_notes:
        return
    _emote_notes.add(what)
    _plog('[EMOTE] applied via %s' % (what,))
    # v8.06: an emote is now showing in the hall - keep the paint away
    # so it can play out (the paint would replace the emote model).
    # v8.10: the window opens in MATCHES too (15s - the longest emote
    # anim) - it gates the hero_skin_proto property force that puts
    # our skin on the TPS body (gameplay emotes + sprays). cached_-
    # property values read before the window opened stick in the
    # instance dict, so the cache is purged when it opens.
    try:
        _striker_emote_until[0] = max(_striker_emote_until[0],
                                      time.time() + 15.0)
        _striker_invalidate_skin_caches('emote-start')
    except Exception:
        pass

def _install_emote_hooks(verbose=False):
    installed = []
    missing = []
    for mod_name, cls_name, attr, mode in _EA_SPECS:
        label = '%s.%s' % (cls_name, attr)
        mod = _ea_import(mod_name)
        cls = getattr(mod, cls_name, None) if mod is not None else None
        if not isinstance(cls, type):
            missing.append(label)
            continue
        fn = cls.__dict__.get(attr)
        if fn is None:
            # inherited: wrap on this class anyway so the subclass gets it
            fn = getattr(cls, attr, None)
        if not callable(fn):
            missing.append(label)
            continue
        if getattr(fn, '_treacky_emote', False):
            installed.append(label)
            continue
        try:
            wrapped = _emote_wrap(mode, fn, label)
            setattr(cls, attr, wrapped)
            installed.append(label)
        except Exception as e:
            missing.append('%s(%r)' % (label, e))
    _EMOTE_HOOKED[:] = installed
    # v6.5: this used to print on every pass (the loop retries forever, one
    # spec is never present), which buried the log under an 'installed=15'
    # line every 5s. Print only when the picture actually changes.
    sig = (len(installed), tuple(missing))
    if verbose or sig != _emote_hook_sig[0]:
        _emote_hook_sig[0] = sig
        _plog("[EMOTE] hooks installed=%d %r missing=%r"
              % (len(installed), installed, missing))
    return installed

# ---- the actual fix: replay on selection change -----------------------------
def _emote_replay():
    """Make the picked emote play on the live models, in the game's own order.

    Device evidence (v6.1 run):
      [EMOTE] replay item=6041000161 ... targets=7  played=[] misses=7
      [EMOTE] replay item=9970000013 name='Emote - Throne' ... misses=14
    i.e. objects were found but none of them ever started anything, and the
    prop emotes (Throne, One Shot Victory) never played even once.
    Three things changed here:
      1. the game's own entry points run FIRST - EnterHallEmoteState /
         EnterEmoteState take an item id and do the whole job (attach models,
         camera, dlc, sound), which is exactly what the prop emotes need;
      2. the model path is tried with the node's real signature
         (ShowEmoteModel(proto, emote_loop=True)) and then the cue;
      3. what each class actually did is reported, so a miss is never silent.
    v6.3: the entry point is chosen by scene (combat avatars never get the hall
    call), re-entry is blocked, and live objects are recorded by the hooks
    instead of walking the heap (that walk blocked the game thread ~1 s).
    """
    if _emote_replay_busy[0]:
        return 0
    _emote_replay_busy[0] = True
    try:
        return _emote_replay_inner()
    finally:
        _emote_replay_busy[0] = False

_emote_traces = set()

def _emote_trace(cls_name, meth, exc):
    """Once per (class, method), the real traceback.

    repr() alone hid where the game's own code fell over in a match; the last
    two frames of the traceback name the internal call that received None.
    """
    key = (cls_name, meth)
    if key in _emote_traces:
        return
    _emote_traces.add(key)
    try:
        import traceback
        tb = traceback.format_exc(limit=4).strip().splitlines()
        tail = ' <- '.join(l.strip() for l in tb[-3:])
        _plog('[EMOTE] %s.%s failed: %r | %s' % (cls_name, meth, exc, tail[:400]))
    except Exception:
        pass

_emote_replay_busy = [False]

def _emote_replay_inner():
    proto = _get_forced_emote_proto()
    item_id = _get_forced_emote()
    name = _get_forced_emote_name()
    done = []
    misses = []
    errors = []
    targets = _emote_expand_targets(_emote_live_objects())
    # v6.6: only objects that belong to the scene we are in. The list still
    # holds the training avatar while you stand in the lobby, and calling a
    # match emote entry point from the hall is what "emotes only work in
    # training" looked like.
    try:
        scene_ok = [o for o in targets if _hero_scene_ok(o)]
        if scene_ok:
            targets = scene_ok
    except Exception:
        pass
    if proto is None or item_id is None:
        return 0
    for obj in targets:
        cls_name = type(obj).__name__
        played = None
        # v6.3: the entry point has to match the scene. Calling the HALL one on
        # an in-match combat avatar was the last thing the payload did before
        # the app died on device:
        #     [EMOTE] applied via PlayerCombatAvatar.EnterHallEmoteState
        #     <end of log>
        # Combat avatars get EnterEmoteState, hall objects get the hall one,
        # and neither is ever asked to do the other's job.
        mod = (type(obj).__module__ or '')
        hall_like = ('hall' in mod) or ('models.' in mod) or \
                    ('gamesystem' in mod and 'logic_base' not in mod)
        entries = (('EnterHallEmoteState',) if hall_like
                   else ('EnterEmoteState',))
        # ---- 1. the game's own emote entry points -------------------------
        for meth in entries:
            fn = getattr(obj, meth, None)
            if not callable(fn):
                continue
            # v6.4: the match avatar's signature is
            #   EnterEmoteState(item_id, follow_avatar='', is_hall_emote=False)
            # and its own body raises TypeError('cannot unpack non-iterable
            # NoneType object') when it is handed only an item id, so every
            # shape the device can want is tried here.
            for args, kwargs in (
                    ((item_id,), {}),
                    ((item_id, ''), {}),
                    ((item_id, ''), {'is_hall_emote': False}),
                    ((), {'item_id': item_id})):
                try:
                    fn(*args, **kwargs)
                    played = '%s.%s' % (cls_name, meth)
                    break
                except TypeError as e:
                    _emote_trace(cls_name, meth, e)
                    continue
                except Exception as e:
                    _emote_trace(cls_name, meth, e)
                    break
            if played:
                break
        # ---- 2. the model path -------------------------------------------
        if played is None:
            # v6.6: prop emotes (Throne 9970000013, One Shot Victory) attach a
            # separate model through a DLC record. The doll asks for that info
            # itself right before it shows the model, so ask for it here.
            _emote_call(obj, '_RefreshDlcInfoForPlayEmote', (item_id,))
            for _cargs, _ckw in (((False,), {'emote_item_id': item_id}),
                                 ((), {'emote_item_id': item_id}),
                                 ((item_id,), {}),
                                 ((), {})):
                if _emote_call(obj, 'CheckEmoteModelAttach', _cargs, _ckw):
                    break
            for meth in ('ClearEmoteInfo', 'CancelEmoteAnim', 'ClearEmoteModel'):
                _emote_call(obj, meth)
            show = getattr(obj, 'ShowEmoteModel', None)
            if callable(show):
                for args, kwargs in (((proto,), {'emote_loop': True}),
                                     ((proto,), {}),
                                     ((proto, True), {})):
                    try:
                        show(*args, **kwargs)
                        played = '%s.ShowEmoteModel' % cls_name
                        break
                    except TypeError:
                        continue
                    except Exception as e:
                        errors.append('%s.ShowEmoteModel:%r' % (cls_name, e))
                        break
            if played is None:
                anim = getattr(obj, 'PlayEmoteAnim', None)
                if callable(anim):
                    try:
                        anim(interrupt=True)
                        played = '%s.PlayEmoteAnim' % cls_name
                    except TypeError:
                        try:
                            anim()
                            played = '%s.PlayEmoteAnim' % cls_name
                        except Exception as e:
                            errors.append('%s.PlayEmoteAnim:%r' % (cls_name, e))
                    except Exception as e:
                        errors.append('%s.PlayEmoteAnim:%r' % (cls_name, e))
        if played:
            done.append(played)
        else:
            misses.append(cls_name)
    _emote_replay_stats['targets'] = len(targets)
    _emote_replay_stats['done'] = sorted(set(done))[:8]
    _emote_replay_stats['misses'] = len(misses)
    if misses and not _debug_dump_seen[0]:
        _debug_dump_seen[0] = _safe_int(sync_attrs.get('iDebugDump', 0), 0) or 1
        try:
            _debug_dump_emote('auto: emote refused to play')
        except Exception:
            pass
    if misses and not done:
        try:
            _emote_explore(targets, item_id, proto, errors)
        except Exception:
            pass
    _emote_replay_stats['errors'] = errors[:4]
    _plog('[EMOTE] replay item=%d name=%r targets=%d played=%r misses=%d '
          'miss_types=%r errors=%r'
          % (item_id, name, len(targets), _emote_replay_stats['done'],
             len(misses), sorted(set(misses))[:6], errors[:4]))
    return len(_emote_replay_stats['done'])
