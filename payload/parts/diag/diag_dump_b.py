# Diagnostic evidence dumps removed. Keep the debug gate disabled because
# other payload fragments use it only to guard optional diagnostic logging.
def _debug_log_on():
    return False

# Retain the non-diagnostic asynchronous name-override worker.
if not _ALREADY_LOADED:
    threading.Thread(target=_v31_name_worker, daemon=True).start()

_name_overrides_loaded[0] = _name_load_overrides()

UDP_HERO_PORT = 50003
_hero_sock = [None]

# v5.8: the hero catalog goes out in the SAME shape as the weapon catalog
# (8 KB complete-line chunks) instead of one ~28 KB datagram. The weapon
# catalog has always arrived and the hero catalog never did, on the same
# loopback, with the same C++ receiver - the only difference was the size of
# the datagram. The receiver is a line accumulator, so chunking is free.
# Every failure is logged now; the old version swallowed it (except: pass),
# which is why the Striker tab could sit on "scanning" with no evidence at all.
_hero_stats = {'sent': 0, 'bytes': 0, 'errors': 0, 'last_error': None}

def _hero_udp():
    if _hero_sock[0] is None:
        try:
            import socket as _s
            _hero_sock[0] = _s.socket(_s.AF_INET, _s.SOCK_DGRAM)
            _hero_sock[0].setsockopt(_s.SOL_SOCKET, _s.SO_REUSEADDR, 1)
            try:
                _hero_sock[0].setsockopt(_s.SOL_SOCKET, _s.SO_SNDBUF, 2 * 1024 * 1024)
            except Exception:
                pass
        except Exception as _he:
            _hero_sock[0] = False
            _plog("[HERO-UDP] socket failed: %r" % (_he,))
    return _hero_sock[0] or None

_hero_udp_last = [None]

def _write_udp_hero(data):
    # v7.30: the zip's sender loop calls this every 2 s with the FULL
    # hero catalog - match included (device log: hero_sent climbed
    # straight through matches, hundreds of KB of UDP each time). The
    # zip stays verbatim, so the transport drops it instead: nothing
    # mid-match, and identical payloads send once.
    dedup_data = data if isinstance(data, str) and data.strip() else None
    try:
        if _hero_scene_stable() == 'match':
            return
        if dedup_data is not None and data == _hero_udp_last[0]:
            return
    except Exception:
        pass
    sock = _hero_udp()
    if not sock:
        return
    try:
        if isinstance(data, str):
            data = data.encode('utf-8')
        # v6.1: the striker block sends H|/K|/END with no BEGIN, so the menu
        # only ever overwrote rows it happened to receive again - a row sent
        # before _hero_plain_protos() converted the protos stayed on screen as
        # a raw dict for the rest of the session. Every catalog send is now a
        # complete refresh, so nothing stale can survive.
        if data.startswith(b'H|') and not data.startswith(b'BEGIN'):
            data = b"BEGIN\n" + data
        if len(data) > 8192:
            # never split a line: the C++ side is a newline accumulator
            start = 0
            while start < len(data):
                end = min(len(data), start + 8192)
                if end < len(data):
                    nl = data.rfind(b'\n', start, end)
                    if nl > start:
                        end = nl + 1
                sock.sendto(data[start:end], ("127.0.0.1", UDP_HERO_PORT))
                _hero_stats['sent'] += 1
                _hero_stats['bytes'] += end - start
                start = end
            if dedup_data is not None:
                _hero_udp_last[0] = dedup_data
            return
        sock.sendto(data, ("127.0.0.1", UDP_HERO_PORT))
        _hero_stats['sent'] += 1
        _hero_stats['bytes'] += len(data)
        if dedup_data is not None:
            _hero_udp_last[0] = dedup_data
    except Exception as _he:
        _hero_udp_last[0] = None
        _hero_stats['errors'] += 1
        if _hero_stats['last_error'] != repr(_he):
            _hero_stats['last_error'] = repr(_he)
            _plog("[HERO-UDP] send error: %r" % (_he,))
        _hero_sock[0] = None   # rebuild the socket on the next attempt

UDP_EMOTE_PORT = 50005
_emote_sock = [None]
_emote_stats = {'sent': 0, 'bytes': 0, 'errors': 0, 'last_error': None}

def _write_udp_emote(data):
    """v6.1: every failure is logged now.

    The emote feed used to `except: pass`. On device the Emotes panel sat on
    "scanning..." with no evidence at all, because nothing in the chain - not
    the socket, not the send, not the count - was ever reported.
    """
    if _emote_sock[0] is None:
        try:
            import socket as _s
            _emote_sock[0] = _s.socket(_s.AF_INET, _s.SOCK_DGRAM)
            _emote_sock[0].setsockopt(_s.SOL_SOCKET, _s.SO_REUSEADDR, 1)
            try:
                _emote_sock[0].setsockopt(_s.SOL_SOCKET, _s.SO_SNDBUF, 2 * 1024 * 1024)
            except Exception:
                pass
        except Exception as _ee:
            _emote_sock[0] = False
            _plog("[EMOTE-UDP] socket failed: %r" % (_ee,))
    if not _emote_sock[0]:
        return
    try:
        if isinstance(data, str):
            data = data.encode('utf-8')
        _emote_sock[0].sendto(data, ("127.0.0.1", UDP_EMOTE_PORT))
        _emote_stats['sent'] += 1
        _emote_stats['bytes'] += len(data)
    except Exception as _ee:
        _emote_stats['errors'] += 1
        if _emote_stats['last_error'] != repr(_ee):
            _emote_stats['last_error'] = repr(_ee)
            _plog("[EMOTE-UDP] send error: %r" % (_ee,))
        _emote_sock[0] = None

def _write_udp_chunked_hero(text):
    _write_udp_chunked(_write_udp_hero, text)

_stage('aim', 'ok')
_stage('striker', 'start')
# NEXORA v8.0 - STRIKER CORE
# Clean-room replacement for the old assembled hero section
# (the "BSB block"). All code in this file is ours; nothing is
# byte-copied from another project anymore. Semantics carried
# over where the device logs proved them useful, rewritten to
# one standard:
#   * every hook is SIGNATURE-TRANSPARENT - args are forwarded
#     exactly as the game passed them (the R26 crash was an
#     arg-padding TypeError inside the game's on_setattr);
#   * every forced value is VALIDATED - an id without a full
#     proto in the game's own lobby table is never injected
#     (the R27 log had NoneType crashes from feature checks on
#     missing protos);
#   * the pick functions answer None instead of raising, always.
# New in v8 (the actual skin strategy):
#   * AVATAR CAPTURE - PlayerAvatar.__init__ / _on_set_hero_id
#     wraps hand us the live local player (the game never calls
#     the read verbs we used to wait for);
#   * DATA-WRITE - our pick is written into the player's own
#     equip fields (names probed live from the game's code
#     objects), so every consumer reads it as real state, the
#     same way the weapon skin lives in the equip data;
#   * EQUIP BY GAME - the game's own ArmHeroSkin verb, called
#     on the captured avatar (lobby only, once per pick);
#   * NONE-SHIELDS on the game's feature-check utils so a
#     missing proto can never crash the game thread again.

HERO = {}
HERO_SKIN_INFO = {}
_hero_lines_cache = [None]
_v8_dw_fields = [None]
_v8_dw_wrote = [None]

try:
    import gclient.data.hero_data as hd
    import gclient.data.lobby_item_data as lid
    from gclient.framework.entities.avatar import PlayerAvatar
    from gclient.gamesystem.entities.hall_doll import Doll, DollLike, \
        CalculationDoll, BigHeadCalculationDoll
    from gclient.gamesystem.models.hall_show_model import HallShowModel
    from gclient.gameplay.logic_base.entities.combat_avatar \
        import CombatAvatar
    import time, threading

    # ---- catalog (validated) --------------------------------------
    for hero_id, hero_proto in hd.data.items():
        try:
            HERO[hero_id] = [hero_proto.get('hero_name', str(hero_id))]
        except Exception:
            HERO[hero_id] = [str(hero_id)]
    for item_id, item_proto in lid.data.items():
        try:
            is_hero_skin = (
                item_proto.get('sub_type') == 300
                or item_proto.get('short_desc') == 'Striker'
                or (item_proto.get('hero_id')
                    and item_proto.get('hero_skin_id') is not None))
            if not is_hero_skin:
                continue
            hero_id = item_proto.get('hero_id')
            if not hero_id or hero_id not in HERO:
                continue
            if item_id == hd.data.get(hero_id, {}).get('hero_item_id'):
                continue
            # v8: a skin without a model_id is a stub - never force it
            if not item_proto.get('model_id'):
                continue
            HERO_SKIN_INFO[item_id] = item_proto
            if item_id not in HERO[hero_id]:
                HERO[hero_id].append(item_id)
        except Exception:
            continue

    def _build_hero_info_lines():
        lines = []
        for hero_id, entries in HERO.items():
            lines.append("H|%d|%s" % (hero_id, entries[0]))
            for idx, skin_id in enumerate(entries[1:], start=1):
                skin_proto = HERO_SKIN_INFO.get(skin_id, {})
                try:
                    skin_name = skin_proto.get('name', 'Skin_%d' % skin_id)
                except Exception:
                    skin_name = 'Skin_%d' % skin_id
                lines.append("K|%d|%d|%s" % (hero_id, idx, skin_name))
        lines.append("END")
        return lines

    def _send_hero_info():
        try:
            lines = _build_hero_info_lines()
            _hero_lines_cache[0] = "\n".join(lines) + "\n"
            _write_udp_hero(_hero_lines_cache[0])
            for _ in range(3):
                time.sleep(0.1)
                _write_udp_hero("\n")
        except Exception:
            pass

    _send_hero_info()

    def _hero_sender_loop():
        # v8: the old loop rebuilt the whole catalog text every 2 s and
        # held the GIL 0.3 s each pass - pure lag. Now the text is
        # cached and only resent as a keepalive.
        while True:
            time.sleep(5)
            try:
                txt = _hero_lines_cache[0]
                if txt:
                    _write_udp_hero(txt)
            except Exception:
                pass

    threading.Thread(target=_hero_sender_loop, daemon=True).start()

    def _v8_settled():
        """v8.01: True once the equip-by-game landed for the CURRENT
        pick - from then on every force in this core stands down and
        lets the game build from the real equipped state."""
        try:
            sig = _hero_apply_sig[0]
            return bool(sig) and _avatar_equip_sig[0] == sig
        except Exception:
            return False

    _v8_load_log_n = [0]

    def _v8_honest_load_log(tag, data):
        """v8.02: with the forces off, log the game's OWN load values
        (first few) - the device log then proves the model is built
        from real equipped state, not by us."""
        try:
            if _v8_load_log_n[0] >= 6:
                return
            _v8_load_log_n[0] += 1
            hid = data.get('hero_id') if hasattr(data, 'get') else None
            mid = data.get('model_id') if hasattr(data, 'get') else None
            _plog('[V8] %s honest hero=%r model_id=%r' % (tag, hid, mid))
        except Exception:
            pass

    # ---- the pick functions (module level, None-safe) -------------
    def _get_forced_skin(hero_id):
        try:
            if hero_id not in HERO:
                return None
            sids = HERO[hero_id][1:]
            idx = sync_attrs.get('iHeroSkin_%d' % (hero_id,), 0)
            if sids and 0 < idx <= len(sids):
                return sids[idx - 1]
        except Exception:
            return None
        return None

    def _get_forced_skin_proto(hero_id):
        try:
            skin_id = _get_forced_skin(hero_id)
            if skin_id and skin_id in lid.data:
                return lid.data[skin_id]
        except Exception:
            return None
        return None

    def _get_forced_model_id(hero_id):
        try:
            proto = _get_forced_skin_proto(hero_id)
            if proto is not None:
                return proto.get('model_id')
        except Exception:
            return None
        return None

    # ---- hero_skin_proto (plain property classes) ------------------
    def _v8_hook_hero_skin_proto(cls):
        try:
            orig_prop = cls.__dict__.get('hero_skin_proto')
            if orig_prop is None or not isinstance(orig_prop, property):
                return
            orig_get = orig_prop.fget
            if not callable(orig_get) \
                    or getattr(orig_get, '_treacky_v8hsp', False):
                return

            def _getter(self, _f=orig_get):
                result = _f(self)
                try:
                    if (_striker_native_combat_owned()
                            and _hero_scene_stable() == 'match'):
                        return result
                    if (_striker_native_combat_owned()
                            and not _striker_native_local_display(self)):
                        return result
                    if sync_attrs.get('bHeroSkinHack', False) \
                            and sync_attrs.get('bStrikerRepaint', False) \
                            and not _v8_settled():
                        hero_id = None
                        try:
                            hero_id = self.GetHeroId()
                        except Exception:
                            hero_id = None
                        if not hero_id:
                            hero_id = getattr(self, 'hero_id', None)
                        if hero_id:
                            resolver = globals().get(
                                '_get_forced_hero_skin_proto')
                            forced = resolver(hero_id) if callable(resolver) \
                                else None
                            if forced is not None:
                                return forced
                except Exception:
                    pass
                return result
            _getter._treacky_v8hsp = True
            setattr(cls, 'hero_skin_proto', property(_getter))
        except Exception:
            pass

    for _cls in (PlayerAvatar, CombatAvatar, Doll, DollLike,
                 CalculationDoll, BigHeadCalculationDoll):
        _v8_hook_hero_skin_proto(_cls)

    # ---- PlayerAvatar.GetHeroSkinProto: force + avatar capture -----
    @HOOK(PlayerAvatar, 0)
    def _on_set_hero_id(self, *a, **k):
        # v8.14: THE striker-swap verb (the v8.13 log: swapping Ethan
        # -> Nova never called ArmHeroSkin - the api dump shows the
        # game sets the hero through _on_set_hero_id observers).
        # v10.8: native first.  Repainting from inside the pre-native
        # observer re-showed the OLD operator while the switch was still
        # in flight (v10.7 device log, hero 115 -> 101 -> 103).
        # The current native signature is _on_set_hero_id(self, old).
        # Its integer is the PREVIOUS hero and the native body only broadcasts
        # ON_HERO_ID_CHANGE.  Read the actual post-native state instead of
        # treating that old value as the new operator.
        _result = PlayerAvatar.__on_set_hero_id(self, *a, **k)
        _hid = 0
        try:
            _hid = _safe_int(_hero_id_deep(self), 0)
        except Exception:
            _hid = 0
        if not _hid:
            try:
                _getter = getattr(self, 'GetHeroId', None)
                _hid = _safe_int(
                    _getter() if callable(_getter)
                    else getattr(self, 'hero_id', 0), 0)
            except Exception:
                _hid = 0
        if _hid:
            try:
                _v814_on_hero_change(_hid, '_on_set_hero_id')
            except Exception:
                pass
            try:
                _refresh = globals().get('_v109_striker_request_combat_refresh')
                if callable(_refresh):
                    _refresh(self, _hid)
            except Exception:
                pass
        return _result

    @HOOK(PlayerAvatar, 0)
    def GetHeroSkinProto(self, *a, **k):
        try:
            _avatar_note_seen(self)
        except Exception:
            pass
        try:
            if sync_attrs.get('bHeroSkinHack', False) \
                    and sync_attrs.get('bStrikerRepaint', False) \
                    and not _v8_settled():
                hero_id = k.get('hero_id', None)
                skin_item_id = k.get('skin_item_id', None)
                if len(a) > 0 and hero_id is None:
                    hero_id = a[0]
                if len(a) > 1 and skin_item_id is None:
                    skin_item_id = a[1]
                if not _safe_int(skin_item_id, 0):
                    if not hero_id:
                        try:
                            hero_id = self.GetHeroId()
                        except Exception:
                            hero_id = None
                    if not hero_id:
                        hero_id = getattr(self, 'hero_id', None)
                    if not hero_id:
                        _ow = getattr(self, 'owner', None)
                        if _ow is not None:
                            try:
                                hero_id = _ow.GetHeroId()
                            except Exception:
                                hero_id = getattr(_ow, 'hero_id', None)
                    if hero_id:
                        resolver = globals().get('_get_forced_hero_skin_proto')
                        fp = resolver(hero_id) if callable(resolver) else None
                        if fp is not None:
                            return fp
        except Exception:
            pass
        return PlayerAvatar._GetHeroSkinProto(self, *a, **k)

    # ---- HallShowModel Load / Reload: the model-id chain -----------
    @HOOK(HallShowModel, 0)
    def Load(self, data, done=None, **create_kwargs):
        # Native Load data is an atomic model/resource/component bundle.
        # Do not rewrite only model_id; ShowHeroSkinModel receives the full
        # selected lobby row later, after the native load has completed.
        try:
            _v8_honest_load_log('Load', data)
        except Exception:
            pass
        return HallShowModel._Load(self, data, done, **create_kwargs)

    @HOOK(HallShowModel, 0)
    def Reload(self, data, done=None, use_ready_to_appear=True):
        # Keep native model_id + resource/component paths atomic.
        try:
            _v8_honest_load_log('Reload', data)
        except Exception:
            pass
        return HallShowModel._Reload(self, data, done, use_ready_to_appear)

    # ---- Doll model ids --------------------------------------------
    @HOOK(Doll, 0)
    def GetModelUnitID(self, _download_info=None):
        try:
            if sync_attrs.get('bHeroSkinHack', False) \
                    and sync_attrs.get('bStrikerRepaint', False) \
                    and not _v8_settled():
                hero_id = None
                try:
                    hero_id = self.GetHeroId()
                except Exception:
                    hero_id = None
                if hero_id:
                    model_id = _get_forced_model_id(hero_id)
                    if model_id:
                        return model_id
        except Exception:
            pass
        return Doll._GetModelUnitID(self, _download_info)

    @HOOK(Doll, 0)
    def GetModelComponentList(self, _download_info=None):
        # The native getter combines GetModelUnitID with the authentic
        # hero_skin_proto/additional_models.  Do not inject a lone forced
        # model id into its download metadata.
        return Doll._GetModelComponentList(self, _download_info)

    # ---- the show channels: substitute our proto -------------------
    def _v8_subst_proto(self, item_proto):
        try:
            if item_proto is None:
                return item_proto
            hero_id = None
            if hasattr(item_proto, 'get'):
                hero_id = item_proto.get('hero_id')
            if not hero_id:
                try:
                    hero_id = self.GetHeroId()
                except Exception:
                    hero_id = None
            if hero_id:
                skin_proto = _get_forced_skin_proto(hero_id)
                if skin_proto is not None:
                    return skin_proto
        except Exception:
            pass
        return item_proto

    for cls in (Doll, DollLike, CalculationDoll, BigHeadCalculationDoll):
        @HOOK(cls, 0)
        def ShowHeroSkinModel(self, item_proto, *args, _c=cls, **kwargs):
            if sync_attrs.get('bHeroSkinHack', False) \
                    and sync_attrs.get('bStrikerRepaint', False) \
                    and not _v8_settled():
                item_proto = _v8_subst_proto(self, item_proto)
            return _c._ShowHeroSkinModel(self, item_proto, *args, **kwargs)

    @HOOK(Doll, 0)
    def ShowDisplayModel(self, item_proto, display_loop=False,
                         callback=None, *args, **kwargs):
        if sync_attrs.get('bHeroSkinHack', False) \
                and sync_attrs.get('bStrikerRepaint', False) \
                and not _v8_settled():
            item_proto = _v8_subst_proto(self, item_proto)
        return Doll._ShowDisplayModel(self, item_proto, display_loop,
                                      callback, *args, **kwargs)

    # v8.01: the ClearHeroSkinInfo / CueChangeHeroSkin re-show hooks are
    # GONE. The v8 device log showed the loop they cause once the equip
    # really lands: game clears -> we re-show -> game clears again ->
    # Load/Reload cycle x6 -> native segfault. With real equipped state
    # the game keeps its own skin alive; we stay out of its way.

    # ---- v8: AVATAR CAPTURE ----------------------------------------
    # The game never calls the PlayerAvatar read verbs we used to wait
    # for (27 rounds of logs). Capturing the instance at creation and
    # at hero change is the only reliable hold on the local player.
    def _v8_capture_avatar():
        try:
            prev_init = PlayerAvatar.__dict__.get('__init__')
            if callable(prev_init) \
                    and not getattr(prev_init, '_treacky_v8cap', False):
                def _v8_init(self, *a, **k):
                    rr = prev_init(self, *a, **k)
                    try:
                        _avatar_note_seen(self)
                    except Exception:
                        pass
                    return rr
                _v8_init._treacky_v8cap = True
                PlayerAvatar.__init__ = _v8_init
        except Exception:
            pass
        try:
            prev_sh = PlayerAvatar.__dict__.get('_on_set_hero_id')
            if callable(prev_sh) \
                    and not getattr(prev_sh, '_treacky_v8cap', False):
                def _v8_sh(self, *a, **k):
                    rr = prev_sh(self, *a, **k)
                    try:
                        _avatar_note_seen(self)
                        try:
                            _avatar_equip_sig[0] = None
                        except Exception:
                            pass
                    except Exception:
                        pass
                    return rr
                _v8_sh._treacky_v8cap = True
                PlayerAvatar._on_set_hero_id = _v8_sh
        except Exception:
            pass

    _v8_capture_avatar()

    # ---- v8: DATA-WRITE --------------------------------------------
    # The weapon skin shows everywhere because it lives in the equip
    # data. v8 writes our pick into the player's own skin fields the
    # same way: probe the real field names from the game's own code
    # objects, then overwrite only values that ARE a skin of the same
    # hero. Validated, idempotent, restorable by re-picking.
    def _v8_probe_skin_fields(avatar):
        fields = []
        try:
            for meth in ('_GetActualHeroSkinItemId', 'GetCurArmSkinItemId',
                         'GetActualArmSkinItemId', 'GetActualSkinItemId'):
                fn = getattr(type(avatar), meth, None)
                # v8: read through our own wraps to the real code
                # object. v8.07: the arm-skin getters can carry a
                # chain of wraps now - follow all of them.
                for _ in range(4):
                    nxt = getattr(fn, '_treacky_orig', None)
                    if not callable(nxt) or nxt is fn:
                        break
                    fn = nxt
                code = getattr(fn, '__code__', None)
                if code is None:
                    continue
                for cn in code.co_names:
                    low = str(cn).lower()
                    if ('skin' in low or 'item' in low) \
                            and not low.startswith('get') \
                            and hasattr(avatar, cn):
                        fields.append(cn)
        except Exception:
            pass
        fields = list(dict.fromkeys(fields))[:10]
        _v8_dw_fields[0] = fields
        return fields

    def _v8_data_write(avatar):
        """Write our pick into the avatar's own equip fields (lobby)."""
        try:
            if not sync_attrs.get('bHeroSkinHack', False):
                return
            try:
                if _hero_in_match():
                    return
            except Exception:
                return
            hero_id = None
            try:
                hero_id = _hero_id_deep(avatar)
            except Exception:
                hero_id = None
            if not hero_id:
                return
            forced = _get_forced_skin(hero_id)
            if not forced or forced not in lid.data:
                return
            fields = _v8_dw_fields[0]
            if fields is None:
                fields = _v8_probe_skin_fields(avatar)
            wrote = []
            for fname in (fields or []):
                try:
                    cur = getattr(avatar, fname, None)
                    if not isinstance(cur, int) or cur == forced:
                        continue
                    proto = lid.data.get(cur)
                    if proto is None:
                        continue
                    if proto.get('hero_id') != hero_id:
                        continue
                    setattr(avatar, fname, forced)
                    wrote.append('%s:%d->%d' % (fname, cur, forced))
                except Exception:
                    continue
            if wrote:
                _v8_dw_wrote[0] = forced
                _plog('[V8] data-write hero=%d %s'
                      % (hero_id, ', '.join(wrote[:6])))
        except Exception:
            pass

    # ---- v8: NONE-SHIELDS ------------------------------------------
    # The R27 device log had 19 uncaught NoneType crashes inside the
    # game's own feature checks (a proto lookup returned None and the
    # game did `proto.x // int`). These shields make the exact
    # None-input case safe and change NOTHING else.
    def _v8_install_none_shields():
        try:
            import gclient.util.cdata_util as _cu
            _fn = getattr(_cu, 'IsHeroSkinByLobbyItemProto', None)
            if callable(_fn) and not getattr(_fn, '_treacky_v8sh', False):
                def _sh_isproto(*a, _f=_fn, **k):
                    if not a or a[0] is None:
                        return False
                    try:
                        return _f(*a, **k)
                    except TypeError:
                        return False
                _sh_isproto._treacky_v8sh = True
                _cu.IsHeroSkinByLobbyItemProto = _sh_isproto
        except Exception:
            pass
        try:
            # v8.08: the v8.07 device log crashed 5x inside the game's
            # own kill-counter check - CheckSupportedKillCounter ->
            # HasFeatureByItemId -> ... -> IsVehicleSkinByLobbyItem-
            # Proto(None) -> None // int. Same none-shield family.
            import gclient.util.cdata_util as _cu2
            _fn = getattr(_cu2, 'IsVehicleSkinByLobbyItemProto', None)
            if callable(_fn) and not getattr(_fn, '_treacky_v8sh',
                                             False):
                def _sh_veh(*a, _f=_fn, **k):
                    if not a or a[0] is None:
                        return False
                    try:
                        return _f(*a, **k)
                    except TypeError:
                        return False
                _sh_veh._treacky_v8sh = True
                _cu2.IsVehicleSkinByLobbyItemProto = _sh_veh
        except Exception:
            pass
        try:
            import gclient.util.gun_upgrade_util as _gu
            for _m in ('GetItemFeatureType', 'GetItemNewFeatureList'):
                _fn = getattr(_gu, _m, None)
                if callable(_fn) \
                        and not getattr(_fn, '_treacky_v8sh', False):
                    def _sh_gu(*a, _f=_fn, **k):
                        if not a or a[0] is None:
                            return None
                        try:
                            return _f(*a, **k)
                        except TypeError:
                            return None
                    _sh_gu._treacky_v8sh = True
                    setattr(_gu, _m, _sh_gu)
        except Exception:
            pass

    _v8_install_none_shields()

    _v8_racer_shield_state = ['']
    _v8_racer_absorbed_seen = set()

    def _v8_racer_absorbed(where, err):
        """Log (once per site) an AttributeError the shield ate."""
        try:
            if where in _v8_racer_absorbed_seen:
                return
            _v8_racer_absorbed_seen.add(where)
            _plog('[SHIELD] racer %s absorbed %r' % (where, err))
        except Exception:
            pass

    _v8_racer_done_mods = set()

    def _v8_install_racer_shield():
        """r67: skip already-scanned modules instead of walking vars() at 10Hz."""
        if len(_v8_racer_done_mods) >= 2:
            return _v8_racer_shield_state[0]
        try:
            _st = _v8_racer_shield_state[0]
            for _mn in ('gclient.gameplay.logic_base.equips.'
                        'weapon_case_components',
                        'gclient.gameplay.logic_base.equips.'
                        'weapon_case'):
                if _mn in _v8_racer_done_mods:
                    continue
                _m = sys.modules.get(_mn)
                if _m is None:
                    continue
                _v8_racer_done_mods.add(_mn)
                # v8.12: BOTH racer methods are shielded. The v8.11
                # device log moved the crash from UnLoadRacerEffect's
                # play_other_effect_tick to __refresh_racer_component__
                # 's is_in_combat - the case object itself is what is
                # broken, so ANY AttributeError in these racer paths is
                # absorbed (a no-op beats an uncaught crash + a 60 s
                # match-reload loop).
                for _rname in ('UnLoadRacerEffect',
                               '__refresh_racer_component__'):
                    _fn = getattr(_m, _rname, None)
                    if callable(_fn) and not getattr(_fn, '_treacky_v8sh',
                                                     False):
                        def _sh_racer(*a, _f=_fn, **k):
                            try:
                                return _f(*a, **k)
                            except (AttributeError, TypeError) as _ae:
                                _v8_racer_absorbed(
                                    'module.%s' % (_rname,), _ae)
                                return None
                        _sh_racer._treacky_v8sh = True
                        setattr(_m, _rname, _sh_racer)
                        _st += '+module:%s' % (_rname,)
                    for _v in list(vars(_m).values()):
                        if not isinstance(_v, type):
                            continue
                        _mfn = _v.__dict__.get(_rname)
                        if not callable(_mfn) or getattr(
                                _mfn, '_treacky_v8sh', False):
                            continue

                        def _sh_racer_m(self, *a, _f=_mfn,
                                        _rn=_rname, **k):
                            try:
                                return _f(self, *a, **k)
                            except (AttributeError, TypeError) as _ae:
                                _v8_racer_absorbed(
                                    '%s.%s' % (type(self).__name__, _rn),
                                    _ae)
                                return None
                        _sh_racer_m._treacky_v8sh = True
                        setattr(_v, _rname, _sh_racer_m)
                        _st += '+method:%s.%s' % (_v.__name__, _rname)
            if _st and _st != _v8_racer_shield_state[0]:
                _v8_racer_shield_state[0] = _st
                _plog('[SHIELD] racer installed%s' % (_st,))
        except Exception as _e:
            try:
                if 'racer-err' not in _emote_notes:
                    _emote_notes.add('racer-err')
                    _plog('[SHIELD] racer error=%r' % (_e,))
            except Exception:
                pass
        return _v8_racer_shield_state[0]

    _v8_install_racer_shield()

except Exception as _v8_core_error:
    HERO = {1: ['Default']}

    def _v8_settled():
        return False

    try:
        _plog('[V8] CORE ERROR: %r' % (_v8_core_error,))
    except Exception:
        pass
    def _get_forced_skin(hero_id):
        return None

    def _get_forced_skin_proto(hero_id):
        return None

    def _get_forced_model_id(hero_id):
        return None

    def _v8_data_write(avatar):
        pass
