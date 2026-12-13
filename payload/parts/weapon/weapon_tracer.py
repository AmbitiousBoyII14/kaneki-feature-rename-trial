# v5.3: tracer targeting
# The dump of gshare.effect_util.PlayBallisticEffect is stubbed, so the way
# it reaches the tracer cannot be read out of the file - only its constant
# table is intact, and that says 'weapon_case' comes first and the
# fps_/tps_/extra_ tracer ids are read after it. Two shots (v5.1, v5.2) of
# writing to a single guessed location were not enough, so instead of
# guessing again we now write to EVERY plausible carrier and log the shape
# of the object once, so the next log ends the guessing.
_FX_CASE_KEYS = ('weapon_case', 'weaponCase', 'case', 'equip_case', 'equipCase')

def _fx_looks_like_case(obj):
    """A weapon case is anything that carries a skin id or tracer fields."""
    if obj is None or isinstance(obj, (str, bytes, int, float, bool, dict, list, tuple)):
        return False
    cls_name = obj.__class__.__name__.lower()
    if 'case' in cls_name or 'weapon' in cls_name or 'skin' in cls_name:
        return True
    for attr in ('skin_id', 'cur_skin_id', 'guise_id', 'fps_tracer_bullet_id',
                 'change_weapon_skin', 'ChangeWeaponSkin'):
        try:
            if getattr(obj, attr, None) is not None:
                return True
        except Exception:
            continue
    return False

def _fx_find_cases(root, depth=0, seen=None, out=None):
    """Collect every object inside the effect that could be the weapon case."""
    if out is None:
        out = []
    if seen is None:
        seen = set()
    if root is None or depth > 2 or id(root) in seen:
        return out
    seen.add(id(root))
    if _fx_looks_like_case(root):
        out.append(root)
    for getter in ('items',):
        try:
            if hasattr(root, getter):
                for k, v in list(root.items()):
                    if isinstance(k, str) and k in _FX_CASE_KEYS and v is not None:
                        out.append(v)
                    _fx_find_cases(v, depth + 1, seen, out)
                return out
        except Exception:
            pass
    try:
        for attr in ('weapon_case', 'weaponCase', 'case', 'equip_case'):
            v = getattr(root, attr, None)
            if v is not None:
                out.append(v)
    except Exception:
        pass
    return out

def _fx_dump_effect_once(skin_id, ballistic_effect, key, tracer):
    """One structured dump per skin: tells us exactly what the game handed
    the effect player, and where our value landed."""
    if (not _V841PERF_AUTO_DIAGNOSTICS
            or ('fx-shape', skin_id) in _weaponfx_logged):
        return
    try:
        shape = {}
        for k in _mapping_keys(ballistic_effect)[:24]:
            try:
                v = _mapping_get(ballistic_effect, k, None)
            except Exception:
                v = None
            shape[k] = type(v).__name__
        cases = _fx_find_cases(ballistic_effect)
        case_info = []
        for c in cases[:3]:
            try:
                attrs = [a for a in dir(c) if 'tracer' in a.lower() or 'skin' in a.lower()][:8]
            except Exception:
                attrs = []
            case_info.append('%s tracer_now=%r' % (c.__class__.__name__, _mapping_get(c, key, None)))
        _weaponfx_log_once(
            ('fx-shape', skin_id),
            '[FX] effect shape skin=%s key=%s tracer=%r keys=%r cases=%r'
            % (skin_id, key, tracer, shape, case_info))
    except Exception as e:
        _plog('[FX] shape dump error=%r' % (e,))

def _install_effect_util_hooks():
    if _weaponfx_effect_hooks_installed[0]:
        return True
    _weaponfx_effect_hook_attempts[0] += 1
    attempt = _weaponfx_effect_hook_attempts[0]
    try:
        effect_util = _import_module('gshare.effect_util')
    except Exception as e:
        if attempt == 1 or attempt % 20 == 0:
            _plog('[WEAPONFX] effect_util import deferred attempt=%d error=%r' % (attempt, e))
        return False

    originals = {}
    for name in ('PlayBallisticEffect', 'WrapperHitEffectResult', 'PlayHitEffect', 'ConfigBallisticEffect'):
        fn = getattr(effect_util, name, None)
        if callable(fn) and not getattr(fn, '_treacky_weaponfx', False):
            originals[name] = fn
    if not originals:
        _weaponfx_effect_hooks_installed[0] = True
        return True

    def _inject_selected_tracer(caster, ballistic_effect, simple_version=False, ads_override=None):
        skin_id = _selected_skin_for_caster(caster)
        if not skin_id or not sync_attrs.get('bSkinHack', False):
            return 0
        info = WEP_SKIN_INFO.get(skin_id) or {}
        is_ads = (bool(ads_override) if ads_override is not None else
                  bool(getattr(caster, 'is_ads', False) or
                       getattr(caster, 'is_real_ads', False)))
        if simple_version:
            key = 'fps_simple_adstracer_bullet_id' if is_ads else 'fps_simple_tracer_bullet_id'
        else:
            key = 'fps_adstracer_bullet_id' if is_ads else 'fps_tracer_bullet_id'
        tracer = info.get(key) or _skin_raw_field(info, key)
        if not tracer:
            # Keep the ADS family when a simple ADS row is absent.  The
            # old non-ADS-first fallback silently drew the wrong tracer.
            if is_ads:
                fallbacks = ('fps_adstracer_bullet_id',
                             'fps_tracer_bullet_id',
                             'extra_ballistic_tracer_bullet_id',
                             'tps_tracer_bullet_id')
            else:
                fallbacks = ('fps_tracer_bullet_id',
                             'fps_adstracer_bullet_id',
                             'extra_ballistic_tracer_bullet_id',
                             'tps_tracer_bullet_id')
            for fallback in fallbacks:
                tracer = info.get(fallback) or _skin_raw_field(info, fallback)
                if tracer:
                    break
        _case_count = 0
        _case_values = []
        if tracer and ballistic_effect is not None:
            _mapping_set(ballistic_effect, key, tracer)
            _mapping_set(ballistic_effect, 'skin_effect_id', tracer)
            if _mapping_get(ballistic_effect, 'effect_id', None) is not None:
                _mapping_set(ballistic_effect, 'effect_id', tracer)
            # v5.1 THE TRACER FIX.
            #
            # gshare.effect_util.PlayBallisticEffect resolves the tracer
            # from the WEAPON CASE carried inside the effect dict, not from
            # the dict itself - its constants start with 'weapon_case' and
            # then 'fps_tracer_bullet_id' / 'fps_adstracer_bullet_id' /
            # 'fps_simple_*' / 'extra_ballistic_tracer_bullet_id'. v5.0
            # (and the original) only wrote the top-level dict, so the shot
            # still had no tracer to draw.
            try:
                _cases = _fx_find_cases(ballistic_effect)
                if not _cases:
                    # Device-shaped PlayBallisticEffect dictionaries can
                    # contain no weapon_case.  Use the real current case
                    # instead of assuming the host-test shape.
                    _case_owner = caster
                    if _case_owner is None:
                        try:
                            _get_local = globals().get('_local_combat_avatar')
                            _case_owner = (_get_local()
                                           if callable(_get_local) else None)
                        except Exception:
                            _case_owner = None
                    try:
                        _weapon = (_case_owner.GetCurWeapon()
                                   if _case_owner is not None else None)
                        _guid = getattr(_weapon, 'guid', None)
                        if _guid and hasattr(_case_owner, 'GetWeaponCase'):
                            _one_case = _case_owner.GetWeaponCase(_guid)
                            if _one_case is not None:
                                _cases.append(_one_case)
                    except Exception:
                        pass
                    if not _cases:
                        _cases = _current_weapon_cases(_case_owner)
                _case_count = len(_cases)
                for _wc in _cases:
                    _mapping_set(_wc, key, tracer)
                    if getattr(_wc, '_v67_tracer_skin', None) != skin_id:
                        for _alt in ('fps_tracer_bullet_id', 'fps_adstracer_bullet_id',
                                     'fps_simple_tracer_bullet_id',
                                     'fps_simple_adstracer_bullet_id',
                                     'extra_ballistic_tracer_bullet_id'):
                            _val = info.get(_alt) or _skin_raw_field(info, _alt)
                            if _val:
                                _mapping_set(_wc, _alt, _val)
                        _mapping_set(_wc, 'show_guise_bullet_trace', True)
                        _set_case_attr(_wc, '_v67_tracer_skin', skin_id)
                _case_values = [_mapping_get(_wc, key, None)
                                for _wc in _cases[:3]]
                _fx_dump_effect_once(skin_id, ballistic_effect, key, tracer)
            except Exception as _wc_err:
                _weaponfx_log_once(('ballistic-wc-err', repr(_wc_err)),
                                   '[FX] weapon_case tracer error=%r' % (_wc_err,))
        if ('ballistic', skin_id, key) not in _weaponfx_logged:
            _weaponfx_log_once(
                ('ballistic', skin_id, key),
                '[WEAPONFX] ballistic inject skin=%s simple=%r ads=%s key=%s tracer=%r effect_keys=%r cases=%d case_values=%r'
                % (skin_id, simple_version, is_ads, key, tracer,
                   _mapping_keys(ballistic_effect), _case_count, _case_values))
        return tracer or 0

    _v826_ballistic_slow = [0]

    def PlayBallisticEffect(caster, spell_id, ballistic_effect, simple_version, *args, **kwargs):
        _bt0 = time.time()
        try:
            _inject_selected_tracer(caster, ballistic_effect, simple_version)
        except Exception as e:
            _weaponfx_log_once(('ballistic-error', repr(e)), '[WEAPONFX] ballistic hook error=%r' % (e,))
        try:
            _bdt = time.time() - _bt0
            if _bdt > 0.05 and _v826_ballistic_slow[0] < 5:
                _v826_ballistic_slow[0] += 1
                _plog('[V826] PlayBallisticEffect took %.0f ms (#%d)'
                      % (_bdt * 1000.0, _v826_ballistic_slow[0]))
        except Exception:
            pass
        return originals['PlayBallisticEffect'](caster, spell_id, ballistic_effect, simple_version, *args, **kwargs)

    def WrapperHitEffectResult(target, hit_pos, hit_normal, hit_material_type, hit_dir, caster, weapon_id, effect_id=0, extra_effect_id=None, heirloom_color=None, *args, **kwargs):
        try:
            skin_id = _selected_skin_for_caster(caster)
            if skin_id and sync_attrs.get('bSkinHack', False):
                hit_id = _selected_hit_effect_id(skin_id, hit_material_type)
                if hit_id and not extra_effect_id:
                    extra_effect_id = hit_id
                _weaponfx_log_once(
                    ('hitwrap', skin_id, _safe_int(hit_material_type, -1)),
                    '[WEAPONFX] hit wrapper skin=%s weapon=%r material=%r '
                    'hit_id=%r effect=%r extra=%r'
                    % (skin_id, weapon_id, hit_material_type, hit_id,
                       effect_id, extra_effect_id))
        except Exception as e:
            _weaponfx_log_once(('hitwrap-error', repr(e)), '[WEAPONFX] hit wrapper error=%r' % (e,))
        return originals['WrapperHitEffectResult'](
            target, hit_pos, hit_normal, hit_material_type, hit_dir, caster,
            weapon_id, effect_id, extra_effect_id, heirloom_color, *args, **kwargs)

    def PlayHitEffect(caster, spell_id, hit_effect, is_immune=False, heirloom_color=None, *args, **kwargs):
        try:
            skin_id = _selected_skin_for_caster(caster)
            if skin_id and sync_attrs.get('bSkinHack', False):
                material_type = _mapping_get(hit_effect, 'hit_material_type', None)
                hit_id = _selected_hit_effect_id(skin_id, material_type)
                if hit_id:
                    if not _mapping_get(hit_effect, 'hit_effect_id', None):
                        _mapping_set(hit_effect, 'hit_effect_id', hit_id)
                    _mapping_set(hit_effect, 'show_hit_effect', True)
                _weaponfx_log_once(
                    ('playhit', skin_id, _safe_int(material_type, -1)),
                    '[WEAPONFX] PlayHitEffect skin=%s material=%r hit_id=%r '
                    'hit_keys=%r'
                    % (skin_id, material_type, hit_id, _mapping_keys(hit_effect)))
        except Exception as e:
            _weaponfx_log_once(('playhit-error', repr(e)), '[WEAPONFX] PlayHitEffect hook error=%r' % (e,))
        return originals['PlayHitEffect'](caster, spell_id, hit_effect, is_immune, heirloom_color, *args, **kwargs)

    def ConfigBallisticEffect(ballistic_effect_id, is_ads, bullet_speed, hit_dis, *args, **kwargs):
        try:
            if sync_attrs.get('bSkinHack', False):
                caster = None
                frame = inspect.currentframe()
                try:
                    caller = frame.f_back if frame is not None else None
                    locals_map = caller.f_locals if caller is not None else {}
                    caster = locals_map.get('caster') or locals_map.get('self')
                    _weaponfx_log_once(
                        'config-ballistic-first',
                        '[WEAPONFX] ConfigBallisticEffect first id=%r ads=%r caller=%s locals=%r'
                        % (ballistic_effect_id, is_ads,
                           caller.f_code.co_name if caller is not None else '?',
                           [k for k in list(locals_map.keys())[:24]]))
                finally:
                    del frame
                skin_id = _selected_skin_for_caster(caster)
                if skin_id:
                    info = WEP_SKIN_INFO.get(skin_id) or {}
                    key = 'fps_adstracer_bullet_id' if is_ads else 'fps_tracer_bullet_id'
                    tracer = info.get(key) or _skin_raw_field(info, key) or info.get('fps_tracer_bullet_id')
                    if tracer:
                        _weaponfx_log_once(
                            ('config-ballistic', skin_id, key),
                            '[WEAPONFX] ConfigBallisticEffect replace skin=%s %r -> %r ads=%s'
                            % (skin_id, ballistic_effect_id, tracer, is_ads))
                        ballistic_effect_id = tracer
        except Exception as e:
            _weaponfx_log_once(('config-ballistic-error', repr(e)), '[WEAPONFX] ConfigBallisticEffect hook error=%r' % (e,))
        _cfg_result = originals['ConfigBallisticEffect'](
            ballistic_effect_id, is_ads, bullet_speed, hit_dis, *args, **kwargs)
        # v5.3 addition (the v4.2 id swap above is untouched): that swap only
        # reaches effects the game builds from the id. Whatever dict it does
        # build is what PlayBallisticEffect receives, so paint that too.
        try:
            if sync_attrs.get('bSkinHack', False) and isinstance(_cfg_result, dict):
                # ConfigBallisticEffect has an ADS argument but no simple
                # argument.  Preserve those as separate states; the old
                # `not is_ads` call mixed them and lost ADS with no caster.
                _inject_selected_tracer(None, _cfg_result, False, is_ads)
        except Exception as _ce:
            _weaponfx_log_once(('cfg-err', repr(_ce)), '[FX] config inject error=%r' % (_ce,))
        return _cfg_result

    wrappers = {
        'PlayBallisticEffect': PlayBallisticEffect,
        'ConfigBallisticEffect': ConfigBallisticEffect,
        'WrapperHitEffectResult': WrapperHitEffectResult,
        'PlayHitEffect': PlayHitEffect,
    }
    patched_modules = []
    for name, original in originals.items():
        wrapper = wrappers[name]
        wrapper._treacky_weaponfx = True
        try:
            setattr(effect_util, '_treacky_orig_' + name, original)
            setattr(effect_util, name, wrapper)
            patched_modules.append('gshare.effect_util.' + name)
        except Exception:
            pass
        # Callers that did `from gshare.effect_util import X` keep their
        # own module-global reference; patch identical references too.
        try:
            for mod_name, mod in list(sys.modules.items()):
                if mod is None or mod is effect_util:
                    continue
                _mod_lower = str(mod_name).lower()
                if not any(token in _mod_lower for token in ('combat', 'effect', 'spell', 'weapon')):
                    continue
                try:
                    if getattr(mod, name, None) is original:
                        setattr(mod, name, wrapper)
                        patched_modules.append(str(mod_name) + '.' + name)
                except Exception:
                    pass
        except Exception:
            pass

    _weaponfx_effect_hooks_installed[0] = True
    _plog('[WEAPONFX] effect_util hooks installed attempt=%d patched=%r' % (attempt, patched_modules[:16]))
    return True

_skinsel = {}

def _load_skinsel():
    global _skinsel
    _skinsel = {}
    for key, value in sync_attrs.items():
        if key.startswith('iSkin_'):
            equip_id = key.replace('iSkin_', '')
            if value > 0:
                _skinsel[str(equip_id)] = value

def _pick_wep_skin(equip_id):
    try:
        _load_skinsel()
        sel = _skinsel.get(str(int(equip_id)))
        if sel:
            return sel
        return None
    except:
        return None

def _get_forced_skin(equip_id):
    if equip_id not in WEP:
        return None
    wids = WEP[equip_id][1:]
    idx = sync_attrs.get(f'iSkin_{equip_id}', 0)
    return wids[idx - 1] if wids and 0 < idx <= len(wids) else None

def _striker_is_local_avatarish(av):
    """v8.07: True for ANY flavor of the local player's avatar - the
    combat avatar, the hall PlayerAvatar, an avatarish owner. Used by
    the gun-skin local gates and the arm-skin id force."""
    try:
        if av is None:
            return False
        if _striker_is_local(av):
            return True
        try:
            genv_obj = globals().get('genv')
            if av is getattr(genv_obj, 'avatar', None):
                return True
        except Exception:
            pass
        try:
            sp = getattr(Space, '_instance', None)
            owner = getattr(sp, 'owner', None) if sp else None
            if owner is not None:
                if av is getattr(owner, 'avatar', None):
                    return True
                if av is getattr(owner, 'combat_avatar', None):
                    return True
        except Exception:
            pass
        return False
    except Exception:
        return False

def _doll_is_local(doll):
    """v8.07: is this doll the local player's? Keeps gun skins off
    OTHER players' weapons while in a match."""
    try:
        if doll is None:
            return False
        if _striker_is_local_avatarish(doll):
            return True
        for attr in ('owner', 'avatar', 'player_avatar',
                     'combat_avatar'):
            try:
                o = getattr(doll, attr, None)
                if o is not None and _striker_is_local_avatarish(o):
                    return True
            except Exception:
                pass
        return False
    except Exception:
        return False

def _striker_native_local_display(obj):
    """Authenticate a local lobby/profile display without a hero-only guess.

    Native Striker selection is process-local, but many dolls can share one
    hero.  Only the established avatar/combat links or the official local
    hall_model_mgr.main_npc chain are eligible.  Unknown profile/result/team
    objects fail closed; their official server/replay appearance is retained.
    """
    try:
        if obj is None:
            return False
        if _doll_is_local(obj):
            return True
        candidates = []
        genv_obj = globals().get('genv')
        if genv_obj is None:
            getter = globals().get('_game_genv')
            if callable(getter):
                try:
                    genv_obj = getter()
                except Exception:
                    genv_obj = None
        for value in (
                getattr(genv_obj, 'avatar', None),
                getattr(getattr(genv_obj, 'hall_model_mgr', None),
                        'main_npc', None)):
            if value is not None and all(value is not old for old in candidates):
                candidates.append(value)
        try:
            sp = getattr(Space, '_instance', None)
            owner = getattr(sp, 'owner', None) if sp else None
            for value in (getattr(owner, 'avatar', None),
                          getattr(owner, 'combat_avatar', None)):
                if value is not None and all(
                        value is not old for old in candidates):
                    candidates.append(value)
        except Exception:
            pass
        if not candidates:
            return False
        queue = [obj]
        seen = set()
        steps = 0
        while queue and steps < 12:
            current = queue.pop(0)
            steps += 1
            if current is None or id(current) in seen:
                continue
            seen.add(id(current))
            if any(current is candidate for candidate in candidates):
                return True
            for attr in ('owner', 'avatar', 'player_avatar', 'combat_avatar',
                         'model_owner', 'doll', 'npc', 'ctrl'):
                try:
                    value = getattr(current, attr, None)
                except Exception:
                    value = None
                if value is not None and id(value) not in seen:
                    queue.append(value)
    except Exception:
        pass
    return False

def _create_owner_is_local(args, kwargs):
    """v8.07: EquipCaseFactory.Create runs for EVERY weapon in the
    match - enemies, teammates, training-range robots. The v8.06 leak:
    our selected gun skin was armed on ALL of them (user: 'gun skin
    shows on other players too'). Only the LOCAL player's creates get
    the skin now; everything else stays honest."""
    try:
        cands = []
        if args:
            cands.append(args[0])
        cands.extend(kwargs.values())
        saw_avatar = False
        for c in cands:
            if hasattr(c, 'GetCurWeapon') or hasattr(
                    c, 'combat_avatar'):
                saw_avatar = True
                if _striker_is_local_avatarish(c):
                    return True
        if saw_avatar:
            return False
        # no owner in the args: world/pickup creates in a match stay
        # honest; the hall keeps the old behavior (the lobby weapon
        # show relies on it)
        try:
            return not _hero_in_match()
        except Exception:
            return False
    except Exception:
        return False

# pairicon4: retain the exact local weapon-instance identity for an own drop.
# EquipCaseFactory.Create carries (owner, guid, weapon_id, ...).  A world case
# is eligible only when its guid was previously observed on a LOCAL create and
# the weapon id still matches.  This deliberately cannot paint every floor
# weapon of the same base, and another player's create remains excluded.
_v218drop_local_guids = {}
_v218drop_log_seen = {}

def _v218drop_log(key, message, limit=1):
    try:
        count = _v218drop_log_seen.get(key, 0)
        if count >= limit:
            return
        if len(_v218drop_log_seen) >= 64 and key not in _v218drop_log_seen:
            return
        _v218drop_log_seen[key] = count + 1
        _plog('[V218DROP] %s' % message)
    except Exception:
        pass

def _v218drop_call_guid(wid, args):
    """Return the documented factory guid only for the proven call layout."""
    try:
        if (len(args) < 3
                or _safe_int(args[2], 0) != _safe_int(wid, 0)):
            return ''
        guid = args[1]
        if not isinstance(guid, str) or not guid:
            return ''
        return guid
    except Exception:
        return ''

def _v218drop_note_local(wid, args):
    try:
        guid = _v218drop_call_guid(wid, args)
        if not guid:
            return
        wid = _safe_int(wid, 0)
        _v218drop_local_guids[guid] = (wid, time.time())
        if len(_v218drop_local_guids) > 128:
            # Dict order is insertion order; bound memory without a scan.
            _v218drop_local_guids.pop(next(iter(_v218drop_local_guids)))
        # One creation-time record per weapon, never a per-frame case log.
        _v218drop_log(
            ('local-create', wid),
            'local create wid=%d guid=%r owner=%s match=%r'
            % (wid, guid, type(args[0]).__name__ if args else 'none',
               _hero_in_match()))
    except Exception:
        pass

def _v218drop_forced_skin(wid, args, kwargs):
    """Resolve one own dropped world case; all other creates fail closed."""
    try:
        guid = _v218drop_call_guid(wid, args)
        if not guid:
            return None
        wid = _safe_int(wid, 0)
        entry = _v218drop_local_guids.get(guid)
        if entry is None or _safe_int(entry[0], 0) != wid:
            # Pairicon5 bounded evidence: check an ownerless in-match create
            # once per wid.  Held/other-player creates still do no scene or
            # selection query, and subsequent misses remain lookup-only.
            diagnostic_key = ('unmatched-check', wid)
            if diagnostic_key not in _v218drop_log_seen:
                _v218drop_log_seen[diagnostic_key] = 1
                candidates = list(args[:1]) + list(kwargs.values())
                held = any(hasattr(candidate, 'GetCurWeapon')
                           or hasattr(candidate, 'combat_avatar')
                           for candidate in candidates)
                if not held and _hero_in_match():
                    forced = _get_forced_weapon_skin(wid)
                    if forced:
                        known = [key for key, value in
                                 _v218drop_local_guids.items()
                                 if _safe_int(value[0], 0) == wid][-4:]
                        _v218drop_log(
                            ('unmatched-create', wid),
                            'unmatched ownerless create wid=%d guid=%r '
                            'local_guids=%r skin=%d'
                            % (wid, guid, known, forced))
            return None
        if time.time() - entry[1] > 1800.0:
            _v218drop_local_guids.pop(guid, None)
            return None
        candidates = []
        if args:
            candidates.append(args[0])
        candidates.extend(kwargs.values())
        for candidate in candidates:
            if (hasattr(candidate, 'GetCurWeapon')
                    or hasattr(candidate, 'combat_avatar')):
                # A local or remote avatar is holding this create.  The local
                # path above handles the former; neither is a world drop.
                return None
        if not _hero_in_match():
            return None
        forced = _get_forced_weapon_skin(wid)
        if not forced:
            return None
        _v218drop_log(('world-apply', guid, wid, forced),
                      'own drop matched wid=%d guid=%r skin=%d'
                      % (wid, guid[:32], forced))
        return forced
    except Exception:
        return None

_v813_wv_probe_done = [False]   # one-shot weapon-visual API probe
_v836_melee_born_clean = set()  # v8.36: melees born clean, applied after

@HOOK(EquipCaseFactory, 0)
def Create(wid, *args, **kwargs):
    # v8.70 reference picker repair, scoped to authentic melee rows only.
    try:
        normalizer = globals().get('_v109_melee_create_id')
        if callable(normalizer):
            wid = normalizer(wid)
    except Exception:
        pass
    # v8.10: lazy racer shield retry - weapons are being created, so
    # the equip modules are loaded by now (the boot install missed).
    try:
        _v8_install_racer_shield()
    except Exception:
        pass
    _create_diag_once(wid, args, kwargs)
    args_list = list(args)
    forced_skin = None
    _native_preview_gate = globals().get('_v109_native_equip_takeover')
    _native_preview = False
    try:
        if callable(_native_preview_gate):
            _native_preview = _native_preview_gate(wid)
    except Exception:
        _native_preview = False
    if (sync_attrs.get('bSkinHack') and not _native_preview
            and _v842_has_weapon_row(wid)):
        if _create_owner_is_local(args, kwargs):
            _v218drop_note_local(wid, args_list)
            try:
                _v2190_note_melee_create(wid, args_list)
            except Exception:
                pass
            forced_skin = _get_forced_weapon_skin(wid)
        else:
            # No base-wide world fallback: only the exact guid recorded by a
            # local create can identify the player's own dropped weapon.
            forced_skin = _v218drop_forced_skin(wid, args_list, kwargs)
        if forced_skin is not None:
            # v8.13: born-with-skin is RESTORED - it is the only
            # channel that refreshes the weapon MODEL. The v8.12
            # removal proved it: effects kept working (case data) but
            # the visible model stayed default. The v8.10/11 crash
            # loop is handled separately now: a case born with an
            # UNOWNED skin comes out half-initialized, so the two
            # known holes are completed right here (below) and the
            # racer shields absorb anything else.
            # v8.23: inject ONLY into an int/None slot 4 - every call
        # shape in the device logs carries an int there (0), but (see the R*_FIXES.md changelogs)
            _melee836 = wid in (globals().get('WEP_MELEE_IDS') or {})
            if not _melee836 and len(args_list) > 4:
                # r67: route non-guise 'skin' cosmetics to slot 3 (skin_id)
                # and 'guise' cosmetics to slot 4 (guise_id), clearing the
                # opposing slot so enemy/floor skin_id never collides.
                _kind67 = ''
                try:
                    _rec67 = _v218li_selected_equip(wid)
                    _kf67 = globals().get('_v218pair_cosmetic_kind')
                    if _rec67 and callable(_kf67):
                        _kind67 = _kf67(_rec67) or ''
                except Exception:
                    _kind67 = ''
                _s3_ok = args_list[3] is None or isinstance(args_list[3], int)
                _s4_ok = args_list[4] is None or isinstance(args_list[4], int)
                if _kind67 == 'skin' and _s3_ok:
                    args_list[3] = forced_skin
                    if _s4_ok:
                        args_list[4] = 0
                elif _s4_ok:
                    args_list[4] = forced_skin
                    if _s3_ok:
                        args_list[3] = 0
            elif _melee836:
                try:
                    if wid not in _v836_melee_born_clean:
                        _v836_melee_born_clean.add(wid)
                        _plog('[V836] melee wid=%s born CLEAN (no '
                              'slot-4 injection; pick=%s lands via the '
                              'post-create apply)'
                              % (wid, forced_skin))
                except Exception:
                    pass
    result = EquipCaseFactory._Create(wid, *args_list, **kwargs)
    # v8.13: complete a born-with-skin case. v8.10/11 device logs: the
    # factory aborts partway for unowned skins -> the case is missing
    # is_in_combat and play_other_effect_tick -> the racer refresh
    # crashed the game thread. Fill the two known holes at the source;
    # the (now broad) racer shields stay as the net for the rest.
    if result is not None and forced_skin is not None:
        try:
            _miss = [a2 for a2 in ('is_in_combat',
                                   'play_other_effect_tick',
                                   'is_show_simple_part_model')
                     if not hasattr(result, a2)]
            if _miss:
                if 'is_in_combat' in _miss:
                    result.is_in_combat = bool(_hero_in_match())
                    result._treacky_case_state_default = True
                if 'play_other_effect_tick' in _miss:
                    # v8.14: must return a 2-TUPLE - the game unpacks
                    # it (cimp_emote.py:550 'cannot unpack non-
                    # iterable NoneType' crashed EnterEmoteState in
                    # the v8.13 log).
                    result.play_other_effect_tick = \
                        lambda *a3, **k3: (None, None)
                if 'is_show_simple_part_model' in _miss:
                    # v8.14: the profile homepage's weapon refresh
                    # crashed on this one (v8.13 log).
                    result.is_show_simple_part_model = False
                _plog('[V813] completed born-with-skin case wid=%s '
                      'missing=%r' % (wid, _miss))
        except Exception:
            pass
        try:
            if not _v813_wv_probe_done[0] and _hero_in_match() \
                    and result is not None:
                _v813_wv_probe_done[0] = True
                _meths = [m for m in dir(result)
                          if any(t in m.lower() for t in
                                 ('model', 'skin', 'guise', 'load',
                                  'refresh', 'show', 'attach'))]
                _plog('[V813] weapon-visual probe %s modelish=%r'
                      % (type(result).__name__, _meths[:150]))
                # v8.14: the melee skin needs the game's per-item
                # resource download (born-with-skin alone did not
                # fetch it). Find the download/cdn managers so the
                # next log names the exact call to wire.
                try:
                    _dl_mods = [m for m in list(sys.modules)
                                if any(t in m.lower() for t in
                                       ('download', 'cdn', 'preload'))
                                and not m.startswith('_')][:12]
                    _dl_detail = []
                    for _dm in _dl_mods[:6]:
                        try:
                            _mo = sys.modules.get(_dm)
                            _fns = [n for n in dir(_mo)
                                    if callable(getattr(_mo, n, None))
                                    and not n.startswith('_')][:20]
                            _dl_detail.append('%s:%r' % (_dm, _fns))
                        except Exception:
                            pass
                    _plog('[V814] download-api probe mods=%r detail=%r'
                          % (_dl_mods, _dl_detail))
                except Exception as _dpe:
                    _plog('[V814] download-api probe error=%r'
                          % (_dpe,))
        except Exception:
            pass
    if result and sync_attrs.get('bSkinHack'):
        if forced_skin is not None:
            _apply_weapon_case_skin(result, wid, forced_skin, 'EquipCaseFactory.Create')
    return result

@HOOK(Doll, 0)
def AddWeaponForDoll(self, equip_id=None, skin_id=None, guise_id=None, part_slots=None, extra=None, *args, **kwargs):
    # v8.21: the original v7.30R26 gate, restored - the v8.x
    # in-match local-doll gate and the _v8_last_wid bookkeeping
    # are gone (owner directive: bring back the 7.30 behavior).
    try:
        _striker_doll_note(self)
    except Exception:
        pass
    _native_gate = globals().get('_v109_native_equip_takeover')
    _native_block = (callable(_native_gate) and _native_gate(equip_id))
    if (sync_attrs.get('bSkinHack') and not _native_block
            and equip_id is not None
            and _v842_has_weapon_row(equip_id)):
        try:
            new_skin = _get_forced_weapon_skin(equip_id)
            if new_skin is not None:
                if guise_id is not None:
                    guise_id = new_skin
                else:
                    # v8.23: was "elif skin_id is not None" - a
                    # slotless add (skin AND guise both None) never
                    # substituted. Set the skin slot unconditionally.
                    skin_id = new_skin
        except:
            pass
    return Doll._AddWeaponForDoll(self, equip_id, skin_id, guise_id, part_slots, extra, *args, **kwargs)

@HOOK(Doll, 0)
def AddWeaponByEquipId(self, equip_id=None, skin_id=None, guise_id=None, part_slots=None, principle_role=False, extra=None, *args, **kwargs):
    # v8.21: the original v7.30R26 gate, restored - the v8.x
    # in-match local-doll gate and the _v8_last_wid bookkeeping
    # are gone (owner directive: bring back the 7.30 behavior).
    try:
        _striker_doll_note(self)
    except Exception:
        pass
    _native_gate = globals().get('_v109_native_equip_takeover')
    _native_block = (callable(_native_gate) and _native_gate(equip_id))
    if (sync_attrs.get('bSkinHack') and not _native_block
            and equip_id is not None
            and _v842_has_weapon_row(equip_id)):
        try:
            new_skin = _get_forced_weapon_skin(equip_id)
            if new_skin is not None:
                if guise_id is not None:
                    guise_id = new_skin
                else:
                    # v8.23: slotless adds substitute too (see
                    # AddWeaponForDoll above).
                    skin_id = new_skin
        except:
            pass
    return Doll._AddWeaponByEquipId(self, equip_id, skin_id, guise_id, part_slots, principle_role, extra, *args, **kwargs)

@HOOK(Doll, 0)
def AddWeaponByEquipIdForHeroSkin(self, *args, **kwargs):
    # v8.22: the HERO-SKIN weapon channel. The v8.20/v8.21 device
    # logs: the lobby/profile weapon adds carry skin_id=0 (the REAL
    # equip state has no skin), and this sibling method exists on
    # Doll and every showroom controller (BS_IDs dump) - while a
    # hero skin is showing (this payload's default state) the
    # weapon rides THIS channel. Same R26 argument gate as the
    # other two adds: substitute the picked skin into the EXISTING
    # argument slot (never reorders - the exact signature is
    # unverified, so the slot map follows the known siblings:
    # (equip, skin, guise, ...)). No apply chain, no case surgery.
    try:
        _striker_doll_note(self)
    except Exception:
        pass
    try:
        _equip = args[0] if args else kwargs.get('equip_id')
        _native_gate = globals().get('_v109_native_equip_takeover')
        _native_block = (callable(_native_gate) and _native_gate(_equip))
        if (sync_attrs.get('bSkinHack') and not _native_block
                and _equip is not None and _v842_has_weapon_row(_equip)):
            new_skin = _get_forced_weapon_skin(_equip)
            if new_skin is not None:
                _a = list(args)
                if len(_a) >= 3 and _a[2] is not None:
                    _a[2] = new_skin
                elif len(_a) >= 2:
                    _a[1] = new_skin          # v8.23: even when None
                elif kwargs.get('guise_id') is not None:
                    kwargs['guise_id'] = new_skin
                else:
                    kwargs['skin_id'] = new_skin   # v8.23: slotless too
                args = tuple(_a)
    except Exception:
        pass
    return Doll._AddWeaponByEquipIdForHeroSkin(self, *args, **kwargs)

# (v2: Doll._DoAddWeapon hook removed - no such method in the game stubs;
#  the old code had installed a wrapper that could only crash-call a
#  nonexistent original. AddWeaponForDoll/AddWeaponByEquipId cover it.)

@HOOK(Doll, 0)
def ChangeWeaponSkinId(self, skin_id, *args, **kwargs):
    if sync_attrs.get('bSkinHack'):
        try:
            equip_id = getattr(self, 'equip_id', 0)
            _native_gate = globals().get('_v109_native_equip_takeover')
            _native_block = (callable(_native_gate) and _native_gate(equip_id))
            if not _native_block and _v842_has_weapon_row(equip_id):
                new_skin = _get_forced_weapon_skin(equip_id)
                if new_skin is not None:
                    skin_id = new_skin
        except:
            pass
    return Doll._ChangeWeaponSkinId(self, skin_id, *args, **kwargs)
