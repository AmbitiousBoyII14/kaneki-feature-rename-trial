# v6.5: GAME-THREAD PUMP  --  the crash fix
# Everything in this payload that runs on a timer runs on a Python thread, and
# the game objects it calls (models, entities, dlc, effects) belong to the game
# thread. Calling them from ours is what killed the app the moment an emote was
# applied in a match - the log stops between the selection line and the replay
# line, i.e. inside the game call itself, with no Python exception to catch
# because it dies natively.
#
# So: a thread may ENQUEUE, only the game thread EXECUTES. The pump is drained
# from functions the game engine itself calls every frame
# (_esp_aim_tick on a Space post-tick, and every emote/proto hook we own).
# In the lobby, where no Space tick exists, the calls are still safe (the game
# tolerates them there) so they run inline.
_GAME_ACTIONS = []
_GAME_ACTIONS_LOCK = threading.Lock()
_GAME_PUMP_BUSY = [False]
_GAME_TID = [None]
_GAME_STATS = {'posted': 0, 'ran': 0, 'errors': 0, 'last_error': None}

def _game_mark_thread():
    """Remember which thread the game calls us on."""
    if _GAME_TID[0] is None:
        _GAME_TID[0] = threading.current_thread().ident

def _game_on_game_thread():
    tid = _GAME_TID[0]
    return tid is not None and tid == threading.current_thread().ident

def _game_post(name, fn, *args, **kwargs):
    with _GAME_ACTIONS_LOCK:
        # A burst of menu picks must not queue a sequence of stale native
        # rebuilds.  Keep the newest equip request; other action types retain
        # their original FIFO behavior.
        if name in ('weapon-equip', 'hero-equip',
                    'attachment-catalog', 'attachment-inject',
                    'special-optic-catalog', 'special-optic-apply',
                    'special-optic-restore', 'special-optic-enforce',
                    'striker-combat-refresh', 'v109-native-visual-ticks',
                    'v109-melee-visual-apply', 'v109-melee-visual-restore'):
            for i, action in enumerate(_GAME_ACTIONS):
                if action[0] == name:
                    _GAME_ACTIONS[i] = (name, fn, args, kwargs)
                    break
            else:
                _GAME_ACTIONS.append((name, fn, args, kwargs))
        else:
            if len(_GAME_ACTIONS) > 8:      # never let a queue grow
                del _GAME_ACTIONS[:-8]
            _GAME_ACTIONS.append((name, fn, args, kwargs))
    _GAME_STATS['posted'] += 1
    return True

def _game_pump():
    """Run whatever a thread queued. Called from the game thread only."""
    if _GAME_PUMP_BUSY[0]:
        return 0
    _GAME_MARK = threading.current_thread().ident
    if _GAME_TID[0] is None:
        _GAME_TID[0] = _GAME_MARK
    _GAME_PUMP_BUSY[0] = True
    ran = 0
    try:
        for _ in range(3):
            with _GAME_ACTIONS_LOCK:
                if not _GAME_ACTIONS:
                    break
                name, fn, args, kwargs = _GAME_ACTIONS.pop(0)
            try:
                if name == 'weapon-scopesync':
                    # rev 30 (vc260): during a gunsmith browse the UI
                    # rebuilds preview cases constantly; each rebuild posted
                    # a full optic apply that fought the UI on the same
                    # thread (debug-15 stalls + logout).  Drop them - the
                    # pump re-applies the whole state once the browse ends.
                    _refit = globals().get('_v218r_refit_active')
                    if callable(_refit) and _refit():
                        _GAME_STATS['dropped'] = \
                            _GAME_STATS.get('dropped', 0) + 1
                        continue
                fn(*args, **kwargs)
                _GAME_STATS['ran'] += 1
                ran += 1
            except Exception as e:
                _GAME_STATS['errors'] += 1
                if _GAME_STATS['last_error'] != repr(e):
                    _GAME_STATS['last_error'] = repr(e)
                    _plog('[THREAD] %s failed: %r' % (name, e))
    finally:
        _GAME_PUMP_BUSY[0] = False
    return ran

def _game_run(name, fn, *args, **kwargs):
    """Run a game call from a safe context.

    On a match the Space post-tick is guaranteed, so queue it. In the lobby
    (or before the tid is known) run it inline - that is what already worked
    there.
    """
    try:
        if _game_on_game_thread() or not _hero_in_match():
            return fn(*args, **kwargs)
    except NameError:
        return fn(*args, **kwargs)
    _plog('[THREAD] %s queued for the game thread' % (name,))
    _game_post(name, fn, *args, **kwargs)
    return None

# v8.30: rescan state for the unlock-hook retry (the names were
# referenced but never defined, so the block silently died).
_unlock_sig = [False]
_unlock_mod_seen = [0]
_emote_hooks_last = [None]


def _unlock_enabled():
    try:
        return bool(sync_attrs.get('bHeroSkinHack', False)
                     or sync_attrs.get('bUnlockWeapons', False)
                     or sync_attrs.get('bUnlockEmotes', False))
    except Exception:
        return False


def _install_unlock_hooks():
    try:
        fn = globals().get('_install_striker_unlock')
        if callable(fn):
            fn()
    except Exception:
        pass
    return 0


def _install_emote_unlock_hooks():
    try:
        fn = globals().get('_v820_install_emote_ownership')
        if callable(fn):
            fn()
        wrapped = globals().get('_v820_owned_wrapped') or set()
        return sorted(wrapped, key=repr)
    except Exception:
        pass
    return []


def _install_hall_item_emote_unlock():
    try:
        fn = globals().get('_v820_install_emote_ownership')
        if callable(fn):
            fn()
    except Exception:
        pass
    return 0


def _process_emote_selection():
    """When the menu changes the emote pick, play it NOW.

    v6.0 only cleared cached state and hoped the next read would pick the new
    value up. Nothing re-reads it, so the doll kept looping the emote it had
    already started - exactly the "same animation whatever I choose" bug.
    v6.1 replays: clear the live model, then start the forced emote on it.
    """
    try:
        if not _emote_gate():
            return False
        cur = _safe_int(sync_attrs.get('iEmoteSel', 0), 0)
        if cur == _emote_sel_seen[0]:
            return False
        _emote_sel_seen[0] = cur
        _plog('[EMOTE] selection idx=%d item=%r name=%r'
              % (cur, _emote_forced(), globals().get('_get_forced_emote_name',
                                                    lambda: None)()))
        replay = globals().get('_emote_replay')
        if callable(replay):
            _game_run('emote-replay', replay)
        return True
    except Exception as e:
        _plog('[EMOTE] selection error=%r' % (e,))
        return False

def _process_equip_nonces(reason='tick'):
    processed = False
    # v5.5: the Striker tab bumps iHeroEquipNonce and nothing used to read it,
    # so equipping a Striker did nothing at all until the lobby was rebuilt.
    try:
        _process_emote_selection()
    except Exception:
        pass
    try:
        _process_debug_requests()
    except Exception:
        pass
    try:
        _auto_debug_tick()
    except Exception:
        pass
    try:
        _auto_avatar_watch()
    except Exception:
        pass
    try:
        # v7.23: v7.22 stopped rescanning once ANYTHING was hooked
        # (`not _UNLOCK_SIG[0]`), so modules that load later - the vault
        # UI with its emote checks - were never wrapped. Rescan whenever
        # the set of loaded gclient modules changes while a switch is on.
        if _unlock_enabled():
            _modn = 0
            for _mn in sys.modules:
                if _mn.startswith('gclient'):
                    _modn += 1
            if (_modn != _unlock_mod_seen[0] or not _UNLOCK_SIG[0]) and \
                    time.time() - _unlock_try_at[0] > 30.0:
                _unlock_try_at[0] = time.time()
                _unlock_mod_seen[0] = _modn
                _install_unlock_hooks()
                _UNLOCK_SIG[0] = True
                _ew = _install_emote_unlock_hooks()
                if _ew != _emote_hooks_last[0]:
                    _emote_hooks_last[0] = list(_ew)
                    _plog('[EMOTE-HOOKS] wrapped=%d %r'
                          % (len(_ew), _ew[:16]))
                _install_hall_item_emote_unlock()
            # v7.30R17: the vault-card getter wrap was v7.30-block code;
            # the ORIGINAL BSB block has none, so there is nothing to
            # retry here.
    except Exception:
        pass
    # v7.30R18: the hero equip branch is GONE. The user wants the striker
    # hack EXACTLY as the original BSB SRC - and the original has NO equip
    # or nudge machinery at all. A pick lands through the BSB hooks on the
    # game's next natural show (switch hero tab / re-enter hall / emote).
    try:
        weapon_nonce = _safe_int(sync_attrs.get('iSkinEquipNonce', 0), 0)
        if weapon_nonce != _weapon_equip_nonce_seen[0]:
            _weapon_equip_nonce_seen[0] = weapon_nonce
            _plog('[WEAPONFX] Equip nonce=%d reason=%s' % (weapon_nonce, reason))
            try:
                globals()['_weaponfx_current_signature'][0] = None
            except Exception:
                pass
            apply_current = globals().get('_apply_current_weapon_skin_effects')
            if callable(apply_current):
                # _treacky_apply_loop runs on a worker thread even during a
                # match.  Calling ChangeWeaponSkin/LoadModelSkin there can
                # terminate the game natively.  Only the established game
                # thread may execute this chain; a worker contributes a
                # coalesced request to _game_pump instead.
                if _game_on_game_thread():
                    apply_current('equip', force_check=True, force_apply=True)
                else:
                    _game_post('weapon-equip', apply_current, 'equip',
                               force_check=True, force_apply=True)
            processed = True
    except Exception as e:
        _plog('[WEAPONFX] Equip process error=%r' % (e,))
    # optimized1: Attachments and Special Optics were removed by request.
    # Their old helpers remain dormant for source compatibility, but no catalog,
    # inject, apply, restore, or enforcement work is dispatched by this loop.
    # Ordinary weapon-skin optics continue through _apply_weapon_case_skin_core.
    return processed
