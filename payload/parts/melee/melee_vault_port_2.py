
def _v2105_melee_render(item_id, owner):
    """Guarded replacement for the retired v2.104 melee hook.

    Targets the ACTUAL local owner from _v109_melee_active_visual() - the
    genuine-GUID, authentic-backpack scope (PlayerCombatAvatarShootingRange
    in the Range, NOT a detached/hall object).  Accepts cases ONLY through
    the official registry-class compatibility check for the genuine equip id.
    Repairs missing cases ONLY through official incremental refresh.  Drives
    official no-arg model/attachment channels and ONE official
    OnWeaponListChanged rebuild.  No case field writes, no bare ShowModel,
    no invented GUID / class / id / animation.
    """
    now = time.time()
    if _V2105_BUSY[0] or now - _V2105_MELEE[0] < 0.35:
        return []
    _V2105_MELEE[0] = now
    _V2105_BUSY[0] = True
    try:
        active = globals().get('_v109_melee_active_visual')
        if not callable(active):
            return []
        try:
            scope = active()
        except Exception:
            return []
        if not scope or len(scope) < 3:
            return []
        player, backpack, record = scope[0], scope[1], scope[2]
        if player is None or backpack is None or not _v2105_mapping(record):
            return []
        live = False
        try:
            live = _v2105_not_detached(player)
        except Exception:
            live = False
        if not live:
            try:
                guid_probe = record.get('new_guid')
                want = record.get('new_item')
                if guid_probe and want is not None:
                    held = _v109_melee_visual_get(backpack, guid_probe)
                    live = held is want
            except Exception:
                live = False
        if not live:
            _v2105_note('melee-detached',
                        '[V2105FIX] active melee owner really is detached '
                        '(backpack no longer holds the record item); '
                        'render deferred', 2)
            return []
        guid = record.get('new_guid')
        new_item = record.get('new_item')
        if not guid or new_item is None:
            return []
        try:
            cur_melee_fn = getattr(backpack, 'GetMeleeWeapon', None)
            cur_melee_guid = cur_melee_fn() if callable(cur_melee_fn) else None
            if cur_melee_guid and cur_melee_guid != guid:
                return []
        except Exception:
            pass
        equip_id = (_v2105_int(getattr(new_item, 'display_equip_id', 0), 0)
                    or _v2105_int(getattr(new_item, 'equip_id', 0), 0))
        if not equip_id:
            return []
        target_fn = globals().get('_v109_melee_visual_target_classes')
        if callable(target_fn):
            try:
                pair = target_fn(equip_id)
                expected = pair[0] if pair else None
                replay = pair[1] if pair and len(pair) > 1 else None
            except Exception:
                expected, replay = None, None
        else:
            expected, replay = None, None
        compatible = globals().get('_v109_melee_visual_case_compatible')
        cases = _v2105_melee_cases(player, guid, expected, replay,
                                   compatible)
        if not cases:
            repair = globals().get('_v109_melee_visual_repair_cases')
            if callable(repair):
                try:
                    repair(player, reason='v2105-render')
                except Exception as exc:
                    _v2105_note('melee-repair',
                                '[V2105FIX] official incremental case repair '
                                'declined %s' % type(exc).__name__, 1)
            cases = _v2105_melee_cases(player, guid, expected, replay,
                                       compatible)
        if not cases:
            _v2105_note('melee-no-case',
                        '[V2105FIX] Range/Vault melee equip=%d owner=%s has '
                        'no official class-compatible genuine-GUID case; '
                        'no case invented, no bare ShowModel, no field write '
                        '(device proof pending)'
                        % (equip_id, type(player).__name__), 3)
            return []
        used = []
        for case in cases:
            _v64_drive_melee_channels(case, used, _v2105_note, 'melee-')
        refresh = globals().get('_v109_melee_visual_refresh')
        if callable(refresh):
            try:
                if refresh(player):
                    used.append('OnWeaponListChanged')
            except Exception:
                pass
        _v2105_note('melee-render',
                    '[V2105FIX] official Range melee render owner=%s '
                    'equip=%d guid-preserved cases=%d channels=%r '
                    '(official registry classes + incremental refresh only; '
                    'no invented class/id/animation; device proof pending)'
                    % (type(player).__name__, equip_id, len(cases),
                       tuple(used[:14])), 3)
        return used
    finally:
        _V2105_BUSY[0] = False

_v2105_orig_present_evo = globals().get('_v2104_present_evo')
_v2105_orig_melee_model = globals().get('_v2104_melee_model')
_v2105_orig_melee_visual_apply = globals().get(
    '_v2104_base_melee_visual_apply')
_v2105_orig_core_plog = globals().get('_v2104_core_plog')

_v2104_present_evo = _v2105_present_evo
_v2104_melee_model = _v2105_melee_render
if callable(_v2105_orig_melee_visual_apply):
    _v109_melee_visual_apply = _v2105_orig_melee_visual_apply
if callable(_v2105_orig_core_plog):
    _v2103_base_plog = _v2105_orig_core_plog
_V2105_RETIRED[0] = bool(callable(_v2105_orig_present_evo)
                         and callable(_v2105_orig_melee_model))

_v2105_core_log('[V2105FIX] corrective layer ready %s (integer-as-proto and '
                'bare no-arg ShowModel hooks RETIRED; mapping-shaped official '
                'Striker skin render + class-compatible GUID-preserving '
                'Range melee rebuild; full diagnostics restored; device '
                'acceptance open)' % _V2105_TAG)
_v2105_core_log('[V2105FIX] v2.102/v2.103/v2.104 DEVICE ACCEPTANCE FAILED; '
                'fresh levi_debug-4.txt shows 7 uncaught crashes and 12 '
                'int.get errors introduced by v2.104; this build is a '
                'CANDIDATE, not a fix claim')
# <<< V2105_CONTEXT_BLOCK_END

# >>> V2106_CONTEXT_BLOCK_START

_V2106_TAG = 'NEXORA-V2106-OWNER-CASE-RELOAD-FIX-v10.12.3-scopesync3'
_V2106_NOTES = {}
_V2106_FPS = [0.0]
_V2106_FORM = [0.0]
_V2106_COALESCE_WINDOW = 0.25
_V2106_RETIRED = [False]

def _v2106_log(msg):
    fn = globals().get('_v2105_core_log')
    if callable(fn):
        try:
            fn(msg)
            return
        except Exception:
            pass
    fn2 = globals().get('_v2103_base_plog')
    if callable(fn2):
        try:
            fn2(msg)
        except Exception:
            pass

def _v2106_note(key, msg, limit=2):
    """Bounded, de-duplicated diagnostics; never a per-frame log stream."""
    try:
        count = _V2106_NOTES.get(key, 0)
        if count >= limit:
            return
        if len(_V2106_NOTES) >= 64 and key not in _V2106_NOTES:
            for old in list(_V2106_NOTES.keys())[:16]:
                _V2106_NOTES.pop(old, None)
        _V2106_NOTES[key] = count + 1
        _v2106_log(msg)
    except Exception:
        pass

def _v2106_live_owner(obj):
    """True only for a live owner the GAME'S OWN resolvers identify as local.

    v2.105 demanded GetHeroId / hero_id / GetHeroSkinProto on the object.  The
    real local PlayerCombatAvatarShootingRange exposes none of them, so every
    render was deferred.  Here every acceptance path is an official predicate
    or an official getter; no owner object is ever constructed or guessed.
    """
    if obj is None:
        return False
    try:
        if getattr(obj, 'is_destroyed', False):
            return False
        if getattr(obj, 'detached', False):
            return False
    except Exception:
        return False

    for name in ('_v2102_local_ok', '_striker_is_local'):
        fn = globals().get(name)
        if callable(fn):
            try:
                if fn(obj):
                    return True
            except Exception:
                pass

    cav = globals().get('_v2103_local_cav')
    if callable(cav):
        try:
            if cav() is obj:
                return True
        except Exception:
            pass

    player_fn = globals().get('_v109_melee_visual_player')
    if callable(player_fn):
        try:
            root, player = player_fn()
            if player is not None and player is obj:
                return True
        except Exception:
            pass

    hero = globals().get('_hero_id_deep')
    if callable(hero):
        try:
            if _v2105_int(hero(obj), 0):
                return True
        except Exception:
            pass
    if _v2105_hero_id(obj):
        return True
    if callable(getattr(obj, 'GetHeroSkinProto', None)):
        return True

    combat = None
    cav_fn = globals().get('_v2102_local_cav')
    if callable(cav_fn):
        try:
            combat = cav_fn()
        except Exception:
            combat = None
    if combat is None and callable(getattr(obj, 'GetActualSkinItemId', None)) \
            and callable(getattr(obj, 'ChangeArmClothes', None)):
        return True
    return False

def _v2106_case_supported(case):
    """Official same-case contract without the 'heirloom' name veto.

    The final v2.105 session resolves target_class to
    'HeirloomCase/ReplayHeirloomCase' although the shipped helper rejected any
    label containing 'heirloom'.  The authoritative class decision is left to
    _v109_melee_visual_case_compatible(), which identity-checks against the
    official EQUIP_CASE_DICT classes from _v109_melee_visual_target_classes().
    """
    if case is None:
        return False
    if not callable(getattr(case, 'ChangeWeaponGuise', None)):
        return False
    model = getattr(case, 'model', None)
    if model is None or not callable(getattr(model, 'ChangePartModel', None)):
        return False
    left = getattr(case, 'lefthand_melee_model', None)
    if left is not None and not callable(getattr(left, 'ChangePartModel', None)):
        return False
    return True

def _v2106_hand_model_ready(obj):
    """Official hand-model presence, through attributes the payload already
    reads in _v109_melee_visual_repair_cases().  No invented model or id."""
    hand = getattr(obj, 'hand_model', None)
    if hand is None:
        return False
    if getattr(hand, 'model', None) is not None:
        return True
    table = getattr(hand, 'weapon_dict', None)
    if _v2105_mapping(table):
        try:
            return len(table) > 0
        except Exception:
            return False
    return False

def _v2106_hand_model_for(self):
    """Guard the shipped alt-form FPP override against a None attach model.

    Returning 0 makes the already-installed hand_model_id property answer the
    OFFICIAL fps_model_id (the official value).  No id is invented and no
    game class / property is patched.
    """
    if not callable(_v2106_base_hand_model_for):
        return 0
    try:
        forced = _v2106_base_hand_model_for(self)
    except Exception:
        forced = 0
    if not _v2105_int(forced, 0):
        return forced
    if _v2106_hand_model_ready(self):
        return forced
    _v2106_note('hand-defer',
                '[V2106FIX] alt-form FPP hand id deferred: official hand model '
                'not loaded (guards CheckKillNumModel -> ShowModel on a None '
                'model); native fps_model_id retained', 2)
    return 0

def _v2106_fps_refresh(owner, hero_id, item_id):
    now = time.time()
    if now - _V2106_FPS[0] < _V2106_COALESCE_WINDOW:
        _v2106_note('fps-coalesce',
                    '[V2106FIX] duplicate FPS-arm refresh coalesced '
                    '(single official hand-model rebuild per event burst)', 2)
        return 0
    _V2106_FPS[0] = now
    if not callable(_v2106_orig_fps_refresh):
        return 0
    return _v2106_orig_fps_refresh(owner, hero_id, item_id)

def _v2106_apply_form(label, owner):
    now = time.time()
    if now - _V2106_FORM[0] < _V2106_COALESCE_WINDOW:
        _v2106_note('form-coalesce',
                    '[V2106FIX] duplicate EVO form hand pass coalesced '
                    '(single official hand-model rebuild per event burst)', 2)
        return 0
    _V2106_FORM[0] = now
    if not callable(_v2106_orig_apply_form):
        return 0
    return _v2106_orig_apply_form(label, owner)

_v2106_base_hand_model_for = globals().get('_v109_hand_model_for')
_v2106_orig_fps_refresh = globals().get('_v2100_fps_refresh')
_v2106_orig_apply_form = globals().get('_v2103_apply_form')
_v2106_orig_not_detached = globals().get('_v2105_not_detached')
_v2106_orig_case_supported = globals().get(
    '_v109_melee_visual_case_supported')

if callable(_v2106_orig_not_detached):
    _v2105_not_detached = _v2106_live_owner
if callable(_v2106_orig_case_supported):
    _v109_melee_visual_case_supported = _v2106_case_supported
if _v2106_base_hand_model_for is not None:
    _v109_hand_model_for = _v2106_hand_model_for
if callable(_v2106_orig_fps_refresh):
    _v2100_fps_refresh = _v2106_fps_refresh
if callable(_v2106_orig_apply_form):
    _v2103_apply_form = _v2106_apply_form

_V2106_RETIRED[0] = bool(callable(_v2106_orig_not_detached)
                         and callable(_v2106_orig_case_supported))

_v2106_log('[V2106FIX] corrective layer ready %s (D1 official local owner, '
           'D2 official HeirloomCase registry contract, D3 guarded FPP '
           'hand rebuild + coalesced model events; v2.105 int-as-proto '
           'retirements kept; DEVICE ACCEPTANCE OPEN)' % _V2106_TAG)
_v2106_log('[V2106FIX] v2.102/v2.103/v2.104/v2.105 are DEVICE-FAILED or '
           'USER-REPORTED FAILED; final levi_debug-5 session shows 0 '
           'int.get errors but 6 deferred V2105 render passes, 2 "held case '
           'cannot express", 1 NoneType.Hardpoint crash; this build is a '
           'CANDIDATE, not a device-acceptance claim')
# <<< V2106_CONTEXT_BLOCK_END

# >>> V2108_STRIKER_SKIN_BLOCK_START
_V2108_TAG = 'NEXORA-V2108-STRIKER-SKIN-DRIVE-v10.12.3-scopesync3'
_V2108_NOTES = {}
_V2108_TICK = [0.0]
_V2108_BUSY = [False]
_V2108_MIN_INTERVAL = 1.0
_V2108_MAX_ATTEMPTS = 6
_V2108_DONE_SIG = [None]
_V2108_ATTEMPT_SIG = [None]
_V2108_ATTEMPTS = [0]
_V2108_INSTALLED = []

def _v2108_note(key, msg, limit=3):
    """Bounded, de-duplicated, VISIBLE diagnostics.  Never raises."""
    try:
        count = _V2108_NOTES.get(key, 0)
        if count >= limit:
            return
        if len(_V2108_NOTES) >= 32 and key not in _V2108_NOTES:
            for old in list(_V2108_NOTES.keys())[:8]:
                _V2108_NOTES.pop(old, None)
        _V2108_NOTES[key] = count + 1
        _plog('[V2108] %s (#%d)' % (msg, count + 1))
    except Exception:
        pass

def _v2108_gate():
    """READ-ONLY user-intent gate: the toggles the user actually flips."""
    try:
        return bool(sync_attrs.get('bSkinHack', False)
                    or sync_attrs.get('bHeroSkinHack', False))
    except Exception:
        return False

def _v2108_liveness(obj):
    """Veto ONLY a SUCCESSFUL destroyed/detached read.

    The delivered predicates veto when the attribute read itself raises
    (native __getattr__ objects) - exactly how the live local avatar got
    rejected at debug-6 lines 900/915.  An unreadable attribute is NOT
    evidence of a destroyed object; a successful truthy read is."""
    for name in ('is_destroyed', 'detached'):
        try:
            value = getattr(obj, name, None)
        except Exception:
            value = None
        if value:
            return False
    return True

def _v2108_accept(obj):
    """Accept ONLY the device-proven local identity predicate."""
    if obj is None:
        return False
    if not _v2108_liveness(obj):
        return False
    check = globals().get('_striker_is_local')
    if not callable(check):
        return False
    try:
        return bool(check(obj))
    except Exception:
        return False

def _v2108_owner():
    """The live local avatar, from the OFFICIAL resolver chain only."""
    for name in ('_v2103_local_cav', '_v2102_local_cav'):
        fn = globals().get(name)
        if not callable(fn):
            continue
        try:
            cav = fn()
        except Exception:
            cav = None
        if _v2108_accept(cav):
            return cav
    fn = globals().get('_v109_melee_visual_player')
    if callable(fn):
        try:
            _root, player = fn()
        except Exception:
            player = None
        if _v2108_accept(player):
            return player
    return None

def _v2108_drive(label, owner):
    """ONE bounded official presentation pass.  Fails closed per channel.

    No toggle write, no integer-as-proto, no bare no-argument model call,
    no case access: only delivered official channel tuples with the exact
    delivered argument shapes, driven on an owner accepted exclusively by
    _striker_is_local."""
    now = time.time()
    if _V2108_BUSY[0] or now - _V2108_TICK[0] < _V2108_MIN_INTERVAL:
        _v2108_note('coalesce',
                    'duplicate event within %.1fs coalesced (single drive '
                    'per event burst)' % _V2108_MIN_INTERVAL, 2)
        return
    _V2108_TICK[0] = now
    if not _v2108_gate():
        _v2108_note('gate-off',
                    'skin toggle off; striker drive idle (no toggle is '
                    'written here)', 1)
        return
    target = owner if _v2108_accept(owner) else _v2108_owner()
    if target is None:
        _v2108_note('no-owner',
                    'live local owner not accepted by _striker_is_local; '
                    'drive deferred (%s)' % str(label), 3)
        return
    evo = globals().get('_v2103_evo')
    try:
        sel = tuple(evo()) if callable(evo) else (0, 0, 0, 0)
    except Exception:
        sel = (0, 0, 0, 0)
    if not sel:
        sel = (0, 0, 0, 0)
    hero_sel = sel[0] if len(sel) > 0 else 0
    base = sel[1] if len(sel) > 1 else 0
    twin = sel[2] if len(sel) > 2 else 0
    latch = globals().get('_V2104_FORM')
    alt = 1 if latch and latch[0] else 0
    item_id = twin if (alt and twin) else base
    for name in ('GetDisplayHeroSkinItemId', '_GetActualHeroSkinItemId'):
        getter = getattr(target, name, None)
        if not callable(getter):
            continue
        try:
            value = int(getter())
        except Exception:
            continue
        if value:
            item_id = value
            break
    hero_id = 0
    current = globals().get('_v109_striker_current_hero')
    if callable(current):
        try:
            hero_id = int(current(target) or 0)
        except Exception:
            hero_id = 0
    if not hero_id:
        hero_id = hero_sel if hero_sel else 0
    hero_helper = globals().get('_v2105_hero_id')
    if not hero_id and callable(hero_helper):
        try:
            hero_id = int(hero_helper(target) or 0)
        except Exception:
            hero_id = 0
    sig = (id(target), hero_id, item_id)
    if _V2108_DONE_SIG[0] == sig:
        return
    if _V2108_ATTEMPT_SIG[0] != sig:
        _V2108_ATTEMPT_SIG[0] = sig
        _V2108_ATTEMPTS[0] = 0
    if _V2108_ATTEMPTS[0] >= _V2108_MAX_ATTEMPTS:
        _v2108_note('attempts',
                    'attempt cap %d reached for the current state; drive '
                    'stops until the state changes' % _V2108_MAX_ATTEMPTS, 1)
        return
    proto = None
    proto_fn = globals().get('_v2105_skin_proto')
    if callable(proto_fn):
        try:
            proto = proto_fn(target, hero_id, item_id)
        except Exception:
            proto = None
    mapping = globals().get('_v2105_mapping')
    if not (callable(mapping) and mapping(proto)):
        _v2108_note('shape-guard',
                    'official item_proto SHAPE GUARD rejected item=%s '
                    'type=%s; NO channel called (integer-as-proto stays '
                    'retired)' % (str(item_id), type(proto).__name__), 3)
        return
    clothes = None
    clothes_build = globals().get('_v2105_arm_clothes')
    if callable(clothes_build):
        try:
            clothes = clothes_build(proto)
        except Exception:
            clothes = None
    _V2108_BUSY[0] = True
    try:
        used = []
        channels = globals().get('_V2105_SKIN_CHANNELS')
        for entry in tuple(channels) if channels else ():
            name = entry[0]
            mode = entry[1] if len(entry) > 1 else 'none'
            call = getattr(target, name, None)
            if not callable(call):
                continue
            try:
                if mode == 'proto':
                    call(proto)
                elif mode == 'display':
                    call(proto, False, None)
                elif mode == 'clothes':
                    if clothes is None:
                        continue
                    call(clothes)
                elif mode == 'reload':
                    call(False)
                else:
                    call()
                used.append(name)
            except Exception as exc:
                _v2108_note('decline-' + name,
                            'official %s declined %s'
                            % (name, type(exc).__name__), 2)
        evo_channels = globals().get('_V2105_EVO_NOARG')
        for name in tuple(evo_channels) if evo_channels else ():
            call = getattr(target, name, None)
            if not callable(call):
                continue
            try:
                call()
                used.append(name)
            except Exception:
                continue
        count_fn = globals().get('_v2105_official_count')
        if callable(count_fn):
            try:
                count = count_fn(target)
            except Exception:
                count = None
            if count is not None:
                call = getattr(target, 'OnGuiseKillCountChanged', None)
                if callable(call):
                    try:
                        call(count)
                        used.append('OnGuiseKillCountChanged')
                    except Exception:
                        pass
        form_fn = globals().get('_v2103_apply_form')
        if callable(form_fn):
            try:
                form_fn('v2108', target)
            except Exception:
                pass
        _V2108_ATTEMPTS[0] += 1
        if used:
            _V2108_DONE_SIG[0] = sig
        _v2108_note('drive',
                    'striker drive %s owner=%s.%s hero=%s item=%s '
                    'proto=mapping channels=%r attempts=%d'
                    % (str(label), type(target).__module__.rsplit('.', 1)[-1],
                       type(target).__name__, str(hero_id), str(item_id),
                       tuple(used[:12]), _V2108_ATTEMPTS[0]), 4)
    finally:
        _V2108_BUSY[0] = False

_V2108_EVENT_METHODS = (
    ('gclient.gameplay.logic_base.entities.combat_avatar',
     'PlayerCombatAvatar', 'OnReloadHandModel'),
    ('gclient.gameplay.logic_base.entities.combat_avatar',
     'PlayerCombatAvatar', 'OnModelLoadedForResetUnit'),
    ('gclient.gameplay.logic_base.entities.combat_avatar',
     'PlayerCombatAvatar', 'OnReloadPlayerModel'),
    ('gclient.gameplay.logic_base.entities.combat_avatar',
     'PlayerCombatAvatar', 'NotifyNovaSkinTransformStateChanged'),
)

def _v2108_wrap(mod_name, cls_name, meth):
    mod = sys.modules.get(mod_name)
    cls = getattr(mod, cls_name, None) if mod is not None else None
    if not isinstance(cls, type):
        return False
    prev = cls.__dict__.get(meth)
    if not isinstance(prev, type(lambda: 0)):
        return False
    if getattr(prev, '_v2108_probe', False):
        return False
    label = '%s.%s' % (cls_name, meth)

    def _make(_prev, _label):
        @functools.wraps(_prev)
        def wrapper(self, *a, **k):
            result = _prev(self, *a, **k)
            try:
                if _v2108_accept(self):
                    _v2108_drive(_label, self)
            except Exception:
                pass
            return result
        wrapper._v2108_probe = True
        wrapper._v2108_prev = _prev
        return wrapper

    setattr(cls, meth, _make(prev, label))
    return True

def _v2108_install():
    wrapped = []
    for mod_name, cls_name, meth in _V2108_EVENT_METHODS:
        key = (mod_name, cls_name, meth)
        if key in _V2108_INSTALLED:
            continue
        try:
            if _v2108_wrap(mod_name, cls_name, meth):
                _V2108_INSTALLED.append(key)
                wrapped.append('%s.%s' % (cls_name, meth))
        except Exception:
            continue
    return wrapped

_v2108_step0_prev = globals().get('_step0_install_event_probes')
if callable(_v2108_step0_prev) \
        and not getattr(_v2108_step0_prev, '_v2108_step0', False):
    def _v2108_step0_with_install():
        try:
            newly = _v2108_step0_prev()
        except Exception:
            newly = []
        try:
            wrapped = _v2108_install()
            if wrapped:
                _V2108_WRAPPED.extend(wrapped)
                _v2108_note('late-install',
                            'combat classes appeared; striker drive '
                            'methods wrapped %r' % (wrapped,), 1)
        except Exception:
            pass
        return newly
    _v2108_step0_with_install._v2108_step0 = True
    _step0_install_event_probes = _v2108_step0_with_install

_V2108_WRAPPED = _v2108_install()
_plog('[V2108] striker drive layer ready %s (event-driven re-drive of the '
      'official channels; owner accepted only via _striker_is_local; '
      'read-only toggles; no new thread/tick; late install rides the '
      'delivered STEP0 watcher retry; DEVICE ACCEPTANCE STAYS OPEN) '
      'wrapped=%r' % (_V2108_TAG, _V2108_WRAPPED))
# <<< V2108_STRIKER_SKIN_BLOCK_END

# >>> V2109_STRIKER_OWN_BLOCK_START

_V2109_TAG = 'NEXORA-V2109-STRIKER-OWN-v10.12.3-scopesync3'
_V2109_NOTES = {}
_V2109_ATTEMPTS = {}
_V2109_MAX_ATTEMPTS = 6
_V2109_DONE = [None]

def _v2109_note(key, message, limit=2):
    count = _V2109_NOTES.get(key, 0)
    if count >= limit or len(_V2109_NOTES) >= 32:
        return
    _V2109_NOTES[key] = count + 1
    _plog('[V2109] %s %s' % (key, message))

def _v2109_int(value, default=0):
    try:
        return int(value)
    except Exception:
        return default

def _v2109_targets(pick):
    """Delivered-data target ids for one equipped pick (no invented ids)."""
    ids = [pick]
    family = ()
    try:
        family = _v109_striker_evolution_family(pick) or ()
    except Exception:
        family = ()
    for entry in family:
        try:
            item = entry[1]
        except Exception:
            item = entry
        item = _v2109_int(item, 0)
        if item and item not in ids:
            ids.append(item)
    try:
        module = sys.modules.get('gclient.util.hero_transform_util')
        normalizer = getattr(module, 'GetCombatHeroTransformSkinItemId', None)
        resolver = getattr(module, 'GetHeroTransformItemId', None)
        normalized = _v2109_int(normalizer(pick), 0) \
            if callable(normalizer) else 0
        transform_id = _v2109_int(resolver(normalized), 0) \
            if normalized and callable(resolver) else 0
        if transform_id and callable(_v109_striker_transform_binding) \
                and _v109_striker_transform_binding(transform_id) is not None \
                and transform_id not in ids:
            ids.append(transform_id)
    except Exception:
        pass
    return tuple(ids)

def _v2109_own_pass():
    """Complete ownership for the equipped striker skin (delivered prims)."""
    owner = None
    try:
        owner = _v2105_local_owner()
    except Exception:
        owner = None
    if owner is None:
        try:
            _native, owner = _v109_native_avatar()
        except Exception:
            owner = None
    if owner is None:
        _v2109_note('no-owner', 'live local owner unavailable')
        return False
    try:
        hero = _v2109_int(_v109_striker_current_hero(owner), 0)
    except Exception:
        hero = 0
    if not hero:
        _v2109_note('no-hero', 'current striker hero unresolved')
        return False
    pick = 0
    try:
        pick = _v2109_int(_V109_COSMETIC_SAVED.get(('ArmHeroSkin', hero)), 0)
    except Exception:
        pick = 0
    if not pick:
        _v2109_note('no-pick', 'equipped striker pick missing hero=%d' % hero)
        return False
    sig = (hero, pick)
    if _V2109_DONE[0] == sig:
        return True
    try:
        if _v109_injected_record(pick) is not None:
            _V2109_DONE[0] = sig
            _v2109_note('own-complete',
                        'hero=%d pick=%d already an injected owned record'
                        % (hero, pick), 1)
            return True
    except Exception:
        pass
    attempts = _V2109_ATTEMPTS.get(sig, 0)
    if attempts >= _V2109_MAX_ATTEMPTS:
        _v2109_note('attempt cap %d' % _V2109_MAX_ATTEMPTS,
                    'hero=%d pick=%d' % (hero, pick), 1)
        return False
    warehouse = getattr(owner, 'warehouse', None)
    if warehouse is None:
        try:
            _native, warehouse = _v109_native_avatar()
        except Exception:
            warehouse = None
    if warehouse is None:
        _v2109_note('no-warehouse', 'native warehouse unavailable')
        return False
    targets = _v2109_targets(pick)
    try:
        _v109_queue(warehouse, (pick,), reason='v2109-own-pick',
                    immediate=True)
        rest = tuple(item for item in targets[1:])
        if rest:
            _v109_queue(warehouse, rest, reason='v2109-own')
    except Exception as exc:
        _v2109_note('inject-error', 'hero=%d pick=%d error=%r'
                    % (hero, pick, exc), 1)
        _V2109_ATTEMPTS[sig] = attempts + 1
        return False
    armed = False
    try:
        if _v109_injected_record(pick) is not None:
            armed = bool(_v109_striker_enable_max_features(
                owner, hero, pick, pick, persist=True))
    except Exception as exc:
        _v2109_note('enable-error', 'hero=%d pick=%d error=%r'
                    % (hero, pick, exc), 1)
    _V2109_ATTEMPTS[sig] = attempts + 1
    _v2109_note('own-drive',
                'hero=%d pick=%d targets=%r injected=%r transform-armed=%r'
                % (hero, pick, targets,
                   _v109_injected_record(pick) is not None, armed), 2)
    if _v109_injected_record(pick) is not None:
        _V2109_DONE[0] = sig
        return True
    return False

_v2109_step0_prev = globals().get('_step0_install_event_probes')
if callable(_v2109_step0_prev) \
        and not getattr(_v2109_step0_prev, '_v2109_step0', False):
    def _v2109_step0_with_own():
        try:
            newly = _v2109_step0_prev()
        except Exception:
            newly = []
        try:
            _v2109_own_pass()
        except Exception:
            pass
        return newly
    _v2109_step0_with_own._v2109_step0 = True
    _step0_install_event_probes = _v2109_step0_with_own

try:
    _v2109_own_pass()
except Exception:
    pass

_plog('[V2109] striker own layer ready %s (ownership completion via the '
      'delivered _v109_queue/_v109_injected_record/_v109_striker_enable_'
      'max_features primitives; equipped pick from _V109_COSMETIC_SAVED; '
      'chained onto the delivered STEP0 watcher retry; no new thread/tick; '
      'no RPC; client-side only - other clients cannot see injected skins; '
      'DEVICE ACCEPTANCE STAYS OPEN) notes=%r'
      % (_V2109_TAG, sorted(_V2109_NOTES)))
# <<< V2109_STRIKER_OWN_BLOCK_END

# >>> V2110_STRIKER_SYNC_BLOCK_START

_V2110_TAG = 'NEXORA-V2110-STRIKER-SYNC-v10.12.3-scopesync3'
_V2110_NOTES = {}

def _v2110_note(key, message, limit=2):
    count = _V2110_NOTES.get(key, 0)
    if count >= limit or len(_V2110_NOTES) >= 32:
        return
    _V2110_NOTES[key] = count + 1
    _plog('[V2110] %s %s' % (key, message))

def _v2110_current_item(owner, hero):
    """The CURRENTLY displayed striker item (native reads only)."""
    try:
        getter = getattr(owner, 'GetDisplayHeroSkinItemId', None)
        if callable(getter):
            item = _v109_int(getter(), 0)
            if item:
                return item
    except Exception:
        pass
    try:
        ok, value = _v109_path_get(
            owner, 'hero_map', ('hero_infos', hero, 'appearance'))
        item = _v109_int(value, 0) if ok else 0
        if item:
            return item
    except Exception:
        pass
    return 0

def _v2110_sync(owner, hero):
    """Sync the delivered pick stores to the displayed variant, then
    re-drive the delivered refreshes.  Returns the synced item or 0."""
    current = _v2110_current_item(owner, hero)
    if not current:
        _v2110_note('no-current', 'displayed striker item unresolved')
        return 0
    try:
        mirror = _v109_int(
            _V109_COSMETIC_SAVED.get(('ArmHeroSkin', hero)), 0)
    except Exception:
        mirror = 0
    if mirror != current:
        try:
            _v109_cosmetic_remember_pick('ArmHeroSkin', hero, current)
        except Exception as exc:
            _v2110_note('mirror-error', 'hero=%d item=%d error=%r'
                        % (hero, current, exc), 1)
    try:
        skins = globals().get('HERO', {}).get(hero) or ()
        if current in skins:
            sync_attrs['iHeroSkin_%d' % (hero,)] = list(skins).index(current)
    except Exception as exc:
        _v2110_note('index-error', 'hero=%d item=%d error=%r'
                    % (hero, current, exc), 1)
    drove = []
    try:
        if callable(globals().get('_v2100_fps_refresh')):
            _v2100_fps_refresh(owner, hero, current)
            drove.append('fps')
    except Exception as exc:
        _v2110_note('fps-error', 'hero=%d error=%r' % (hero, exc), 1)
    try:
        if callable(globals().get('_v109_striker_request_combat_refresh')):
            _v109_striker_request_combat_refresh(owner, hero)
            drove.append('body')
    except Exception as exc:
        _v2110_note('body-error', 'hero=%d error=%r' % (hero, exc), 1)
    armed = False
    try:
        armed = bool(_v109_striker_enable_max_features(
            owner, hero, current, current, persist=True))
        drove.append('transform-link' if armed else 'transform-link=False')
    except Exception as exc:
        _v2110_note('link-error', 'hero=%d error=%r' % (hero, exc), 1)
    _v2110_note('synced', 'hero=%d item=%d mirror=%d drove=%r'
                % (hero, current, mirror, drove), 2)
    return current

def _v2110_after(action):
    """Post-action sync; never breaks the official action."""
    try:
        owner = _v2102_local_cav()
    except Exception:
        owner = None
    if owner is None:
        try:
            _native, owner = _v109_native_avatar()
        except Exception:
            owner = None
    if owner is None:
        _v2110_note('no-owner', '%s: live local owner unavailable' % (action,))
        return
    try:
        hero = _v109_int(_v109_striker_current_hero(owner), 0)
    except Exception:
        hero = 0
    if not hero:
        _v2110_note('no-hero', '%s: current striker hero unresolved'
                    % (action,))
        return
    _v2110_sync(owner, hero)

for _v2110_name in ('_v2101_nova_switch', '_v2101_nova_change_look'):
    _v2110_base = globals().get(_v2110_name)
    if not callable(_v2110_base) or getattr(
            _v2110_base, '_v2110_sync', False):
        continue

    def _v2110_make(prev, action):
        def _v2110_action_wrapper():
            result = False
            try:
                result = bool(prev())
            except Exception:
                pass
            try:
                _v2110_after(action)
            except Exception:
                pass
            return result
        return _v2110_action_wrapper

    _v2110_wrapped = _v2110_make(_v2110_base, _v2110_name)
    _v2110_wrapped._v2110_sync = True
    globals()[_v2110_name] = _v2110_wrapped
    _v2110_note('wrapped', '%s (call-through first)' % (_v2110_name,), 1)

_v2110_base_own = globals().get('_v2109_own_pass')

def _v2110_own_pass_all():
    done = False
    if callable(_v2110_base_own):
        try:
            done = bool(_v2110_base_own())
        except Exception:
            done = False
    if done:
        return True
    try:
        entries = list(_V109_COSMETIC_SAVED.items())
    except Exception:
        entries = []
    for (rpc, hero), pick in entries[:8]:
        if rpc != 'ArmHeroSkin':
            continue
        pick = _v109_int(pick, 0)
        hero = _v109_int(hero, 0)
        if not pick or not hero:
            continue
        try:
            if _v109_injected_record(pick) is None:
                owner = None
                try:
                    owner = _v2105_local_owner()
                except Exception:
                    owner = None
                if owner is None:
                    try:
                        _native, owner = _v109_native_avatar()
                    except Exception:
                        owner = None
                if owner is None:
                    break
                warehouse = getattr(owner, 'warehouse', None)
                if warehouse is not None:
                    _v2110_note('own-pass',
                                'hero=%d pick=%d completing (no injected '
                                'record)' % (hero, pick), 2)
                    _v109_queue(warehouse, (pick,),
                                reason='v2110-own', immediate=True)
        except Exception:
            continue
    return False

_step0_install_event_probes_prev = globals().get('_step0_install_event_probes')
if callable(_step0_install_event_probes_prev) and not getattr(
        _step0_install_event_probes_prev, '_v2110_step0', False):
    def _v2110_step0_with_sync():
        try:
            newly = _step0_install_event_probes_prev()
        except Exception:
            newly = []
        try:
            _v2110_own_pass_all()
        except Exception:
            pass
        return newly
    _v2110_step0_with_sync._v2110_step0 = True
    _step0_install_event_probes = _v2110_step0_with_sync

_plog('[V2110] striker variant sync layer ready %s (mirror+index sync and '
      'delivered refreshes after Transform/Change Look; own-pass completes '
      'all mirrored picks; client-side only; DEVICE ACCEPTANCE STAYS OPEN) '
      'notes=%r' % (_V2110_TAG, sorted(_V2110_NOTES)))
# <<< V2110_STRIKER_SYNC_BLOCK_END

# >>> V2111_STRIKER_SURFACES_BLOCK_START
_V2111_TAG = 'NEXORA-V2111-STRIKER-SURFACES-v10.12.3-scopesync3'
_V2111_NOTES = {}
_V2111_CONFIRMS = [0]

def _v2111_note(key, message, limit=2):
    try:
        count = _V2111_NOTES.get(key, 0)
    except Exception:
        _V2111_NOTES[key] = 0
        count = 0
    if count >= limit or len(_V2111_NOTES) >= 32:
        return
    _V2111_NOTES[key] = count + 1
    _plog('[V2111] %s %s' % (key, message))

def _v2111_twin(hero, item):
    """The OTHER family variant, resolved ONLY from delivered resolvers."""
    item = _v109_int(item, 0)
    if not item:
        return 0
    try:
        module = sys.modules.get(
            'gclient.gameplay.logic_base.models.'
            'nova_twin_skin_model_component')
        if module is None:
            importer = globals().get('_ea_import')
            module = (importer('gclient.gameplay.logic_base.models.'
                               'nova_twin_skin_model_component')
                      if callable(importer) else None)
        resolver = getattr(module, 'GetNovaTwinSkinItemId', None)
        twin = _v109_int(resolver(item), 0) if callable(resolver) else 0
        if twin:
            return twin
    except Exception:
        pass
    try:
        others = [_v109_int(s, 0)
                  for s in (globals().get('HERO', {}).get(hero) or ())]
        others = [s for s in others if s and s != item]
        if len(others) == 1:
            return others[0]
    except Exception:
        pass
    return 0

def _v2111_candidate(hero):
    """(item, source): the variant the action MEANT.

    The displayed item wins when it already moved off the stored pick;
    otherwise the action was a flip and the TWIN of the stored pick is the
    variant the user just chose (the displayed read lags one action).
    """
    try:
        mirror = _v109_int(
            _V109_COSMETIC_SAVED.get(('ArmHeroSkin', hero)), 0)
    except Exception:
        mirror = 0
    displayed = 0
    try:
        avatar, _warehouse = _v109_native_avatar()
        if avatar is not None:
            displayed = _v109_int(
                _v109_striker_actual_skin(avatar, hero), 0)
    except Exception:
        displayed = 0
    if displayed and displayed != mirror:
        return displayed, 'displayed'
    twin = _v2111_twin(hero, mirror or displayed)
    if twin:
        return twin, 'twin'
    if displayed:
        return displayed, 'displayed'
    return mirror, 'mirror'

def _v2111_apply(owner, hero, candidate, label):
    """Apply ONE variant through the delivered local equippers, then
    re-drive the delivered refreshes for EVERY local surface.  Local
    only: the server-side equip/transform state is never touched."""
    candidate = _v109_int(candidate, 0)
    if not candidate:
        return 0
    applied = []
    try:
        avatar, _warehouse = _v109_native_avatar()
        if avatar is None:
            avatar = owner
        try:
            skin = _v109_int(
                _v109_striker_info_item(avatar, hero), 0) or candidate
        except Exception:
            skin = candidate
        hero_skin = globals().get('_v109_striker_hero_skin')
        if callable(hero_skin):
            hero_skin(avatar, (hero, candidate), persist=False)
            applied.append('hero-skin')
        low = globals().get('_v109_striker_low_level')
        if callable(low):
            low(avatar, (candidate, candidate), persist=False)
            applied.append('low-level')
        action = globals().get('_v109_striker_action_rpc')
        if callable(action):
            action(avatar, 'ArmDisplayItem',
                   ([[hero, skin, candidate]],), persist=False)
            applied.append('display-item')
        remember = globals().get('_v109_cosmetic_remember_pick')
        if callable(remember):
            remember('ArmHeroSkin', hero, candidate, persist=True)
            remember('ArmDisplayItem', hero, candidate, persist=True)
            applied.append('picks')
        try:
            skins = [ _v109_int(s, 0)
                      for s in (globals().get('HERO', {}).get(hero) or ()) ]
            if candidate in skins:
                sync_attrs['iHeroSkin_%d' % (hero,)] = skins.index(candidate)
        except Exception:
            pass
        request = globals().get('_v109_striker_request_combat_refresh')
        if callable(request):
            request(owner, hero)
            applied.append('body')
        fps = globals().get('_v2100_fps_refresh')
        if callable(fps):
            fps(owner, hero, candidate)
            applied.append('fps')
        form = globals().get('_v2103_apply_form')
        if callable(form):
            form(label, owner)
            applied.append('form')
        arm = globals().get('_v109_striker_enable_max_features')
        if callable(arm):
            armed = bool(arm(owner, hero, candidate, candidate, persist=True))
            applied.append('link' if armed else 'link=False')
    except Exception as exc:
        _v2111_note('apply-error', '%s hero=%d item=%d error=%r'
                    % (label, hero, candidate, exc), 2)
    _v2111_note(label, 'hero=%d item=%d applied=%r'
                % (hero, candidate, applied), 2)
    return candidate

def _v2111_after(action):
    """Post-action variant apply; never breaks the official action."""
    try:
        owner = _v2102_local_cav()
    except Exception:
        owner = None
    if owner is None:
        try:
            _native, owner = _v109_native_avatar()
        except Exception:
            owner = None
    if owner is None:
        _v2111_note('no-owner', '%s: live local owner unavailable' % (action,))
        return
    try:
        hero = _v109_int(_v109_striker_current_hero(owner), 0)
    except Exception:
        hero = 0
    if not hero:
        _v2111_note('no-hero', '%s: current striker hero unresolved'
                    % (action,))
        return
    candidate, source = _v2111_candidate(hero)
    if candidate:
        _v2111_apply(owner, hero, candidate, '%s:%s' % (action, source))

def _v2111_make(prev, action):
    if getattr(prev, '_v2111_sync', False):
        return prev
    def _v2111_action_wrapper():
        result = prev()
        try:
            _v2111_after(action)
        except Exception:
            pass
        return result
    _v2111_action_wrapper._v2111_sync = True
    return _v2111_action_wrapper

for _v2111_name, _v2111_action in (('_v2101_nova_switch', 'v2111-switch'),
                                   ('_v2101_nova_change_look', 'v2111-look')):
    _v2111_prev = globals().get(_v2111_name)
    if callable(_v2111_prev):
        globals()[_v2111_name] = _v2111_make(_v2111_prev, _v2111_action)

def _v2111_confirm():
    """Step0 event pass: correct a variant that moved AFTER the action."""
    if _V2111_CONFIRMS[0] >= 4:
        return
    try:
        avatar, _warehouse = _v109_native_avatar()
        if avatar is None:
            return
        hero = _v109_int(_v109_striker_current_hero(avatar), 0)
        if not hero:
            return
        mirror = _v109_int(
            _V109_COSMETIC_SAVED.get(('ArmHeroSkin', hero)), 0)
        displayed = _v109_int(_v109_striker_actual_skin(avatar, hero), 0)
        if displayed and mirror and displayed != mirror:
            _V2111_CONFIRMS[0] += 1
            _v2111_apply(avatar, hero, displayed, 'confirm')
    except Exception as exc:
        _v2111_note('confirm-error', repr(exc), 1)

_step0_install_event_probes_prev = globals().get('_step0_install_event_probes')
if callable(_step0_install_event_probes_prev) and not getattr(
        _step0_install_event_probes_prev, '_v2111_step0', False):
    def _v2111_step0_with_surfaces():
        try:
            newly = _step0_install_event_probes_prev()
        except Exception:
            newly = []
        try:
            base = globals().get('_v2110_own_pass_all')
            if callable(base):
                base()
        except Exception:
            pass
        try:
            _v2111_confirm()
        except Exception:
            pass
        return newly
    _v2111_step0_with_surfaces._v2111_step0 = True
    _step0_install_event_probes = _v2111_step0_with_surfaces

_plog('[V2111] striker surfaces layer ready %s (variant-meant apply through '
      'delivered local equippers incl. the display item for cabin/MVP; '
      'bounded confirm on step0 events; boot operator stays server-side; '
      'client ceiling unchanged; DEVICE ACCEPTANCE STAYS OPEN) notes=%r'
      % (_V2111_TAG, sorted(_V2111_NOTES)))
# <<< V2111_STRIKER_SURFACES_BLOCK_END

# >>> V2112_STRIKER_VARIANT_LOCK_BLOCK_START
_V2112_TAG = 'NEXORA-V2112-STRIKER-VARIANT-LOCK-v10.12.3-scopesync3'
_V2112_NOTES = {}
_V2112_CONFIRMS = [0]

def _v2112_note(key, message, limit=2):
    try:
        count = _V2112_NOTES.get(key, 0)
    except Exception:
        _V2112_NOTES[key] = 0
        count = 0
    if count >= limit or len(_V2112_NOTES) >= 32:
        return
    _V2112_NOTES[key] = count + 1
    _plog('[V2112] %s %s' % (key, message))

def _v2112_neutralize(name):
    """Rebind an earlier layer's per-action entry to a bounded no-op."""
    prev = globals().get(name)
    if prev is None or getattr(prev, '_v2112_noop', False):
        return
    def _v2112_noop(*args, **kwargs):
        return 0
    _v2112_noop._v2112_noop = True
    _v2112_noop._v2112_replaced = prev
    globals()[name] = _v2112_noop

_v2112_neutralize('_v2110_sync')
_v2112_neutralize('_v2111_apply')
_v2112_neutralize('_v2111_confirm')

def _v2112_twin(hero, item):
    """The OTHER family variant, resolved ONLY from delivered resolvers."""
    item = _v109_int(item, 0)
    if not item:
        return 0
    try:
        module = sys.modules.get(
            'gclient.gameplay.logic_base.models.'
            'nova_twin_skin_model_component')
        if module is None:
            importer = globals().get('_ea_import')
            module = (importer('gclient.gameplay.logic_base.models.'
                               'nova_twin_skin_model_component')
                      if callable(importer) else None)
        resolver = getattr(module, 'GetNovaTwinSkinItemId', None)
        twin = _v109_int(resolver(item), 0) if callable(resolver) else 0
        if twin and twin != item:
            return twin
    except Exception:
        pass
    try:
        others = [_v109_int(s, 0)
                  for s in (globals().get('HERO', {}).get(hero) or ())]
        others = [s for s in others if s and s != item]
        if len(others) == 1:
            return others[0]
    except Exception:
        pass
    return 0

def _v2112_candidate(hero, pre):
    """(item, source): the variant the action MEANT, from the TRUE
    pre-action pick.  A fast native flip shows up as displayed != pre and
    is trusted; a lagging read (displayed == pre) means the action was a
    flip and the TWIN of the pre-pick is the picked variant."""
    displayed = 0
    try:
        avatar, _warehouse = _v109_native_avatar()
        if avatar is not None:
            displayed = _v109_int(
                _v109_striker_actual_skin(avatar, hero), 0)
    except Exception:
        displayed = 0
    if displayed and displayed != pre:
        return displayed, 'displayed'
    twin = _v2112_twin(hero, pre or displayed)
    if twin:
        return twin, 'twin'
    return (displayed or pre), 'current'

def _v2112_apply(owner, hero, candidate, label):
    """Apply ONE variant through the delivered local equippers, then
    re-drive the delivered refreshes for EVERY local surface.  Local
    only: the server-side equip/transform state is never touched."""
    candidate = _v109_int(candidate, 0)
    if not candidate:
        return 0
    applied = []
    try:
        avatar, _warehouse = _v109_native_avatar()
        if avatar is None:
            avatar = owner
        try:
            skin = _v109_int(
                _v109_striker_info_item(avatar, hero), 0) or candidate
        except Exception:
            skin = candidate
        hero_skin = globals().get('_v109_striker_hero_skin')
        if callable(hero_skin):
            hero_skin(avatar, (hero, candidate), persist=False)
            applied.append('hero-skin')
        low = globals().get('_v109_striker_low_level')
        if callable(low):
            low(avatar, (candidate, candidate), persist=False)
            applied.append('low-level')
        action = globals().get('_v109_striker_action_rpc')
        if callable(action):
            action(avatar, 'ArmDisplayItem',
                   ([[hero, skin, candidate]],), persist=False)
            applied.append('display-item')
        remember = globals().get('_v109_cosmetic_remember_pick')
        if callable(remember):
            remember('ArmHeroSkin', hero, candidate, persist=True)
            remember('ArmDisplayItem', hero, candidate, persist=True)
            applied.append('picks')
        try:
            skins = [_v109_int(s, 0)
                     for s in (globals().get('HERO', {}).get(hero) or ())]
            if candidate in skins:
                sync_attrs['iHeroSkin_%d' % (hero,)] = skins.index(candidate)
        except Exception:
            pass
        request = globals().get('_v109_striker_request_combat_refresh')
        if callable(request):
            request(owner, hero)
            applied.append('body')
        fps = globals().get('_v2100_fps_refresh')
        if callable(fps):
            fps(owner, hero, candidate)
            applied.append('fps')
        form = globals().get('_v2103_apply_form')
        if callable(form):
            form(label, owner)
            applied.append('form')
        arm = globals().get('_v109_striker_enable_max_features')
        if callable(arm):
            armed = bool(arm(owner, hero, candidate, candidate, persist=True))
            applied.append('link' if armed else 'link=False')
    except Exception as exc:
        _v2112_note('apply-error', '%s hero=%d item=%d error=%r'
                    % (label, hero, candidate, exc), 2)
    _v2112_note(label, 'hero=%d item=%d applied=%r'
                % (hero, candidate, applied), 2)
    return candidate

def _v2112_after(action, pre):
    """Post-action variant lock; never breaks the official action."""
    try:
        owner = _v2102_local_cav()
    except Exception:
        owner = None
    if owner is None:
        try:
            _native, owner = _v109_native_avatar()
        except Exception:
            owner = None
    if owner is None:
        _v2112_note('no-owner', '%s: live local owner unavailable' % (action,))
        return
    try:
        hero = _v109_int(_v109_striker_current_hero(owner), 0)
    except Exception:
        hero = 0
    if not hero:
        _v2112_note('no-hero', '%s: current striker hero unresolved'
                    % (action,))
        return
    if not pre:
        try:
            pre = _v109_int(
                _V109_COSMETIC_SAVED.get(('ArmHeroSkin', hero)), 0)
        except Exception:
            pre = 0
    candidate, source = _v2112_candidate(hero, pre)
    if candidate:
        _v2112_apply(owner, hero, candidate,
                     '%s:%s' % (action, source))

def _v2112_make(prev, action):
    if getattr(prev, '_v2112_sync', False):
        return prev
    def _v2112_action_wrapper():
        pre = 0
        try:
            avatar, _warehouse = _v109_native_avatar()
            hero0 = (_v109_int(_v109_striker_current_hero(avatar), 0)
                     if avatar is not None else 0)
            if hero0:
                pre = _v109_int(_V109_COSMETIC_SAVED.get(
                    ('ArmHeroSkin', hero0)), 0)
        except Exception:
            pre = 0
        result = prev()
        try:
            _v2112_after(action, pre)
        except Exception:
            pass
        return result
    _v2112_action_wrapper._v2112_sync = True
    return _v2112_action_wrapper

for _v2112_name, _v2112_action in (('_v2101_nova_switch', 'v2112-switch'),
                                   ('_v2101_nova_change_look', 'v2112-look')):
    _v2112_prev = globals().get(_v2112_name)
    if callable(_v2112_prev):
        globals()[_v2112_name] = _v2112_make(_v2112_prev, _v2112_action)

def _v2112_confirm():
    """Step0 event pass: correct TRUE drift only (store != displayed)."""
    if _V2112_CONFIRMS[0] >= 4:
        return
    try:
        avatar, _warehouse = _v109_native_avatar()
        if avatar is None:
            return
        hero = _v109_int(_v109_striker_current_hero(avatar), 0)
        if not hero:
            return
        mirror = _v109_int(
            _V109_COSMETIC_SAVED.get(('ArmHeroSkin', hero)), 0)
        displayed = _v109_int(_v109_striker_actual_skin(avatar, hero), 0)
        if displayed and mirror and displayed != mirror:
            _V2112_CONFIRMS[0] += 1
            _v2112_apply(avatar, hero, displayed, 'confirm')
    except Exception as exc:
        _v2112_note('confirm-error', repr(exc), 1)

_step0_install_event_probes_prev = globals().get('_step0_install_event_probes')
if callable(_step0_install_event_probes_prev) and not getattr(
        _step0_install_event_probes_prev, '_v2112_step0', False):
    def _v2112_step0_with_lock():
        try:
            newly = _step0_install_event_probes_prev()
        except Exception:
            newly = []
        try:
            base = globals().get('_v2110_own_pass_all')
            if callable(base):
                base()
        except Exception:
            pass
        try:
            _v2112_confirm()
        except Exception:
            pass
        return newly
    _v2112_step0_with_lock._v2112_step0 = True
    _step0_install_event_probes = _v2112_step0_with_lock

_plog('[V2112] striker variant lock ready %s (single-layer variant lock '
      'from the TRUE pre-action pick; earlier per-action syncs neutralized; '
      'apply through delivered local equippers incl. the cabin/MVP display '
      'item; boot operator stays server-side; client ceiling unchanged; '
      'DEVICE ACCEPTANCE STAYS OPEN) notes=%r'
      % (_V2112_TAG, sorted(_V2112_NOTES)))
# <<< V2112_STRIKER_VARIANT_LOCK_BLOCK_END

# >>> V2113_MELEE_VISIBLE_BLOCK_START
_V2113_TAG = 'NEXORA-V2113-MELEE-VISIBLE-v10.12.3-scopesync3'
_V2113_NOTES = {}
_V2113_LAST = [0.0]
_V2113_BUSY = [False]
_V2113_CONVERGE = {}
_V2113_PREV = [None]

def _v2113_note(key, message, limit=2):
    try:
        count = _V2113_NOTES.get(key, 0)
    except Exception:
        _V2113_NOTES[key] = 0
        count = 0
    if count >= limit or len(_V2113_NOTES) >= 32:
        return
    _V2113_NOTES[key] = count + 1
    _plog('[V2113] %s %s' % (key, message))

def _v2113_int(value, default=0):
    try:
        result = int(value)
    except Exception:
        return default
    return result

def _v2113_mapping(table):
    return table is not None and callable(getattr(table, 'get', None))

def _v2113_owner_live(player, record):
    """Corrected liveness: the combat backpack holds the genuine GUID now.

    The v2.105 gate probes hero id / GetHeroSkinProto, which the
    shooting-range avatar does not expose at render time, so the LIVE
    Range owner was misread as detached/hall state.  Holding the genuine
    melee GUID in a live combat backpack is stronger evidence of a real
    combat owner; destroyed owners are still rejected outright.
    """
    if player is None or record is None:
        return False
    try:
        if getattr(player, 'is_destroyed', False):
            return False
    except Exception:
        return False
    guid = record.get('new_guid')
    if not guid:
        return False
    backpack = getattr(player, 'backpack', None)
    getter = getattr(backpack, 'GetMeleeWeapon', None)
    if not callable(getter):
        return False
    try:
        if getter() != guid:
            return False
    except Exception:
        return False
    for holder_name in ('hand_model', 'model'):
        holder = getattr(player, holder_name, None)
        table = getattr(holder, 'weapon_dict', None) \
            if holder is not None else None
        if _v2113_mapping(table):
            return True
    return False

def _v2113_cases(player, guid, expected, replay, compatible):
    """Only official class-compatible, GENUINE-GUID cases on the live owner."""
    found = []
    for holder_name in ('hand_model', 'model'):
        holder = getattr(player, holder_name, None)
        table = getattr(holder, 'weapon_dict', None) \
            if holder is not None else None
        if not _v2113_mapping(table):
            continue
        try:
            case = table.get(guid)
        except Exception:
            case = None
        if case is None:
            continue
        if callable(compatible):
            try:
                ok = compatible(case, expected, replay)
            except Exception:
                ok = False
            if not ok:
                _v2113_note('case-class',
                            'held %s on %s cannot express the genuine '
                            'appearance; NOT force-replaced'
                            % (type(case).__name__, holder_name), 2)
                continue
        if not any(existing is case for existing in found):
            found.append(case)
        if len(found) >= 4:
            break
    return found

def _v2113_converge(player, record):
    """Unpoison THIS pair and repair stale case fields officially, bounded."""
    guid = record.get('new_guid')
    new_item = record.get('new_item')
    if not guid or new_item is None:
        return
    equip_id = (_v2113_int(getattr(new_item, 'display_equip_id', 0), 0)
                or _v2113_int(getattr(new_item, 'equip_id', 0), 0))
    if not equip_id:
        return
    matches = globals().get('_v109_melee_visual_case_matches')
    if not callable(matches):
        return
    models = []
    for holder_name in ('hand_model', 'model'):
        holder = getattr(player, holder_name, None)
        table = getattr(holder, 'weapon_dict', None) \
            if holder is not None else None
        if _v2113_mapping(table):
            models.append(table)
    if not models:
        return

    def _all_ready():
        for table in models:
            try:
                case = table.get(guid)
            except Exception:
                return False
            if case is None:
                return False
            try:
                if not matches(case, new_item):
                    return False
            except Exception:
                return False
        return True

    if _all_ready():
        return
    state = _V2113_CONVERGE.get((guid, equip_id))
    if state is None:
        state = [0, 0.0]
        _V2113_CONVERGE[(guid, equip_id)] = state
    now = time.time()
    if state[0] >= 4:
        _v2113_note('converge-exhausted',
                    'equip=%d guid=%r still not verified after 4 bounded '
                    'attempts; memos left in place (fail-closed)'
                    % (equip_id, guid), 1)
        return
    if now - state[1] < 0.75:
        return
    state[0] += 1
    state[1] = now
    failed = globals().get('_V109_MELEE_VISUAL_FAILED')
    if isinstance(failed, dict):
        if failed.pop((guid, equip_id), None) is not None:
            _v2113_note('unpoison',
                        'cleared failure memo for guid=%r equip=%d (case '
                        'now built; memos stop storms, not visibility)'
                        % (guid, equip_id), 2)
    parked = globals().get('_V2101_MELEE_ITEM_BLOCK')
    if isinstance(parked, dict):
        parked.pop(_v2113_int(record.get('item_id'), 0), None)
    change = globals().get('_v109_melee_visual_change_cases')
    if not callable(change):
        return
    try:
        repaired = change(player, guid, new_item, True)
    except Exception as exc:
        _v2113_note('converge-error', 'equip=%d error=%r'
                    % (equip_id, exc), 2)
        return
    _v2113_note('converge', 'equip=%d attempt=%d official same-case '
                'transaction repaired=%r ready=%r'
                % (equip_id, state[0], bool(repaired), _all_ready()), 2)

def _v2113_render(item_id, owner):
    """Render the ACTIVE melee on the LIVE owner; else the v2.105 render.

    Replaces the v2.105 melee render binding.  With no active melee scope
    (or a non-live owner) the ORIGINAL render runs unchanged, so hall and
    failure behaviour are preserved byte-for-byte.
    """
    now = time.time()
    if _V2113_BUSY[0] or now - _V2113_LAST[0] < 0.35:
        return []
    active = globals().get('_v109_melee_active_visual')
    scope = None
    if callable(active):
        try:
            scope = active()
        except Exception:
            scope = None
    live = (bool(scope) and len(scope) >= 3
            and scope[0] is not None and scope[1] is not None
            and _v2113_mapping(scope[2])
            and _v2113_owner_live(scope[0], scope[2]))
    if not live:
        prev = _V2113_PREV[0]
        if callable(prev):
            return prev(item_id, owner)
        return []
    _V2113_LAST[0] = now
    _V2113_BUSY[0] = True
    try:
        player, record = scope[0], scope[2]
        _v2113_converge(player, record)
        guid = record.get('new_guid')
        new_item = record.get('new_item')
        equip_id = (_v2113_int(getattr(new_item, 'display_equip_id', 0), 0)
                    or _v2113_int(getattr(new_item, 'equip_id', 0), 0))
        if not guid or new_item is None or not equip_id:
            return []
        expected = None
        replay = None
        target_fn = globals().get('_v109_melee_visual_target_classes')
        if callable(target_fn):
            try:
                pair = target_fn(equip_id)
                expected = pair[0] if pair else None
                replay = pair[1] if pair and len(pair) > 1 else None
            except Exception:
                expected, replay = None, None
        compatible = globals().get('_v109_melee_visual_case_compatible')
        cases = _v2113_cases(player, guid, expected, replay, compatible)
        if not cases:
            repair = globals().get('_v109_melee_visual_repair_cases')
            if callable(repair):
                try:
                    repair(player, reason='v2113-render')
                except Exception as exc:
                    _v2113_note('repair-declined', 'equip=%d error=%r'
                                % (equip_id, exc), 1)
            cases = _v2113_cases(player, guid, expected, replay, compatible)
        if not cases:
            _v2113_note('no-case',
                        'live melee owner=%s equip=%d has no official '
                        'class-compatible genuine-GUID case; nothing '
                        'invented (device proof pending)'
                        % (type(player).__name__, equip_id), 2)
            return []
        used = []
        for case in cases:
            _v64_drive_melee_channels(case, used, _v2113_note, 'chan-')
        refresh = globals().get('_v109_melee_visual_refresh')
        if callable(refresh):
            try:
                if refresh(player):
                    used.append('OnWeaponListChanged')
            except Exception as exc:
                _v2113_note('refresh-declined',
                            'official OnWeaponListChanged declined %s'
                            % type(exc).__name__, 1)
        _v2113_note('render',
                    'live melee owner=%s item=%d equip=%d official '
                    'channels=%r (Range liveness by genuine GUID in the '
                    'combat backpack; no bare ShowModel, no visibility '
                    'toggle, no invented id; device proof pending)'
                    % (type(player).__name__,
                       _v2113_int(record.get('item_id'), 0), equip_id,
                       tuple(used[:14])), 3)
        return used
    finally:
        _V2113_BUSY[0] = False

_v2113_prev_melee_model = globals().get('_v2104_melee_model')
if callable(_v2113_prev_melee_model) and not getattr(
        _v2113_prev_melee_model, '_v2113_render', False):
    _V2113_PREV[0] = _v2113_prev_melee_model
    _v2113_render._v2113_render = True
    _v2104_melee_model = _v2113_render
elif callable(_v2113_prev_melee_model) and getattr(
        _v2113_prev_melee_model, '_v2113_render', False):
    _V2113_PREV[0] = getattr(
        _v2113_prev_melee_model, '_v2113_prev',
        globals().get('_v2105_melee_render'))
    _v2113_render._v2113_render = True
    _v2104_melee_model = _v2113_render

_step0_install_event_probes_v2113_prev = globals().get(
    '_step0_install_event_probes')
if callable(_step0_install_event_probes_v2113_prev) and not getattr(
        _step0_install_event_probes_v2113_prev, '_v2113_step0', False):
    def _v2113_step0_with_melee():
        try:
            newly = _step0_install_event_probes_v2113_prev()
        except Exception:
            newly = []
        try:
            saved = globals().get('_V109_MELEE_SAVED')
            item_id = 0
            if _v2113_mapping(saved):
                item_id = _v2113_int(saved.get('item_id'), 0)
            visual = globals().get('_v109_melee_visual_apply')
            if item_id and callable(visual):
                visual(item_id)
        except Exception:
            pass
        return newly
    _v2113_step0_with_melee._v2113_step0 = True
    _step0_install_event_probes = _v2113_step0_with_melee

_plog('[V2113] melee visible ready %s (corrected Range liveness: the owner '
      'is live when its combat backpack holds the genuine melee GUID; '
      'failure memo + 20 s park unpoisoned for the ACTIVE pair, bounded 4 '
      'convergence attempts; official same-case transaction then the '
      'official v2.105 channel list drives construction/attach/refresh; '
      'all melee weapons and variants, no id literals; no new thread/tick/'
      'poll; client ceiling unchanged; DEVICE ACCEPTANCE STAYS OPEN) '
      'notes=%r' % (_V2113_TAG, sorted(_V2113_NOTES)))
# <<< V2113_MELEE_VISIBLE_BLOCK_END

# >>> V2114_MELEE_VISIBLE2_BLOCK_START
_V2114_TAG = 'NEXORA-V2114-MELEE-VISIBLE2-v10.12.3-scopesync3'
_V2114_NOTES = {}
_V2114_CONVERGE = {}
_V2114_PREV = [None]
_V2114_LAST = [0.0]

def _v2114_note(key, message, limit=2):
    try:
        count = _V2114_NOTES.get(key, 0)
    except Exception:
        _V2114_NOTES[key] = 0
        count = 0
    if count >= limit or len(_V2114_NOTES) >= 32:
        return
    _V2114_NOTES[key] = count + 1
    _plog('[V2114] %s %s' % (key, message))

def _v2114_int(value, default=0):
    try:
        return int(value)
    except Exception:
        return default

def _v2114_player():
    """The exact v2.103 player resolution (live in hall, locker and combat)."""
    player_fn = globals().get('_v109_melee_visual_player')
    if callable(player_fn):
        try:
            _root, player = player_fn()
            if player is not None:
                return player
        except Exception:
            pass
    cav = globals().get('_v2103_local_cav')
    if callable(cav):
        try:
            return cav()
        except Exception:
            pass
    return None

def _v2114_cases(player):
    """Live MeleeCase instances on the resolved player's two models.

    Actual MeleeCase subclasses from runtime dump:
      - MeleeCase (base)            gclient.gameplay.logic_base.equips.melee_case
      - HeirloomCase                gclient.gameplay.logic_base.equips.heirloom_case
      - DualMeleeCase               gclient.gameplay.logic_base.equips.dual_melee_case
      - GunMeleeCase                gclient.gameplay.logic_base.equips.gun_melee_case
    """
    found = []
    melee_case_names = {'MeleeCase', 'HeirloomCase', 'DualMeleeCase', 'GunMeleeCase'}
    for name in ('hand_model', 'model'):
        obj = getattr(player, name, None)
        cases = getattr(obj, 'weapon_dict', None)
        if cases is None or not callable(getattr(cases, 'values', None)):
            continue
        try:
            values = list(cases.values())[:16]
        except Exception:
            continue
        for case in values:
            if case is None or type(case).__name__ not in melee_case_names:
                continue
            if not any(existing[2] is case for existing in found):
                found.append((name, obj, case))
    return found

def _v2114_active_pick():
    """Fields of the ACTIVE injected melee pick, or None (no literals)."""
    try:
        saved = globals().get('_V109_MELEE_SAVED')
        if not saved or not callable(getattr(saved, 'get', None)):
            return None
        item_id = _v2114_int(saved.get('item_id'), 0)
        if not item_id:
            return None
        lookup = globals().get('_v109_injected_record')
        record = lookup(item_id) if callable(lookup) else None
        if not record or record[1] != 'melee':
            return None
        native = record[2]
        row = _v109_lobby_item_row(item_id) if callable(globals().get('_v109_lobby_item_row')) else None
        skin_id = (_v2114_int(getattr(native, 'skin_template_id', 0), 0)
                   or (_v109_melee_template(native, row, 'skin', item_id)
                       if callable(globals().get('_v109_melee_template')) else 0))
        guise_id = (_v2114_int(getattr(native, 'guise_template_id', 0), 0)
                    or (_v109_melee_template(native, row, 'guise', item_id)
                        if callable(globals().get('_v109_melee_template')) else 0))
        equip_id = (_v2114_int(getattr(native, 'display_equip_id', 0), 0)
                    or _v2114_int(getattr(native, 'equip_id', 0), 0))
        if not equip_id and (skin_id or guise_id):
            try:
                wu = sys.modules.get('gshare.weapon_util')
                fn = getattr(wu, 'GetMeleeSkinRealEquipId', None) if wu else None
                if callable(fn):
                    equip_id = _v2114_int(fn(skin_id or guise_id), 0)
            except Exception:
                equip_id = 0
        if not equip_id and row is not None and callable(globals().get('_v109_melee_equip')):
            equip_id = _v2114_int(_v109_melee_equip(row), 0)
        if not equip_id:
            return None
        return {
            'item_id': item_id,
            'equip_id': equip_id,
            'skin_id': skin_id,
            'guise_id': guise_id,
            'guise_item_id': (_v2114_int(getattr(native, 'display_guise_item_id', 0), 0)
                              or (item_id if guise_id else 0)),
        }
    except Exception:
        return None

def _v2114_guise_repair(case, model, fields):
    """Official guise transaction; half-built case -> fields + first channel."""
    changed = False
    target_guise = fields['guise_id']
    target_item = fields['guise_item_id']
    try:
        current = _v2114_int(getattr(case, 'guise_id', 0), 0)
    except Exception:
        current = 0
    guise = getattr(case, 'ChangeWeaponGuise', None)
    if current != target_guise and callable(guise):
        ready_fn = globals().get('_v2101_melee_guise_ready')
        can_guise = bool(ready_fn(case)) if callable(ready_fn) else True
        ok = False
        if can_guise:
            try:
                guise(target_guise or None, target_item or None)
                changed = True
                ok = True
            except Exception as exc:
                _v2114_note('guise-crash',
                            'official ChangeWeaponGuise declined %s on %s; '
                            'committing authenticated fields directly'
                            % (type(exc).__name__, type(case).__name__), 2)
        if not ok:
            for name, value in (('weapon_id', fields['equip_id']),
                                ('body_weapon_id', fields['equip_id']),
                                ('skin_id', fields['skin_id']),
                                ('guise_id', target_guise),
                                ('guise_item_id', target_item or None)):
                try:
                    setattr(case, name, value)
                    changed = True
                except Exception:
                    continue
            drv = globals().get('_v44_melee_drive_official_model')
            if callable(drv):
                try:
                    used = drv(case) or []
                    if used:
                        _v2114_note('guise-fallback',
                                    'official drive %r took over (equip retained)'
                                    % (tuple(used),), 2)
                        changed = True
                except Exception:
                    pass
    return changed

def _v2114_drive(case, model, fields):
    """Official side-safe refresh + guise repair on ONE live case."""
    used = []
    _v64_drive_melee_channels(case, used, _v2114_note, 'chan-')
    try:
        current = _v2114_int(getattr(case, 'weapon_id', 0), 0)
    except Exception:
        current = 0
    if fields and current == fields['equip_id']:
        _v2114_guise_repair(case, model, fields)
    return used

def _v2114_unpoison(fields, guids):
    """Clear THIS pick's stale memos now that the case provably builds."""
    if not fields:
        return
    state = _V2114_CONVERGE.setdefault(fields['equip_id'], [0, 0.0])
    now = time.time()
    if state[0] >= 4:
        _v2114_note('unpoison-exhausted',
                    'equip=%d still unverified after 4 bounded passes'
                    % fields['equip_id'], 1)
        return
    if now - state[1] < 0.75:
        return
    state[0] += 1
    state[1] = now
    cleared = 0
    failed = globals().get('_V109_MELEE_VISUAL_FAILED')
    if isinstance(failed, dict):
        for key in [k for k in list(failed)[:32]
                    if k[1] == fields['equip_id'] and k[0] in guids]:
            failed.pop(key, None)
            cleared += 1
    parked = globals().get('_V2101_MELEE_ITEM_BLOCK')
    if isinstance(parked, dict) and parked.pop(fields['item_id'], None) \
            is not None:
        cleared += 1
    if cleared:
        _v2114_note('unpoison',
                    'equip=%d cleared %d stale memo(s) after a successful '
                    'construction drive (memos stop storms, not visibility)'
                    % (fields['equip_id'], cleared), 2)

def _v2114_melee_model_refresh(item_id):
    """v2.103 refresh FIRST, then the equip-site construction drive."""
    result = None
    prev = _V2114_PREV[0]
    if callable(prev):
        try:
            result = prev(item_id)
        except Exception:
            result = None
    try:
        now = time.time()
        if now - _V2114_LAST[0] < 0.35:
            return result
        _V2114_LAST[0] = now
        player = _v2114_player()
        if player is None:
            return result
        pairs = _v2114_cases(player)
        if not pairs:
            return result
        fields = _v2114_active_pick()
        guids = set()
        used_all = []
        for _label, model, case in pairs:
            try:
                guid = getattr(case, 'weapon_guid', None)
                if guid:
                    guids.add(guid)
            except Exception:
                continue
            try:
                for name in _v2114_drive(case, model, fields or {
                        'equip_id': 0, 'skin_id': 0, 'guise_id': 0,
                        'guise_item_id': 0, 'item_id': 0}):
                    if name not in used_all:
                        used_all.append(name)
            except Exception as exc:
                _v2114_note('drive-error', 'case drive declined %s'
                            % type(exc).__name__, 2)
        refresh = globals().get('_v109_melee_visual_refresh')
        if callable(refresh) and pairs:
            try:
                if refresh(player):
                    used_all.append('OnWeaponListChanged')
            except Exception as exc:
                _v2114_note('refresh-declined',
                            'official OnWeaponListChanged declined %s'
                            % type(exc).__name__, 1)
        if fields and used_all:
            _v2114_unpoison(fields, guids)
        _v2114_note('drive',
                    'equip-site construction drive item=%s cases=%d '
                    'official channels=%r (live models via the v2.103 '
                    'resolution; no bare ShowModel, no visibility toggle, '
                    'no invented id; device proof pending)'
                    % (fields and fields['item_id'] or _v2114_int(item_id,
                       0), len(pairs), tuple(used_all[:14])), 3)
    except Exception as exc:
        _v2114_note('drive-guard', 'guarded error %r' % (exc,), 2)
    return result

def _v2114_install():
    prev = globals().get('_v2103_melee_model_refresh')
    if not callable(prev):
        return False
    if getattr(prev, '_v2114_refresh', False):
        _V2114_PREV[0] = getattr(prev, '_v2114_prev', None)
    else:
        _V2114_PREV[0] = prev
    _v2114_melee_model_refresh._v2114_prev = _V2114_PREV[0]
    _v2114_melee_model_refresh._v2114_refresh = True
    globals()['_v2103_melee_model_refresh'] = _v2114_melee_model_refresh
    return True

_v2114_installed = _v2114_install()

_step0_install_event_probes_v2114_prev = globals().get(
    '_step0_install_event_probes')
if callable(_step0_install_event_probes_v2114_prev) and not getattr(
        _step0_install_event_probes_v2114_prev, '_v2114_step0', False):
    def _v2114_step0_with_drive():
        try:
            newly = _step0_install_event_probes_v2114_prev()
        except Exception:
            newly = []
        try:
            saved = globals().get('_V109_MELEE_SAVED')
            item_id = 0
            if saved and callable(getattr(saved, 'get', None)):
                item_id = _v2114_int(saved.get('item_id'), 0)
            refresh = globals().get('_v2103_melee_model_refresh')
            if item_id and callable(refresh):
                refresh(item_id)
        except Exception:
            pass
        return newly
    _v2114_step0_with_drive._v2114_step0 = True
    _step0_install_event_probes = _v2114_step0_with_drive

_plog('[V2114] melee visible 2 ready %s (equip-site construction drive on '
      'the live models the v2.103 resolution already reaches: official '
      'v2.105 channel list per MeleeCase + crash-safe guise repair for the '
      'ACTIVE pick + bounded memo unpoison + step0 re-drive; the v2.113 '
      'combat-record render stays for live combat; all melee weapons and '
      'variants, no id literals; no new thread/tick/poll; client ceiling '
      'unchanged; DEVICE ACCEPTANCE STAYS OPEN) installed=%r notes=%r'
      % (_V2114_TAG, _v2114_installed, sorted(_V2114_NOTES)))
# <<< V2114_MELEE_VISIBLE2_BLOCK_END

# >>> V2116_THREAD_DISCIPLINE_BLOCK_START

_game_mark_thread_v2116_base = globals().get('_game_mark_thread')

def _game_mark_thread():
    """v2.116: only an already-proven game thread may claim the tid."""
    try:
        if _game_on_game_thread():
            _game_mark_thread_v2116_base()
    except Exception:
        pass

_game_pump_v2116_base = globals().get('_game_pump')

def _game_pump():
    """v2.116: never drain queued engine work off the game thread."""
    try:
        if not _game_on_game_thread():
            return 0
    except Exception:
        return 0
    return _game_pump_v2116_base()

_V2116_ESP_BASE = globals().get('_esp_aim_tick')
if callable(_V2116_ESP_BASE) and not getattr(_V2116_ESP_BASE,
                                             '_v2116_stamp', False):
    def _v2116_esp_tick(*a, **k):
        try:
            _game_mark_thread_v2116_base()
        except Exception:
            pass
        return _V2116_ESP_BASE(*a, **k)
    _v2116_esp_tick._v2116_stamp = True
    _esp_aim_tick = _v2116_esp_tick

_V2116_BASE_DRIVE = globals().get('_v2114_drive')

def _v2114_drive(case, model, fields):
    """v2.116: official construction channels run on the game thread."""
    base = _V2116_BASE_DRIVE
    if not callable(base):
        return []
    try:
        safe = _v842_safe_game_thread()
    except Exception:
        safe = False
    if safe:
        try:
            used = base(case, model, fields) or []
        except Exception as exc:
            _v2114_note('v2116-drive-inline', 'inline drive declined %s'
                        % type(exc).__name__, 2)
            return []
        if fields and used:
            try:
                guid = getattr(case, 'weapon_guid', None)
                _v2114_unpoison(fields, {guid} if guid else set())
            except Exception:
                pass
        return used

    def _v2116_job():
        try:
            base(case, model, fields)
        except Exception as exc:
            _v2114_note('v2116-drive-queued', 'queued drive declined %s'
                        % type(exc).__name__, 2)
        if fields:
            try:
                guid = getattr(case, 'weapon_guid', None)
                _v2114_unpoison(fields, {guid} if guid else set())
            except Exception:
                pass

    try:
        _game_post('v2116-melee-drive', _v2116_job)
    except Exception:
        return []
    _v2114_note('v2116-queue', 'construction drive queued for the game '
                'thread (off-thread engine calls crashed 3x in the v2.115 '
                'device log)', 2)
    return ['v2116-queued-game-thread']

_plog('[V2116] thread discipline ready %s (game-thread stamping pinned to '
      'the Space post-tick; the pump refuses off-thread drains; the v2.114 '
      'melee construction drive dispatches through the existing game-thread '
      'pump instead of calling attach/effect channels on workers; no new '
      'thread/tick/poll; all earlier contracts retained; DEVICE ACCEPTANCE '
      'STAYS OPEN) esp_stamp=%r base_drive=%r'
      % ('NEXORA-V2116-THREAD-DISCIPLINE-v10.12.3-scopesync3',
         getattr(globals().get('_esp_aim_tick'), '_v2116_stamp', False),
         callable(_V2116_BASE_DRIVE)))
# <<< V2116_THREAD_DISCIPLINE_BLOCK_END

# >>> V2117_MARSHAL_COMPLETE_BLOCK_START

_V2117_BASE_REFRESH = globals().get('_v2103_melee_model_refresh')

def _v2117_melee_model_refresh(item_id):
    """v2.117: the whole v2.114 refresh runs on the game thread only."""
    base = _V2117_BASE_REFRESH
    if not callable(base):
        return []
    try:
        safe = _v842_safe_game_thread()
    except Exception:
        safe = False
    if safe:
        return base(item_id)

    def _v2117_job():
        try:
            base(item_id)
        except Exception as exc:
            _v2114_note('v2117-refresh-queued',
                        'queued refresh declined %s' % type(exc).__name__, 2)

    try:
        _game_post('v2117-melee-refresh', _v2117_job)
    except Exception:
        return []
    _v2114_note('v2117-queue', 'full melee refresh queued for the game '
                'thread (the v2.103 prev-refresh crashed inline on the '
                'watcher in the v2.116 device log)', 2)
    return []

if callable(_V2117_BASE_REFRESH) and not getattr(
        _V2117_BASE_REFRESH, '_v2117_guard', False):
    _v2117_melee_model_refresh._v2117_guard = True
    globals()['_v2103_melee_model_refresh'] = _v2117_melee_model_refresh

_plog('[V2117] marshal complete ready %s (the WHOLE v2.114 melee refresh '
      '- including the v2.103 prev-refresh with its InitWeapon/channel '
      'list - now runs only on a proven game thread or through the '
      'existing game-thread pump; no new thread/tick/poll; no earlier '
      'block touched; DEVICE ACCEPTANCE STAYS OPEN) guarded=%r base=%r'
      % ('NEXORA-V2117-MARSHAL-COMPLETE-v10.12.3-scopesync3',
         getattr(globals().get('_v2103_melee_model_refresh'),
                 '_v2117_guard', False),
         callable(_V2117_BASE_REFRESH)))
# <<< V2117_MARSHAL_COMPLETE_BLOCK_END

# >>> V2118_STRIKER_MENU_REMOVED_BLOCK_START
_V2118_HEAVY_JOB_NAMES = ('v2116-melee-drive', 'v2117-melee-refresh', 'weapon-scopesync')

_game_post_v2118_base = globals().get('_game_post')

def _game_post(name, fn, *args, **kwargs):
    """v2.118: heavy melee jobs keep-newest-only; everything else as before."""
    if name not in _V2118_HEAVY_JOB_NAMES:
        return _game_post_v2118_base(name, fn, *args, **kwargs)
    try:
        with _GAME_ACTIONS_LOCK:
            for i, action in enumerate(_GAME_ACTIONS):
                if action[0] == name:
                    _GAME_ACTIONS[i] = (name, fn, args, kwargs)
                    _GAME_STATS['posted'] += 1
                    return True
            _GAME_ACTIONS.append((name, fn, args, kwargs))
        _GAME_STATS['posted'] += 1
        return True
    except Exception:
        return _game_post_v2118_base(name, fn, *args, **kwargs)

_V2118_LAST_QUEUE = [0.0]
_v2118_refresh_base = globals().get('_v2103_melee_model_refresh')

def _v2103_melee_model_refresh(item_id):
    """v2.118: at most one queued whole-refresh per 1.0 s window."""
    base = _v2118_refresh_base
    if not callable(base) or getattr(base, '_v2118_throttle', False):
        result = base(item_id) if callable(base) else []
        return result
    try:
        import time as _t
        now = _t.time()
        if now - _V2118_LAST_QUEUE[0] < 1.0:
            return []
        _V2118_LAST_QUEUE[0] = now
    except Exception:
        pass
    return base(item_id)

_v2103_melee_model_refresh._v2118_throttle = True

_plog('[V2118] striker menu removed + game-thread budget ready %s '
      '(native picker card REMOVED per user direction; the unlock-'
      'striker row and every payload unlock-layer contract remain; the '
      'v2.117 on-thread melee work is retained but COALESCED to '
      'newest-only and THROTTLED to <=1 queued refresh per 1.0 s so the '
      'game thread can no longer be stalled into an ANR kill; no new '
      'thread/tick/poll; no earlier block touched; DEVICE ACCEPTANCE '
      'STAYS OPEN) coalesce=%r throttle=%r'
      % ('NEXORA-V2118-STRIKER-MENU-REMOVED-v10.12.3-scopesync3',
         'v2117-melee-refresh' in _V2118_HEAVY_JOB_NAMES,
         getattr(globals().get('_v2103_melee_model_refresh'),
                 '_v2118_throttle', False)))
# <<< V2118_STRIKER_MENU_REMOVED_BLOCK_END

# >>> V2129_PERF_SWEEP_BLOCK_START

_V2129_ROW_CACHE = {}
_V2129_HITMAP_CACHE = {}
_V2129_PURGE_SEEN = [0]
_v2129_prev_template_row = _v218a_template_row
_v2129_prev_hit_map = _v218a_hit_map
_v2129_prev_merge_skin = _v218m_merge_skin

def _v2129_invalidate_fx_caches():
    """One clear point for both per-skin memo caches."""
    _V2129_ROW_CACHE.clear()
    _V2129_HITMAP_CACHE.clear()
    _he = globals().get('_V65_HIT_EFFECT_CACHE')
    if isinstance(_he, dict):
        _he.clear()

def _v218a_template_row(skin_id):
    """v2.129 PERF-SWEEP: memoized template-row lookup.

    The original re-walked every FX source module for the row TWICE per
    bullet hit (and again inside the repair path).  The rows are live
    module-table objects that the merge channels mutate IN PLACE, so a
    cached (template_id, row) pair stays fresh; the merge wrapper below
    clears the cache whenever a merge touches the tables.  Bounded at
    64 skins - a session uses a handful."""
    cached = _V2129_ROW_CACHE.get(skin_id, False)
    if cached is not False:
        return cached
    result = _v2129_prev_template_row(skin_id)
    if len(_V2129_ROW_CACHE) > 64:
        _V2129_ROW_CACHE.clear()
    _V2129_ROW_CACHE[skin_id] = result
    return result

def _v218a_hit_map(skin_id):
    """v2.129 PERF-SWEEP: memoized hit map, handed out as a copy.

    The original rebuilt this dict from the template tables on every
    bullet hit (twice in the prepare path).  The authentic values only
    change through _v218m_merge_skin, which now invalidates this cache,
    so a memo is byte-equivalent between merges.  Callers may store the
    returned dict into hit-effect mappings and mutate it, so the cache
    hands out a shallow copy of its small map."""
    cached = _V2129_HITMAP_CACHE.get(skin_id, False)
    if cached is not False:
        return dict(cached) if cached else None
    result = _v2129_prev_hit_map(skin_id)
    if len(_V2129_HITMAP_CACHE) > 64:
        _V2129_HITMAP_CACHE.clear()
    _V2129_HITMAP_CACHE[skin_id] = result
    return dict(result) if result else None

def _v218m_merge_skin(skin_id):
    """v2.129 PERF-SWEEP: the merge mutates the shared rows in place -
    after it runs, both memo caches are cleared so the next hit reads
    the freshly merged authentic values."""
    result = _v2129_prev_merge_skin(skin_id)
    _v2129_invalidate_fx_caches()
    return result

def _v8_purge_skin_proto_cache():
    """v2.129 PERF-SWEEP: TARGETED purge - no full-heap walk.

    THE v2.126-SESSION MEASUREMENT: the original walked the WHOLE
    Python heap (the gc object list) on the calling thread, and the
    caller is the striker addon pass DURING equips/hero swaps on the
    game thread.  The fresh window measured game-thread stalls of
    0.68 s / 0.78 s / 2.05 s directly after [HERO-FX] lines.  Same
    contract (cooldown, note line, pop 'hero_skin_proto' from instance
    dicts so the wrapped cached_property recomputes), but the walk now
    covers the LIVE hero/avatar objects only: the local combat avatar,
    the space's entities and the tracked hero live objects - exactly
    the instances that read hero_skin_proto.  Sub-millisecond; no new
    thread; no heap materialization; the earlier block's def stays in
    the file but this later def is the one Python calls."""
    try:
        if time.time() - _v8_purge_at[0] < 5.0:
            return
        _v8_purge_at[0] = time.time()
        targets = []
        try:
            me = globals().get('_local_combat_avatar')
            obj = me() if callable(me) else None
            if obj is not None:
                targets.append(obj)
        except Exception:
            pass
        try:
            sp = globals().get('_esp_space')
            inst = sp() if callable(sp) else None
            ents = getattr(inst, 'entities', None)
            if ents:
                targets.extend(list(ents.values())[:64])
        except Exception:
            pass
        try:
            live = globals().get('_hero_live_objects')
            if callable(live):
                targets.extend(list(live())[:64])
        except Exception:
            pass
        n = 0
        seen = set()
        for obj in targets:
            try:
                if obj is None:
                    continue
                key = id(obj)
                if key in seen:
                    continue
                seen.add(key)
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
                         'hero_skin_proto cache purged n=%d (targeted)'
                         % (n,))
        elif _V2129_PURGE_SEEN[0] < 3:
            _herofx_note('hsp-purge',
                         'targeted purge found no cached instances '
                         '(request #%d; the full-heap walk is retired '
                         'in v2.129)' % (_V2129_PURGE_SEEN[0] + 1,))
        _V2129_PURGE_SEEN[0] += 1
    except Exception:
        pass

_plog('[V2129] perf-sweep ready %s (the user asked: scan the whole src '
      'for ms drop / lag and fix or remove.  EVIDENCE-FIRST scan of the '
      'v2.126 session: 16 game-thread stalls of 0.43-2.05 s, clustered '
      'on equip/hero-swap events - 5 directly after [CUNLOCK] (the '
      'unlock feature own work, untouched by design), the THREE '
      'BIGGEST after [HERO-FX]: the v8.10 cache purge walked the '
      'WHOLE Python heap (the gc object list) on the game thread at '
      'every addon pass.  FIX 1: the purge is now TARGETED at the live '
      'hero/avatar objects (sub-ms, same contract, deep walk retired) - '
      'kills the 0.7-2.05 s equip/hero-swap stalls.  FIX 2: the '
      'per-bullet-hit path rebuilt the template-row lookup and the hit '
      'map from the FX tables TWICE per hit - both are now memoized per '
      'skin (bounded 64) and invalidated by the merge wrapper, so the '
      'values stay byte-identical between merges.  NOT TOUCHED on '
      'purpose: CUNLOCK warehouse injection work (the unlock feature '
      'itself), the V2114 coalesced melee refresh (wake-adjacent), the '
      'ESP gates (already 10 Hz + idle-gated), the buffered async '
      'logging (never on the game thread), and NOTHING structural - no '
      'new thread, no earlier block touched, the v2.118 rollback bytes '
      'stay a byte-exact prefix of this payload; DEVICE ACCEPTANCE '
      'STAYS OPEN) resolver=%r purge_prev=%r memo_prev=%r'
      % ('NEXORA-V2129-PERF-SWEEP-v10.12.3-scopesync3',
         callable(globals().get('_local_combat_avatar')),
         callable(globals().get('_v2129_prev_merge_skin')),
         callable(globals().get('_v2129_prev_hit_map'))))
# <<< V2129_PERF_SWEEP_BLOCK_END

# >>> V2130_MELEE_VISIBLE_ALL_BLOCK_START

_V2130_PREV_GATE = globals().get('_v2105_not_detached')
_V2130_NOTES = {}

def _v2130_note(key, message, limit=2):
    """Bounded, de-duplicated diagnostic; never a per-frame stream."""
    try:
        count = _V2130_NOTES.get(key, 0)
        if count >= limit:
            return
        if len(_V2130_NOTES) >= 64 and key not in _V2130_NOTES:
            for old in list(_V2130_NOTES.keys())[:16]:
                _V2130_NOTES.pop(old, None)
        _V2130_NOTES[key] = count + 1
        fn = globals().get('_plog')
        if callable(fn):
            fn('%s' % (message,))
    except Exception:
        pass

def _v2130_owner_holds_live_melee(obj):
    """Object-owned ownership proof (the v2.113 standard, GUID-agnostic).

    Reads ONLY the object: not destroyed, not detached, the combat
    backpack currently holds A melee weapon (any guid - no id literals),
    and a model weapon_dict is still reachable.  Two bounded getattr
    chains; called only from the throttled render pass.
    """
    if obj is None:
        return False
    try:
        if getattr(obj, 'is_destroyed', False):
            return False
        if getattr(obj, 'detached', False):
            return False
    except Exception:
        return False
    backpack = getattr(obj, 'backpack', None)
    getter = getattr(backpack, 'GetMeleeWeapon', None)
    if not callable(getter):
        return False
    try:
        if not getter():
            return False
    except Exception:
        return False
    for holder_name in ('hand_model', 'model'):
        holder = getattr(obj, holder_name, None)
        table = getattr(holder, 'weapon_dict', None) \
            if holder is not None else None
        if table is not None and callable(getattr(table, 'get', None)):
            return True
    return False

def _v2105_not_detached(obj):
    """v2.130: runtime verdict first; reopen for a live melee owner.

    The original chain (the v2.105 probes plus the v2.106 official
    resolver identities) stays authoritative.  When it declines a LIVE
    match owner - which leaves every melee unrendered after the match
    hand rebuild - the object-owned v2.113-standard proof reopens the
    gate so the official render drive runs again, for every melee skin.
    """
    prev = _V2130_PREV_GATE
    if prev is not None:
        try:
            if prev(obj):
                return True
        except Exception:
            pass
    try:
        if _v2130_owner_holds_live_melee(obj):
            _v2130_note('gate-reopened',
                        '[V2130] render gate reopened for a live melee '
                        'owner (match hand rebuild)')
            return True
    except Exception:
        pass
    return False

_plog('[V2130] melee visible all ready '
      'NEXORA-V2130-MELEE-VISIBLE-ALL-v10.12.3-scopesync3 '
      '(the render gate now also accepts the object-owned v2.113 '
      'liveness proof; prev chain %s)'
      % ('bound' if _V2130_PREV_GATE is not None else 'MISSING'))
# <<< V2130_MELEE_VISIBLE_ALL_BLOCK_END

# >>> V2131_MELEE_PERSIST_BLOCK_START

_V2131_PREV_GATE = globals().get('_v2105_not_detached')
_V2131_PREV_ENFORCE = globals().get('_weaponfx_enforce')
_V2131_NOTES = {}
_V2131_INSTALLED = [False]
_V2131_LAST_TRY = [0.0]

def _v2131_note(key, message, limit=2):
    """Bounded, de-duplicated diagnostic; never a per-frame stream."""
    try:
        count = _V2131_NOTES.get(key, 0)
        if count >= limit:
            return
        if len(_V2131_NOTES) >= 64 and key not in _V2131_NOTES:
            for old in list(_V2131_NOTES.keys())[:16]:
                _V2131_NOTES.pop(old, None)
        _V2131_NOTES[key] = count + 1
        fn = globals().get('_plog')
        if callable(fn):
            fn('%s' % (message,))
    except Exception:
        pass

def _v2131_install():
    """Wrap the arity-bearing case channels ONCE on the official classes."""
    try:
        from gclient.gameplay.logic_base.equips.equip_case import EQUIP_CASE_DICT as _REG
    except Exception:
        return False
    if not isinstance(_REG, dict) or not _REG:
        return False
    installed = 0
    for _cls in list(dict.fromkeys(_REG.values())):
        if not callable(_cls) or not hasattr(_cls, '__mro__'):
            continue
        for _name, _kind in (
                ('_CreateWeaponModel', 'create'),
                ('PostWeaponModelTachForAvatar', 'owner'),
                ('ShowWeaponBodyEffectVisible', 'visible'),
                ('ModelAnimArmWeapon', 'model')):
            try:
                _prev = getattr(_cls, _name, None)
            except Exception:
                continue
            if not callable(_prev):
                continue
            if getattr(_prev, '_v2131_official_shape', False) \
                    or getattr(_cls, '_v2131_done_' + _name, False):
                continue

            def _make(_prev, _kind, _name):
                def wrapper(self, *a, **k):
                    if a or k:
                        return _prev(self, *a, **k)
                    try:
                        if _kind == 'create':
                            current = getattr(self, 'model', None)
                            if current is not None:
                                return current
                            wid = getattr(self, 'weapon_id', None)
                            sid = getattr(self, 'skin_id', None)
                            if wid is None or sid is None:
                                return None
                            model = _prev(self, wid, sid)
                            if model is not None:
                                try:
                                    self.model = model
                                except Exception:
                                    pass
                            return model
                        if _kind == 'owner':
                            owner = getattr(self, 'owner', None)
                            if owner is None:
                                return None
                            return _prev(self, owner)
                        if _kind == 'visible':
                            return _prev(self, True)
                        model = getattr(self, 'model', None) \
                            or getattr(self, 'weapon_model', None)
                        if model is None:
                            return None
                        return _prev(self, model)
                    except Exception as _exc:
                        _v2131_note('shim-' + _name,
                                    '[V2131] %s official-shape shim '
                                    'declined %s' % (_name,
                                                     type(_exc).__name__))
                        return None
                wrapper._v2131_official_shape = True
                wrapper.__name__ = getattr(_prev, '__name__', _name)
                return wrapper

            try:
                setattr(_cls, _name, _make(_prev, _kind, _name))
                setattr(_cls, '_v2131_done_' + _name, True)
                installed += 1
            except Exception:
                continue
    if installed:
        _v2131_note('install',
                    '[V2131] official-shape shims installed on %d case '
                    'channel(s) (registry classes; zero-arg calls get the '
                    'official defaults, arg calls pass through)'
                    % installed, 1)
        _V2131_INSTALLED[0] = True
    return _V2131_INSTALLED[0]

if _V2131_PREV_ENFORCE is not None and not getattr(
        _V2131_PREV_ENFORCE, '_v2131_rearm', False):
    def _v2131_enforce_with_rearm(reason='pump', *a, **k):
        """Prev first; a rebuild event re-arms the bounded melee budgets."""
        rebuilt = _V2131_PREV_ENFORCE(reason, *a, **k)
        try:
            if rebuilt:
                converge = globals().get('_V2114_CONVERGE')
                if isinstance(converge, dict) and converge:
                    for _key in list(converge)[:32]:
                        converge[_key] = [0, 0.0]
                _v2131_note('rearm',
                            '[V2131] %d case(s) rebuilt by the game - '
                            'bounded melee converge budgets re-armed'
                            % rebuilt, 3)
        except Exception:
            pass
        return rebuilt
    _v2131_enforce_with_rearm._v2131_rearm = True
    _weaponfx_enforce = _v2131_enforce_with_rearm

def _v2105_not_detached(obj):
    """v2.131: the v2.130 verdict first; install the shims when ready.

    The v2.130 shadow (runtime chain + the v2.113-standard object proof)
    stays authoritative; this layer only adds the once-per-10s install
    attempt for the official-shape shims until the equips module exists.
    """
    try:
        if not _V2131_INSTALLED[0]:
            now = time.time()
            if now - _V2131_LAST_TRY[0] >= 10.0:
                _V2131_LAST_TRY[0] = now
                _v2131_install()
    except Exception:
        pass
    prev = _V2131_PREV_GATE
    if prev is not None:
        try:
            if prev(obj):
                return True
        except Exception:
            pass
    try:
        probe = globals().get('_v2130_owner_holds_live_melee')
        if callable(probe) and probe(obj):
            _v2131_note('gate-reopened',
                        '[V2130] render gate reopened for a live melee '
                        'owner (match hand rebuild)')
            return True
    except Exception:
        pass
    return False

_v2131_install()
_plog('[V2131] melee persist ready '
      'NEXORA-V2131-MELEE-PERSIST-v10.12.3-scopesync3 '
      '(official-shape shims: zero-arg case channels get the '
      'corpus-decoded official defaults from the case itself; rebuild '
      're-arm: every game case rebuild re-arms the bounded melee '
      'converge budgets; prev gate chain intact)')
# <<< V2131_MELEE_PERSIST_BLOCK_END

# >>> V2132_WEAPONS_UNLOCK_ALL_BLOCK_START

_V109_NATIVE_CATEGORIES = _V109_NATIVE_CATEGORIES | frozenset(('weapon',))
_V109_CATEGORY_KEYS = _V109_CATEGORY_KEYS + (('weapon', 'bUnlockWeapons'),)
_V109_CATEGORY_KEY_MAP = dict(_V109_CATEGORY_KEYS)
_V109_ACTIVE_LOCAL_RPCS = _V109_ACTIVE_LOCAL_RPCS | frozenset(
    ('ArmGunSkin', 'ArmGunGuise'))

_V2132_PREV_FORCED_WEAPON_SKIN = globals().get('_get_forced_weapon_skin')

def _get_forced_weapon_skin(equip_id):
    """v2.132: real vault equips own the identity while the vault is on.

    The menu skin changer was removed; a stale iSkin_<equip> selection
    must not override the game's own real equip (and with it the HUD /
    tracer / muzzle / broadcast identity that flows from real equips).
    """
    try:
        if sync_attrs.get('bUnlockWeapons', False):
            return None
    except Exception:
        pass
    prev = _V2132_PREV_FORCED_WEAPON_SKIN
    if prev is not None:
        try:
            return prev(equip_id)
        except Exception:
            pass
    return None

_plog('[V2132] weapons unlock all ready '
      'NEXORA-V2132-WEAPONS-UNLOCK-ALL-v10.12.3-scopesync3 '
      '(weapon vault category enabled behind bUnlockWeapons; '
      'ArmGunSkin/ArmGunGuise active with the ApplyMelee contract; '
      'stale iSkin injection yields to real equips while the vault is '
      'on; FX identity rides real equips and bSkinHack)')
# <<< V2132_WEAPONS_UNLOCK_ALL_BLOCK_END

# >>> V2133_WEAPONS_ROUND2_BLOCK_START

_V2133_PREV_LOCAL_RPCS = globals().get('_V109_LOCAL_RPCS')
if _V2133_PREV_LOCAL_RPCS is not None:
    _V109_LOCAL_RPCS = frozenset(tuple(_V2133_PREV_LOCAL_RPCS) +
                                 ('ArmGunSkin', 'ArmGunGuise'))

_v2133_sweep = {'sig': None, 'queued': 0}
_v2133_template_to_item = {}
_v2133_arg_cache = {}
_v2133_owned_reported = [0]

def _v2133_weapon_subtypes():
    """Resolve gun cosmetic subtype numbers from the game's own enums."""
    values = []
    try:
        consts = sys.modules.get('gshare.consts')
        enum = getattr(consts, 'WarehouseItemType', None) if consts else None
        if enum is None:
            module = sys.modules.get('gshare.ihall_item')
            inner = getattr(module, 'consts', None) if module else None
            enum = getattr(inner, 'WarehouseItemType', None) if inner else None
        for name in ('GunSkin', 'GunGuise'):
            value = None
            try:
                value = getattr(enum, 'name_to_values', {}).get(name)
            except Exception:
                value = None
            if value is None and enum is not None:
                value = getattr(enum, name, None)
            number = _v109_int(value, 0)
            if number:
                values.append((number, False))
    except Exception:
        pass
    try:
        enum = _v109_enum()
        for name in ('GunSkin', 'GunOpticReticle', 'GunDiyAnim', 'Heirloom'):
            value = None
            try:
                value = getattr(enum, 'name_to_values', {}).get(name)
            except Exception:
                value = None
            if value is None and enum is not None:
                value = getattr(enum, name, None)
            number = _v109_int(value, 0)
            if number:
                values.append((number, True))
    except Exception:
        pass
    return values

def _v2133_build_template_map():
    """One-shot template->item map from the small gun-skin catalog module."""
    if _v2133_template_to_item:
        return _v2133_template_to_item
    try:
        module = sys.modules.get('gclient.data.lobby_gun_skin_item_data')
        data = getattr(module, 'data', None) if module else None
        if isinstance(data, dict):
            for raw_id, row in list(data.items())[:8192]:
                item_id = _v109_int(raw_id, 0)
                skin = _v109_field(row, 'skin', {}) or {}
                template = _v109_int(_v109_field(skin, 'template_id', 0), 0)
                if item_id and template:
                    _v2133_template_to_item[template] = item_id
    except Exception:
        pass
    return _v2133_template_to_item

def _v2133_weapon_sweep(warehouse):
    """Queue every gun cosmetic id from the native subtype indexes once."""
    if warehouse is None:
        return 0
    signature = _v109_signature()
    if _v2133_sweep.get('sig') == signature:
        return _v2133_sweep.get('queued', 0)
    _v2133_sweep['sig'] = signature
    total = 0
    try:
        for sub_type, detail in _v2133_weapon_subtypes():
            ids = _v109_candidate_ids(sub_type, detail)
            try:
                count = len(ids)
            except Exception:
                ids = list(ids or ())
                count = len(ids)
            if not count:
                continue
            total += _v109_queue(warehouse, ids,
                                 'v2133-weapon-sweep:%d' % sub_type)
            if total >= 8192:
                break
    except Exception as exc:
        _v109_log(('v2133-sweep-error', repr(exc)),
                  'weapon sweep guarded error=%r' % (exc,), 1)
    _v2133_sweep['queued'] = total
    if total:
        _v109_log(('v2133-sweep', total),
                  'weapon sweep queued=%d gun cosmetic ids '
                  '(Timer batches, fail-closed per id)' % total, 1)
    return total

def _v2133_weapon_arg_item(value):
    """Resolve a gun skin/guise item argument; classification is the gate."""
    try:
        candidate = _v109_int(value, 0)
        if candidate:
            if candidate in _v2133_arg_cache:
                return _v2133_arg_cache[candidate]
            resolved = candidate if _v109_category(candidate) == 'weapon' else 0
            if len(_v2133_arg_cache) >= 4096:
                _v2133_arg_cache.clear()
            _v2133_arg_cache[candidate] = resolved
            if resolved:
                return resolved
            mapped = _v2133_build_template_map().get(candidate, 0)
            if mapped and _v109_category(mapped) == 'weapon':
                return mapped
            return 0
        for field in ('item_id', 'skin_item_id', 'guise_item_id', 'id',
                      'skin_id', 'guise_id'):
            candidate = _v109_int(_v109_field(value, field, 0), 0)
            if candidate:
                resolved = candidate if _v109_category(candidate) == 'weapon' else 0
                if resolved:
                    return resolved
    except Exception:
        pass
    return 0

def _v2133_weapon_owned_factory(previous):
    def wrapper(*args, **kwargs):
        item_id = 0
        warehouse = None
        if _v109_category_enabled('weapon'):
            _avatar, warehouse = _v109_native_avatar()
            for value in tuple(args) + tuple(kwargs.values()):
                item_id = _v2133_weapon_arg_item(value)
                if item_id:
                    break
            if warehouse is not None:
                _v2133_weapon_sweep(warehouse)
                if item_id:
                    try:
                        _v109_ensure_item(warehouse, item_id)
                    except Exception as exc:
                        _v109_log(('v2133-owned-ensure-error', repr(exc)),
                                  'weapon owned ensure guarded error=%r' % (exc,), 1)
        result = previous(*args, **kwargs)
        if result or not item_id:
            return result
        record = _v109_injected_record(item_id)
        if record and record[1] == 'weapon':
            if _v2133_owned_reported[0] < 4:
                _v2133_owned_reported[0] += 1
                _v109_log(('v2133-weapon-owned', item_id),
                          'weapon owned answered item=%d (injected native row)' % item_id, 1)
            return True
        return result
    return wrapper

_V2133_PREV_INSTALL_MELEE_OBSERVERS = globals().get(
    '_v109_install_melee_observers')

def _v2133_install_weapon_observers():
    added = 0
    gun_module = sys.modules.get('gclient.util.gun_skin_util')
    targets = []
    candidate = getattr(gun_module, 'GunSkinUtil', None) if gun_module else None
    for target in (gun_module, candidate,
                   type(candidate) if candidate is not None and
                   not isinstance(candidate, type) else None):
        if target is not None and all(id(target) != id(old) for old in targets):
            targets.append(target)
    for target in targets:
        key = (id(target), 'v2133:CheckGunSkinOwned')
        if key in _v109_install_seen:
            continue
        if _v109_wrap_method(target, 'CheckGunSkinOwned',
                             _v2133_weapon_owned_factory):
            _v109_install_seen.add(key)
            added += 1
    return added

def _v109_install_melee_observers():
    added = 0
    if _V2133_PREV_INSTALL_MELEE_OBSERVERS is not None:
        try:
            added = _V2133_PREV_INSTALL_MELEE_OBSERVERS() or 0
        except Exception:
            added = 0
    try:
        added += _v2133_install_weapon_observers()
    except Exception:
        pass
    return added

_plog('[V2133] weapons unlock round 2 ready '
      'NEXORA-V2133-WEAPONS-ROUND2-v10.12.3-scopesync3 '
      '(ArmGunSkin/ArmGunGuise routed into the local vault equip set; '
      'GunSkinUtil.CheckGunSkinOwned weapon-scoped owned answer; '
      'one-shot native-index weapon sweep through the Timer batches; '
      'genuine rows keep the official server path)')
# <<< V2133_WEAPONS_ROUND2_BLOCK_END

# >>> V2134_ARMGUN_MELEE_LIVENESS_BLOCK_START

_V2134_PREV_ACTIVE_RPCS = globals().get('_V109_ACTIVE_LOCAL_RPCS')
if _V2134_PREV_ACTIVE_RPCS is not None \
        and 'ArmGun' not in _V2134_PREV_ACTIVE_RPCS:
    _V109_ACTIVE_LOCAL_RPCS = frozenset(
        tuple(_V2134_PREV_ACTIVE_RPCS) + ('ArmGun',))

_V2134_PREV_LOCAL_RPCS = globals().get('_V109_LOCAL_RPCS')
if _V2134_PREV_LOCAL_RPCS is not None \
        and 'ArmGun' not in _V2134_PREV_LOCAL_RPCS:
    _V109_LOCAL_RPCS = frozenset(
        tuple(_V2134_PREV_LOCAL_RPCS) + ('ArmGun',))

_V2134_ARMGUN_SHAPES = {}

def _v2134_armgun_gun_slot(owner, params):
    """First param that names an existing gun_infos entry; params[0] next."""
    for value in params:
        candidate = _v109_int(value, 0)
        if not candidate:
            continue
        try:
            ok, _value = _v109_path_get(
                owner, 'obj', ('gun_infos', candidate, 'skin_item_id'))
        except Exception:
            ok = False
        if ok:
            return candidate
    for value in params:
        candidate = _v109_int(value, 0)
        if candidate:
            return candidate
    return 0

def _v2134_local_equip(owner, rpc, params, *args, **kwargs):
    """ArmGun local contract; every other rpc delegates to the vault."""
    if rpc != 'ArmGun':
        return _V2134_PREV_LOCAL_EQUIP(owner, rpc, params, *args, **kwargs)
    try:
        record = None
        for value in params:
            record = _v109_injected_record(value)
            if record is not None:
                break
        if record is None:
            return False
        item_id, _category, item = record
        gun = _v2134_armgun_gun_slot(owner, params)
        if not gun:
            _v109_log(('v2134-armgun-shape', tuple(
                type(value).__name__ for value in params)),
                'ArmGun equip withheld: no gun slot in shape '
                'param_types=%r (injected item=%d kept local)'
                % (tuple(type(value).__name__ for value in params),
                   item_id), 1)
            return False
        operations = [('obj', ('gun_infos', gun, 'skin_item_id'), item_id)]
        if len(params) > 3:
            operations.append(
                ('obj', ('gun_infos', gun, 'skin_random'), params[3]))
        if not _v109_apply_equip(item_id, owner, operations):
            return False
        row = getattr(item, 'item_proto', None) or _v109_row(item_id)
        template_row = _v109_field(row, 'skin', {}) or {}
        expected = _v109_int(_v109_field(template_row, 'template_id', 0), 0)
        ok, actual = _v109_path_get(
            owner, 'obj', ('gun_infos', gun, 'skin_template_id'))
        if not (ok and expected > 0 and actual == expected):
            _v109_restore_item(_v109_state, item_id)
            _v109_log(('v2134-armgun-readback', gun, item_id),
                'ArmGun equip gun=%d item=%d readback expected=%r '
                'actual=%r; genuine baseline restored' % (gun, item_id,
                expected, actual if ok else None), 2)
            return False
        _v109_log(('v2134-armgun-equip', gun, item_id),
            'local equip RPC=ArmGun gun=%d item=%d readback ok' % (gun,
            item_id), 1)
        warehouse = _v109_method_warehouse(owner)
        if warehouse is not None:
            _v2133_weapon_sweep(warehouse)
        return True
    except Exception as exc:
        _v109_log(('v2134-armgun-error', repr(exc)),
                  'ArmGun local equip guarded error=%r' % (exc,), 1)
        return False

_V2134_PREV_LOCAL_EQUIP = globals().get('_v109_local_equip')
if _V2134_PREV_LOCAL_EQUIP is not None:
    _v109_local_equip = _v2134_local_equip

def _v2134_model_alive(model):
    """Official liveness only: the model's own IsValid; missing = keep.

    r51: WeaponModel defines NO IsValid (grep of the code index finds IsValid
    only on room_loadout / camera placers / entities).  The real members are
    the two the SDK dump lists on INST WeaponModel:
        _modelIsValid, loaded
    So probe those first and fall back to IsValid for classes that have it.
    The old version returned True for EVERY model because getattr found
    nothing - it could not tell a Loaded model from a bare constructor.
    """
    if model is None:
        return False
    for name in ('_modelIsValid', 'loaded', 'IsValid'):
        try:
            probe = getattr(model, name, None)
        except Exception:
            probe = None
        if probe is None:
            continue
        try:
            v = probe() if callable(probe) else probe
        except Exception:
            continue
        if v is True:
            return True
        if v is False:
            return False
    return True

def _v2134_official_from(inner, name):
    """Recover the v2.131 wrapper's captured official from its closure."""
    if not getattr(inner, '_v2131_official_shape', False):
        return inner if callable(inner) else None
    for cell in (getattr(inner, '__closure__', None) or ()):
        try:
            value = cell.cell_contents
        except ValueError:
            continue
        if callable(value) and getattr(value, '__name__', '') == name:
            return value
    return None

_V2134_REPAIR_NOTES = {}

def _v2134_repair_note(key, message):
    try:
        count = _V2134_REPAIR_NOTES.get(key, 0)
        if count >= 2:
            return
        _V2134_REPAIR_NOTES[key] = count + 1
        fn = globals().get('_plog')
        if callable(fn):
            fn(message)
    except Exception:
        pass

def _v2134_make_shim(official, kind, name):
    def wrapper(self, *a, **k):
        if a or k:
            return official(self, *a, **k)
        try:
            if kind == 'create':
                current = getattr(self, 'model', None)
                if current is not None and _v2134_model_alive(current):
                    return current
                wid = getattr(self, 'weapon_id', None)
                sid = getattr(self, 'skin_id', None)
                if wid is None or sid is None:
                    _v2134_repair_note('create-no-ids',
                        '[V2134] %s repair skipped: case ids not ready'
                        % name)
                    return None
                model = official(self, wid, sid)
                if model is not None:
                    try:
                        self.model = model
                    except Exception:
                        pass
                return model
            if kind == 'owner':
                owner = getattr(self, 'owner', None)
                if owner is None:
                    return None
                return official(self, owner)
            if kind == 'visible':
                return official(self, True)
            model = getattr(self, 'model', None) \
                or getattr(self, 'weapon_model', None)
            if model is None:
                return None
            return official(self, model)
        except AttributeError:
            repairs = getattr(self, '_v2134_repairs', 0)
            try:
                setattr(self, '_v2134_repairs', repairs + 1)
            except Exception:
                return None
            if repairs + 1 > 2:
                _v2134_repair_note('repair-cap-' + name,
                    '[V2134] %s repair cap reached on one case' % name)
                return None
            try:
                wid = getattr(self, 'weapon_id', None)
                sid = getattr(self, 'skin_id', None)
                if wid is None or sid is None:
                    return None
                cur = getattr(self, 'model', None)
                if cur is not None and _v2134_model_alive(cur) \
                        and _v44_model_loaded(cur):
                    _v2134_repair_note('repair-kept-loaded-' + name,
                        '[V2134] %s kept the LOADED case model instead of '
                        'rebuilding a bare one' % name)
                    if kind == 'owner':
                        owner = getattr(self, 'owner', None)
                        return official(self, owner) if owner is not None else None
                    if kind == 'visible':
                        return official(self, True)
                    return cur
                model = official(self, wid, sid)
                if model is None:
                    return None
                try:
                    self.model = model
                except Exception:
                    pass
                _v2134_repair_note('repair-' + name,
                    '[V2134] %s rebuilt a dead case model and retried the '
                    'official call' % name)
                if kind == 'owner':
                    owner = getattr(self, 'owner', None)
                    if owner is None:
                        return None
                    return official(self, owner)
                if kind == 'visible':
                    return official(self, True)
                if kind == 'model':
                    return official(self, model)
                return model
            except Exception:
                return None
        except Exception:
            return None
    wrapper._v2134_official_shape = True
    wrapper.__name__ = name
    return wrapper

def _v2134_install_shims():
    """Replace the v2.131 shims with liveness-aware ones, once per class."""
    try:
        from gclient.gameplay.logic_base.equips.equip_case \
            import EQUIP_CASE_DICT as registry
    except Exception:
        return False
    if not isinstance(registry, dict) or not registry:
        return False
    installed = 0
    for cls in list(dict.fromkeys(registry.values())):
        if not callable(cls) or not hasattr(cls, '__mro__'):
            continue
        for name, kind in (
                ('_CreateWeaponModel', 'create'),
                ('PostWeaponModelTachForAvatar', 'owner'),
                ('ShowWeaponBodyEffectVisible', 'visible'),
                ('ModelAnimArmWeapon', 'model')):
            try:
                inner = getattr(cls, name, None)
            except Exception:
                continue
            if not callable(inner):
                continue
            if getattr(inner, '_v2134_official_shape', False) \
                    or getattr(cls, '_v2134_done_' + name, False):
                continue
            official = _v2134_official_from(inner, name)
            if official is None:
                continue
            try:
                setattr(cls, name, _v2134_make_shim(official, kind, name))
                setattr(cls, '_v2134_done_' + name, True)
                installed += 1
            except Exception:
                continue
    if installed:
        _v2134_repair_note('install', '[V2134] liveness-aware melee shims '
            'installed on %d case channel(s) (IsValid before keep; '
            'repair-only reconstruction; one bounded retry per case)'
            % installed)
    return installed > 0

_V2134_PREV_V2131_INSTALL = globals().get('_v2131_install')

def _v2131_install():
    ok = False
    if _V2134_PREV_V2131_INSTALL is not None:
        try:
            ok = bool(_V2134_PREV_V2131_INSTALL())
        except Exception:
            ok = False
    try:
        ok = bool(_v2134_install_shims()) or ok
    except Exception:
        pass
    return ok

_v2134_install_shims()

_plog('[V2134] armgun + melee liveness ready '
      'NEXORA-V2134-ARMGUN-MELEE-LIVENESS-v10.12.3-scopesync3 '
      '(ArmGun local contract with the existing readback gate; genuine '
      'ArmGun keeps the server path; melee shims keep a stored model only '
      'when it answers its own IsValid; dead models are reconstructed '
      'from the case ids with one bounded retry)')
# <<< V2134_ARMGUN_MELEE_LIVENESS_BLOCK_END

# >>> V2135_ACCEPT_MASTER_RESHIM_BLOCK_START

_V2135_ARMGUN_EQUIPS = {}
_V2135_ARMGUN_SHAPES = []

def _v2135_note(key, message, limit=2):
    try:
        count = _V2134_REPAIR_NOTES.get(key, 0)
        if count >= limit:
            return
        _V2134_REPAIR_NOTES[key] = count + 1
        fn = globals().get('_plog')
        if callable(fn):
            fn(message)
    except Exception:
        pass

def _v2135_expected_template(row):
    """Widest honest template read from the item row (decode only)."""
    for kind in ('skin',):
        nested = _v109_field(row, kind, {}) or {}
        value = _v109_int(_v109_field(nested, 'template_id', 0), 0)
        if value:
            return value
    for key in ('template_id', 'skin_id'):
        value = _v109_int(_v109_field(row, key, 0), 0)
        if value:
            return value
    return 0

def _v2135_local_equip(owner, rpc, params, *args, **kwargs):
    """ArmGun: accept on the stored field; never un-own; record + decode."""
    if rpc != 'ArmGun':
        return _V2134_PREV_LOCAL_EQUIP_CHAIN(owner, rpc, params,
                                             *args, **kwargs)
    try:
        record = None
        for value in params:
            record = _v109_injected_record(value)
            if record is not None:
                break
        if record is None:
            return _V2134_PREV_LOCAL_EQUIP_CHAIN(owner, rpc, params,
                                                 *args, **kwargs)
        item_id, _category, item = record
        shape = tuple(type(value).__name__ for value in params)
        if shape not in _V2135_ARMGUN_SHAPES and len(_V2135_ARMGUN_SHAPES) < 8:
            _V2135_ARMGUN_SHAPES.append(shape)
            _v109_log(('v2135-armgun-shape', shape),
                      'ArmGun raw shape param_types=%r ints=%r (bounded '
                      'one-time decode)' % (shape, tuple(
                          _v109_int(v, 0) for v in params
                          if isinstance(v, int)
                          and not isinstance(v, bool))), 1)
        gun = _v2134_armgun_gun_slot(owner, params)
        if not gun:
            _v109_log(('v2135-armgun-noslot', shape),
                      'ArmGun equip withheld: no gun slot in shape %r '
                      '(item=%d kept local, row kept)' % (shape, item_id), 1)
            return False
        operations = [('obj', ('gun_infos', gun, 'skin_item_id'), item_id)]
        if len(params) > 3:
            operations.append(
                ('obj', ('gun_infos', gun, 'skin_random'), params[3]))
        if not _v109_apply_equip(item_id, owner, operations):
            return False
        ok, stored = _v109_path_get(
            owner, 'obj', ('gun_infos', gun, 'skin_item_id'))
        if not (ok and _v109_int(stored, 0) == _v109_int(item_id, 0)):
            _v109_log(('v2135-armgun-stored', gun, item_id),
                      'ArmGun equip gun=%d item=%d stored-field readback '
                      'mismatch (%r); write NOT applied' % (gun, item_id,
                      stored if ok else None), 1)
            return False
        row = getattr(item, 'item_proto', None) or _v109_row(item_id)
        expected = _v2135_expected_template(row)
        if expected:
            _tok, actual = _v109_path_get(
                owner, 'obj', ('gun_infos', gun, 'skin_template_id'))
            if _v109_int(actual, 0) != expected:
                _v109_log(('v2135-armgun-template-decode', gun, item_id),
                          'ArmGun gun=%d item=%d template getter=%r '
                          'row-expected=%r (decode only; equip KEPT)'
                          % (gun, item_id, actual, expected), 1)
        _V2135_ARMGUN_EQUIPS[gun] = {'item': _v109_int(item_id, 0),
                                     'at': time.time()}
        try:
            _v2190_record_pick(gun, expected, item_id, 'armgun')
        except Exception:
            pass
        if len(_V2135_ARMGUN_EQUIPS) > 64:
            oldest = sorted(_V2135_ARMGUN_EQUIPS.items(),
                            key=lambda kv: kv[1].get('at', 0.0))
            for key, _value in oldest[:-64]:
                _V2135_ARMGUN_EQUIPS.pop(key, None)
        _v109_log(('v2135-armgun-equip', gun, item_id),
                  'local equip RPC=ArmGun gun=%d item=%d accepted on the '
                  'stored field (row kept)' % (gun, item_id), 1)
        warehouse = _v109_method_warehouse(owner)
        if warehouse is not None:
            _v2133_weapon_sweep(warehouse)
        return True
    except Exception as exc:
        _v109_log(('v2135-armgun-error', repr(exc)),
                  'ArmGun local equip guarded error=%r' % (exc,), 1)
        return False

_V2134_PREV_LOCAL_EQUIP_CHAIN = globals().get('_v109_local_equip')
if _V2134_PREV_LOCAL_EQUIP_CHAIN is not None:
    _v109_local_equip = _v2135_local_equip

_V2135_PREV_FORCED_WEAPON_SKIN = globals().get('_get_forced_weapon_skin')

def _get_forced_weapon_skin(equip_id):
    """v2.135: the recorded vault equip is the forced-visual source."""
    try:
        if sync_attrs.get('bUnlockWeapons', False):
            key = _v109_int(equip_id, 0)
            if key:
                record = _V2135_ARMGUN_EQUIPS.get(key)
                if record is not None:
                    return record.get('item', 0)
                _avatar, _warehouse = _v109_native_avatar()
                if _avatar is not None:
                    ok, stored = _v109_path_get(
                        _avatar, 'obj',
                        ('gun_infos', key, 'skin_item_id'))
                    if ok and _v109_injected_record(
                            _v109_int(stored, 0)) is not None:
                        return _v109_int(stored, 0)
            return None
    except Exception:
        pass
    prev = _V2135_PREV_FORCED_WEAPON_SKIN
    if prev is not None:
        try:
            return prev(equip_id)
        except Exception:
            pass
    return None

def _v2135_model_alive(model):
    """r51: same correction as _v2134_model_alive.

    WeaponModel has no IsValid (code index: IsValid exists only on
    room_loadout / camera placers / c_destructible_entity / cbuilding).  The
    real members are the ones the SDK dump lists on INST WeaponModel:
        _modelIsValid, loaded
    The old getattr('IsValid') always returned None -> "alive" for a bare
    shell, so this predicate could never hold a Dead model out.
    """
    if model is None:
        return False
    for name in ('_modelIsValid', 'loaded', 'IsValid'):
        try:
            probe = getattr(model, name, None)
        except Exception:
            probe = None
        if probe is None:
            continue
        try:
            v = probe() if callable(probe) else probe
        except Exception:
            continue
        if v is True:
            return True
        if v is False:
            return False
    return True

def _v2135_recover_official(inner, name, layers=3):
    """Walk wrapper layers (v2134 -> v2131 -> official) via closures."""
    current = inner
    for _depth in range(layers):
        if not callable(current):
            return None
        if getattr(current, '__name__', '') != name:
            return None
        found = None
        for cell in (getattr(current, '__closure__', None) or ()):
            try:
                value = cell.cell_contents
            except ValueError:
                continue
            if callable(value) and getattr(value, '__name__', '') == name:
                found = value
                break
        if found is None:
            return None
        current = found
        if not (getattr(current, '_v2131_official_shape', False)
                or getattr(current, '_v2134_official_shape', False)):
            return current
    return None

def _v2135_make_shim(official, kind, name):
    def wrapper(self, *a, **k):
        if a or k:
            return official(self, *a, **k)
        try:
            if kind == 'create':
                current = getattr(self, 'model', None)
                if current is not None and _v2135_model_alive(current):
                    return current
                wid = getattr(self, 'weapon_id', None)
                sid = getattr(self, 'skin_id', None)
                if wid is None or sid is None:
                    return None
                model = official(self, wid, sid)
                if model is not None:
                    try:
                        self.model = model
                    except Exception:
                        pass
                return model
            if kind == 'owner':
                owner = getattr(self, 'owner', None)
                if owner is None:
                    return None
                return official(self, owner)
            if kind == 'visible':
                return official(self, True)
            model = getattr(self, 'model', None) \
                or getattr(self, 'weapon_model', None)
            if model is None:
                return None
            return official(self, model)
        except AttributeError:
            repairs = getattr(self, '_v2135_repairs', 0)
            try:
                setattr(self, '_v2135_repairs', repairs + 1)
            except Exception:
                return None
            if repairs + 1 > 6:
                _v2135_note('cap-' + name,
                            '[V2135] %s repair budget (6) reached on one '
                            'case' % name)
                return None
            try:
                wid = getattr(self, 'weapon_id', None)
                sid = getattr(self, 'skin_id', None)
                if wid is None or sid is None:
                    return None
                cur = getattr(self, 'model', None)
                if cur is not None and _v44_model_loaded(cur):
                    _v2135_note('keep-' + name,
                                '[V2135] %s kept the LOADED case model '
                                '(no bare rebuild)' % name)
                    if kind == 'owner':
                        owner = getattr(self, 'owner', None)
                        return official(self, owner) if owner is not None else None
                    if kind == 'visible':
                        return official(self, True)
                    return cur
                model = official(self, wid, sid)
                if model is None:
                    return None
                try:
                    self.model = model
                except Exception:
                    pass
                _v2135_note('ok-' + name,
                            '[V2135] %s rebuilt a dead case model and '
                            're-ran the official call (repair %d/6)'
                            % (name, repairs + 1))
                converge = globals().get('_V2114_CONVERGE')
                if isinstance(converge, dict) and converge:
                    for _key in list(converge)[:32]:
                        converge[_key] = [0, 0.0]
                if kind == 'owner':
                    owner = getattr(self, 'owner', None)
                    if owner is None:
                        return None
                    return official(self, owner)
                if kind == 'visible':
                    return official(self, True)
                if kind == 'model':
                    return official(self, model)
                return model
            except Exception:
                return None
        except Exception:
            return None
    wrapper._v2135_official_shape = True
    wrapper.__name__ = name
    return wrapper

def _v2135_install_shims():
    try:
        from gclient.gameplay.logic_base.equips.equip_case \
            import EQUIP_CASE_DICT as registry
    except Exception:
        return False
    if not isinstance(registry, dict) or not registry:
        return False
    installed = 0
    for cls in list(dict.fromkeys(registry.values())):
        if not callable(cls) or not hasattr(cls, '__mro__'):
            continue
        for name, kind in (
                ('_CreateWeaponModel', 'create'),
                ('PostWeaponModelTachForAvatar', 'owner'),
                ('ShowWeaponBodyEffectVisible', 'visible'),
                ('ModelAnimArmWeapon', 'model')):
            try:
                current = getattr(cls, name, None)
            except Exception:
                continue
            if not callable(current):
                continue
            if getattr(current, '_v2135_official_shape', False) \
                    or getattr(cls, '_v2135_done_' + name, False):
                continue
            official = _v2135_recover_official(current, name)
            if official is None:
                _v2135_note('recover-' + name,
                            '[V2135] %s official recovery failed; the '
                            'previous shim stays' % name)
                continue
            try:
                setattr(cls, name, _v2135_make_shim(official, kind, name))
                setattr(cls, '_v2135_done_' + name, True)
                installed += 1
            except Exception:
                continue
    if installed:
        _v2135_note('install', '[V2135] melee shims re-installed on %d '
            'case channel(s) (repair budget 6 per case; successful '
            'reconstruction re-arms the converge budgets)' % installed)
    return installed > 0

_V2135_PREV_V2134_INSTALL = globals().get('_v2134_install_shims')
if _V2135_PREV_V2134_INSTALL is not None:
    def _v2134_install_shims():
        ok = False
        if _V2135_PREV_V2134_INSTALL is not None:
            try:
                ok = bool(_V2135_PREV_V2134_INSTALL())
            except Exception:
                ok = False
        try:
            ok = bool(_v2135_install_shims()) or ok
        except Exception:
            pass
        return ok

_v2135_install_shims()

_plog('[V2135] acceptance + master + reshim ready '
      'NEXORA-V2135-ACCEPT-MASTER-RESHIM-v10.12.3-scopesync3 '
      '(ArmGun accepted on the stored field - a failed decode never '
      'un-owns a row; bSkinHack armed by the native WEAPONS page seed; '
      'forced-visual source is the recorded vault equip, per-weapon '
      'only; melee shims re-installed with a 6-per-case repair budget '
      'and converge re-arm on successful reconstruction)')
# <<< V2135_ACCEPT_MASTER_RESHIM_BLOCK_END

# >>> V2136_GUN_UNIFY_MASTER_ARM_BLOCK_START

_V2136_GUN_RPCS = frozenset(('ArmGun', 'ArmGunSkin', 'ArmGunGuise'))
_V2136_PREV_LOCAL_EQUIP = globals().get('_v109_local_equip')
_V2136_FORCED_UNKNOWN = []
_V2136_FORCED_HITS = [0]

def _v2136_expected_template(row):
    nested = _v109_field(row, 'skin', {}) or {}
    value = _v109_int(_v109_field(nested, 'template_id', 0), 0)
    if value:
        return value
    for key in ('template_id', 'skin_id'):
        value = _v109_int(_v109_field(row, key, 0), 0)
        if value:
            return value
    return 0

def _v2136_local_equip(owner, rpc, params, *args, **kwargs):
    """Gun trio: stored-field acceptance; everything else -> prev chain."""
    try:
        if rpc not in _V2136_GUN_RPCS:
            return _V2136_PREV_LOCAL_EQUIP(owner, rpc, params,
                                           *args, **kwargs)
        record = None
        for value in params:
            record = _v109_injected_record(value)
            if record is not None:
                break
        if record is None:
            return _V2136_PREV_LOCAL_EQUIP(owner, rpc, params,
                                           *args, **kwargs)
        item_id, _category, item = record
        if rpc == 'ArmGun':
            gun = _v2134_armgun_gun_slot(owner, params)
        else:
            gun = _v109_int(params[0], 0) if params else 0
        if not gun:
            _v109_log(('v2136-gun-noslot', rpc),
                      '%s equip withheld: no gun slot resolved (item=%d '
                      'kept local, row kept)' % (rpc, item_id), 1)
            return False
        field = 'guise_item_id' if rpc == 'ArmGunGuise' else 'skin_item_id'
        operations = [('obj', ('gun_infos', gun, field), item_id)]
        if len(params) > 3:
            random_field = ('guise_random' if rpc == 'ArmGunGuise'
                            else 'skin_random')
            operations.append(
                ('obj', ('gun_infos', gun, random_field), params[3]))
        if not _v109_apply_equip(item_id, owner, operations):
            return False
        ok, stored = _v109_path_get(owner, 'obj', ('gun_infos', gun, field))
        if not (ok and _v109_int(stored, 0) == _v109_int(item_id, 0)):
            _v109_log(('v2136-gun-stored', rpc, gun, item_id),
                      '%s gun=%d item=%d stored-field readback mismatch '
                      '(%r); write NOT accepted' % (rpc, gun, item_id,
                      stored if ok else None), 1)
            return False
        row = getattr(item, 'item_proto', None) or _v109_row(item_id)
        expected = _v2136_expected_template(row)
        if expected and rpc != 'ArmGunGuise':
            _tok, actual = _v109_path_get(
                owner, 'obj', ('gun_infos', gun, 'skin_template_id'))
            if _v109_int(actual, 0) != expected:
                _v109_log(('v2136-gun-template-decode', gun, item_id),
                          '%s gun=%d item=%d template getter=%r '
                          'row-expected=%r (decode only; equip KEPT)'
                          % (rpc, gun, item_id, actual, expected), 1)
        if rpc != 'ArmGunGuise':
            _V2135_ARMGUN_EQUIPS[gun] = {'item': _v109_int(item_id, 0),
                                         'at': time.time()}
            try:
                _v2190_record_pick(gun, expected, item_id, 'armgun2')
            except Exception:
                pass
            if len(_V2135_ARMGUN_EQUIPS) > 64:
                oldest = sorted(_V2135_ARMGUN_EQUIPS.items(),
                                key=lambda kv: kv[1].get('at', 0.0))
                for key, _value in oldest[:-64]:
                    _V2135_ARMGUN_EQUIPS.pop(key, None)
        _v109_log(('v2136-gun-equip', rpc, gun, item_id),
                  'local equip RPC=%s gun=%d item=%d accepted on the '
                  'stored field (row kept)' % (rpc, gun, item_id), 1)
        warehouse = _v109_method_warehouse(owner)
        if warehouse is not None:
            _v2133_weapon_sweep(warehouse)
        return True
    except Exception as exc:
        _v109_log(('v2136-gun-error', rpc, repr(exc)),
                  '%s local equip guarded error=%r' % (rpc, exc), 1)
        return False

if _V2136_PREV_LOCAL_EQUIP is not None:
    _v109_local_equip = _v2136_local_equip

_V2136_PREV_FORCED_WEAPON_SKIN = globals().get('_get_forced_weapon_skin')

def _get_forced_weapon_skin(equip_id):
    """v2.136: the recorded vault equip + a bounded key-space decode."""
    try:
        if sync_attrs.get('bUnlockWeapons', False):
            key = _v109_int(equip_id, 0)
            if key:
                record = _V2135_ARMGUN_EQUIPS.get(key)
                if record is not None:
                    if _V2136_FORCED_HITS[0] < 4:
                        _V2136_FORCED_HITS[0] += 1
                        _v109_log(('v2136-forced-hit', key),
                                  'forced weapon skin equip=%d -> vault '
                                  'item=%d' % (key, record.get('item', 0)),
                                  1)
                    return record.get('item', 0)
                _avatar, _warehouse = _v109_native_avatar()
                if _avatar is not None:
                    ok, stored = _v109_path_get(
                        _avatar, 'obj',
                        ('gun_infos', key, 'skin_item_id'))
                    if ok and _v109_injected_record(
                            _v109_int(stored, 0)) is not None:
                        return _v109_int(stored, 0)
                if key not in _V2136_FORCED_UNKNOWN \
                        and len(_V2136_FORCED_UNKNOWN) < 8:
                    _V2136_FORCED_UNKNOWN.append(key)
                    _v109_log(('v2136-forced-unknown', key),
                              'forced weapon skin asked for equip=%d with '
                              'no recorded vault equip yet (key-space '
                              'decode, bounded)' % key, 1)
            return None
    except Exception:
        pass
    prev = _V2136_PREV_FORCED_WEAPON_SKIN
    if prev is not None:
        try:
            return prev(equip_id)
        except Exception:
            pass
    return None

_plog('[V2136] gun unify + master arm ready '
      'NEXORA-V2136-GUN-UNIFY-MASTER-ARM-v10.12.3-scopesync3 '
      '(ArmGun/ArmGunSkin/ArmGunGuise on one stored-field acceptance - '
      'no gun path restores or un-owns; dashboard arms bUnlockWeapons + '
      'bSkinHack on the first menu visit; forced-weapon-skin decode '
      'logs the equip key space, bounded)')
# <<< V2136_GUN_UNIFY_MASTER_ARM_BLOCK_END
# >>> V2137_GUN_LOCK_OPEN_BLOCK_START

_v2137_gunlock_seen = {}
_v2137_gunlock_budget = [64]

def _v2137_gunlock_log(key, message):
    seen = _v2137_gunlock_seen.get(key, 0)
    if seen >= 2 or _v2137_gunlock_budget[0] <= 0:
        return
    _v2137_gunlock_seen[key] = seen + 1
    _v2137_gunlock_budget[0] -= 1
    _v109_log(key, message, 1)

def _v2137_first_int(args, kwargs):
    for value in tuple(args) + tuple(kwargs.values()):
        candidate = _v109_int(value, 0)
        if candidate:
            return candidate
    return 0

def _v2137_gun_id_lock_factory(previous):
    def wrapper(*args, **kwargs):
        result = previous(*args, **kwargs)
        if not result or not _v109_category_enabled('weapon'):
            return result
        gun_id = _v2137_first_int(args, kwargs)
        _v2137_gunlock_log(('v2137-gun-id-lock', gun_id),
                           'IsGunIdLock gun=%d original=%r -> open '
                           '(bUnlockWeapons)' % (gun_id, result))
        return False
    return wrapper

def _v2137_bp_unlock_factory(previous):
    def wrapper(*args, **kwargs):
        result = previous(*args, **kwargs)
        if result or not _v109_category_enabled('weapon'):
            return result
        gun_id = _v2137_first_int(args, kwargs)
        _v2137_gunlock_log(('v2137-bp-unlock', gun_id),
                           'IsGunUnlockByBP gun=%d original=%r -> True '
                           '(bUnlockWeapons)' % (gun_id, result))
        return True
    return wrapper

def _v2137_lock_text_factory(previous):
    def wrapper(*args, **kwargs):
        result = previous(*args, **kwargs)
        if not result or not _v109_category_enabled('weapon'):
            return result
        gun_id = _v2137_first_int(args, kwargs)
        _v2137_gunlock_log(('v2137-lock-text', gun_id),
                           'GetGunUnlockConditionText gun=%d original=%r '
                           '-> empty (bUnlockWeapons)' % (gun_id, result))
        return ''
    return wrapper

def _v2137_equip_lock_probe_factory(previous):
    def wrapper(*args, **kwargs):
        result = previous(*args, **kwargs)
        if result and _v109_category_enabled('weapon'):
            equip_id = _v2137_first_int(args, kwargs)
            _v2137_gunlock_log(('v2137-equip-lock', equip_id),
                               'IsEquipIdLock equip=%d original=%r '
                               '(decode only, melee-scoped answer kept)'
                               % (equip_id, result))
        return result
    return wrapper

def _v2137_lock_state_probe_factory(previous):
    def wrapper(*args, **kwargs):
        result = previous(*args, **kwargs)
        if _v109_category_enabled('weapon'):
            gun_id = _v2137_first_int(args, kwargs)
            _v2137_gunlock_log(('v2137-lock-state', gun_id),
                               'GetGunLockStateByGunId gun=%d -> %r '
                               '(decode only, passed through)'
                               % (gun_id, result))
        return result
    return wrapper

_V2137_PREV_INSTALL_MELEE_OBSERVERS = globals().get(
    '_v109_install_melee_observers')

def _v2137_install_lock_observers():
    added = 0
    weapon_util = sys.modules.get('gshare.weapon_util')
    if weapon_util is not None:
        for name, factory in (
                ('IsGunIdLock', _v2137_gun_id_lock_factory),
                ('IsGunUnlockByBP', _v2137_bp_unlock_factory),
                ('IsEquipIdLock', _v2137_equip_lock_probe_factory),
                ('IsEquipIdLockByTrial', _v2137_equip_lock_probe_factory)):
            key = (id(weapon_util), 'v2137:%s' % name)
            if key in _v109_install_seen:
                continue
            if _v109_wrap_method(weapon_util, name, factory):
                _v109_install_seen.add(key)
                added += 1
    gun_ui_util = sys.modules.get('gclient.util.gun_ui_util')
    if gun_ui_util is not None:
        for name, factory in (
                ('GetGunUnlockConditionText', _v2137_lock_text_factory),
                ('GetGunUnlockConditionTextDetails',
                 _v2137_lock_text_factory),
                ('GetGunLockStateByGunId',
                 _v2137_lock_state_probe_factory)):
            key = (id(gun_ui_util), 'v2137:%s' % name)
            if key in _v109_install_seen:
                continue
            if _v109_wrap_method(gun_ui_util, name, factory):
                _v109_install_seen.add(key)
                added += 1
    return added

def _v109_install_melee_observers():
    added = 0
    if _V2137_PREV_INSTALL_MELEE_OBSERVERS is not None:
        try:
            added = _V2137_PREV_INSTALL_MELEE_OBSERVERS() or 0
        except Exception:
            added = 0
    try:
        added += _v2137_install_lock_observers()
    except Exception:
        pass
    return added

_plog('[V2137] gun lock open ready '
      'NEXORA-V2137-GUN-LOCK-OPEN-v10.12.3-scopesync3 '
      '(weapon_util.IsGunIdLock -> False and IsGunUnlockByBP -> True, '
      'gun_ui_util lock condition text -> empty - all behind '
      'bUnlockWeapons; GetGunLockStateByGunId + IsEquipIdLock decode '
      'only; v2.136 gun equip chain untouched)')
# <<< V2137_GUN_LOCK_OPEN_BLOCK_END
# >>> V2138_GUN_ROW_ALL_BLOCK_START

_v2138_gunrow = {'sig': None, 'queued': 0}
_V2138_EQUIP_GUN = {}
_V2138_EQUIP_MAP_STATE = [False, 0]
_V2138_LOCK_REPORTED = [False]

def _v2138_enum_number(name):
    """Resolve a WarehouseItemType member by name (the v2.133 pattern)."""
    try:
        consts = sys.modules.get('gshare.consts')
        enum = getattr(consts, 'WarehouseItemType', None) if consts else None
        if enum is None:
            module = sys.modules.get('gshare.ihall_item')
            inner = getattr(module, 'consts', None) if module else None
            enum = getattr(inner, 'WarehouseItemType', None) if inner else None
        value = None
        try:
            value = getattr(enum, 'name_to_values', {}).get(name)
        except Exception:
            value = None
        if value is None and enum is not None:
            value = getattr(enum, name, None)
        return _v109_int(value, 0)
    except Exception:
        return 0

def _v2138_gun_item_ids():
    """Every weapon-category item the native subtype indexes know."""
    ids = []
    seen = set()
    for name in ('Gun', 'Weapon'):
        sub = _v2138_enum_number(name)
        if not sub:
            continue
        for detail in (True, False):
            for candidate in _v109_candidate_ids(sub, detail):
                item = _v109_int(candidate, 0)
                if not item or item in seen:
                    continue
                seen.add(item)
                if _v109_category(item) == 'weapon':
                    ids.append(item)
        if len(ids) >= 512:
            break
    return ids[:512]

def _v2138_gun_row_pass(warehouse):
    if warehouse is None:
        return 0
    signature = _v109_signature()
    if _v2138_gunrow.get('sig') == signature:
        return _v2138_gunrow.get('queued', 0)
    _v2138_gunrow['sig'] = signature
    total = 0
    try:
        ids = _v2138_gun_item_ids()
        if ids:
            total = _v109_queue(warehouse, ids, 'v2138-gun-rows')
    except Exception as exc:
        _v109_log(('v2138-gunrow-error', repr(exc)),
                  'gun row sweep guarded error=%r' % (exc,), 1)
    _v2138_gunrow['queued'] = total
    if total:
        _v109_log(('v2138-gun-rows', total),
                  'gun row sweep queued=%d weapon items through the '
                  'ownership-list pipeline' % total, 1)
    return total

_V2138_PREV_WEAPON_SWEEP = globals().get('_v2133_weapon_sweep')

def _v2133_weapon_sweep(warehouse):
    total = 0
    if _V2138_PREV_WEAPON_SWEEP is not None:
        try:
            total = _V2138_PREV_WEAPON_SWEEP(warehouse) or 0
        except Exception:
            total = 0
    try:
        total += _v2138_gun_row_pass(warehouse)
    except Exception:
        pass
    return total

def _v2138_build_equip_map():
    if _V2138_EQUIP_MAP_STATE[0]:
        return
    _V2138_EQUIP_MAP_STATE[0] = True
    try:
        weapon_util = sys.modules.get('gshare.weapon_util')
        resolver = getattr(weapon_util, 'GetEquipIdByGun', None) \
            if weapon_util is not None else None
        if not callable(resolver):
            _v109_log(('v2138-equip-map', 'absent'),
                      'GetEquipIdByGun unavailable; equip correlation '
                      'stays on the acceptance records', 1)
            return
        for gun in range(1, 65):
            try:
                equip = _v109_int(resolver(gun), 0)
            except Exception:
                continue
            if equip and equip not in _V2138_EQUIP_GUN:
                _V2138_EQUIP_GUN[equip] = gun
    except Exception:
        pass

_V2138_PREV_FORCED_WEAPON_SKIN = globals().get('_get_forced_weapon_skin')

def _get_forced_weapon_skin(equip_id):
    """v2.138: correlate the EQUIP domain back to the GUN domain."""
    try:
        if sync_attrs.get('bUnlockWeapons', False):
            equip = _v109_int(equip_id, 0)
            if equip:
                _v2138_build_equip_map()
                gun = _V2138_EQUIP_GUN.get(equip, 0)
                if gun:
                    record = _V2135_ARMGUN_EQUIPS.get(gun)
                    item = _v109_int((record or {}).get('item', 0), 0)
                    if item:
                        if _V2138_EQUIP_MAP_STATE[1] < 4:
                            _V2138_EQUIP_MAP_STATE[1] += 1
                            _v109_log(
                                ('v2138-forced-hit', equip, gun),
                                'forced weapon skin equip=%d -> gun=%d '
                                '-> vault item=%d' % (equip, gun, item), 1)
                        return item
    except Exception:
        pass
    prev = _V2138_PREV_FORCED_WEAPON_SKIN
    if prev is not None:
        try:
            return prev(equip_id)
        except Exception:
            pass
    return None

_V2138_PREV_INSTALL_MELEE_OBSERVERS = globals().get(
    '_v109_install_melee_observers')

def _v2138_install_lock_report():
    if _V2138_LOCK_REPORTED[0]:
        return 0
    _V2138_LOCK_REPORTED[0] = True
    try:
        weapon_util = sys.modules.get('gshare.weapon_util')
        gun_ui = sys.modules.get('gclient.util.gun_ui_util')
        _v109_log(('v2138-lock-install',),
                  'lock install report weapon_util=%r gun_ui_util=%r '
                  'IsGunIdLock=%r IsGunUnlockByBP=%r '
                  'GetGunLockStateByGunId=%r' % (
                      weapon_util is not None,
                      gun_ui is not None,
                      callable(getattr(weapon_util, 'IsGunIdLock', None)),
                      callable(getattr(weapon_util, 'IsGunUnlockByBP',
                                       None)),
                      callable(getattr(gun_ui, 'GetGunLockStateByGunId',
                                       None))), 1)
    except Exception:
        pass
    return 0

def _v109_install_melee_observers():
    added = 0
    if _V2138_PREV_INSTALL_MELEE_OBSERVERS is not None:
        try:
            added = _V2138_PREV_INSTALL_MELEE_OBSERVERS() or 0
        except Exception:
            added = 0
    try:
        added += _v2138_install_lock_report()
    except Exception:
        pass
    return added

_plog('[V2138] all-gun owned rows ready '
      'NEXORA-V2138-GUN-ROW-ALL-v10.12.3-scopesync3 '
      '(the pistol mechanism scaled: native-index gun items ride the '
      'ownership-list pipeline behind bUnlockWeapons; forced-skin '
      'equip->gun correlation via GetEquipIdByGun; lock install '
      'report; melee untouched)')
# <<< V2138_GUN_ROW_ALL_BLOCK_END
# >>> V2139_GUN_ROW_FEED_BLOCK_START

_v2139_gunrow = {'sig': None, 'queued': 0}

def _v2139_skin_family_items():
    """Skin/guise item ids from the game's own gun-skin item data."""
    family = set()
    try:
        module = sys.modules.get('gclient.data.lobby_gun_skin_item_data')
        for attr in ('GUN_ID_TO_SKIN_ITEM_IDS', 'GUN_ID_TO_GUISE_ITEM_IDS'):
            mapping = getattr(module, attr, None) or {}
            try:
                values = mapping.values()
            except Exception:
                values = ()
            for bucket in values:
                try:
                    for candidate in bucket:
                        item = _v109_int(candidate, 0)
                        if item:
                            family.add(item)
                except Exception:
                    item = _v109_int(bucket, 0)
                    if item:
                        family.add(item)
    except Exception:
        pass
    return family

def _v2139_gun_items():
    """Every gun's real lobby item: WEP templates -> item maps."""
    items = []
    seen = set()
    try:
        wep = globals().get('WEP') or {}
        gun_ids = globals().get('WEP_GUN_IDS') or {}
        melee_ids = globals().get('WEP_MELEE_IDS') or {}
        template_to_item = globals().get('SKIN_TO_ITEM') or {}
        skin_info = globals().get('WEP_SKIN_INFO') or {}
        family = _v2139_skin_family_items()
        for equip_raw, row in list(wep.items()):
            equip = _v109_int(equip_raw, 0)
            if not equip or equip in melee_ids:
                continue
            if not _v109_int(gun_ids.get(equip), 0):
                continue
            try:
                templates = list(row[1:6])
            except Exception:
                templates = []
            for template in templates:
                tid = _v109_int(template, 0)
                if not tid:
                    continue
                item = _v109_int(template_to_item.get(tid, 0), 0)
                if not item:
                    item = _v109_int(
                        (skin_info.get(tid) or {}).get('lobby_item_id', 0), 0)
                if not item or item in family or item in seen:
                    continue
                if _v109_category(item) != 'weapon':
                    continue
                seen.add(item)
                items.append(item)
                break
    except Exception as exc:
        _v109_log(('v2139-wep-error', repr(exc)),
                  'gun row feed WEP pass guarded error=%r' % (exc,), 1)
    if not items:
        try:
            items = list(_v2138_gun_item_ids())
        except Exception:
            items = []
    return items[:512]

def _v2139_gun_row_pass(warehouse):
    if warehouse is None:
        return 0
    signature = _v109_signature()
    if _v2139_gunrow.get('sig') == signature:
        return _v2139_gunrow.get('queued', 0)
    _v2139_gunrow['sig'] = signature
    total = 0
    count = 0
    try:
        ids = _v2139_gun_items()
        count = len(ids)
        if ids:
            total = _v109_queue(warehouse, ids, 'v2139-gun-rows')
    except Exception as exc:
        _v109_log(('v2139-gunrow-error', repr(exc)),
                  'gun row feed guarded error=%r' % (exc,), 1)
    _v2139_gunrow['queued'] = total
    _v109_log(('v2139-gun-rows', count),
              'gun row feed resolved=%d queued=%d weapon items (WEP '
              'table + skin item maps, family excluded)' % (count, total), 1)
    return total

def _v2139_gunlist_factory(previous):
    def wrapper(*args, **kwargs):
        result = previous(*args, **kwargs)
        try:
            if sync_attrs.get('bUnlockWeapons', False):
                _avatar, warehouse = _v109_native_avatar()
                if warehouse is not None:
                    _v2139_gun_row_pass(warehouse)
        except Exception:
            pass
        return result
    return wrapper

def _v2139_install_gunlist_trigger():
    added = 0
    try:
        gun_module = sys.modules.get('gclient.util.gun_skin_util')
        targets = []
        for candidate in _v841m2_gun_skin_targets(gun_module):
            if candidate is not None and all(id(candidate) != id(old)
                                             for old in targets):
                targets.append(candidate)
        for target in targets:
            key = (id(target), 'v2139:GetAllGunSkinItemList')
            if key in _v109_install_seen:
                continue
            if _v109_wrap_method(target, 'GetAllGunSkinItemList',
                                 _v2139_gunlist_factory):
                _v109_install_seen.add(key)
                added += 1
    except Exception:
        pass
    return added

_V2139_PREV_WEAPON_SWEEP = globals().get('_v2133_weapon_sweep')

def _v2133_weapon_sweep(warehouse):
    try:
        _sc = globals().get('_hero_scene_stable')
        if callable(_sc) and _sc() == 'match':
            return 0
    except Exception:
        pass
    total = 0
    if _V2139_PREV_WEAPON_SWEEP is not None:
        try:
            total = _V2139_PREV_WEAPON_SWEEP(warehouse) or 0
        except Exception:
            total = 0
    try:
        total += _v2139_gun_row_pass(warehouse)
    except Exception:
        pass
    return total

_V2139_PREV_FORCED_WEAPON_SKIN = globals().get('_get_forced_weapon_skin')

def _get_forced_weapon_skin(equip_id):
    """v2.139: correlation + a right-domain gun_infos readback."""
    try:
        if sync_attrs.get('bUnlockWeapons', False):
            equip = _v109_int(equip_id, 0)
            if equip:
                _v2138_build_equip_map()
                gun = _V2138_EQUIP_GUN.get(equip, 0)
                if gun:
                    record = _V2135_ARMGUN_EQUIPS.get(gun)
                    item = _v109_int((record or {}).get('item', 0), 0)
                    if not item:
                        _avatar, _warehouse = _v109_native_avatar()
                        if _avatar is not None:
                            ok, stored = _v109_path_get(
                                _avatar, 'obj',
                                ('gun_infos', gun, 'skin_item_id'))
                            if ok and _v109_injected_record(
                                    _v109_int(stored, 0)) is not None:
                                item = _v109_int(stored, 0)
                    if item:
                        if _V2138_EQUIP_MAP_STATE[1] < 4:
                            _V2138_EQUIP_MAP_STATE[1] += 1
                            _v109_log(
                                ('v2138-forced-hit', equip, gun),
                                'forced weapon skin equip=%d -> gun=%d '
                                '-> vault item=%d' % (equip, gun, item), 1)
                        return item
    except Exception:
        pass
    prev = _V2139_PREV_FORCED_WEAPON_SKIN
    if prev is not None:
        try:
            return prev(equip_id)
        except Exception:
            pass
    return None

_V2139_PREV_INSTALL_MELEE_OBSERVERS = globals().get(
    '_v109_install_melee_observers')

def _v109_install_melee_observers():
    added = 0
    if _V2139_PREV_INSTALL_MELEE_OBSERVERS is not None:
        try:
            added = _V2139_PREV_INSTALL_MELEE_OBSERVERS() or 0
        except Exception:
            added = 0
    try:
        added += _v2139_install_gunlist_trigger()
    except Exception:
        pass
    return added

_plog('[V2139] gun row feed ready '
      'NEXORA-V2139-GUN-ROW-FEED-v10.12.3-scopesync3 '
      '(gun items from the WEP table through the proven owned-row '
      'pipeline; sweep + GetAllGunSkinItemList triggers; pass always logs '
      'resolved/queued; forced-skin correlation gains the right-domain '
      'gun_infos readback; melee untouched)')
# <<< V2139_GUN_ROW_FEED_BLOCK_END
# >>> V2140_GUN_ROW_CANON_BLOCK_START

_V2140_GUN_COVER = {'native': 0, 'mapped': 0}

def _v2140_native_gun_ids():
    """All gun ids from the native cdata canon (never guessed)."""
    ids = []
    try:
        cdata = sys.modules.get('gclient.util.cdata_util')
        getter = getattr(cdata, 'GetAllGunIds', None) \
            if cdata is not None else None
        if callable(getter):
            raw = getter()
            try:
                values = list(raw)
            except Exception:
                values = []
            for value in values:
                gid = _v109_int(value, 0)
                if gid:
                    ids.append(gid)
            _v109_log(('v2140-get-all-gun-ids', len(ids)),
                      'GetAllGunIds -> %d gun ids' % len(ids), 1)
    except Exception as exc:
        _v109_log(('v2140-ganimals-error', repr(exc)),
                  'GetAllGunIds guarded error=%r' % (exc,), 1)
    return ids

def _v2140_item_from_gun_info(gun):
    """Real lobby item via GetGunInfoByGunId attribute probes."""
    try:
        gun_ui = sys.modules.get('gclient.util.gun_ui_util')
        getter = getattr(gun_ui, 'GetGunInfoByGunId', None) \
            if gun_ui is not None else None
        if not callable(getter):
            return 0
        info = getter(gun)
        if info is None:
            return 0
        for attr in ('lobby_item_id', 'base_item_id', 'item_id',
                     'item_proto', 'gun_proto'):
            try:
                value = getattr(info, attr)
            except Exception:
                value = None
            if callable(value):
                try:
                    value = value()
                except Exception:
                    value = None
            item = _v109_int(value, 0)
            if item and _v109_category(item) == 'weapon':
                return item
    except Exception:
        pass
    return 0

def _v2140_gun_items():
    """Every gun item: native ids -> WEP maps -> gun-info probes."""
    native = _v2140_native_gun_ids()
    base = []
    try:
        base = list(_v2139_gun_items())
    except Exception:
        base = []
    covered = set(base)
    added = []
    for gun in native:
        item = _v2140_item_from_gun_info(gun)
        if item and item not in covered:
            covered.add(item)
            added.append(item)
    items = (base + added)[:512]
    _V2140_GUN_COVER['native'] = len(native)
    _V2140_GUN_COVER['mapped'] = len(items)
    return items

_v2140_gunrow = {'sig': None, 'queued': 0}

def _v2139_gun_row_pass(warehouse):
    """v2.140 canon pass (rebinds the v2.139 feed for both triggers)."""
    if warehouse is None:
        return 0
    signature = _v109_signature()
    if _v2140_gunrow.get('sig') == signature:
        return _v2140_gunrow.get('queued', 0)
    _v2140_gunrow['sig'] = signature
    total = 0
    count = 0
    try:
        ids = _v2140_gun_items()
        count = len(ids)
        if ids:
            total = _v109_queue(warehouse, ids, 'v2140-gun-rows')
    except Exception as exc:
        _v109_log(('v2140-gunrow-error', repr(exc)),
                  'gun row canon guarded error=%r' % (exc,), 1)
    _v2140_gunrow['queued'] = total
    _v109_log(('v2140-gun-rows', count),
              'gun row canon resolved=%d queued=%d weapon items '
              '(native guns=%d mapped=%d; WEP feed + gun-info probes)'
              % (count, total, _V2140_GUN_COVER.get('native', 0),
                 _V2140_GUN_COVER.get('mapped', 0)), 1)
    return total

def _v2140_gun_can_show_factory(previous):
    def wrapper(*args, **kwargs):
        result = previous(*args, **kwargs)
        if result or not _v109_category_enabled('weapon'):
            return result
        _v109_log(('v2140-gun-can-show',),
                  'CheckGunCanShow original=%r -> True (bUnlockWeapons)'
                  % (result,), 1)
        return True
    return wrapper

def _v2140_warehouse_filter_factory(previous):
    def wrapper(*args, **kwargs):
        result = previous(*args, **kwargs)
        if _v109_category_enabled('weapon'):
            _v109_log(('v2140-warehouse-filter',),
                      'FilterItemListForWarehouseVisible -> %r '
                      '(decode only, passed through)' % (result,), 1)
        return result
    return wrapper

def _v2140_install_canon():
    added = 0
    try:
        cdata = sys.modules.get('gclient.util.cdata_util')
        if cdata is not None:
            key = (id(cdata), 'v2140:CheckGunCanShow')
            if key not in _v109_install_seen and _v109_wrap_method(
                    cdata, 'CheckGunCanShow',
                    _v2140_gun_can_show_factory):
                _v109_install_seen.add(key)
                added += 1
            key = (id(cdata), 'v2140:FilterItemListForWarehouseVisible')
            if key not in _v109_install_seen and _v109_wrap_method(
                    cdata, 'FilterItemListForWarehouseVisible',
                    _v2140_warehouse_filter_factory):
                _v109_install_seen.add(key)
                added += 1
    except Exception:
        pass
    return added

_V2140_PREV_INSTALL_MELEE_OBSERVERS = globals().get(
    '_v109_install_melee_observers')

def _v109_install_melee_observers():
    added = 0
    if _V2140_PREV_INSTALL_MELEE_OBSERVERS is not None:
        try:
            added = _V2140_PREV_INSTALL_MELEE_OBSERVERS() or 0
        except Exception:
            added = 0
    try:
        added += _v2140_install_canon()
    except Exception:
        pass
    return added

_plog('[V2140] gun row canon ready '
      'NEXORA-V2140-GUN-ROW-CANON-v10.12.3-scopesync3 '
      '(GetAllGunIds primary enumeration, WEP feed + GetGunInfoByGunId '
      'probes as mappers, both triggers ride the canon pass via '
      'rebind, CheckGunCanShow opened behind bUnlockWeapons, warehouse '
      'filter decode-only; melee untouched)')
# <<< V2140_GUN_ROW_CANON_BLOCK_END
# >>> V2143_VAULT_SAFETY_BLOCK_START
_stage('striker', 'ok')
_stage('unlocks', 'start')
def _v2140_gun_can_show_factory(previous):
    """v2.143: decode-only. Never mutates the vault's visible list."""
    def wrapper(*args, **kwargs):
        result = previous(*args, **kwargs)
        try:
            if result or not _v109_category_enabled('weapon'):
                return result
            if sync_attrs.get('bVaultForceShow', False):
                _v109_log(('v2143-can-show',),
                          'CheckGunCanShow original=%r -> True '
                          '(bVaultForceShow opt-in)' % (result,), 1)
                return True
            _v109_log(('v2143-can-show-decode',),
                      'CheckGunCanShow -> %r (decode only, vault '
                      'safety)' % (result,), 1)
        except Exception as exc:
            try:
                _v109_log(('v2143-guard', repr(exc)),
                          '[V2143] can-show guard swallowed %r' % (exc,), 1)
            except Exception:
                pass
        return result
    return wrapper

def _v2140_warehouse_filter_factory(previous):
    """v2.143: decode-only, fully armored (logging can never raise)."""
    def wrapper(*args, **kwargs):
        result = previous(*args, **kwargs)
        try:
            if _v109_category_enabled('weapon'):
                _v109_log(('v2143-warehouse-filter',),
                          'FilterItemListForWarehouseVisible -> %r '
                          '(decode only)' % (result,), 1)
        except Exception:
            pass
        return result
    return wrapper

def _v2140_gun_items():
    """v2.143: per-gun probe armor - one bad gun skips itself."""
    native = []
    try:
        native = _v2140_native_gun_ids() or []
    except Exception as exc:
        _v109_log(('v2143-native-ids-error', repr(exc)),
                  '[V2143] GetAllGunIds probe guarded error=%r' % (exc,), 1)
        native = []
    base = []
    try:
        base = list(_v2139_gun_items())
    except Exception:
        base = []
    covered = set(base)
    added = []
    skipped = 0
    for gun in native:
        try:
            item = _v2140_item_from_gun_info(gun)
        except Exception:
            skipped += 1
            continue
        if item and item not in covered:
            covered.add(item)
            added.append(item)
    items = (base + added)[:512]
    _V2140_GUN_COVER['native'] = len(native)
    _V2140_GUN_COVER['mapped'] = len(items)
    _V2140_GUN_COVER['skipped'] = skipped
    if skipped:
        _v109_log(('v2143-gun-items', skipped),
                  '[V2143] gun items native=%d mapped=%d skipped=%d '
                  '(guarded)' % (len(native), len(items), skipped), 1)
    return items

_plog('[V2143] vault safety ready '
      'NEXORA-V2143-VAULT-SAFETY-v10.12.3-scopesync3 '
      '(CheckGunCanShow decode-only behind bUnlockWeapons, forced show '
      'parked behind bVaultForceShow opt-in, warehouse filter decode '
      '+ armor, per-gun probe armor in the canon feed; v2.139 row feed '
      'and melee untouched)')
# <<< V2143_VAULT_SAFETY_BLOCK_END
# >>> V2144_GUN_ROW_RENDER_BLOCK_START
# V2144 GUN-ROW-RENDER  NEXORA-V2144-GUN-ROW-RENDER-v10.12.3-scopesync3
# Device state (user report on v2.143): vault opens fine with the
# weapon master ON, guns still DISPLAYED locked -> the remaining layer
# is the vault row renderer. v2.144: decode-first probe of
# GunArmoryWeaponListItemNode.RefreshData (DISPLAYSYNC family) plus a
# display-level lock-state open behind the SAME bUnlockWeapons master.
# SAFETY SHAPE (v2.143 lesson): RefreshData runs per EXISTING row for
# display only - we never touch list construction, never raise into
# the game (per-row guards), and everything is fail-closed. If the
# class is absent this logs the miss and exits.
_V2144_ROW_STATE = {'found': 0, 'scanned': 0, 'unlocked': 0, 'sig': None}
_V2144_ROW_LOGGED = [0]

def _v2144_row_modules():
    """Candidate modules for the vault gun row node (bounded)."""
    names = []
    for name in list(sys.modules):
        low = name.lower()
        if ('armory' in low or 'weaponlist' in low or
                ('warehouse' in low and 'ui' in low) or
                ('gun' in low and ('ui' in low or 'node' in low))):
            names.append(name)
    return names[:400]

def _v2144_find_row_class():
    for mod_name in _v2144_row_modules():
        mod = sys.modules.get(mod_name)
        if mod is None:
            continue
        cls = getattr(mod, 'GunArmoryWeaponListItemNode', None)
        if cls is not None and hasattr(cls, 'RefreshData'):
            return mod_name, cls
        for attr in ('GunArmoryWeaponListItemNode',):
            holder = getattr(mod, attr, None)
            if holder is not None and hasattr(holder, 'RefreshData'):
                return mod_name, holder
    return None, None

def _v2144_row_unlock(node):
    """Display-level lock open on one existing row. Guarded, bounded."""
    changed = 0
    for holder in (node, getattr(node, 'data', None),
                   getattr(node, 'equip', None)):
        if holder is None:
            continue
        try:
            if hasattr(holder, 'is_lock'):
                cur = getattr(holder, 'is_lock', None)
                if cur:
                    try:
                        holder.is_lock = 0
                        changed += 1
                    except Exception:
                        pass
            if hasattr(holder, 'unlock_type'):
                try:
                    cur_ut = getattr(holder, 'unlock_type', None)
                    if cur_ut not in (None, 0):
                        holder.unlock_type = 0
                        changed += 1
                except Exception:
                    pass
        except Exception:
            continue
    for meth, arg in (('SetLock', False), ('SetLockState', False),
                      ('ShowLock', False), ('SetIsLock', 0)):
        try:
            fn = getattr(node, meth, None)
            if callable(fn):
                fn(arg)
                changed += 1
        except Exception:
            pass
    return changed

def _v2144_refresh_factory(previous):
    def wrapper(self, *args, **kwargs):
        result = previous(self, *args, **kwargs)
        try:
            if not _v109_category_enabled('weapon'):
                return result
            sig = _v109_signature()
            first = _V2144_ROW_STATE.get('sig') != sig
            if first:
                _V2144_ROW_STATE['sig'] = sig
                _V2144_ROW_LOGGED[0] = 0
            _V2144_ROW_STATE['found'] = _V2144_ROW_STATE.get('found', 0) + 1
            if _V2144_ROW_LOGGED[0] < 40:
                _V2144_ROW_LOGGED[0] += 1
                probe = {}
                for holder in (self, getattr(self, 'data', None),
                               getattr(self, 'equip', None)):
                    if holder is None:
                        continue
                    for key in ('is_lock', 'unlock_type', 'gun_id',
                                'item_id', 'skin_item_id', 'template_id'):
                        try:
                            val = getattr(holder, key, None)
                            if val is not None:
                                probe[key] = repr(val)[:24]
                        except Exception:
                            pass
                _v109_log(('v2144-row-decode',),
                          'row decode %s' % (probe,), 1)
            changed = _v2144_row_unlock(self)
            if changed:
                _V2144_ROW_STATE['unlocked'] = \
                    _V2144_ROW_STATE.get('unlocked', 0) + 1
        except Exception as exc:
            try:
                _v109_log(('v2144-guard', repr(exc)),
                          '[V2144] row guard swallowed %r' % (exc,), 1)
            except Exception:
                pass
        return result
    return wrapper

_V2144_PREV_INSTALL_MELEE_OBSERVERS = globals().get(
    '_v109_install_melee_observers')

def _v2144_install_row_render():
    added = 0
    try:
        mod_name, cls = _v2144_find_row_class()
        _V2144_ROW_STATE['scanned'] = len(_v2144_row_modules())
        if cls is None:
            _v109_log(('v2144-install',),
                      '[V2144] row node not found (modules scanned=%d) '
                      '- decode names the miss' % (
                          _V2144_ROW_STATE.get('scanned', 0),), 1)
            return 0
        key = (id(cls), 'v2144:RefreshData')
        if key not in _v109_install_seen and _v109_wrap_method(
                cls, 'RefreshData', _v2144_refresh_factory):
            _v109_install_seen.add(key)
            added += 1
            _v109_log(('v2144-install-ok',),
                      '[V2144] RefreshData wrapped in %s' % (mod_name,), 1)
    except Exception as exc:
        try:
            _v109_log(('v2144-install-error', repr(exc)),
                      '[V2144] install guarded error=%r' % (exc,), 1)
        except Exception:
            pass
    return added

def _v109_install_melee_observers():
    added = 0
    if _V2144_PREV_INSTALL_MELEE_OBSERVERS is not None:
        try:
            added = _V2144_PREV_INSTALL_MELEE_OBSERVERS() or 0
        except Exception:
            added = 0
    try:
        added += _v2144_install_row_render()
    except Exception:
        pass
    return added

_plog('[V2144] gun row render ready '
      'NEXORA-V2144-GUN-ROW-RENDER-v10.12.3-scopesync3 '
      '(vault row RefreshData decode + display-level lock open behind '
      'bUnlockWeapons, per-row guarded, list construction untouched; '
      'melee untouched)')
# <<< V2144_GUN_ROW_RENDER_BLOCK_END
# >>> V2145_WEP_FEED_FIX_BLOCK_START
# V2145 WEP-FEED-FIX  NEXORA-V2145-WEP-FEED-FIX-v10.12.3-scopesync3
# Device log levi_debug-3.txt (final session, v2.144): the whole
# gun-row stack fired blank - `gun row canon resolved=0 queued=0
# (native guns=44 mapped=0)` while `[FEED] weapon_ready=True WEP=47`
# proved the table was populated. ROOT CAUSE: the v2.139 family
# exclusion reads GUN_ID_TO_SKIN_ITEM_IDS - the SAME skin items the
# WEP templates resolve to - so every candidate was excluded by its
# own family set, forever. The category gate also failed closed when
# the lobby row was not loaded yet (row None -> category None ->
# skip). Fix (this redefinition wins at call time; the v2.143 canon
# feed and the v2.140 pass both resolve _v2139_gun_items by name):
# guise-only exclusion (skin items stay), category as diagnostic,
# full drop-reason counters in a bounded never-silent log line.
# Web intel (unknowncheats Bloodstrike threads) confirmed the WEP
# dict shape WEP[equip]=[base, skin ids...] - matches row[1:6] here.
def _v2139_gun_items():
    """v2.145: WEP -> lobby items, family-bypass + drop diagnostics."""
    items = []
    seen = set()
    stats = {'guns': 0, 'no_gunid': 0, 'no_template': 0, 'no_item': 0,
             'guise': 0, 'rowless': 0, 'ok': 0}
    try:
        wep = globals().get('WEP') or {}
        gun_ids = globals().get('WEP_GUN_IDS') or {}
        melee_ids = globals().get('WEP_MELEE_IDS') or {}
        template_to_item = globals().get('SKIN_TO_ITEM') or {}
        skin_info = globals().get('WEP_SKIN_INFO') or {}
        module = sys.modules.get('gclient.data.lobby_gun_skin_item_data')
        guise_map = getattr(module, 'GUN_ID_TO_GUISE_ITEM_IDS', None) or {}
        guise = set()
        for bucket in list(guise_map.values()):
            try:
                for candidate in bucket:
                    g = _v109_int(candidate, 0)
                    if g:
                        guise.add(g)
            except Exception:
                g = _v109_int(bucket, 0)
                if g:
                    guise.add(g)
        for equip_raw, row in list(wep.items()):
            equip = _v109_int(equip_raw, 0)
            if not equip or equip in melee_ids:
                continue
            if not _v109_int(gun_ids.get(equip), 0):
                stats['no_gunid'] += 1
                continue
            stats['guns'] += 1
            try:
                templates = list(row[1:6])
            except Exception:
                templates = []
            if not templates:
                stats['no_template'] += 1
                continue
            for template in templates:
                tid = _v109_int(template, 0)
                if not tid:
                    continue
                item = _v109_int(template_to_item.get(tid, 0), 0)
                if not item:
                    item = _v109_int(
                        (skin_info.get(tid) or {}).get('lobby_item_id', 0), 0)
                if not item:
                    stats['no_item'] += 1
                    continue
                if item in seen:
                    break
                if item in guise:
                    stats['guise'] += 1
                    continue
                try:
                    row_lookup = _v109_row(item)
                except Exception:
                    row_lookup = None
                if row_lookup is None:
                    stats['rowless'] += 1
                seen.add(item)
                items.append(item)
                stats['ok'] += 1
                break
    except Exception as exc:
        _v109_log(('v2145-wep-error', repr(exc)),
                  'v2145 WEP pass guarded error=%r' % (exc,), 1)
    if not items:
        try:
            items = list(_v2138_gun_item_ids())
        except Exception:
            items = []
    if items or stats['guns']:
        _v109_log(('v2145-wep-feed',),
                  'v2145 WEP feed guns=%d items=%d (no_gunid=%d '
                  'no_template=%d no_item=%d guise=%d rowless=%d)'
                  % (stats['guns'], len(items), stats['no_gunid'],
                     stats['no_template'], stats['no_item'],
                     stats['guise'], stats['rowless']), 1)
    return items[:512]

_plog('[V2145] WEP feed fix ready '
      'NEXORA-V2145-WEP-FEED-FIX-v10.12.3-scopesync3 '
      '(family exclusion now guise-only, category diagnostic, '
      'drop-reason counters; canon + pass + row render resolve the '
      'fixed mapper by name; melee untouched)')
# <<< V2145_WEP_FEED_FIX_BLOCK_END
# >>> V2146_GUN_ITEMS_LIVE_BLOCK_START
# V2146 GUN-ITEMS-LIVE  NEXORA-V2146-GUN-ITEMS-LIVE-v10.12.3-scopesync3
# Device log levi_debug-4.txt (v2.145 session): `v2145 WEP feed
# guns=44 items=0 (... guise=205 ...)` - EVERY resolved item sat in
# GUN_ID_TO_GUISE_ITEM_IDS. The game's own family dicts list the
# guns' OWN skin items; excluding either bucket excludes everything.
# The exclusion concept is bankrupt: this redefinition queues every
# resolved item (no family filter), tries the gun's NEXT template
# when one is already seen, adds the _v842r upgrade-table refresh as
# a resolver fallback (the _v843l display path's established move),
# and logs the first 3 equip>template>item samples so the item
# domain is self-describing in the next log. Counters stay bounded.
def _v2139_gun_items():
    """v2.146: WEP -> lobby items, NO family exclusion, per-gun retry."""
    items = []
    seen = set()
    stats = {'guns': 0, 'no_gunid': 0, 'no_template': 0, 'no_item': 0,
             'rowless': 0, 'ok': 0}
    samples = []
    try:
        wep = globals().get('WEP') or {}
        gun_ids = globals().get('WEP_GUN_IDS') or {}
        melee_ids = globals().get('WEP_MELEE_IDS') or {}
        template_to_item = globals().get('SKIN_TO_ITEM') or {}
        skin_info = globals().get('WEP_SKIN_INFO') or {}
        for equip_raw, row in list(wep.items()):
            equip = _v109_int(equip_raw, 0)
            if not equip or equip in melee_ids:
                continue
            if not _v109_int(gun_ids.get(equip), 0):
                stats['no_gunid'] += 1
                continue
            stats['guns'] += 1
            try:
                templates = list(row[1:6])
            except Exception:
                templates = []
            if not templates:
                stats['no_template'] += 1
                continue
            for template in templates:
                tid = _v109_int(template, 0)
                if not tid:
                    continue
                item = _v109_int(template_to_item.get(tid, 0), 0)
                if not item:
                    item = _v109_int(
                        (skin_info.get(tid) or {}).get('lobby_item_id', 0), 0)
                if not item:
                    resolver = globals().get('_v842r_item_id')
                    if callable(resolver):
                        try:
                            resolver(tid)
                        except Exception:
                            pass
                        item = _v109_int(template_to_item.get(tid, 0), 0)
                        if not item:
                            item = _v109_int(
                                (skin_info.get(tid) or {}).get(
                                    'lobby_item_id', 0), 0)
                if not item:
                    stats['no_item'] += 1
                    continue
                if item in seen:
                    continue
                try:
                    row_lookup = _v109_row(item)
                except Exception:
                    row_lookup = None
                if row_lookup is None:
                    stats['rowless'] += 1
                seen.add(item)
                items.append(item)
                stats['ok'] += 1
                if len(samples) < 3:
                    samples.append('%d>t%d>i%d' % (equip, tid, item))
                break
    except Exception as exc:
        _v109_log(('v2146-wep-error', repr(exc)),
                  'v2146 WEP pass guarded error=%r' % (exc,), 1)
    if not items:
        try:
            items = list(_v2138_gun_item_ids())
        except Exception:
            items = []
    if items or stats['guns']:
        _v109_log(('v2146-wep-feed',),
                  'v2146 WEP feed guns=%d items=%d (no_gunid=%d '
                  'no_template=%d no_item=%d rowless=%d) samples=%s'
                  % (stats['guns'], len(items), stats['no_gunid'],
                     stats['no_template'], stats['no_item'],
                     stats['rowless'], ' '.join(samples) or '-'), 1)
    return items[:512]

_plog('[V2146] gun items live ready '
      'NEXORA-V2146-GUN-ITEMS-LIVE-v10.12.3-scopesync3 '
      '(family exclusion removed - device log 4 proved the guise map '
      'holds the guns own skin items; per-gun retry on seen; _v842r '
      'resolver fallback; sample log; melee untouched)')
# <<< V2146_GUN_ITEMS_LIVE_BLOCK_END
# >>> V2147_GUN_CATEGORY_SET_BLOCK_START
_V2147_PREV_GUN_ITEMS = globals().get('_v2139_gun_items')
_V2147_GUN_ITEM_SET = set()

def _v2139_gun_items():
    """v2.147: v2.146 logic + stash resolved items for the classifier."""
    items = []
    seen = set()
    stats = {'guns': 0, 'no_gunid': 0, 'no_template': 0, 'no_item': 0,
             'rowless': 0, 'ok': 0}
    samples = []
    try:
        wep = globals().get('WEP') or {}
        gun_ids = globals().get('WEP_GUN_IDS') or {}
        melee_ids = globals().get('WEP_MELEE_IDS') or {}
        template_to_item = globals().get('SKIN_TO_ITEM') or {}
        skin_info = globals().get('WEP_SKIN_INFO') or {}
        for equip_raw, row in list(wep.items()):
            equip = _v109_int(equip_raw, 0)
            if not equip or equip in melee_ids:
                continue
            if not _v109_int(gun_ids.get(equip), 0):
                stats['no_gunid'] += 1
                continue
            stats['guns'] += 1
            try:
                templates = list(row[1:6])
            except Exception:
                templates = []
            if not templates:
                stats['no_template'] += 1
                continue
            for template in templates:
                tid = _v109_int(template, 0)
                if not tid:
                    continue
                item = _v109_int(template_to_item.get(tid, 0), 0)
                if not item:
                    item = _v109_int(
                        (skin_info.get(tid) or {}).get('lobby_item_id', 0), 0)
                if not item:
                    resolver = globals().get('_v842r_item_id')
                    if callable(resolver):
                        try:
                            resolver(tid)
                        except Exception:
                            pass
                        item = _v109_int(template_to_item.get(tid, 0), 0)
                        if not item:
                            item = _v109_int(
                                (skin_info.get(tid) or {}).get(
                                    'lobby_item_id', 0), 0)
                if not item:
                    stats['no_item'] += 1
                    continue
                if item in seen:
                    continue
                try:
                    row_lookup = _v109_row(item)
                except Exception:
                    row_lookup = None
                if row_lookup is None:
                    stats['rowless'] += 1
                seen.add(item)
                items.append(item)
                stats['ok'] += 1
                if len(samples) < 3:
                    samples.append('%d>t%d>i%d' % (equip, tid, item))
                break
    except Exception as exc:
        _v109_log(('v2147-wep-error', repr(exc)),
                  'v2147 WEP pass guarded error=%r' % (exc,), 1)
    if not items:
        try:
            items = list(_v2138_gun_item_ids())
        except Exception:
            items = []
    if items:
        _V2147_GUN_ITEM_SET.update(int(i) for i in items)
    if items or stats['guns']:
        _v109_log(('v2147-wep-feed',),
                  'v2147 WEP feed guns=%d items=%d (no_gunid=%d '
                  'no_template=%d no_item=%d rowless=%d) samples=%s'
                  % (stats['guns'], len(items), stats['no_gunid'],
                     stats['no_template'], stats['no_item'],
                     stats['rowless'], ' '.join(samples) or '-'), 1)
    return items[:512]

_V2147_PREV_CATEGORY = globals().get('_v109_category')

def _v109_category(item_id, row=None):
    """v2.147: authentic classifier + our verified gun items as weapon."""
    try:
        _v34_n = item_id if isinstance(item_id, int) else _v109_int(item_id, 0)
        if _v34_n > 99999999 and _v109_category_enabled('weapon'):
            if _v34_n >= 1000000000:
                if 510 <= _v34_n // 10000000 <= 589:
                    return 'weapon'
            elif 51 <= _v34_n // 10000000 <= 58:
                return 'weapon'
    except Exception:
        pass
    result = None
    if _V2147_PREV_CATEGORY is not None:
        try:
            result = _V2147_PREV_CATEGORY(item_id, row)
        except Exception:
            result = None
    try:
        if result != 'weapon' and item_id is not None:
            if _v109_int(item_id, 0) in _V2147_GUN_ITEM_SET:
                return 'weapon'
    except Exception:
        pass
    return result

_plog('[V2147] gun category set ready '
      'NEXORA-V2147-GUN-CATEGORY-SET-v10.12.3-scopesync3 '
      '(classifier falls back to the feed-verified gun item set; '
      'enable stays behind bUnlockWeapons; melee guard untouched; '
      'no game gate forced)')
# <<< V2147_GUN_CATEGORY_SET_BLOCK_END
# >>> V2148_GUN_SKINS_ALL_BLOCK_START
def _v2139_gun_items():
    """v2.148: FULL skin catalog per gun - family dicts + all WEP rows."""
    items = []
    seen = set()
    stats = {'guns': 0, 'no_gunid': 0, 'catalog': 0, 'wep': 0,
             'no_item': 0, 'rowless': 0}
    try:
        wep = globals().get('WEP') or {}
        gun_ids = globals().get('WEP_GUN_IDS') or {}
        melee_ids = globals().get('WEP_MELEE_IDS') or {}
        template_to_item = globals().get('SKIN_TO_ITEM') or {}
        skin_info = globals().get('WEP_SKIN_INFO') or {}
        gun_id_set = set()
        for gid in gun_ids.values():
            g = _v109_int(gid, 0)
            if g:
                gun_id_set.add(g)

        def _add(item):
            item = _v109_int(item, 0)
            if not item or item in seen:
                return False
            try:
                row_lookup = _v109_row(item)
            except Exception:
                row_lookup = None
            if row_lookup is None:
                stats['rowless'] += 1
            seen.add(item)
            items.append(item)
            return True

        module = sys.modules.get('gclient.data.lobby_gun_skin_item_data')
        for attr in ('GUN_ID_TO_SKIN_ITEM_IDS', 'GUN_ID_TO_GUISE_ITEM_IDS'):
            mapping = getattr(module, attr, None) or {}
            for gun_key, bucket in list(mapping.items()):
                try:
                    if _v109_int(gun_key, 0) not in gun_id_set:
                        continue
                except Exception:
                    continue
                try:
                    candidates = list(bucket)
                except Exception:
                    candidates = [bucket]
                for candidate in candidates:
                    if _add(candidate):
                        stats['catalog'] += 1

        for equip_raw, row in list(wep.items()):
            equip = _v109_int(equip_raw, 0)
            if not equip or equip in melee_ids:
                continue
            if not _v109_int(gun_ids.get(equip), 0):
                stats['no_gunid'] += 1
                continue
            stats['guns'] += 1
            try:
                templates = list(row[1:8])
            except Exception:
                templates = []
            for template in templates:
                tid = _v109_int(template, 0)
                if not tid:
                    continue
                item = _v109_int(template_to_item.get(tid, 0), 0)
                if not item:
                    item = _v109_int(
                        (skin_info.get(tid) or {}).get('lobby_item_id', 0), 0)
                if not item:
                    resolver = globals().get('_v842r_item_id')
                    if callable(resolver):
                        try:
                            resolver(tid)
                        except Exception:
                            pass
                        item = _v109_int(template_to_item.get(tid, 0), 0)
                        if not item:
                            item = _v109_int(
                                (skin_info.get(tid) or {}).get(
                                    'lobby_item_id', 0), 0)
                if not item:
                    stats['no_item'] += 1
                    continue
                if _add(item):
                    stats['wep'] += 1
    except Exception as exc:
        _v109_log(('v2148-wep-error', repr(exc)),
                  'v2148 WEP pass guarded error=%r' % (exc,), 1)
    if not items:
        try:
            items = list(_v2138_gun_item_ids())
        except Exception:
            items = []
    if items:
        _V2147_GUN_ITEM_SET.update(int(i) for i in items)
    if items or stats['guns']:
        _v109_log(('v2148-wep-feed',),
                  'v2148 WEP feed guns=%d items=%d (catalog=%d wep=%d '
                  'no_gunid=%d no_item=%d rowless=%d)'
                  % (stats['guns'], len(items), stats['catalog'],
                     stats['wep'], stats['no_gunid'], stats['no_item'],
                     stats['rowless']), 1)
    return items[:1024]

_plog('[V2148] gun skins all ready '
      'NEXORA-V2148-GUN-SKINS-ALL-v10.12.3-scopesync3 '
      '(full per-gun catalogs from the game family dicts + every WEP '
      'template, no per-gun break; same stash set drives the proven '
      'batch inserts; melee untouched; no game gate forced)')
# <<< V2148_GUN_SKINS_ALL_BLOCK_END
# >>> V2149_LAG_RELIEF_BLOCK_START
_stage('unlocks', 'ok')
_stage('lagrelief', 'start')
_V2149_WRAP_STATS = {'calls': 0, 'hits': 0, 'copies': 0}

def _v2149_cache_scan(cls, method, ttl=0.2):
    """Memoize one warehouse SCAN wrapper for ttl seconds (v2.149)."""
    prev = getattr(cls, method, None)
    if not callable(prev) or getattr(prev, '_v2149_cache', False):
        return False
    cache = {}
    stats = _V2149_WRAP_STATS

    def wrapper(*args, **kwargs):
        stats['calls'] += 1
        key = args + (None,) + tuple(sorted(kwargs.items()))
        now = time.time()
        hit = cache.get(key)
        if hit is not None and now - hit[0] < ttl:
            stats['hits'] += 1
            return hit[1]
        result = prev(*args, **kwargs)
        store = False
        try:
            if isinstance(result, list):
                result = list(result)
                stats['copies'] += 1
                store = True
            elif isinstance(result, (bool, int, tuple, type(None))):
                store = True
        except Exception:
            store = False
        if store:
            if len(cache) > 192:
                cache.clear()
            cache[key] = (now, result)
        return result

    wrapper._v2149_cache = True
    wrapper._v109_wrap = getattr(prev, '_v109_wrap', True)
    try:
        setattr(cls, method, wrapper)
        return True
    except Exception:
        return False

_V2149_CACHED_WRAPPERS = 0
for _v2149_module_name in (
        'gshare.ihall_item',
        'gclient.gamesystem.entities.avatarmembers.cimp_hall_item'):
    _v2149_module = sys.modules.get(_v2149_module_name)
    _v2149_cls = (getattr(_v2149_module, 'IHallItems', None)
                  if _v2149_module else None)
    if not isinstance(_v2149_cls, type):
        continue
    for _v2149_method in ('GetItemsBySubType',
                          'GetItemsByDetailSubType',
                          'IterItemsByDetailSubType',
                          'HasItemsByDetailSubType',
                          'GetItemsByDetailSubTypeList'):
        try:
            if _v2149_cache_scan(_v2149_cls, _v2149_method):
                _V2149_CACHED_WRAPPERS += 1
        except Exception:
            pass
del _v2149_module_name, _v2149_module, _v2149_cls, _v2149_method

_V2149_PREV_PLOG = globals().get('_plog')

def _plog(line):
    try:
        if (isinstance(line, str)
                and '[STALL] game thread blocked' in line):
            s = _V2149_WRAP_STATS
            _v109_log(('v2149-stall',),
                      'v2149 wrap stats calls=%d hits=%d copies=%d '
                      'cached_wrappers=%d'
                      % (s['calls'], s['hits'], s['copies'],
                         _V2149_CACHED_WRAPPERS), 1)
    except Exception:
        pass
    prev = _V2149_PREV_PLOG
    if prev is not None:
        return prev(line)

_plog('[V2149] lag relief ready '
      'NEXORA-V2149-LAG-RELIEF-v10.12.3-scopesync3 '
      '(0.2s memo over the warehouse SCAN wrappers only - lists '
      'copied, iterators never cached, direct lookups untouched; '
      'stall x-ray reports wrapper counters on every STALL line; '
      'inserts/catalog/unlock behavior unchanged; melee untouched)')
# <<< V2149_LAG_RELIEF_BLOCK_END
# >>> V2150_LAG_RETREAT_BLOCK_START
_V2150_UNWRAPPED = 0
for _v2150_module_name in (
        'gshare.ihall_item',
        'gclient.gamesystem.entities.avatarmembers.cimp_hall_item'):
    _v2150_module = sys.modules.get(_v2150_module_name)
    _v2150_cls = (getattr(_v2150_module, 'IHallItems', None)
                  if _v2150_module else None)
    if not isinstance(_v2150_cls, type):
        continue
    for _v2150_method in ('GetItemsBySubType',
                          'GetItemsByDetailSubType',
                          'IterItemsByDetailSubType',
                          'HasItemsByDetailSubType',
                          'GetItemsByDetailSubTypeList'):
        try:
            _v2150_attr = getattr(_v2150_cls, _v2150_method, None)
            if (not callable(_v2150_attr)
                    or not getattr(_v2150_attr, '_v2149_cache', False)):
                continue
            _v2150_prev = None
            for _v2150_cell in (_v2150_attr.__closure__ or ()):
                try:
                    _v2150_candidate = _v2150_cell.cell_contents
                except Exception:
                    continue
                if callable(_v2150_candidate):
                    _v2150_prev = _v2150_candidate
                    break
            if _v2150_prev is not None:
                setattr(_v2150_cls, _v2150_method, _v2150_prev)
                _V2150_UNWRAPPED += 1
        except Exception:
            pass
del _v2150_module_name, _v2150_module, _v2150_cls, _v2150_method
del _v2150_attr, _v2150_prev, _v2150_cell, _v2150_candidate

def _v2139_gun_items():
    """v2.150: full catalog logic, volume-gated to one item per gun."""
    per_gun = {}
    order = []
    all_items = []
    seen = set()
    stats = {'guns': 0, 'no_gunid': 0, 'catalog': 0, 'wep': 0,
             'no_item': 0, 'rowless': 0}
    try:
        wep = globals().get('WEP') or {}
        gun_ids = globals().get('WEP_GUN_IDS') or {}
        melee_ids = globals().get('WEP_MELEE_IDS') or {}
        template_to_item = globals().get('SKIN_TO_ITEM') or {}
        skin_info = globals().get('WEP_SKIN_INFO') or {}
        gun_id_set = set()
        for gid in gun_ids.values():
            g = _v109_int(gid, 0)
            if g:
                gun_id_set.add(g)

        def _add(item, gid):
            item = _v109_int(item, 0)
            if not item or item in seen:
                return False
            try:
                row_lookup = _v109_row(item)
            except Exception:
                row_lookup = None
            if row_lookup is None:
                stats['rowless'] += 1
            seen.add(item)
            all_items.append(item)
            if gid and gid not in per_gun:
                per_gun[gid] = item
                order.append(gid)
            return True

        module = sys.modules.get('gclient.data.lobby_gun_skin_item_data')
        for attr in ('GUN_ID_TO_SKIN_ITEM_IDS', 'GUN_ID_TO_GUISE_ITEM_IDS'):
            mapping = getattr(module, attr, None) or {}
            for gun_key, bucket in list(mapping.items()):
                try:
                    gid = _v109_int(gun_key, 0)
                except Exception:
                    continue
                if gid not in gun_id_set:
                    continue
                try:
                    candidates = list(bucket)
                except Exception:
                    candidates = [bucket]
                for candidate in candidates:
                    if _add(candidate, gid):
                        stats['catalog'] += 1

        for equip_raw, row in list(wep.items()):
            equip = _v109_int(equip_raw, 0)
            if not equip or equip in melee_ids:
                continue
            gid = _v109_int(gun_ids.get(equip), 0)
            if not gid:
                stats['no_gunid'] += 1
                continue
            stats['guns'] += 1
            try:
                templates = list(row[1:8])
            except Exception:
                templates = []
            for template in templates:
                tid = _v109_int(template, 0)
                if not tid:
                    continue
                item = _v109_int(template_to_item.get(tid, 0), 0)
                if not item:
                    item = _v109_int(
                        (skin_info.get(tid) or {}).get('lobby_item_id', 0), 0)
                if not item:
                    resolver = globals().get('_v842r_item_id')
                    if callable(resolver):
                        try:
                            resolver(tid)
                        except Exception:
                            pass
                        item = _v109_int(template_to_item.get(tid, 0), 0)
                        if not item:
                            item = _v109_int(
                                (skin_info.get(tid) or {}).get(
                                    'lobby_item_id', 0), 0)
                if not item:
                    stats['no_item'] += 1
                    continue
                if _add(item, gid):
                    stats['wep'] += 1
    except Exception as exc:
        _v109_log(('v2150-wep-error', repr(exc)),
                  'v2150 WEP pass guarded error=%r' % (exc,), 1)
    try:
        all_mode = bool(sync_attrs.get('bAllGunSkins', False))
    except Exception:
        all_mode = False
    if all_mode:
        items = list(all_items)
    else:
        items = [per_gun[gid] for gid in order]
    if not items:
        try:
            items = list(_v2138_gun_item_ids())
        except Exception:
            items = []
    if items:
        _V2147_GUN_ITEM_SET.update(int(i) for i in items)
    if items or stats['guns']:
        _v109_log(('v2150-wep-feed',),
                  'v2150 WEP feed mode=%s guns=%d items=%d all=%d '
                  '(catalog=%d wep=%d no_gunid=%d no_item=%d rowless=%d)'
                  % ('all' if all_mode else 'one', stats['guns'],
                     len(items), len(all_items), stats['catalog'],
                     stats['wep'], stats['no_gunid'], stats['no_item'],
                     stats['rowless']), 1)
    return items[:1024]

_plog('[V2150] lag retreat ready '
      'NEXORA-V2150-LAG-RETREAT-v10.12.3-scopesync3 '
      '(v2.149 memo wrappers unwrapped via closure restore; mapper '
      'volume-gated: one skin per gun by default - the proven v2.147 '
      'state; full catalog behind bAllGunSkins for the equip round; '
      'melee untouched; no game gate forced)')
# <<< V2150_LAG_RETREAT_BLOCK_END
# >>> V2151_SKINS_ON_EQUIP_BLOCK_START
_stage('lagrelief', 'ok')
_stage('equipskins', 'start')
_V2151_PREV_GUN_ITEMS = globals().get('_v2139_gun_items')

def _v2139_gun_items():
    """v2.151: one card per gun (the proven v2.147 mode). Do NOT force
    bAllGunSkins: listing every upgrade variant for the same gun is
    what made the gun unlocker list one sane gun with each upgrade
    card and lag the vault."""
    return _V2151_PREV_GUN_ITEMS()

_V2151_PREV_FORCED_WEAPON_SKIN = globals().get('_get_forced_weapon_skin')

def _get_forced_weapon_skin(equip_id):
    """v2.151: recorded vault selection equips locally, striker-style."""
    try:
        if sync_attrs.get('bUnlockWeapons', False):
            eid = _v109_int(equip_id, 0)
            gun_ids = globals().get('WEP_GUN_IDS') or {}
            gid = _v109_int(gun_ids.get(eid), 0) if eid else 0
            if gid:
                index = _v109_int(sync_attrs.get('iSkin_%s' % eid, 0), 0)
                resolver = globals().get('_v843l_selected_record')
                if index and callable(resolver):
                    record = None
                    try:
                        record = resolver(gid)
                    except Exception:
                        record = None
                    if record and _v109_int(record[2], 0):
                        item = int(record[2])
                        _v109_log(('v2151-gun-equip', eid),
                                  'v2151 gun skin equip forced item=%d '
                                  'equip=%d gun=%d (local, striker-style)'
                                  % (item, eid, gid), 1)
                        return item
            return None
    except Exception:
        pass
    prev = _V2151_PREV_FORCED_WEAPON_SKIN
    if prev is not None:
        try:
            return prev(equip_id)
        except Exception:
            pass
    return None

_plog('[V2151] skins on equip ready '
      'NEXORA-V2151-SKINS-ON-EQUIP-v10.12.3-scopesync3 '
      '(all-skins catalog re-armed - FPS verdict cleared the volume '
      'theory; recorded vault selections now equip locally through '
      'the proven real-item resolver; fail-closed without a '
      'selection; melee untouched; no game gate forced)')
# <<< V2151_SKINS_ON_EQUIP_BLOCK_END
# >>> V2152_APPLY_ONESHOT_BLOCK_START
try:
    sync_attrs['bSkinHack'] = True
except Exception:
    _plog('[V2152] ERROR bSkinHack arm failed')

_V109_BATCH_SIZE = 4096
_V109_BATCH_SECONDS = 0.0
_V2152_ENSURE_TTL = 30.0

def _v109_ensure_subtype(warehouse, sub_type, detail=True):
    """v2.152: identical gating, 30s completed-cache TTL (was 1.0s)."""
    if warehouse is None or not _v109_any_enabled():
        return 0
    sub_type = _v109_int(sub_type, 0)
    if not detail and not _v109_main_supported(sub_type):
        return 0
    if not detail:
        main_name = _v109_main_name(sub_type)
        main_category = {
            'GunSkin': 'weapon', 'GunGuise': 'weapon',
            'MeleeWeapon': 'melee', 'Vehicle': 'vehicle',
            'Clothes': 'striker', 'Panpan': 'other',
        }.get(main_name)
        if main_category and not _v109_category_enabled(main_category):
            return 0
    state = _v109_get_state(warehouse)
    cache_key = (bool(detail), sub_type)
    now = time.time()
    cached = state.get('completed', {}).get(cache_key)
    if (cached and cached[0] == _v109_signature()
            and now - cached[1] < _V2152_ENSURE_TTL):
        return 0
    if detail:
        name = _v109_subtype_name(sub_type)
        category = _V109_SUBTYPE_CATEGORIES.get(name)
        if (category and name not in ('Suit', 'Body', 'Heirloom')
                and not _v109_category_enabled(category)):
            return 0
    ids = _v109_candidate_ids(sub_type, detail)
    queued = _v109_queue(warehouse, ids, '%s:%d' % (
        'detail' if detail else 'main', sub_type))
    return queued

_plog('[V2152] apply + one-shot ready '
      'NEXORA-V2152-APPLY-ONESHOT-v10.12.3-scopesync3 '
      '(bSkinHack armed: official WeaponCase apply + v2.151 resolver '
      'now live; ensure-subtype completed TTL 1s -> 30s kills the '
      'picker re-queue churn; insert queue drains in one pass - '
      'catalog loads at once; melee untouched; nothing switched off)')
# <<< V2152_APPLY_ONESHOT_BLOCK_END
# >>> V2153_CREATE_APPLY_BLOCK_START
_V109_BATCH_SIZE = 32
_V109_BATCH_SECONDS = 0.004
_V109_TIMER_DELAY = 0.04

_V2153_PREV_FORCED_SKIN = globals().get('_get_forced_weapon_skin')

def _get_forced_weapon_skin(equip_id):
    """v2.153: direct template OR valid index; template namespace."""
    try:
        if sync_attrs.get('bUnlockWeapons', False):
            eid = _v109_int(equip_id, 0)
            if eid and eid not in (globals().get('WEP_MELEE_IDS') or {}):
                raw = _v109_int(sync_attrs.get('iSkin_%s' % (eid,), 0), 0)
                if raw:
                    full_row = None
                    try:
                        full_row = _v842_weapon_row(eid)[1] or []
                    except Exception:
                        full_row = []
                    templates = []
                    for entry in full_row[1:]:
                        tid = _v109_int(entry, 0)
                        if tid:
                            templates.append(tid)
                    if templates:
                        if raw in templates:
                            return raw
                        if 0 < raw <= len(templates):
                            return templates[raw - 1]
                return None
    except Exception:
        pass
    prev = _V2153_PREV_FORCED_SKIN
    if prev is not None:
        try:
            return prev(equip_id)
        except Exception:
            pass
    return None

_V2153_CREATE_TRIES = [0]
