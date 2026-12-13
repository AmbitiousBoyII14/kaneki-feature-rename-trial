# v6.8: KEEP THE GUN SKIN ON THE WEAPON
# The equip path only writes the skin onto the WeaponCase object that exists at
# that moment. Leave the vault and the game builds new cases from the server's
# real loadout, so the skin and the camo vanished - exactly what you saw.
# Every case we touch is remembered (weakref) and the pump re-forces it when the
# game rebuilt it. The marker _treacky_skin_template_id is the tell: if it is
# gone or different, this case is new and has to be pushed again.
_weaponfx_cases = []
_weaponfx_enforce_at = [0.0]
_weaponfx_enforce_stat = {'applied': 0, 'cases': 0, 'last': None}
# r53: combat deferral for the enforce pump.  The pump force-rebuilds every
# drifted case, and a single _apply_weapon_case_skin costs up to 53 ms on this
# device (device log: 'apply ms=53/43/43/35').  During a gunfight the game
# rebuilds cases itself on weapon spawn/pickup/respawn, so the pump fired
# repeatedly and stacked onto the game's own rebuild work: the device log puts
# 're-applied the skin to N rebuilt case(s) (pump)' immediately before the
# 4.65 s and 5.22 s stalls.  Deferring the pass while the local avatar is
# engaged costs nothing visually (the case the game just rebuilt carries the
# authentic skin until we touch it) and removes that entire stall source.
_V53_FX_DEFER = {
    'engaged_at': 0.0,      # last time the local avatar was shooting/ADS
    'owed': False,          # a deferred pass is waiting for a quiet tick
    'deferred': 0,          # deferred passes (diagnostics only)
    'late': 0,              # passes finally paid (diagnostics only)
}
_V53_FX_ENGAGED_HOLD = 4.0   # keep deferring this long after the last shot

def _v53_fx_actively_engaged():
    """True ONLY while the local operator is actively shooting/ADS/reloading.

    r68: split from the hold timer so `_weaponfx_enforce` never refreshes
    `engaged_at` from the cooldown itself (r67 log L2128: permanent latch
    with passes=641 paid=1).
    """
    try:
        av = _local_combat_avatar()
    except Exception:
        av = None
    if av is None:
        return False
    try:
        if getattr(av, 'is_alive', True) is False:
            return False
    except Exception:
        pass
    try:
        if getattr(av, 'is_shooting', False):
            return True
        if getattr(av, 'is_ads', False) or getattr(av, 'is_real_ads', False):
            return True
    except Exception:
        return False
    try:
        w = av.GetCurWeapon()
        if w is not None and (getattr(w, 'is_reloading', False)
                              or getattr(w, 'reloading', False)):
            return True
    except Exception:
        pass
    return False

def _v53_fx_engaged():
    """True while the local operator is in (or just out of) a firefight.

    Read-only.  Fail-open on errors: an unreadable avatar must never stall
    the pump forever, it just means 'not engaged'.
    """
    if _v53_fx_actively_engaged():
        return True
    try:
        return (time.time() - _V53_FX_DEFER['engaged_at']) < _V53_FX_ENGAGED_HOLD
    except Exception:
        return False

# Reference1 Modify repair: compare against what the authentic case actually
# contained after our apply, not a guessed list of fields that must all differ.
# Snapshots are weak-keyed by the remembered case identity, bounded, and read
# only by the existing lobby-only enforce pass (once per 2.5 seconds).
_weaponfx_identity_snapshots = {}
_WEAPONFX_IDENTITY_FIELDS = (
    'skin_id', 'guise_id', 'skin_template_id', 'guise_template_id',
    'skin_item_id', 'guise_item_id', '_selected_skin_id', 'skin_optic_id',
)

def _weaponfx_identity_value(case, name):
    try:
        raw = getattr(case, name, None)
    except Exception:
        return None
    if raw is None or isinstance(raw, (bool, int, float, str)):
        return raw
    try:
        return repr(raw)[:96]
    except Exception:
        return '<unrepresentable>'

def _weaponfx_capture_identity(case, forced):
    try:
        if case is None or not forced:
            return
        values = []
        for name in _WEAPONFX_IDENTITY_FIELDS:
            value = _weaponfx_identity_value(case, name)
            if value is not None:
                values.append((name, value))
        if not values:
            return
        if len(_weaponfx_identity_snapshots) >= 64:
            for key in list(_weaponfx_identity_snapshots)[:16]:
                _weaponfx_identity_snapshots.pop(key, None)
        _weaponfx_identity_snapshots[id(case)] = (
            weakref.ref(case), forced, tuple(values))
    except Exception:
        pass

def _weaponfx_lobby_snapshot_drift(case, forced):
    try:
        entry = _weaponfx_identity_snapshots.get(id(case))
        if not entry:
            return ()
        ref, snapshot_forced, values = entry
        if ref() is not case or snapshot_forced != forced:
            return ()
        drift = []
        for name, before in values:
            after = _weaponfx_identity_value(case, name)
            if after != before:
                drift.append('%s:%r>%r' % (name, before, after))
        return tuple(drift)
    except Exception:
        return ()

def _weaponfx_remember(case, wid=0):
    """Keep (weakref, wid) - the case itself does not always expose its wid."""
    try:
        if case is None:
            return
        _lc = globals().get('_v2199_is_local_case')
        if callable(_lc) and not _lc(case):
            return
        wid = _safe_int(wid, 0) or _weapon_case_wid(case)
        for ref, w in _weaponfx_cases:
            if ref() is case:
                if wid and not w:
                    _weaponfx_cases[_weaponfx_cases.index((ref, w))] = (ref, wid)
                return
        _weaponfx_cases.append((weakref.ref(case), wid))
        del _weaponfx_cases[:-24]
    except Exception:
        pass

def _weapon_case_wid(case):
    for attr in ('equip_id', 'weapon_id', 'wid', 'gun_id'):
        try:
            v = getattr(case, attr, None)
            v = _safe_int(v, 0)
            if v:
                return v
        except Exception:
            continue
    return 0

def _weaponfx_forced_for(wid):
    try:
        if not sync_attrs.get('bSkinHack', False):
            return None
        return _get_forced_weapon_skin(wid)
    except Exception:
        pass
    return None

# ---------------------------------------------------------------- weapon_case
# v6.9: the case objects the game builds on its own never reached our hooks, so
# the skin we wrote onto the old case was simply gone after leaving the vault.
# These wrap the case's OWN setters - whatever path the game uses to put a skin
# on a weapon ends in one of them, and the argument is rewritten to the one you
# picked. Additive: the original still runs, with our skin instead of theirs.
_weapon_case_hooked = []

def _install_weapon_case_hooks(verbose=True):
    mod = sys.modules.get('gclient.gameplay.logic_base.equips.weapon_case')
    if mod is None:
        try:
            mod = __import__('gclient.gameplay.logic_base.equips.weapon_case',
                             globals(), locals(), ['x'], 0)
        except Exception as e:
            if verbose:
                _plog('[WEAPONFX] weapon_case import failed: %r' % (e,))
            return []
    done = []
    for cls_name in ('WeaponCase', 'WeaponCaseBase'):
        cls = getattr(mod, cls_name, None)
        if not isinstance(cls, type):
            continue
        for meth in ('ChangeWeaponSkin', 'ChangeWeaponGuise', 'LoadModelSkin',
                     'ChangeWeaponSkinId', 'InitGuiseIllusion'):
            prev = cls.__dict__.get(meth)
            if not callable(prev) or getattr(prev, '_treacky_case', False):
                if prev is not None and getattr(prev, '_treacky_case', False):
                    done.append('%s.%s' % (cls_name, meth))
                continue

            def _make(_prev, _label):
                def wrapper(self, *a, **k):
                    try:
                        wid = _weapon_case_wid(self)
                        forced = _weaponfx_forced_for(wid)
                        if forced and a and isinstance(a[0], int):
                            if _safe_int(a[0], 0) != forced:
                                a = (forced,) + tuple(a[1:])
                                _weapon_note('%s forced' % _label)
                            _weaponfx_remember(self, wid)
                    except Exception:
                        pass
                    return _prev(self, *a, **k)
                wrapper._treacky_case = True
                return wrapper
            try:
                setattr(cls, meth, _make(prev, '%s.%s' % (cls_name, meth)))
                done.append('%s.%s' % (cls_name, meth))
            except Exception:
                continue
    if verbose and done:
        _plog('[WEAPONFX] weapon_case hooks %r' % (done,))
    _weapon_case_hooked[:] = done
    return done

_weapon_notes = set()

def _weapon_note(msg):
    if msg in _weapon_notes:
        return
    _weapon_notes.add(msg)
    _plog('[WEAPONFX] %s' % (msg,))

try:
    _install_weapon_case_hooks()
except Exception as _wch_err:
    _plog('[WEAPONFX] weapon_case hooks failed: %r' % (_wch_err,))

# v8.26: Zelewin's optic lead - WeaponBody.GetSkinOpticIdByOpticItemId.
# PROBE ONLY: log the first calls (args + the game's own return) so the
# next log shows the optic id space. No substitution yet.
_optic_probe_seen = {}
_optic_probe_found = [False]

def _install_weaponbody_optic_probe():
    if not _V841PERF_AUTO_DIAGNOSTICS:
        return []
    if _optic_probe_found[0]:
        return []
    found = []
    try:
        for _mn, _mod in list(sys.modules.items()):
            if _mod is None or not _mn.startswith(('gclient.', 'gshare.')):
                continue
            try:
                _clses = [c for c in vars(_mod).values()
                          if isinstance(c, type) and c.__name__ == 'WeaponBody']
            except Exception:
                continue
            for _cls in _clses:
                _f = vars(_cls).get('GetSkinOpticIdByOpticItemId')
                if _f is None or getattr(_f, '_treacky_obprobe', False):
                    continue

                def _make_ob(o, label):
                    def _w(self, *a, **k):
                        r = o(self, *a, **k)
                        try:
                            n = _optic_probe_seen.get(label, 0)
                            if n < 5:
                                _optic_probe_seen[label] = n + 1
                                _plog('[OPTIC-PROBE] %s a=%r -> %r'
                                      % (label, [repr(x)[:60] for x in a],
                                         repr(r)[:80]))
                        except Exception:
                            pass
                        return r
                    _w._treacky_obprobe = True
                    return _w

                _lbl = '%s.WeaponBody' % _mn
                setattr(_cls, 'GetSkinOpticIdByOpticItemId',
                        _make_ob(_f, _lbl))
                found.append(_lbl)
    except Exception as _e:
        _plog('[OPTIC-PROBE] install failed: %r' % (_e,))
    if found:
        _optic_probe_found[0] = True
        _plog('[OPTIC-PROBE] WeaponBody probed: %r' % (found,))
    return found

try:
    _install_weaponbody_optic_probe()
except Exception as _obp_err:
    _plog('[OPTIC-PROBE] boot failed: %r' % (_obp_err,))
try:
    _obp_timer = threading.Timer(30.0, _install_weaponbody_optic_probe)
    _obp_timer.daemon = True
    _obp_timer.start()
except Exception:
    pass

def _weaponfx_lobby_identity_reset(case, forced):
    """Detect a lobby/Modify reset hidden by our still-valid marker.

    The attachment preview can rewrite the real skin fields without clearing
    _treacky_skin_template_id.  Return True only when at least one authentic
    identity field is readable and every readable identity differs from the
    selected template.  Missing/unreadable fields preserve the old skip.
    """
    try:
        if getattr(case, '_treacky_skin_template_id', None) != forced:
            return False
        seen = False
        for name in ('skin_id', 'guise_id', 'skin_template_id',
                     'guise_template_id'):
            raw = getattr(case, name, None)
            if raw is None:
                continue
            seen = True
            if _safe_int(raw, 0) == _safe_int(forced, 0):
                return False
        return seen
    except Exception:
        return False

def _weaponfx_enforce(reason='pump'):
    """Re-apply the chosen skin to every live case the game rebuilt."""
    now = time.time()
    # PERF: the old code ran the racer module/class scan and scene detection
    # BEFORE this throttle, so a per-frame pump repeated them every frame.
    if now - _weaponfx_enforce_at[0] < 2.5:
        return 0
    _weaponfx_enforce_at[0] = now
    # v8.10: lazy racer shield retry, now at the intended 2.5 s cadence.
    try:
        _v8_install_racer_shield()
    except Exception:
        pass
    # v7.30R20: match-entry blackout. The R19 device log shows the game
    # thread blocked 14-33 s at every match entry with the pump firing
    # on the first tick after the block - re-applying weapon-case fields
    # while the map is still loading both adds work to the load window
    # and races half-built cases. Let the scene settle for 8 s first;
    # after that ONE pass puts the skin back (the "apply once" the user
    # asked for), and the scan itself drops to one per 2.5 s.
    # Pairicon6: reuse this ONE scene query for the lobby-only deeper check.
    # In-match shooting/pickup keeps the established marker-only fast path.
    check_lobby_identity = False
    try:
        in_match = bool(_hero_in_match())
        check_lobby_identity = not in_match
        if in_match and now - _scene_at[0] < 8.0:
            return 0
    except Exception:
        # Unknown scene state fails closed for the new deeper check only.
        check_lobby_identity = False
    # r53: combat deferral.  In-match the game rebuilds weapon cases on its own
    # (spawn / pickup / respawn / weapon swap) and each rebuilt case makes this
    # pump force a full _apply_weapon_case_skin on it, which costs up to 53 ms
    # here.  Stacked onto a firefight that produced the 4.65 s / 5.22 s stalls.
    # While the operator is engaged we do not force anything: the rebuilt case
    # already carries the authentic skin, so there is nothing to repair yet.
    # The pass is remembered and paid on the first quiet tick, so the skin is
    # never left unrepaired - only moved off the hot path.
    try:
        if in_match:
            _v53_act = _v53_fx_actively_engaged()
            if _v53_act:
                _V53_FX_DEFER['engaged_at'] = now
            if _v53_act or (now - _V53_FX_DEFER['engaged_at']) < _V53_FX_ENGAGED_HOLD:
                _V53_FX_DEFER['owed'] = True
                _V53_FX_DEFER['deferred'] += 1
                # r68: calm 1.0s defer backoff; engaged_at ONLY updates on real
                # active shooting/ADS/reloading so the hold expires after 4.0s.
                _weaponfx_enforce_at[0] = now - 1.5
                return 0
    except Exception:
        pass
    if _V53_FX_DEFER['owed']:
        _V53_FX_DEFER['owed'] = False
        _V53_FX_DEFER['late'] += 1
    applied = 0
    live = 0
    _lc = globals().get('_v2199_is_local_case')
    _live_cur_ids = None
    if in_match:
        try:
            _gl = globals().get('_local_combat_avatar')
            _la = _gl() if callable(_gl) else None
            if _la is not None:
                _live_cur_ids = set(id(_c) for _c in _current_weapon_cases(_la))
        except Exception:
            _live_cur_ids = None
    for item in list(_weaponfx_cases):
        try:
            ref, stored_wid = item
        except Exception:
            ref, stored_wid = item, 0
        try:
            case = ref()
        except Exception:
            case = None
        if case is None:
            try:
                _weaponfx_cases.remove(item)
            except Exception:
                pass
            continue
        if in_match and callable(_lc) and not _lc(case):
            try:
                _weaponfx_cases.remove(item)
            except Exception:
                pass
            continue
        if in_match and _live_cur_ids is not None and id(case) not in _live_cur_ids:
            continue
        live += 1
        if in_match and applied >= 2:
            continue
        wid = stored_wid or _weapon_case_wid(case)
        # r53 MELEE.  A melee case is owned by the v109/v2105 melee visual
        # lifecycle (genuine-GUID clone, ChangeWeaponGuise drive, restore on
        # switch), and that lifecycle writes guise_id / skin_id directly, not
        # our _treacky_skin_template_id marker.  So this pump always saw the
        # case as "drifted, rebuilt by the game" and force-rebuilt it.  The
        # device log is unambiguous:
        #
        #   1354 [WEAPONFX] apply ms=43 reason=enforce:pump equip=97
        #        skin=11000007 item=2010000220 ...
        #   1360 [CUNLOCK] native melee visual preserved genuine later slot
        #        item=2010000220 reason=visual-genuine-later
        #
        # i.e. the melee came up, this pump force-rebuilt its case, and the
        # melee layer then restored the GENUINE item over it - the melee is
        # invisible again a few seconds after it appeared.  It also produced
        # the gunfight freeze: forcing a melee case rebuild costs 43 ms and
        # fires on every drift during combat.
        #
        # Weapons have no other owner, so the pump keeps full authority there.
        # Melee has one, so the pump stays out of it.
        try:
            cls_label = ((type(case).__name__ + '.'
                          + type(case).__module__).lower())
            if ('melee' in cls_label or 'heirloom' in cls_label):
                continue
            if _safe_int(wid, 0) in (globals().get('WEP_MELEE_IDS') or {}):
                continue
        except Exception:
            pass
        forced = _weaponfx_forced_for(wid)
        if not forced:
            continue
        try:
            have = getattr(case, '_treacky_skin_template_id', None)
        except Exception:
            have = None
        if have == forced:
            drift = (_weaponfx_lobby_snapshot_drift(case, forced)
                     if check_lobby_identity else ())
            lobby_reset = (check_lobby_identity and
                           (bool(drift) or
                            _weaponfx_lobby_identity_reset(case, forced)))
            if not lobby_reset:
                continue
            _weaponfx_log_once(
                ('lobby-identity-reset', wid, forced, drift),
                '[WEAPONFX] lobby identity reset wid=%s skin=%s drift=%s; '
                'forcing Modify repair' % (wid, forced, repr(drift)))
        try:
            _apply_weapon_case_skin(case, wid, forced, 'enforce:%s' % reason, force=True)
            applied += 1
        except Exception as e:
            _plog('[WEAPONFX] enforce error wid=%d %r' % (wid, e))
    if applied:
        _weaponfx_enforce_stat['applied'] += applied
        _weaponfx_enforce_stat['last'] = reason
        _plog('[WEAPONFX] re-applied the skin to %d rebuilt case(s) (%s)'
              % (applied, reason))
        # r53: report what the combat deferral saved, so the next device log
        # can confirm the pump is no longer stacked onto the firefight.
        if _V53_FX_DEFER['late']:
            _plog('[WEAPONFX] r53 combat-deferred passes=%d paid=%d '
                  '(skin repaired off the firefight path)'
                  % (_V53_FX_DEFER['deferred'], _V53_FX_DEFER['late']))
    _weaponfx_enforce_stat['cases'] = live
    return applied

def _apply_weapon_case_skin(case, equip_id, forced_skin, reason='apply', force=False):
    # v6.8: keep a handle on every case we force, so the pump can put the skin
    # back when the game rebuilds the weapon (leaving the vault). This lives in
    # the wrapper, never in _apply_weapon_case_skin_core - that block is the
    # vendored weapon pipeline and must stay byte identical.
    _weaponfx_remember(case, equip_id)
    skip = False
    if case is None:
        _weaponfx_skip('case is None', equip_id, forced_skin); skip = True
    elif not forced_skin:
        _weaponfx_skip('no skin selected for this weapon', equip_id, forced_skin); skip = True
    elif not sync_attrs.get('bSkinHack', False):
        _weaponfx_skip('bSkinHack is OFF', equip_id, forced_skin); skip = True
    # v5.0 WEAPON FX - no separate toggle. Same gate and same
    # unconditional style as the kill-animation fix:
    #   seed the skin row BEFORE the core applies it,
    #   mirror onto the case AFTER the case exists.
    if not skip:
        # v8.21: these used to live inside the v8.x core; the core is
        # the restored v7.30R26 body now, so the side utilities moved
        # here - the mat-list heal (v8.15, LoadModelSkin reads those
        # fields) and the per-item DLC prefetch (v8.16, gun + melee -
        # goes through the staggered queue since v8.20).
        try:
            _v815_heal_skin_row(forced_skin)
        except Exception:
            pass
        try:
            _item16 = SKIN_TO_ITEM.get(forced_skin) \
                or (WEP_SKIN_INFO.get(forced_skin) or {}).get(
                    'lobby_item_id') or forced_skin
            _dlc16 = []
            for _mod16 in ('gclient.data.gun_skin_template_data',
                           'gclient.data.gun_skin_template_base_data'):
                _m16 = sys.modules.get(_mod16)
                if _m16 is None:
                    continue
                _row16 = _data_get(getattr(_m16, 'data', None),
                                   forced_skin, None)
                if _row16 is not None:
                    for _f16 in ('dlc_id', 'dlc_pack_ids'):
                        _v16 = _proto_get(_row16, _f16, None)
                        if _v16 is None:
                            continue
                        if isinstance(_v16, (list, tuple)):
                            _dlc16.extend(_safe_int(_x, 0)
                                          for _x in _v16)
                        else:
                            _iv16 = _safe_int(_v16, 0)
                            if _iv16:
                                _dlc16.append(_iv16)
                    break
            _v816_try_dlc_download(_item16, [d for d in _dlc16 if d])
        except Exception:
            pass
        try:
            _fx_seed_row(forced_skin)
        except Exception as e:
            _plog('[FX] seed error=%r' % (e,))
        # BEFORE: the core calls ChangeWeaponSkin / ChangeWeaponGuise /
        # RefreshFireSfxId / RefreshGuiseEffect, and those read the case
        # fields. Mirroring only afterwards meant the game's own refresh
        # ran with the old (empty) values and cached them.
        try:
            _fx_mirror_case(case, forced_skin)
        except Exception as e:
            _plog('[FX] pre-mirror error=%r' % (e,))
    result = _apply_weapon_case_skin_core(case, equip_id, forced_skin, reason, force)
    if not skip:
        # AFTER: whatever the refresh chain clobbered goes straight back.
        try:
            _fx_mirror_case(case, forced_skin)
        except Exception as e:
            _plog('[FX] mirror error=%r' % (e,))
        try:
            _fx_remember_state(case, forced_skin)
        except Exception:
            pass
        if result:
            _weaponfx_capture_identity(case, forced_skin)
    # v7.25: the Skins-tab scope picker is gone ("Forget abt it") -
    # the skin's OWN optic still rides the core, untouched.
    return result

def _current_weapon_cases(ca):
    cases = []
    def _add(value):
        if value is not None and not any(value is old for old in cases):
            cases.append(value)
    if ca is None:
        return cases
    weapon = None
    guid = None
    try:
        weapon = ca.GetCurWeapon()
        guid = getattr(weapon, 'guid', None)
    except Exception:
        pass
    if guid and hasattr(ca, 'GetWeaponCase'):
        for is_fps in (True, False):
            try:
                _add(ca.GetWeaponCase(guid, is_fps_weapon=is_fps))
            except TypeError:
                try:
                    _add(ca.GetWeaponCase(guid, is_fps))
                except Exception:
                    pass
            except Exception:
                pass
        if not cases:
            try:
                _add(ca.GetWeaponCase(guid))
            except Exception:
                pass
    for method_name in ('GetCurWeaponCase', 'GetCurrentWeaponCase'):
        fn = getattr(ca, method_name, None)
        if callable(fn):
            for is_fps in (True, False):
                try:
                    _add(fn(is_fps_weapon=is_fps))
                except TypeError:
                    try:
                        _add(fn(is_fps))
                    except Exception:
                        pass
                except Exception:
                    pass
    return cases

def _get_forced_weapon_skin(equip_id):
    # NOTE: the hero section later defines _get_forced_skin(hero_id),
    # which would shadow the weapon helper of the same name. WeaponFX
    # must use this uniquely named resolver.
    try:
        equip_id = _safe_int(equip_id, 0)
        entries = WEP.get(equip_id)
        if not entries:
            return None
        wids = entries[1:]
        idx = _safe_int(sync_attrs.get(f'iSkin_{equip_id}', 0), 0)
        return wids[idx - 1] if wids and 0 < idx <= len(wids) else None
    except Exception:
        return None

_weaponfx_current_signature = [None]

def _fx_forced():
    """v4.1: the original 14MB payload never rewrote effect ids - it let the
    skin the game spawned supply them. Our forced-FX layer is the only
    functional difference, so it is now opt-in."""
    try:
        return bool(sync_attrs.get('bForceFX', False))
    except Exception:
        return False

def _apply_current_weapon_skin_effects(reason='tick', force_check=False, force_apply=False):
    if not sync_attrs.get('bSkinHack', False):
        return False
    _weaponfx_tick[0] += 1
    if not force_check and (_weaponfx_tick[0] % 15) != 0:
        return False
    ca = None
    get_local = globals().get('_local_combat_avatar')
    if callable(get_local):
        try:
            ca = get_local()
        except Exception:
            ca = None
    if ca is None:
        try:
            sp = getattr(Space, '_instance', None)
            owner = getattr(sp, 'owner', None) if sp else None
            ca = getattr(owner, 'combat_avatar', None) if owner else None
        except Exception:
            ca = None
    if ca is None:
        return False
    try:
        weapon = ca.GetCurWeapon()
    except Exception:
        weapon = None
    equip_id = 0
    if weapon is not None:
        equip_id = _safe_int(getattr(weapon, 'equip_id', 0) or getattr(weapon, 'weapon_id', 0), 0)
    if not equip_id:
        return False
    forced = _get_forced_weapon_skin(equip_id)
    if not forced:
        _weaponfx_current_signature[0] = None
        return False
    weapon_guid = getattr(weapon, 'guid', None)
    signature = (id(ca), str(weapon_guid), equip_id, forced, bool(sync_attrs.get('bSkinHack', False)))
    if not force_apply and signature == _weaponfx_current_signature[0]:
        # v5.1: do NOT trust the signature alone. The game re-creates the
        # weapon case and re-runs its refresh chain, which wipes the fields
        # we mirrored. v5.0 returned True here forever after the first
        # apply, so a wipe was never corrected - the "works, stops, works
        # again" flicker. Now the signature only skips the work while the
        # fields are still in place.
        if _fx_state_is_healthy(forced):
            return True
        # Re-apply the whole chain, but never faster than every 2 s.
        try:
            _now = time.time()
            if (_now - _fx_last_force[0]) < 2.0:
                return True
            _fx_last_force[0] = _now
        except Exception:
            pass
        force_apply = True
    applied = False
    for case in _current_weapon_cases(ca):
        # r48: skip the 11-method chain for cases the game already rebuilt
        # with our FX in place. Only unseeded/new cases and forced passes
        # pay the full cost, so shooting no longer triggers an apply burst.
        if not force_apply and _fx_case_is_seeded(case, forced):
            continue
        applied = _apply_weapon_case_skin(case, equip_id, forced, reason, force=force_apply) or applied
    if applied:
        _weaponfx_current_signature[0] = signature
    return applied

def _selected_skin_for_caster(caster):
    try:
        get_local = globals().get('_local_combat_avatar')
        local = get_local() if callable(get_local) else None
        if local is not None and caster is not None:
            if caster is not local:
                local_id = getattr(local, 'id', None)
                caster_id = getattr(caster, 'id', None)
                if local_id is None or caster_id != local_id:
                    return 0
        ca = local or caster
        weapon = ca.GetCurWeapon() if ca is not None else None
        equip_id = _safe_int(
            getattr(weapon, 'equip_id', 0) or getattr(weapon, 'weapon_id', 0), 0) if weapon else 0
        return _get_forced_weapon_skin(equip_id) or 0
    except Exception:
        return 0

_V65_HIT_EFFECT_CACHE = {}

def _selected_hit_effect_id(skin_id, material_type=None):
    _ck = (skin_id, material_type)
    _hit = _V65_HIT_EFFECT_CACHE.get(_ck, -1)
    if _hit != -1:
        return _hit
    _res = _selected_hit_effect_id_uncached(skin_id, material_type)
    if _res or (skin_id in WEP_SKIN_INFO):
        if len(_V65_HIT_EFFECT_CACHE) >= 512:
            _V65_HIT_EFFECT_CACHE.clear()
        _V65_HIT_EFFECT_CACHE[_ck] = _res
    return _res

def _selected_hit_effect_id_uncached(skin_id, material_type=None):
    info = WEP_SKIN_INFO.get(skin_id) or {}
    for key in (
        # Real gun_skin_template_data field exposed by FXROW-REAL on device.
        # Log 9 proves this is normally a material -> effect mapping, not a
        # scalar.  Select the actual hit material; never int() the dictionary.
        'skin_hit_object_effect_id',
        'hit_effect_id', 'hit_fx_id', 'skin_hit_effect_id',
        'extra_effect_id', 'hit_effect', 'hit_fx',
    ):
        value = _skin_raw_field(info, key)
        entries = _data_items(value) if key == 'skin_hit_object_effect_id' else []
        # Log 10 proves the real map reaches the live case while the reduced
        # WEP_SKIN_INFO/raw mirror can still omit it.  Read the SAME selected
        # skin's authentic row as the already-proven mirror does.  No donor,
        # global scan, fabricated value, or other skin namespace is involved.
        if ((key == 'skin_hit_object_effect_id' and not entries)
                or (key != 'skin_hit_object_effect_id' and value is None)):
            for module_name in FX_SOURCE_MODULES:
                row = _fx_row(module_name, skin_id)
                if row is None:
                    continue
                row_value = _proto_get(row, key, None)
                if key == 'skin_hit_object_effect_id':
                    row_entries = _data_items(row_value)
                    if row_entries:
                        value, entries = row_value, row_entries
                        break
                elif row_value is not None:
                    value = row_value
                    break
        if key == 'skin_hit_object_effect_id':
            if entries:
                wanted = (_safe_int(material_type, None)
                          if material_type is not None else None)
                default_1001 = None
                default_0 = None
                for raw_material, raw_effect in entries:
                    material = _safe_int(raw_material, None)
                    effect = _safe_int(raw_effect, 0)
                    if wanted is not None and material == wanted:
                        # An authentic zero also wins: it means no effect for
                        # this material, not permission to use another row.
                        return effect
                    if material == 1001:
                        default_1001 = effect
                    elif material == 0:
                        default_0 = effect
                if default_1001 is not None:
                    return default_1001
                if default_0 is not None:
                    return default_0
                # No authentic material/default entry: retain legacy fallback.
                continue
        ivalue = _safe_int(value, 0)
        if ivalue:
            return ivalue
    return 0
