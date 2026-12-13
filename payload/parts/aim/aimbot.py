# AIMBOT (v2.5 origin; rev 39: the ESP half is REMOVED)
# Python runs on the game thread via Space.AddSpacePostTick.
# rev 39: the ESP entity feed is REMOVED entirely;
# Aimbot rotates the real FPS camera placer (client-side only).

def _game_genv():
    candidates = []
    try:
        candidates.append(globals().get('genv'))
    except Exception:
        pass
    try:
        candidates.append(sys.modules.get('genv'))
    except Exception:
        pass
    try:
        import builtins
        candidates.append(getattr(builtins, 'genv', None))
    except Exception:
        pass
    try:
        raw_builtins = globals().get('__builtins__')
        if isinstance(raw_builtins, dict):
            candidates.append(raw_builtins.get('genv'))
        elif raw_builtins is not None:
            candidates.append(getattr(raw_builtins, 'genv', None))
    except Exception:
        pass
    for candidate in candidates:
        if candidate is not None:
            return candidate
    try:
        return __import__('genv')
    except Exception:
        return None

def _local_combat_avatar():
    genv_obj = _game_genv()
    try:
        avatar = getattr(genv_obj, 'avatar', None)
        if avatar is not None:
            return getattr(avatar, 'combat_avatar', None)
    except Exception:
        pass
    return None

def Distance(a, b):
    dx = b[0] - a[0]
    dy = b[1] - a[1]
    dz = b[2] - a[2]
    return (dx * dx + dy * dy + dz * dz) ** 0.5

def on_space_tick(dtime):
    # v8.12: the v8.11 exec-skin call that lived here NEVER RAN -
    # on_space_tick is dead code in this SRC (defined, never
    # registered; see the ESP tick block below). The live call site is
    # _esp_aim_tick, which the game runs via AddSpacePostTick.
    try:
        install_fx = globals().get('_install_effect_util_hooks')
        if callable(install_fx):
            install_fx()
        apply_fx = globals().get('_apply_current_weapon_skin_effects')
        if callable(apply_fx):
            apply_fx('space_tick')
    except Exception:
        pass
    try:
        process_equip = globals().get('_process_equip_nonces')
        if callable(process_equip):
            process_equip('space_tick')
    except Exception:
        pass
    try:
        refresh_hero = globals().get('_refresh_hero_if_selection_changed')
        if callable(refresh_hero):
            refresh_hero('space_tick')
    except Exception:
        pass
    try:
        _late_tick = globals().get('_late_enrich_tick')
        _enrich = globals().get('_enrich_weapon_names_late')
        _count_cjk = globals().get('_count_cjk_weapon_names')
        if _late_tick is not None and callable(_enrich) and callable(_count_cjk):
            _late_tick[0] += 1
            if (_late_tick[0] % 300) == 0 and _count_cjk() > 0:
                _enrich('space_tick', allow_gunskinutil=True)
    except Exception:
        pass
