# v7.30R19: STRIKER PER-SCENE BUTTONS + "show in lobby"
# The BSB block above stays byte-verbatim. The scene buttons work
# through the _SyncAttrsDict: every hook of the original block asks
# sync_attrs for 'bHeroSkinHack' before forcing, and the answer now
# depends on the scene:
#   Striker (lobby)  - hall shows/loads (the default state)
#   Striker (emote)  - while an emote plays and ~10 s after (the
#                      Clear/Cue re-assert window)
#   Striker (match)  - in a match (also covers execution animations)
# All default ON = exactly the single original switch.
_striker_emote_until = [0.0]
_striker_hall_models = []          # weakrefs of live HallShowModel
_striker_last_refresh = [0.0]
# v7.30R20: proof counters. The R19 device log could not answer "did the
# game ever call Load/Reload/Clear/Cue after boot?" - the hall model is
# usually loaded BEFORE injection, which is exactly why the R19 refresh
# (registry-only) sat empty all session and the lobby skin never applied.
_striker_calls = {}
_striker_calls_logged = {}
# v7.30R20: refresh bookkeeping - retry until ONE model actually re-shows.
_striker_refresh_ok = [False]
_striker_refresh_tries = [0]
_striker_hall_entry_at = [0.0]
_striker_postshow_logged = [False]
_striker_wrapped_classes = set()
_striker_reinstall_at = [0.0]
_striker_reinstall_tries = [0]   # v7.30R22: post-show errors, once

def _striker_call_log(meth, obj):
    try:
        _striker_calls[meth] = _striker_calls.get(meth, 0) + 1
        n = _striker_calls[meth]
        if n <= 3:
            owner = getattr(obj, 'owner', None)
            hid = None
            try:
                hid = owner.GetHeroId() if hasattr(owner, 'GetHeroId') else None
            except Exception:
                hid = None
            _plog('[HERO-SCENE] game call HallShowModel.%s #%d hero=%r'
                  % (meth, n, hid))
    except Exception:
        pass

def _striker_scene_ensure_wraps():
    try:
        if 'HallDollShowModel' in _striker_wrapped_classes:
            return
        if _striker_reinstall_tries[0] >= 20:
            return
        if time.time() - _striker_reinstall_at[0] < 5.0:
            return
        _striker_reinstall_at[0] = time.time()
        _striker_reinstall_tries[0] += 1
        _hd = sys.modules.get('gclient.gamesystem.entities.hall_doll')
        if _hd is not None and getattr(_hd, 'HallDollShowModel', None) is not None:
            _plog('[HERO-SCENE] late HallDoll found, re-installing wraps try=%d' % (_striker_reinstall_tries[0],))
            _install_striker_scene_wraps()
    except Exception:
        pass

def _striker_scene_gate():
    """True when the striker hack may force in the CURRENT context."""
    try:
        _striker_scene_ensure_wraps()
    except Exception:
        pass
    try:
        if _hero_in_match():
            return bool(sync_attrs.get('bStrikerMatch', True))
    except Exception:
        pass
    try:
        if time.time() < _striker_emote_until[0]:
            return bool(sync_attrs.get('bStrikerEmote', True))
    except Exception:
        pass
    try:
        return bool(sync_attrs.get('bStrikerLobby', True))
    except Exception:
        pass
    return True

def _install_striker_scene_wraps():
    """Record live hall show models + emote cues. Call-through only - the
    forcing decision stays inside the ORIGINAL block (via the gated
    flag), these wraps only observe so we know WHO to re-show.
    v7.30R23: the wraps now cover BOTH show-model classes - the
    previewer/card models are HallShowModel, but the HOME LOBBY model
    is a HallDollShowModel (proven by the R22 device log's emote dump:
    live 'HallDollShowModel mod=gclient.gamesystem.entities.hall_doll'
    alongside the previewer's HallShowModel calls). R21/R22 only ever
    wrapped HallShowModel, so the home lobby model was never recorded,
    never data-forced and never repainted."""
    found = []
    try:
        import weakref
        _targets = []
        try:
            from gclient.gamesystem.models.hall_show_model import \
                HallShowModel as _HSM1
            _targets.append(_HSM1)
        except Exception:
            pass
        try:
            _hd = sys.modules.get('gclient.gamesystem.entities.hall_doll')
            if _hd is None:
                _hd = __import__(
                    'gclient.gamesystem.entities.hall_doll',
                    globals(), locals(), ['HallDollShowModel'], 0)
            _hdsm = getattr(_hd, 'HallDollShowModel', None)
            if isinstance(_hdsm, type):
                _targets.append(_hdsm)
        except Exception:
            pass
        for _HSM in _targets:
            _pfx = getattr(_HSM, '__name__', 'HallShowModel')
            if _pfx in _striker_wrapped_classes:
                continue
            for meth in ('Load', 'Reload', 'ClearHeroSkinInfo',
                         'CueChangeHeroSkin'):
                prev = _HSM.__dict__.get(meth)
                if not callable(prev) or getattr(prev, '_treacky_ssg',
                                                 False):
                    continue

                def _wrap(_prev, _m):
                    def wrapper(self, *a, **k):
                        try:
                            _game_mark_thread()
                            _game_pump()
                        except Exception:
                            pass
                        try:
                            _striker_call_log(_m, self)
                            if _m in ('ClearHeroSkinInfo',
                                      'CueChangeHeroSkin'):
                                try:
                                    _striker_native_intro_cancelled(self)
                                except Exception:
                                    pass
                                # v8.06: in the hall the emote model is
                                # being torn down - open only a SHORT
                                # no-paint window so the skin returns
                                # quickly, and re-arm the one-shot so
                                # it actually does. In a match keep the
                                # classic 10s TPS window.
                                if _hero_in_match():
                                    _striker_emote_until[0] = \
                                        time.time() + 10.0
                                elif _m == 'CueChangeHeroSkin':
                                    # v8.18: only the game's own
                                    # skin-CHANGE cue re-arms the
                                    # active paint. A plain
                                    # ClearHeroSkinInfo is the game's
                                    # ordinary teardown/rebuild (2-3
                                    # per weapon change on the v8.17
                                    # log) - the rebuild reads the
                                    # forced state through the
                                    # wrapped getters on its own, and
                                    # re-arming here fought it:
                                    # apply, unapply, apply, unapply.
                                    _striker_emote_until[0] = 0.0
                                    _striker_invalidate_skin_caches(
                                        'teardown', targets=[self])
                                    _v8_paint_once_key[0] = None
                                    # v8.11: the re-paint that follows
                                    # the emote teardown must NOT
                                    # replay the entrance animation
                                    _v8_emote_rearm[0] = True
                                    # v8.14: ...and it must not be
                                    # delayed by the same-pick show
                                    # dedup either
                                    try:
                                        _striker_owner_last.clear()
                                        _striker_owner_sig.clear()
                                    except Exception:
                                        pass
                                    # re-arm the retry burst so the
                                    # apply loop actually re-paints
                                    try:
                                        _striker_refresh_tries[0] = 0
                                        _striker_refresh_ok[0] = False
                                    except Exception:
                                        pass
                                else:
                                    # v8.18/19: a plain hall Clear is
                                    # the game wiping the shown skin
                                    # (weapon change, scene churn) -
                                    # do NOT re-arm a paint burst (the
                                    # v8.17 apply/unapply fight), but
                                    # DO drop the per-doll "already
                                    # showing" bookkeeping: it is
                                    # stale now, and keeping it is how
                                    # v8.18 lost the skin entirely.
                                    # The next Load dispatch or retry
                                    # pass may re-show each doll once.
                                    _striker_emote_until[0] = 0.0
                                    _striker_invalidate_skin_caches(
                                        'teardown', targets=[self])
                                    try:
                                        _striker_owner_sig.clear()
                                    except Exception:
                                        pass
                            alive = [w for w in _striker_hall_models
                                     if w() is not None and w() is not self]
                            alive.append(weakref.ref(self))
                            del _striker_hall_models[:]
                            _striker_hall_models.extend(alive[:8])
                        except Exception:
                            pass
                        # v7.30R21: the R20 device log proved the current
                        # HallShowModel has NO ShowHeroSkinModel (the refresh
                        # found live models, hero ids resolved through
                        # owner.GetHeroId, yet showed=0 all session) - so the
                        # original block's own re-show after Clear/Cue no-ops
                        # on this game version. Belt and suspenders, all
                        # guarded so the game's call can never break:
                        #   1. observe the native Load/Reload bundle intact,
                        #   2. let the chain run (block wrapper + original),
                        #   3. show the complete pick on the OWNER DOLL after -
                        #      the doll's ShowHeroSkinModel is the channel
                        #      that actually repaints the lobby model.
                        try:
                            # Observe the native bundle, never rewrite only
                            # its model_id/id while leaving resource and
                            # additional-model paths stale.  The complete
                            # selected lobby row is shown after native Load.
                            if _m in ('Load', 'Reload'):
                                _owner0 = getattr(self, 'owner', None)
                                _hid0 = None
                                try:
                                    _hid0 = _owner0.GetHeroId() \
                                        if _owner0 is not None else None
                                except Exception:
                                    _hid0 = None
                                if not _hid0:
                                    _hid0 = _hero_id_deep(self)
                                if not _hid0 and a:
                                    _hid0 = _hero_proto_get(
                                        a[0], 'hero_id', None)
                                if _hid0:
                                    self._treacky_hero_hint = _hid0
                        except Exception:
                            pass
                        _res = None
                        try:
                            _res = _prev(self, *a, **k)
                        except Exception:
                            raise
                        try:
                            # v8.19: the v8.18 "trust the passive
                            # getters, mark the paint done" bet LOST
                            # on device - the home lobby doll does
                            # NOT get our skin from the game's own
                            # rebuild; the striker vanished from the
                            # lobby entirely. The v8.05 dispatch is
                            # back: the game just (re)built a hall
                            # model -> schedule the ONE-SHOT paint.
                            # The flicker protection is NOT here - it
                            # is the never-rule in _striker_show_on_
                            # doll: a doll object already showing the
                            # current (pick, hero) is skipped, so the
                            # repeated Load/Reload/Clear cycles of a
                            # weapon change cost at most ONE re-show
                            # per NEW doll object, with the intro
                            # suppressed and the weapon hold restored
                            # right after.
                            if _m in ('Load', 'Reload') \
                                    and not (sync_attrs.get(
                                        'bStrikerRepaint', False)
                                        or _v8_paint_once_active[0]):
                                # (once-path only: in R23 repaint mode
                                # the legacy post-call re-show already
                                # handles it - v8.02 semantics)
                                # v8.06: NEVER paint on the game thread
                                # - the v8.05 log stalled it up to 76s
                                # (the paint walk waits on model loads).
                                # Defer to a short-lived thread; the
                                # pending flag keeps one in flight.
                                try:
                                    if not _v8_dispatch_pending[0]:
                                        _v8_dispatch_pending[0] = True
                                        _herofx_note(
                                            'v8-dispatch',
                                            '[V8] game %s -> one-shot '
                                            'paint scheduled' % _m)

                                        def _defer(_src):
                                            try:
                                                time.sleep(0.15)
                                                _rfn = globals().get(
                                                    '_striker_lobby_refresh'
                                                )
                                                if callable(_rfn):
                                                    _rfn(_src)
                                            except Exception:
                                                pass
                                            finally:
                                                _v8_dispatch_pending[0] \
                                                    = False
                                        threading.Thread(
                                            target=_defer,
                                            args=('game-%s'
                                                  % _m.lower(),),
                                            daemon=True).start()
                                except Exception:
                                    pass
                            # v8.35: the v8.18 idle-pose nudge after
                            # the game's Load/Reload is REMOVED - the
                            # user report is explicit: the striker
                            # stands in the SKIN pose instead of holding
                            # the gun, and Zelewin's channel (game
                            # re-dress only, no pose calls) held the gun
                            # fine. The game restores its own hold.
                            _owner = getattr(self, 'owner', None)
                            if _owner is not None:
                                _gfp2 = globals().get(
                                    '_get_forced_skin_proto')
                                _ohid = None
                                try:
                                    _ohid = _owner.GetHeroId()
                                except Exception:
                                    _ohid = None
                                if not _ohid:
                                    # v7.30R23: the home lobby doll has no
                                    # GetHeroId - fall back to the model's
                                    # own hero (hint stashed at Load time).
                                    _ohid = _hero_id_deep(self)
                                if (_gfp2 is not None and callable(_gfp2)
                                        and _ohid):
                                    _oproto = _gfp2(_ohid)
                                    if _oproto is not None:
                                        # v7.30R22 (restored in v8.19):
                                        # re-show the pick on the OWNER
                                        # DOLL - on device this is the
                                        # channel that actually paints
                                        # the home lobby model (the
                                        # v8.18 removal is why the
                                        # striker left the lobby).
                                        # v8.19 makes it safe: the
                                        # never-rule in _striker_show_
                                        # on_doll skips a doll already
                                        # showing the current (pick,
                                        # hero), so this fires at most
                                        # once per NEW doll object.
                                        _striker_show_on_doll(_owner,
                                                              _oproto)
                        except Exception as _re:
                            try:
                                if not _striker_postshow_logged[0]:
                                    _striker_postshow_logged[0] = True
                                    _plog('[HERO-SCENE] post-show error '
                                          '(logged once) %r' % (_re,))
                            except Exception:
                                pass
                        return _res
                    wrapper._treacky_ssg = True
                    return wrapper

                setattr(_HSM, meth, _wrap(prev, meth))
                found.append('%s.%s' % (_pfx, meth))
    except Exception:
        pass
    # real emote cues from the emote components - this only marks the
    # scene context (independent of the emote FEATURE's own gates)
    for mod_name, cls_name, meths in (
            ('gclient.gamesystem.models.hall_emote_model_component',
             'EmoteModelComponent',
             ('CueEmoteBegin', 'CueStartShowEmoteModel', 'PlayEmoteAnim')),
            ('gclient.gamesystem.models.hall_model_component',
             'HallModelComponent', ('PlayEmoteAnim', 'ShowEmoteModel'))):
        try:
            mod = sys.modules.get(mod_name)
            if mod is None:
                try:
                    mod = __import__(mod_name, globals(), locals(),
                                     ['x'], 0)
                except Exception:
                    continue
            cls = getattr(mod, cls_name, None)
            if not isinstance(cls, type):
                continue
            for meth in meths:
                prev = cls.__dict__.get(meth)
                if (not callable(prev)
                        or getattr(prev, '_treacky_emc', False)):
                    continue

                def _ewrap(_prev):
                    def wrapper(self, *a, **k):
                        _striker_emote_until[0] = time.time() + 10.0
                        _striker_invalidate_skin_caches('emote-start')
                        return _prev(self, *a, **k)
                    wrapper._treacky_emc = True
                    return wrapper

                setattr(cls, meth, _ewrap(prev))
                found.append('%s.%s' % (cls_name, meth))
        except Exception:
            continue
    try:
        for _HSM in _targets:
            _striker_wrapped_classes.add(getattr(_HSM, '__name__', str(_HSM)))
    except Exception:
        pass
    return found

_striker_wraps_logged = [False]

def _striker_scene_watcher():
    """The emote component classes load late - retry (cheap, idempotent)
    forever; already-wrapped methods are skipped by their markers."""
    _probed = [False]
    while True:
        try:
            found = _install_striker_scene_wraps()
            if found and not _striker_wraps_logged[0]:
                _striker_wraps_logged[0] = True
                _plog('[HERO-SCENE] wraps installed %r' % (found,))
            if not _probed[0]:
                _probed[0] = True
                # v7.30R20 boot probe: is the ORIGINAL block's forcing
                # layer actually installed? hero_skin_proto.fget should
                # be the block's _getter on the doll classes - if it is
                # anything else the block's install failed and that is
                # the skin regression, visible in the next device log.
                try:
                    names = {}
                    try:
                        _hd = __import__('gclient.gamesystem.entities.hall_doll',
                                         globals(), locals(), ['Doll'], 0)
                        for _cn in ('Doll', 'DollLike', 'CalculationDoll',
                                    'BigHeadCalculationDoll'):
                            _c = getattr(_hd, _cn, None)
                            if _c is None:
                                continue
                            _p = _c.__dict__.get('hero_skin_proto')
                            names[_cn] = getattr(getattr(_p, 'fget', None),
                                                 '__name__', None)
                    except Exception as _ie:
                        names['import'] = repr(_ie)
                    from gclient.gamesystem.models.hall_show_model import \
                        HallShowModel as _HSMp
                    _fg = None
                    try:
                        _fg = getattr(_HSMp.__dict__.get('hero_skin_proto'),
                                      'fget', None)
                    except Exception:
                        pass
                    _plog('[HERO-SCENE] block probe HallShowModel.fget=%r '
                          'doll_fgets=%r' %
                          (getattr(_fg, '__name__', None), names))
                except Exception as _pe:
                    _plog('[HERO-SCENE] block probe failed %r' % (_pe,))
        except Exception:
            pass
        try:
            time.sleep(10.0)
        except Exception:
            return

try:
    threading.Thread(target=_striker_scene_watcher, daemon=True).start()
except Exception:
    pass
