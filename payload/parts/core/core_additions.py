# Slim runtime additions: requested aim and weapon-FX paths only.
_v30_sanitized = [False]
_v30_aim_hold = [0.0]

def _fx_restore_effect_util_hooks():
    """Undo _install_effect_util_hooks().

    The installer stashes each untouched callable as
    `_treacky_orig_<name>` on gshare.effect_util and marks its wrapper with
    `_treacky_weaponfx`. Restoring means putting those originals back
    everywhere the wrapper was written, so OFF is bit-for-bit the original
    payload's behaviour.
    """
    try:
        effect_util = _import_module('gshare.effect_util')
    except Exception as e:
        _plog('[WEAPONFX] restore deferred error=%r' % (e,))
        return False
    names = ('PlayBallisticEffect', 'WrapperHitEffectResult',
             'PlayHitEffect', 'ConfigBallisticEffect')
    restored = []
    for name in names:
        orig = getattr(effect_util, '_treacky_orig_' + name, None)
        if orig is None:
            continue
        try:
            setattr(effect_util, name, orig)
            restored.append('gshare.effect_util.' + name)
        except Exception:
            pass
        try:
            for mod_name, mod in list(sys.modules.items()):
                if mod is None or mod is effect_util:
                    continue
                cur = getattr(mod, name, None)
                if cur is not None and getattr(cur, '_treacky_weaponfx', False):
                    setattr(mod, name, orig)
                    restored.append(str(mod_name) + '.' + name)
        except Exception:
            pass
    _weaponfx_effect_hooks_installed[0] = False
    _plog('[WEAPONFX] forced FX OFF - restored=%r' % (restored[:16],))
    return True


def _v31_weapon_fx_pump():
    """Install the effect hooks and keep the selected skin's effects on.

    Why this exists: in the SRC you sent, _install_effect_util_hooks() and
    _apply_current_weapon_skin_effects() have no caller anywhere - the
    whole weapon-FX pipeline is dead code. The gun model still swapped
    because that happens on a different path, which is exactly the
    symptom you described: the skin applies but only some of it works.
    Tracer colour, hit effect and kill effect all live behind those two
    functions, so nothing was ever installed or applied.

    Reload guard: while the weapon is reloading we do not force a re-apply,
    because rebuilding the weapon case mid-reload is what cuts the reload
    animation short. The normal throttled path is allowed through.
    """
    g = globals()
    now = time.time()
    try:
        _weaponfx_enforce('pump')
    except Exception:
        pass
    # Install is cheap once it succeeded, but while the import is failing it
    # retries the import. Cap it at once a second instead of every frame.
    forced = _fx_forced()
    if not forced and g.get('_weaponfx_effect_hooks_installed', [False])[0]:
        # v4.1: switch back to the untouched game behaviour at runtime.
        try:
            restorer = g.get('_fx_restore_effect_util_hooks')
            if callable(restorer):
                restorer()
            _plog('[WEAPONFX] forced FX OFF - original effect hooks restored')
        except Exception as e:
            _plog('[WEAPONFX] hook restore error: %r' % (e,))
        return
    if forced and not g.get('_weaponfx_effect_hooks_installed', [False])[0]:
        if (now - g.get('_v311_install_last', [0.0])[0]) >= 1.0:
            g['_v311_install_last'] = [now]
            try:
                install = g.get('_install_effect_util_hooks')
                if callable(install):
                    install()
            except Exception as e:
                _plog('[WEAPONFX] hook install error: %r' % (e,))

    # r65: check the 0.25s throttle BEFORE per-frame avatar/weapon lookups.
    if (now - g.get('_v311_apply_last', [0.0])[0]) < 0.25:
        return False
    g['_v311_apply_last'] = [now]
    reloading = False
    try:
        get_local = g.get('_local_combat_avatar')
        ca = get_local() if callable(get_local) else None
        if ca is not None:
            for attr in ('is_reloading', 'is_reload', 'reloading', 'IsReloading'):
                v = getattr(ca, attr, None)
                if v:
                    reloading = True
                    break
            if not reloading:
                weapon = None
                try:
                    weapon = ca.GetCurWeapon()
                except Exception:
                    weapon = None
                if weapon is not None:
                    for attr in ('is_reloading', 'reloading'):
                        if getattr(weapon, attr, None):
                            reloading = True
                            break
    except Exception:
        reloading = False

    if reloading:
        return reloading
    try:
        if _v53_fx_engaged():
            return reloading
    except Exception:
        pass
    try:
        apply_fx = g.get('_apply_current_weapon_skin_effects')
        if callable(apply_fx):
            t0 = time.time()
            apply_fx('tick')
            dt = time.time() - t0
            if dt > 0.10 and (time.time() - g.get('_v311_apply_slow', [0.0])[0]) > 2.0:
                g['_v311_apply_slow'] = [time.time()]
                _plog('[WEAPONFX] apply pass took %.2fs' % (dt,))
    except Exception as e:
        _plog('[WEAPONFX] apply error: %r' % (e,))
    return reloading

_V30_AIM_LIMITS = (
    # v8.33: menu slider now reaches FOV 300 (user request) - the
    # clamp table follows the slider instead of silently pulling the
    # saved value back to 200 every frame.
    ("fAIM_Fov", 10.0, 300.0),
    ("fAIM_MaxDist", 10.0, 500.0),
    ("fAIM_SnapStrength", 0.5, 5.0),
    ("fAIM_BulletSpeed", 200.0, 1200.0),
)

def _v31_name_worker():
    """Compatibility no-op: unrelated weapon-name translation is disabled."""
    return None

_V67_CLAMP_SIG = [None]

def _v30_clamp_aim():
    """Clamp the aim keys in place (r67: fast-path when unchanged)."""
    _sig = (sync_attrs.get('fAIM_Fov'), sync_attrs.get('fAIM_MaxDist'),
            sync_attrs.get('fAIM_SnapStrength'),
            sync_attrs.get('fAIM_BulletSpeed'),
            sync_attrs.get('iAIM_TargetBone', 5))
    if _sig == _V67_CLAMP_SIG[0]:
        return []
    changed = []
    for key, lo, hi in _V30_AIM_LIMITS:
        try:
            cur = float(sync_attrs.get(key))
        except Exception:
            continue
        fixed = min(max(cur, lo), hi)
        if abs(fixed - cur) > 1e-6:
            sync_attrs[key] = fixed
            changed.append('%s %.1f->%.1f' % (key, cur, fixed))
    try:
        bone = _safe_int(sync_attrs.get('iAIM_TargetBone', 5), 5)
    except Exception:
        bone = 5
    if bone < 0 or bone > 5:
        sync_attrs['iAIM_TargetBone'] = 5
        changed.append('iAIM_TargetBone %r->5' % (bone,))
    _V67_CLAMP_SIG[0] = (
        sync_attrs.get('fAIM_Fov'), sync_attrs.get('fAIM_MaxDist'),
        sync_attrs.get('fAIM_SnapStrength'),
        sync_attrs.get('fAIM_BulletSpeed'),
        sync_attrs.get('iAIM_TargetBone', 5))
    return changed

def _v30_sanitize_sync():
    """One-shot: clamp, then say so in the log exactly once."""
    changed = _v30_clamp_aim()
    if changed:
        _plog('[AIM] clamped out-of-range aim settings: %s' % (', '.join(changed),))
    else:
        _plog('[AIM] aim settings within safe range')
    _v30_sanitized[0] = True
    return changed

def _v30_aim_gate_open():
    """True only when it is safe to let the aimbot drive the camera.

    bAIM_SafeMode (default ON) additionally requires the player to be
    aiming or firing. Outside those windows AIMUpdate is not called at
    all, so the camera is never held hostage and you can always rotate.
    """
    if not sync_attrs.get('bAIM_SafeMode', True):
        return True
    try:
        local = _local_combat_avatar()
    except Exception:
        local = None
    if local is None:
        return False
    try:
        if not getattr(local, 'is_alive', False):
            return False
    except Exception:
        pass
    try:
        shooting = bool(getattr(local, 'is_shooting', False))
        ads = bool(getattr(local, 'is_ads', False) or getattr(local, 'is_real_ads', False))
    except Exception:
        return True
    return bool(shooting or ads)

def _esp_aim_tick(dtime):
    """Game-thread dispatch for requested aim, weapon FX, and shared hooks."""
    g = globals()
    try:
        try:
            _game_pump()
        except Exception:
            pass

        now = time.time()
        try:
            _v31_weapon_fx_pump()
        except Exception:
            pass

        attrs = g.get('sync_attrs', {})
        if attrs.get('bAIM', False):
            if not g.get('_v30_sanitized', [False])[0]:
                _v30_sanitize_sync()
            else:
                _v30_clamp_aim()
            if _v30_aim_gate_open():
                # Camera state is a safety boundary, not an optional hint:
                # only drive AIMUpdate when the engine explicitly reports an
                # FPS placer. Missing or unreadable state may be TPS/replay.
                fps_camera = False
                try:
                    genv = _game_genv()
                    camera = getattr(genv, 'camera', None) if genv is not None else None
                    fps_camera = (camera is not None and
                                  getattr(camera, 'is_fps_placer', None) is True)
                except Exception:
                    # Do not turn an unknown camera state into permission to
                    # run AIMUpdate; its exception path also rotates placers.
                    fps_camera = False
                if fps_camera:
                    aim_update = g.get('AIMUpdate')
                    if callable(aim_update):
                        aim_update()
                    g['_v30_aim_hold'] = [now]

        # Striker cosmetic restoration after respawn is shared with the striker
        # unlock path; retry until the hook's owning classes are loaded.
        try:
            reborn = g.get('_V79_REBORN')
            if (isinstance(reborn, dict) and not reborn.get('installed')
                    and now - reborn.get('tried_at', 0.0) > 5.0):
                reborn['tried_at'] = now
                install = g.get('_v79_install_reborn_hooks')
                if callable(install):
                    install()
        except Exception:
            pass

        # The engine reads this before invoking our post-tick on some builds.
        try:
            space = _game_space()
            if space is not None and not hasattr(space, 'space_tick_pending'):
                space.space_tick_pending = []
        except Exception:
            pass
    except Exception:
        pass

def _ensure_space_tick_registered():
    try:
        now = time.time()
        if now - _space_tick_last_attempt[0] < 1.0:
            return False
        _space_tick_last_attempt[0] = now
        sp = _game_space()
        if sp is None:
            return False
        for old in _space_tick_spaces:
            try:
                if old() is sp:
                    return True
            except Exception:
                pass
        add = getattr(sp, 'AddSpacePostTick', None)
        if not callable(add):
            _plog('[ESP-TICK] %s has no AddSpacePostTick' % (type(sp).__name__,))
            return False
        add(_esp_aim_tick)
        _space_tick_spaces.append(weakref.ref(sp))
        del _space_tick_spaces[:-4]
        # v8.13: the v8.12 heal lived inside the tick callback - too
        # late, OnSpacePostTick reads space_tick_pending BEFORE it
        # calls us (4x crashes in the v8.12 log, all right after
        # registration). Heal NOW, before the first post-tick runs.
        try:
            if not hasattr(sp, 'space_tick_pending'):
                sp.space_tick_pending = []
                _plog('[V813] healed missing Space.space_tick_pending '
                      '(at registration)')
        except Exception:
            pass
        _plog('[ESP-TICK] registered on %r' % (type(sp).__name__,))
        return True
    except Exception as e:
        _plog('[ESP-TICK] failed: %r' % (e,))
        return False

def _install_esp_enter_hook():
    cls = globals().get('PlayerCombatAvatar', None)
    if cls is None or cls is _Missing:
        return False
    if getattr(cls, '_treacky_esp_enter', False):
        return True

    def _make(_cls):
        def on_enter_space(self, *a, **k):
            r = getattr(_cls, '_on_enter_space')(self, *a, **k)
            try:
                _ensure_space_tick_registered()
            except Exception:
                pass
            return r
        return on_enter_space

    fn = _make(cls)
    fn.__name__ = 'on_enter_space'
    try:
        HOOK(cls, 0)(fn)
        cls._treacky_esp_enter = True
        _plog('[ESP-TICK] PlayerCombatAvatar.on_enter_space hooked')
        return True
    except Exception as e:
        _plog('[ESP-TICK] enter hook failed: %r' % (e,))
        return False

try:
    _install_esp_enter_hook()
except Exception:
    pass
try:
    _ensure_space_tick_registered()
except Exception:
    pass

_plog("[PAYLOAD] slim runtime ready: aimbot + weapon FX")
