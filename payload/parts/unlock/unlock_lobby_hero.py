# v8.28: ZELEWIN'S LOBBY HERO-SKIN CODE (@Zelewin, hall only)
# Integrated as instructed: "Lobby only - in-game use the current we
# made." What is NEW from his snippet (his ShowHeroSkinModel rewrite was
# already covered by our existing wrap of the same argument, so it is
# NOT re-added - no double wrap):
#   1) SetArmClothes / ChangeArmClothes on the hall_doll classes ->
#      arm_clothes replaced by CArmClothes({300: sid}) - his import
#      path and his slot literal, first try; on import failure we log
#      once and pass the original through.
#   2) SkinStartAnimPlayer._GetHeroSkinProto -> the item_proto swapped
#      for the forced hero proto (his snippet's `returns` syntax error
#      fixed to `return`).
# Scene gate: hall only. In a match this whole block stands down and
# the v7.30/v8-core in-match machinery (device-proven) keeps running.
_zle_installed = [False]  # compatibility/diagnostic aggregate
_zle_install_state = {'arm': False, 'skin_start_anim': False}
_zle_notes = set()
_zle_applies = [0]

def _zle_log(msg):
    try:
        if msg not in _zle_notes:
            _zle_notes.add(msg)
            _plog('[ZLSKIN] %s' % (msg,))
    except Exception:
        pass

def _zle_scene_is_hall():
    try:
        s = None
        f = globals().get('_hero_scene_stable')
        if callable(f):
            s = f()
        if not s:
            g = globals().get('_scene_from_space')
            if callable(g):
                s = g()
        return s == 'hall'
    except Exception:
        return False

def _zle_forced_for(hero_id):
    """(sid, proto) for this hero, lobby-gated, or (None, None)."""
    try:
        if not sync_attrs.get('bHeroSkinHack', False):
            return None, None
        if not _zle_scene_is_hall():
            return None, None
        if not hero_id:
            return None, None
        gf = globals().get('_get_forced_skin')
        gfp = globals().get('_get_forced_skin_proto')
        sid = gf(hero_id) if callable(gf) else None
        proto = gfp(hero_id) if callable(gfp) else None
        # rev 31 (vc261): a Suit pick whose row binds to ANOTHER hero (or
        # to hero 0 = universal/base suit) never repaints this hero's doll.
        # debug-16: hero 101's universal suit pick 3000010109 reached
        # Doll.SetArmClothes ("kept 0 slots"), the outfit merge wiped the
        # doll slots and the show-model loads crashed 4x (KeyError(None)).
        # Same fail-closed predicate as the rev-29 hand gate.
        # rev 32 (vc262): the row binding ALONE is not enough - a
        # low-level hero's universal suit row BINDS that hero (debug-17:
        # row_hero=101 for 3000010109), and the repaint still crashed
        # OnLoadModel.  The modern 9-digit fps_model_id is the actual
        # discriminator between a hero's modern striker suit and its
        # low-level/base suit; the doll gate now uses the FULL rev-29
        # predicate (row hero AND fps modernity).
        try:
            if sid:
                _zle_row_hero = -1
                _zle_row_fn = globals().get('_v109_row')
                _zle_row = (_zle_row_fn(sid)
                            if callable(_zle_row_fn) else None)
                if _zle_row is not None:
                    _zle_field_fn = globals().get('_v109_field')
                    if callable(_zle_field_fn):
                        _zle_row_hero = _v109_int(
                            _zle_field_fn(_zle_row, 'hero_id', 0), 0)
                _zle_fps = 0
                try:
                    _zle_hpg = globals().get('_hero_proto_get')
                    if callable(_zle_hpg) and proto is not None:
                        _zle_fps = _v109_int(
                            _zle_hpg(proto, 'fps_model_id', 0), 0)
                    if not _zle_fps:
                        _zle_info = ((globals().get('HERO_SKIN_INFO')
                                      or {}).get(sid) or {})
                        _zle_fps = _v109_int(
                            _zle_info.get('fps_model_id', 0), 0)
                except Exception:
                    _zle_fps = 0
                _zle_legacy_ok = False
                if _zle_row_hero == hero_id and 0 < _zle_fps < 100000000:
                    try:
                        _zle_body = 0
                        _zle_skin = 0
                        if callable(_zle_hpg) and proto is not None:
                            _zle_body = _v109_int(_zle_hpg(proto, 'model_id', 0), 0)
                            _zle_skin = _v109_int(_zle_hpg(proto, 'hero_skin_id', 0), 0)
                        if not _zle_body and _zle_row is not None and callable(_zle_field_fn):
                            _zle_body = _v109_int(_zle_field_fn(_zle_row, 'model_id', 0), 0)
                        if not _zle_skin and _zle_row is not None and callable(_zle_field_fn):
                            _zle_skin = _v109_int(_zle_field_fn(_zle_row, 'hero_skin_id', 0), 0)
                        if _zle_skin > 0 and _zle_body > 0 and _zle_fps != _zle_body:
                            _zle_legacy_ok = True
                    except Exception:
                        _zle_legacy_ok = False
                if _zle_row_hero != hero_id or (_zle_fps < 100000000 and not _zle_legacy_ok):
                    _zle_log(('hero-bind', hero_id, sid, _zle_row_hero,
                              _zle_fps),
                             'doll repaint declined hero=%d pick=%d '
                             'row_hero=%d fps=%d (universal/legacy or '
                             'other-hero suit; the game dress stands)'
                             % (hero_id, sid, _zle_row_hero, _zle_fps), 2)
                    return None, None
        except Exception:
            # An unreadable binding is not a validated suit. Keep the native
            # doll rather than repainting with an unverified model.
            return None, None
        return sid, proto
    except Exception:
        return None, None

_zle_arm_types = set()

def _zle_arm_clothes(sid, existing=None):
    """Zelewin's shape - CArmClothes with slot 300 = sid - but v8.29+
    KEEPS the other slots of the incoming arm_clothes: the v8.28 full
    replacement wiped the doll's remaining outfit slots (weapon-display
    fallout). v8.30: the incoming slots are read through whatever the
    real object offers (keys()/items()/int __dict__ keys/plain dict) -
    the v2.2 log's "kept -1 slots" meant the old .m introspection never
    matched, not that the merge failed. Returns (CArmClothes, kept)."""
    try:
        from gclient.gameplay.logic_base.entities.combatavatarmembers.cimp_model import CArmClothes
        merged = {}
        try:
            if existing is not None:
                try:
                    _zle_arm_types.add(type(existing).__name__)
                except Exception:
                    pass
                if callable(getattr(existing, 'keys', None)):
                    for _k in list(existing.keys()):
                        try:
                            merged[_k] = existing[_k]
                        except Exception:
                            pass
                elif callable(getattr(existing, 'items', None)):
                    for _k, _v in existing.items():
                        merged[_k] = _v
                elif hasattr(existing, '__dict__'):
                    for _k, _v in vars(existing).items():
                        if isinstance(_k, int):
                            merged[_k] = _v
                elif isinstance(existing, dict):
                    merged.update(existing)
        except Exception:
            pass
        kept = len([_k for _k in merged if _k != 300])
        merged[300] = sid
        return CArmClothes(merged), kept
    except Exception as _e:
        _zle_log('CArmClothes import failed: %r' % (_e,))
        return None, 0

def _zle_install_skin_start_anim(done=None):
    """Install the late SkinStartAnimPlayer channel independently of arms."""
    if _zle_install_state.get('skin_start_anim'):
        return False
    try:
        player_cls = None
        modules = []
        exact = sys.modules.get(
            'gclient.gamesystem.uihall.uihero.skin_start_anim_player')
        if exact is not None:
            modules.append(exact)
        else:
            # Bounded fallback for vendor builds that suffix the module;
            # never dir() every loaded game module on a worker thread.
            for module_name, mod in list(sys.modules.items()):
                if (mod is not None
                        and module_name.endswith('.skin_start_anim_player')):
                    modules.append(mod)
                    break
        for mod in modules:
            candidate = getattr(mod, 'SkinStartAnimPlayer', None)
            if (isinstance(candidate, type)
                    and callable(getattr(
                        candidate, '_GetHeroSkinProto', None))):
                player_cls = candidate
                break
        if player_cls is None:
            _zle_log('SkinStartAnimPlayer not found yet (retry scheduled)')
            return False
        fn = vars(player_cls).get('_GetHeroSkinProto')
        if (getattr(fn, '_zle_wrap', False)
                or '_orig__GetHeroSkinProto' in vars(player_cls)):
            _zle_install_state['skin_start_anim'] = True
            return False
        if not callable(fn):
            return False

        def _make_proto(orig_fn):
            def _w(self, item_proto, *args, **kwargs):
                try:
                    if sync_attrs.get('bHeroSkinHack', False):
                        hero_id = None
                        try:
                            if hasattr(item_proto, 'get'):
                                hero_id = item_proto.get('hero_id')
                            elif item_proto is not None:
                                hero_id = getattr(item_proto, 'hero_id', None)
                        except Exception:
                            hero_id = None
                        # This native method accepts a LOBBY item and performs
                        # its own hero_skin_data lookup.  Keep that contract;
                        # do not pass the already-resolved hero row here.
                        _sid, proto = _zle_forced_for(hero_id)
                        if proto is not None:
                            item_proto = proto
                except Exception:
                    pass
                return orig_fn(self, item_proto, *args, **kwargs)
            _w._zle_wrap = True
            _w._treacky_orig = orig_fn
            return _w

        setattr(player_cls, '_orig__GetHeroSkinProto', fn)
        setattr(player_cls, '_GetHeroSkinProto', _make_proto(fn))
        _zle_install_state['skin_start_anim'] = True
        if done is not None:
            done.append('SkinStartAnimPlayer._GetHeroSkinProto')
        _zle_log('SkinStartAnimPlayer installed independently')
        return True
    except Exception as exc:
        _zle_log('SkinStartAnimPlayer hook failed: %r' % (exc,))
        return False

def _zle_install():
    done = []
    arm_seen = False
    # ---- 1) his hall_doll arm-clothes wraps ------------------------
    # v8.31: sys.modules ONLY (the v2.3 boot-storm lesson - never
    # import game modules from our own threads). The Timer(30) retry
    # keeps calling this until the game itself loads hall_doll.
    try:
        _hd = sys.modules.get('gclient.gamesystem.entities.hall_doll')
        for _cls_name in (dir(_hd) if _hd is not None else ()):
            try:
                _cls = getattr(_hd, _cls_name)
                if not isinstance(_cls, type):
                    continue
                # v8.29: Doll-family ONLY. v8.28 also wrapped
                # DollModelComponent / HallModelComponent - the
                # weapon-display components - which is part of the
                # weapon-skin fallout in the v8.28 device report.
                if _cls_name not in ('Doll', 'DollLike', 'CalculationDoll',
                                     'BigHeadCalculationDoll'):
                    continue
                for _m in ('SetArmClothes', 'ChangeArmClothes'):
                    _fn = getattr(_cls, _m, None)
                    if not callable(_fn):
                        continue
                    if (getattr(_fn, '_zle_wrap', False)
                            or ('_orig_' + _m) in vars(_cls)):
                        arm_seen = True
                        continue

                    def _make_arm(orig_fn, label):
                        def _w(self, arm_clothes, *a, **k):
                            try:
                                # v8.34: the game's own re-dress IS the
                                # lobby rebuild signal (post-match the
                                # game calls SetArmClothes but never
                                # Load/Reload again - the v8.33 log had
                                # every retry showed=0 while this very
                                # call carried our merged pick).
                                # Register the doll so the retry passes
                                # find it WITHOUT a heap walk.
                                try:
                                    _striker_doll_note(self)
                                except Exception:
                                    pass
                                # v8.35: FRESH hero first. The v8.34 log
                                # caught the stale-hint clobber: right
                                # after a striker swap the game equipped
                                # the NEW hero's pick itself
                                # (ArmHeroSkin -> 3001240014) and our
                                # merge overwrote slot 300 with the OLD
                                # hero's pick - _hero_id_deep let the
                                # stale _treacky_hero_hint (101) win
                                # over the doll's own fresh GetHeroId.
                                hid = None
                                try:
                                    _gh = getattr(self, 'GetHeroId', None)
                                    if callable(_gh):
                                        hid = _gh()
                                except Exception:
                                    hid = None
                                if not hid:
                                    hid = _v8_paint_hero[0] or None
                                # v8.35: during the swap window a doll
                                # may still report the OLD hero - merging
                                # then clobbers the game's own equip of
                                # the new striker's skin. Stand down and
                                # let the game's dress stand.
                                try:
                                    if (hid and _v8_paint_hero[0]
                                            and hid != _v8_paint_hero[0]
                                            and time.time()
                                            < _v8_swap_gate_until[0]):
                                        hid = None
                                except Exception:
                                    pass
                                sid, _proto = _zle_forced_for(hid)
                                if sid:
                                    # A slot-300 arm merge is only a dress;
                                    # it is NOT proof that the native hero
                                    # body, intro, attachments and effects
                                    # were built. v10.6 logged show-false=1
                                    # after this path had written the full
                                    # paint signature, suppressing the one
                                    # authentic ShowHeroSkinModel required
                                    # after the scene returned. Keep the doll
                                    # registered, but let the next pass show
                                    # it once; a successful full show writes
                                    # the signature and stops later retries.
                                    try:
                                        _cur = None
                                        if callable(getattr(arm_clothes, 'get', None)):
                                            _cur = arm_clothes.get(300)
                                        elif isinstance(arm_clothes, dict):
                                            _cur = arm_clothes.get(300)
                                        if _cur == sid:
                                            # already our pick: no rebuild
                                            return orig_fn(self, arm_clothes, *a, **k)
                                    except Exception:
                                        pass
                                    ac, kept = _zle_arm_clothes(sid, arm_clothes)
                                    if ac is not None:
                                        arm_clothes = ac
                                        if _zle_applies[0] < 6:
                                            _zle_applies[0] += 1
                                            _zle_log('%s -> CArmClothes(300:%s, kept %d slots, in=%s) (#%d)'
                                                     % (label, sid, kept,
                                                        '/'.join(sorted(_zle_arm_types)) or '?',
                                                        _zle_applies[0]))
                            except Exception:
                                pass
                            return orig_fn(self, arm_clothes, *a, **k)
                        _w._zle_wrap = True
                        return _w

                    setattr(_cls, '_orig_' + _m, _fn)
                    setattr(_cls, _m, _make_arm(_fn, '%s.%s' % (_cls_name, _m)))
                    arm_seen = True
                    done.append('%s.%s' % (_cls_name, _m))
            except Exception:
                continue
    except Exception as _e:
        _zle_log('hall_doll scan failed: %r' % (_e,))

    # ---- 2) late native intro resolver, tracked independently --------
    _zle_install_skin_start_anim(done)
    if arm_seen:
        _zle_install_state['arm'] = True
    _zle_installed[0] = bool(_zle_install_state['arm']
                             and _zle_install_state['skin_start_anim'])
    if done:
        _zle_log('installed (lobby-only): %r state=%r'
                 % (done, _zle_install_state))

try:
    _zle_install()
except Exception as _zle_boot_err:
    _zle_log('boot failed: %r' % (_zle_boot_err,))
try:
    _zle_timer = threading.Timer(30.0, _zle_install)
    _zle_timer.daemon = True
    _zle_timer.start()
except Exception:
    pass
