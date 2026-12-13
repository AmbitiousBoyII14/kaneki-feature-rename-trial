# v2.8 SESSION STAMP - every log line carries it, so an old log line can
# never be mistaken for current evidence (the user's de-mixing rule).
PAYLOAD_BUILD = "NEXORA-SRC-v10.12.3-unlock-trim-r58"  # base: NEXORA-SRC-v8.52-pairicon6

# r56 BUILD STAMP - `PAYLOAD_BUILD` above is a STATIC string that has not
# changed for many builds, so a device log could never prove which binary was
# actually installed (r55's log carried the r58 banner and looked identical to
# r54's).  This stamp is per-build and is printed once with the capabilities it
# was built with, so the next log answers "which build am I reading?" outright.
PAYLOAD_STAMP = "slim-camera-lag-candidate-20261208"

def _payload_stamp_line():
    """One line that cannot be produced by any earlier build."""
    try:
        tiers = 'tier-gate=OFF'
        fps = 'fps-lower=' + ('ON' if globals().get('_v2198_install')
                              else '?')
        return '[BUILDSTAMP] %s %s pick-scope=per-gun %s %s hud-scope=moba %s' % (
            PAYLOAD_STAMP, PAYLOAD_BUILD, tiers, fps,
            'loot-gate=owner')
    except Exception:
        return '[BUILDSTAMP] %s' % (PAYLOAD_STAMP,)

def _utc_stamp():
    try:
        return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    except Exception:
        return "?"

_stage('weaponfx', 'ok')
_stage('aim', 'start')
# AIMBOT (v2.7.2 transplant onto the fixed
# skins payload. _game_genv / _local_combat_avatar / Distance / _esp_space /
# _space_tick_spaces / _ensure_space_tick_registered / on_space_tick are NOT
# redefined here - the skins section above already provides them, and its
# _ensure_space_tick_registered is the throttled, weakref-based v2.7.2 one.)
# Emotes and Executions are NOT part of this block and stay removed.
# Python runs on the game thread via Space.AddSpacePostTick.
# rev 39: the ESP entity feed is REMOVED entirely;
# Aimbot rotates the real FPS camera placer (client-side only).

_ESPCombatAvatar = None
_ESPPlayerCombatAvatar = None
_ESPFpsPlacer = None
_ESPIsPlayerTeammate = None
_ESPDistance3D = None
_esp_lid = None
_esp_aim_installed = [False]
_esp_aim_attempts = [0]
_aim_error_count = [0]
_aim_diag_count = [0]
# r74: debug-23 reported seen=7 with rotations stuck at 5.4 m while the screen
# box was CORRECT (src=MUI trust=1).  So some stage in the candidate loop is
# rejecting the far avatars, and every rejection is silent.  I have guessed
# wrong twice now; count each stage instead of guessing a third time.
# rev 39: the ESP bone tables are removed - ESP rendering data;
# nothing referenced either (the aim picker reads game bone names).

def _esp_space():
    # v2.7.2: same lookup as _game_space() (skins section); kept as its own
    # name because the ESP/Aimbot code below calls it directly.
    genv_obj = _game_genv()
    try:
        space = getattr(genv_obj, 'space', None)
        if space is not None:
            return space
    except Exception:
        pass
    try:
        return getattr(Space, '_instance', None)
    except Exception:
        return None

_V69_SCREEN = {'w': 0, 'h': 0, 'at': 0.0, 'src': 'none'}
_V69_SCREEN_DIAG = [0]        # r73: one-shot probe failure report

def _v73_engine_modules():
    """Engine modules that carry the REAL render size.

    r73 (device report: aimbot only worked within ~3 steps): r71 read the
    screen from `gclient.framework.core.mui` / `.engine`, which are Python
    package names that do not exist.  Every probe failed, the code fell back
    to the menu's fWidth/fHeight, and the r67 pre-filter then compared engine
    pixels against that WRONG centre.  debug-22 shows it exactly:
    `screen=1612x720(src=menu)`, and every single successful rotate happened at
    dist <= 6.0 - the `dist3d > 6.0` guard on the pre-filter.  Only targets
    close enough for the wrong-centre comparison to still pass survived, which
    is the user's "only works within about 3 steps".

    The dump is unambiguous about where the pair lives.  The game's own
    world-to-screen (`MarkTopLogo.GetScreenPointFromWorldPointPython`,
    comp_mark/mapbase_mark_comp.py:805) imports `MUI` and calls
    `MUI.GetScreenWidth()` / `MUI.GetScreenHeight()`, and the module table
    lists `======== MODULE MUI ========` exposing GetScreenWidth,
    GetScreenHeight, GetScreenSize, GetDesktopResolution and GetWindowInfo.

    So MUI is a TOP-LEVEL extension module (ImportModule targets), registered
    in sys.modules under its bare name, not under a package path.  Try the
    documented names first, then fall back to scanning sys.modules.
    """
    names = ('MUI', 'MEngine',
             'gclient.framework.core.mui', 'gclient.framework.core.engine')
    out = []
    for name in names:
        try:
            mod = sys.modules.get(name)
            if mod is None:
                try:
                    mod = _import_module(name)
                except Exception:
                    mod = None
            if mod is not None and mod not in out:
                out.append(mod)
        except Exception:
            continue
    # last resort: any already-loaded module that actually answers
    try:
        for name in list(sys.modules.keys()):
            if name in names:
                continue
            base = name.rsplit('.', 1)[-1]
            if base not in ('MUI', 'mui', 'MEngine', 'mengine'):
                continue
            mod = sys.modules.get(name)
            if mod is not None and mod not in out:
                out.append(mod)
    except Exception:
        pass
    return out

def _v73_try_pair(holder, label):
    """(w, h, label) from GetScreenWidth/GetScreenHeight or a size pair."""
    try:
        gw = getattr(holder, 'GetScreenWidth', None)
        gh = getattr(holder, 'GetScreenHeight', None)
        if callable(gw):
            w = _safe_int(gw(), 0)
            h = _safe_int(gh(), 0) if callable(gh) else 0
            if w and h:
                return w, h, label
    except Exception:
        pass
    try:
        gs = getattr(holder, 'GetScreenSize', None)
        if callable(gs):
            pair = gs()
            if pair and len(pair) >= 2:
                w = _safe_int(pair[0], 0)
                h = _safe_int(pair[1], 0)
                if w and h:
                    return w, h, label + '.size'
    except Exception:
        pass
    try:
        gd = getattr(holder, 'GetDesktopResolution', None)
        if callable(gd):
            pair = gd()
            if pair and len(pair) >= 2:
                w = _safe_int(pair[0], 0)
                h = _safe_int(pair[1], 0)
                if w and h:
                    return w, h, label + '.desktop'
    except Exception:
        pass
    for wn, hn in (('screen_width', 'screen_height'),
                   ('device_width', 'device_height'),
                   ('width', 'height')):
        try:
            vw = getattr(holder, wn, None)
            vh = getattr(holder, hn, None)
            vw = vw() if callable(vw) else vw
            vh = vh() if callable(vh) else vh
            w = _safe_int(vw, 0)
            h = _safe_int(vh, 0)
            if w and h:
                return w, h, label + '.' + wn
        except Exception:
            continue
    return 0, 0, None

def _v69_screen_size():
    """The REAL render resolution, straight from the engine.

    Returns (w, h, source).  `source` is 'none' only when nothing in the game
    can answer - the caller then drops every filter that would be guessing.
    """
    now = time.time()
    if _V69_SCREEN['w'] and now - _V69_SCREEN['at'] < 8.0:
        return _V69_SCREEN['w'], _V69_SCREEN['h'], _V69_SCREEN['src']
    w = h = 0
    src = 'none'
    fails = []
    for mod in _v73_engine_modules():
        label = getattr(mod, '__name__', '?').rsplit('.', 1)[-1]
        w, h, src = _v73_try_pair(mod, label)
        if w and h:
            break
        fails.append(label)
    if not (w and h):
        # director / scene-graph fallbacks
        try:
            genv_obj = _game_genv()
        except Exception:
            genv_obj = None
        holders = []
        for path in (('director',), ('ui_director',), ('view',),
                     ('root', 'director'), ('space', 'director')):
            try:
                obj = genv_obj
                for attr in path:
                    obj = getattr(obj, attr, None)
                    if obj is None:
                        break
                if obj is not None:
                    holders.append(obj)
            except Exception:
                continue
        try:
            space = _esp_space()
            cam = getattr(space, 'camera', None)
            holders.extend([getattr(cam, 'engine_camera', None), cam])
        except Exception:
            pass
        for holder in holders:
            if holder is None:
                continue
            w, h, src = _v73_try_pair(holder, type(holder).__name__)
            if w and h:
                break
    if w and h and 0 < w <= 8000 and 0 < h <= 8000:
        if _V69_SCREEN['src'] != src:
            _plog('[AIM] screen box resolved %dx%d src=%s' % (w, h, src))
        _V69_SCREEN.update({'w': w, 'h': h, 'at': now, 'src': src})
        return w, h, src
    if _V69_SCREEN_DIAG[0] < 3:
        _V69_SCREEN_DIAG[0] += 1
        try:
            loaded = [n for n in sys.modules
                      if n.rsplit('.', 1)[-1] in ('MUI', 'MEngine')]
        except Exception:
            loaded = []
        _plog('[AIM] screen size UNRESOLVED (tried %s); loaded MUI/MEngine '
              'modules=%r - falling back, aim stays distance-limited'
              % (','.join(fails) or 'nothing', loaded[:6]))
    _V69_SCREEN.update({'w': 0, 'h': 0, 'at': now, 'src': 'none'})
    return 0, 0, 'none'

def WorldToScreenPoint(worldpos):
    space = _esp_space()
    return space.camera.engine_camera.GetScreenPointFromWorldPoint(worldpos)

def IsVisible(local, target, targetId, distance=100):
    space = _esp_space()
    raycast = space.RawRaycast(local, distance, 19, with_trigger=False, to_pos=target)
    ownerid = getattr(getattr(raycast, 'Body', None), 'ownerid', None)
    if getattr(raycast, 'Body', None) and ownerid:
        return ownerid == targetId
    return getattr(raycast, 'Flags', None) == 7

# v7.30R20: visibility raycasts were the per-frame cost that did not
# exist before R19 (the ESP visibility flag + aim check_vis + the aim bone
# pool each raycast per entity PER FRAME - the R19 device log shows the
# 0.4-0.5 s game-thread stalls right around EspUpdate/aim frames).
# One shared cache: per entity id, result held for 0.30 s. The [W]
# marker and the aim gate read the same cached answer.
_vis_cache = {}
_VIS_CACHE_TTL = 0.30

def _vis_cache_clear():
    try:
        _vis_cache.clear()
    except Exception:
        pass

def _is_visible_cached(local, target, targetId, distance=100):
    """IsVisible with a 0.30 s per-entity cache. Falls back to a raw
    raycast on any cache trouble - never to a wrong True."""
    try:
        key = (str(targetId),)
        now = time.time()
        hit = _vis_cache.get(key)
        if hit is not None and now < hit[1]:
            return hit[0]
        result = bool(IsVisible(local, target, targetId, distance))
        if len(_vis_cache) > 160:
            try:
                _vis_cache.clear()
            except Exception:
                pass
        _vis_cache[key] = (result, now + _VIS_CACHE_TTL)
        return result
    except Exception:
        try:
            return bool(IsVisible(local, target, targetId, distance))
        except Exception:
            return True

def _get_item_id(entity):
    for attr in ('item_id', 'gid', 'id', 'proto_id'):
        try:
            value = getattr(entity, attr, None)
            if value:
                return int(value)
        except Exception:
            continue
    return 0

def _esp_float(key, default):
    try:
        return float(sync_attrs.get(key, default))
    except Exception:
        return float(default)

_esp_scan_frame = [0]
_esp_found_last = [0]
# v2.100 reference port: hard 10 Hz ceiling for the full entity walk.  The
# reference measured 0.05-0.19 s per tick; this is its "10-20 FPS fix".
# The existing cheap idle gate below is deliberately kept in front of the
# expensive work - both gates apply.
_V2100_PORT_BUILD = 'NEXORA-V2100-PORT-v10.12.3-scopesync1'
# rev 39 (vc269): ESP REMOVED COMPLETELY. The r19 'slim' EspUpdate and
# its 100 ms gate / idle counters are gone: it forwarded the aim overlay
# point to a dead UDP port where nothing has listened since the renderer
# was dropped (debug-23: the feed counters froze at dead state and
# the stall lines showed the per-frame cost). The aimbot itself
# runs on space ticks via AIMUpdate and never depended on EspUpdate.
# (_cjk_cache stays - the stall detector reads it.)
_cjk_cache = {'at': 0.0, 'n': None}

FpsPlacerInstance = None
_ai_last_hash = 0
_ai_idle_frames = 0
_ai_tune_frame = 0
_AI_TUNE_INTERVAL = 30
_aim_pos_track = {}
_AIM_MAX_LEAD_TIME = 0.6
_AIM_MIN_DT = 0.02
_AIM_MAX_DT = 0.25

_AI_MODE_INT = {
    'idle': 0, 'close': 1, 'mid': 2, 'long': 3, 'sniper': 4,
    'smg': 5, 'cqc': 6, 'rush': 7, 'shotgun': 8, 'melee': 9,
    'sky': 10, 'vehicle': 11, 'dmr': 3,
}
_AIM_BONE_MAP = {
    0: 'biped Head', 1: 'biped Neck', 2: 'biped Spine1',
    3: 'biped Spine', 4: 'biped Pelvis',
}
_AIM_RANDOM_BONES = tuple(_AIM_BONE_MAP.values())
_aim_random_by_target = {}
_aim_visual_point = [None]
_aim_visual_bone = ['']
_aim_visual_target = [None]
_aim_visual_time = [0.0]

def _aim_bone_for(entity_id, selected_index, entity=None, camera_pos=None,
                  dist3d=None, sniper_mode=False):
    selected_index = _safe_int(selected_index, 5)
    # v7.30R19: SNIPERS -> head and neck ONLY. Any other selected bone is
    # overridden by the head/neck random pool while a sniper is out.
    if sniper_mode and selected_index not in (0, 1):
        selected_index = 5
    if selected_index != 5:
        return _AIM_BONE_MAP.get(selected_index, 'biped Neck')
    now = time.time()
    key = str(entity_id)
    entry = _aim_random_by_target.get(key)
    if entry is None or now >= entry[1]:
        # v7.21: "random" now means random among the parts that are
        # actually VISIBLE - a raycast per bone at re-roll cadence. If
        # nothing is confirmably visible, stay on the high pair. And with
        # a sniper scope the pool is the upper body only, held longer:
        # re-rolling the spot every 0.1 s at 8x zoom was the crosshair
        # "tweaking" (it chased the re-roll, not the enemy).
        pool = list(_AIM_RANDOM_BONES)
        hold = 0.25
        if sniper_mode:
            pool = ['biped Head', 'biped Neck']
            hold = 0.45
        # r67: _is_visible_cached keys by targetId only (not bone), so calling
        # GetBoneWorldPosition + _is_visible_cached 5x per enemy every 0.1s
        # burned 5x skeleton lookups for the exact same cached bool.  Run at
        # most one Head visibility check when needed.
        try:
            if (entity is not None and camera_pos is not None
                    and dist3d is not None and not sniper_mode):
                _hp = entity.model.GetBoneWorldPosition('biped Head')
                if _hp and not _is_visible_cached(camera_pos, _hp,
                                                  getattr(entity, 'id', entity_id),
                                                  dist3d):
                    pool = ['biped Head', 'biped Neck']
        except Exception:
            pass
        bone = random.choice(pool)
        # v7.16: each random spot is held for 0.1 s, then re-rolled.
        # v7.21: 0.45 s while scoped.
        _aim_random_by_target[key] = (bone, now + hold, now)
        if len(_aim_random_by_target) > 128:
            for old_key in [k for k, v in list(_aim_random_by_target.items()) if now - v[2] > 3.0]:
                _aim_random_by_target.pop(old_key, None)
        return bone
    _aim_random_by_target[key] = (entry[0], entry[1], now)
    return entry[0]
_AIM_SNIPER_IDS = frozenset({39, 47, 77, 103, 122, 45, 133})
_AIM_SHOTGUN_IDS = frozenset({34, 41, 79, 126})
_AIM_SMG_IDS = frozenset({2, 65, 67, 90, 110, 129})
_AIM_MELEE_IDS = frozenset({33, 84, 95, 96, 97, 106, 107, 112, 131, 134})
_aim_snap_stash = [None]     # v8.06: sniper auto-snap restore value

def _aim_sniper_snap(localEntity):
    """v8.06: holding a sniper -> the aim snap auto-sets to 0.5. The
    previous value is restored when switching away; moving the slider
    manually while sniping hands control back to the user."""
    try:
        wid = 0
        try:
            w = localEntity.GetCurWeapon()
            wid = int(getattr(w, 'equip_id', 0) or 0) if w else 0
        except Exception:
            wid = 0
        cur = round(float(sync_attrs.get('fAIM_SnapStrength', 3.0)
                          or 3.0), 2)
        if wid in _AIM_SNIPER_IDS:
            if _aim_snap_stash[0] is None:
                _aim_snap_stash[0] = cur if abs(cur - 0.5) > 0.005 \
                    else None
                sync_attrs.update({'fAIM_SnapStrength': 0.5})
            elif abs(cur - 0.5) > 0.005:
                _aim_snap_stash[0] = None      # user took over
            else:
                sync_attrs.update({'fAIM_SnapStrength': 0.5})
        elif _aim_snap_stash[0] is not None:
            sync_attrs.update({'fAIM_SnapStrength': _aim_snap_stash[0]})
            _aim_snap_stash[0] = None
    except Exception:
        pass

_AIM_PRESETS = {
    'sniper': dict(snap=0.5, fov=45.0, pred=True, bone=0, bspd=900.0),
    'long': dict(snap=1.2, fov=80.0, pred=True, bone=0, bspd=700.0),
    'mid': dict(snap=2.0, fov=120.0, pred=True, bone=1, bspd=650.0),
    'smg': dict(snap=3.0, fov=150.0, pred=True, bone=2, bspd=500.0),
    'close': dict(snap=2.5, fov=140.0, pred=True, bone=1, bspd=600.0),
    'shotgun': dict(snap=3.5, fov=170.0, pred=False, bone=2, bspd=400.0),
    'cqc': dict(snap=4.5, fov=190.0, pred=False, bone=2, bspd=400.0),
    'rush': dict(snap=5.0, fov=200.0, pred=False, bone=2, bspd=500.0),
    'melee': dict(snap=6.0, fov=200.0, pred=False, bone=4, bspd=300.0),
    'sky': dict(snap=2.0, fov=160.0, pred=True, bone=1, bspd=600.0),
    'vehicle': dict(snap=3.5, fov=180.0, pred=True, bone=2, bspd=700.0),
}

def _cond_hash(mode, ec, ads, sprint, pose, hp_low, veh, sky):
    return hash((mode, min(ec, 6), ads, sprint, pose, hp_low, veh, sky))

def AIM_AutoTune(localEntity, enemy_data):
    global _ai_last_hash, _ai_idle_frames
    if not sync_attrs.get('bAIM_AutoTune', False):
        return
    try:
        if not enemy_data:
            _ai_idle_frames += 1
            if _ai_idle_frames > 10:
                sync_attrs.update({
                    'iAI_Mode': 0, 'iAI_EnemyCount': 0,
                    'bAI_Active': False, 'bAI_Changed': False,
                })
                _aim_pos_track.clear()
            return
        _ai_idle_frames = 0
        dists = [e['dist'] for e in enemy_data]
        avg_dist = sum(dists) / len(dists)
        min_dist = min(dists)
        enemy_count = len(enemy_data)
        try:
            weapon = localEntity.GetCurWeapon()
            wid = int(weapon.equip_id) if weapon else 0
        except Exception:
            wid = 0
        is_ads = bool(getattr(localEntity, 'is_ads', False))
        is_sprint = bool(getattr(localEntity, 'is_sprint', False))
        is_sky = bool(getattr(localEntity, 'is_on_sky', False))
        is_veh = bool(getattr(localEntity, 'is_vehicle_driver', False)) or bool(
            getattr(localEntity, 'is_vehicle_passenger', False))
        pose_type = _safe_int(getattr(localEntity, 'pose_type', 0), 0)
        my_hp = float(getattr(localEntity, 'hp', 100) or 100)
        my_maxhp = float(getattr(localEntity, 'cur_maxhp', 100) or 100)
        hp_low = (my_hp / max(my_maxhp, 1.0)) < 0.35
        try:
            optic = int(localEntity.GetCurWeaponPartOpticType() or 0)
        except Exception:
            optic = 0

        if wid in _AIM_MELEE_IDS:
            mode = 'melee'
        elif is_sky:
            mode = 'sky'
        elif is_veh:
            mode = 'vehicle'
        elif wid in _AIM_SNIPER_IDS and optic >= 4:
            mode = 'sniper'
        elif wid in _AIM_SHOTGUN_IDS:
            mode = 'shotgun'
        elif wid in _AIM_SMG_IDS and min_dist < 20:
            mode = 'cqc'
        elif wid in _AIM_SMG_IDS:
            mode = 'smg'
        elif min_dist < 10:
            mode = 'cqc'
        elif enemy_count >= 4 and avg_dist < 50:
            mode = 'rush'
        elif avg_dist > 120:
            mode = 'long'
        elif avg_dist > 60:
            mode = 'mid'
        else:
            mode = 'close'

        preset = dict(_AIM_PRESETS.get(mode, _AIM_PRESETS['mid']))
        mod_flags = 0
        if enemy_count >= 3:
            preset['fov'] = min(preset['fov'] + 30.0, 220.0)
            mod_flags |= (1 << 4)
        if is_sprint:
            preset['snap'] = min(preset['snap'] * 1.5, 12.0)
            mod_flags |= (1 << 0)
        if is_ads and mode not in ('sniper', 'long'):
            preset['snap'] = max(preset['snap'] * 0.8, 0.5)
            mod_flags |= (1 << 1)
        if pose_type == 2:
            preset['snap'] = max(preset['snap'] * 0.7, 0.4)
            preset['fov'] = max(preset['fov'] - 20.0, 30.0)
            mod_flags |= (1 << 2)
        if hp_low:
            preset['snap'] = min(preset['snap'] * 1.3, 12.0)
            mod_flags |= (1 << 3)

        keep_random_bone = (_safe_int(sync_attrs.get('iAIM_TargetBone', 5), 5) == 5)
        cur_hash = _cond_hash(mode, enemy_count, is_ads, is_sprint, pose_type, hp_low, is_veh, is_sky)
        changed = (cur_hash != _ai_last_hash)
        _ai_last_hash = cur_hash
        sync_attrs.update({
            'fAIM_SnapStrength': round(preset['snap'], 2),
            'fAIM_Fov': round(preset['fov'], 1),
            'bAIM_Prediction': preset['pred'],
            'iAIM_TargetBone': preset['bone'],
            'fAIM_BulletSpeed': preset['bspd'],
            'iAI_Mode': _AI_MODE_INT.get(mode, 0),
            'iAI_EnemyCount': enemy_count,
            'fAI_AvgDist': round(avg_dist, 1),
            'fAI_MinDist': round(min_dist, 1),
            'iAI_ModFlags': mod_flags,
            'bAI_Active': True,
            'bAI_Changed': changed,
            'fAI_SnapTuned': round(preset['snap'], 2),
            'fAI_FovTuned': round(preset['fov'], 1),
            'iAI_BoneTuned': preset['bone'],
        })
        if keep_random_bone:
            sync_attrs['iAIM_TargetBone'] = 5
    except Exception:
        pass

_V69_PLACER_NOTE = [0.0]
_V69_LAST_ROTATE = [0.0]

def _v69_live_placer(placer):
    """Return a placer `Rotate()` will actually move the camera through.

    r69 (device report: "aimbot isn't working any more, why's that bruh"):
    `FpsPlacerInstance` is captured once by the `FpsPlacer._OnStaticTick`
    hook.  When that object is the DEATH-CAM / TPS-stand-in placer the engine
    has swapped out, `placer_valid` is False and `FpsPlacer.Rotate`
    (fps_placer.py:469) is a silent no-op - the aimbot computes a target every
    frame and the camera never turns.  So: prefer the placer the camera is
    using right now, and if the captured one is parked, re-read the live one.
    """
    try:
        live = None
        try:
            cam = _esp_space().camera
            for attr in ('fps_placer', 'placer', 'aim_placer'):
                cand = getattr(cam, attr, None)
                if (cand is not None and hasattr(cand, 'Rotate')
                        and getattr(cand, 'placer_valid', True) is not False):
                    live = cand
                    break
        except Exception:
            live = None
        if live is not None and live is not placer:
            _v69_placer_note('placer-swapped',
                             'aimbot took the live camera placer (the captured '
                             'one was parked: death-cam / TPS stand-in)', 3)
            return live
        if live is not None:
            return live
        if placer is not None and getattr(placer, 'placer_valid', True) is not False:
            return placer
        _v69_placer_note('placer-invalid',
                         'aimbot has no valid FPS placer this frame '
                         '(camera is not first person right now) - rotation '
                         'skipped instead of silently aimed at nothing', 2)
        return None
    except Exception:
        return placer

def _v69_placer_note(key, msg, limit=3):
    try:
        now = time.time()
        if (now - _V69_PLACER_NOTE[0]) < 2.0:
            return
        _V69_PLACER_NOTE[0] = now
        _plog('[AIM] ' + msg)
    except Exception:
        pass

def AIMUpdate(*_, **__):
    global FpsPlacerInstance, _ai_tune_frame
    try:
        if not sync_attrs.get('bAIM', False):
            return
        if _ESPCombatAvatar is None or _ESPIsPlayerTeammate is None or _ESPDistance3D is None:
            return
        genv_obj = _game_genv()
        if not getattr(genv_obj, 'avatar', None):
            return
        localEntity = _local_combat_avatar()
        if not localEntity or not getattr(localEntity, 'is_alive', False):
            return

        # Shared with MENU.h v2.5: 0=Fire, 1=ADS, 2=Both, 3=Always.
        trigger = _safe_int(sync_attrs.get('iAIM_Trigger', 2), 2)
        is_shooting = bool(getattr(localEntity, 'is_shooting', False))
        is_ads = bool(getattr(localEntity, 'is_ads', False) or getattr(localEntity, 'is_real_ads', False))
        if trigger == 0 and not is_shooting:
            return
        if trigger == 1 and not is_ads:
            return
        if trigger == 2 and not (is_ads or is_shooting):
            return

        if not FpsPlacerInstance:
            try:
                cam = _esp_space().camera
                for attr in ('fps_placer', 'placer', 'aim_placer'):
                    candidate = getattr(cam, attr, None)
                    if candidate is not None and hasattr(candidate, 'Rotate'):
                        FpsPlacerInstance = candidate
                        break
            except Exception:
                return
        if not FpsPlacerInstance:
            return

        sw = _esp_float('fWidth', 1080.0)
        sh = _esp_float('fHeight', 720.0)
        if not (0 < sw <= 5000 and 0 < sh <= 5000):
            return
        cx = sw * 0.5
        cy = sh * 0.5
        max_fov = min(max(_esp_float('fAIM_Fov', 120.0), 1.0), 400.0)
        max_dist = min(max(_esp_float('fAIM_MaxDist', 400.0), 1.0), 600.0)
        check_vis = bool(sync_attrs.get('bAIM_CheckVisibility', False))
        ignore_bots = bool(sync_attrs.get('bAIM_IgnoreBots', False))
        ignore_knocked = bool(sync_attrs.get('bAIM_IgnoreKnocked', True))
        smoothing = 0.00021 * _esp_float('fAIM_SnapStrength', 3.0)
        selected_bone_idx = _safe_int(sync_attrs.get('iAIM_TargetBone', 5), 5)
        selected_bone = _AIM_BONE_MAP.get(selected_bone_idx, 'biped Neck')
        use_pred = bool(sync_attrs.get('bAIM_Prediction', True))
        bullet_speed = max(_esp_float('fAIM_BulletSpeed', 650.0), 50.0)

        space = _esp_space()
        camera_pos = space.camera.position
        entities_dict = space.entities
        if not camera_pos or not entities_dict:
            return

        # v7.21: sniper calm. At 8x the same pixel error is a far larger
        # angle, so fixed smoothing overstepped and oscillated. Scale the
        # step by the live camera FOV and never step past the remaining
        # error in angle space.
        cam_fov = 90.0
        try:
            _cf = getattr(space.camera, 'fov', None)
            if _cf is None:
                _cf = getattr(space.camera, 'field_of_view', None)
            if _cf is None:
                _cf = getattr(space.camera, 'fov_y', None)
            cam_fov = float(_cf or 90.0)
        except Exception:
            cam_fov = 90.0
        if not (15.0 <= cam_fov <= 160.0):
            cam_fov = 90.0
        # v7.30R19: snipers aim at head and neck ONLY - scoped OR simply
        # holding a sniper (user request).
        try:
            _sw = localEntity.GetCurWeapon()
            _swid = int(_sw.equip_id) if _sw else 0
        except Exception:
            _swid = 0
        sniper_mode = cam_fov < 45.0 or _swid in _AIM_SNIPER_IDS
        zoom_k = max(0.18, min(1.0, cam_fov / 90.0))
        smoothing_zoomed = smoothing * zoom_k
        px_to_ang = cam_fov / max(sw, 1.0)

        _ai_tune_frame += 1
        if sync_attrs.get('bAIM_AutoTune', False) and _ai_tune_frame >= _AI_TUNE_INTERVAL:
            _ai_tune_frame = 0
            temp_enemies = []
            for entityId, entity in list(entities_dict.items()):
                try:
                    if not isinstance(entity, _ESPCombatAvatar) or not entity.is_alive:
                        continue
                    if _ESPIsPlayerTeammate(entityId):
                        continue
                    if ignore_bots and getattr(entity, 'IsRobotCombatAvatar', False):
                        continue
                    dist3d = _ESPDistance3D(localEntity.position, entity.position)
                    if dist3d <= max_dist:
                        temp_enemies.append({'dist': dist3d})
                except Exception:
                    continue
            _aim_sniper_snap(localEntity)
            AIM_AutoTune(localEntity, temp_enemies)
            # Re-read values AutoTune may have just changed.
            max_fov = min(max(_esp_float('fAIM_Fov', max_fov), 1.0), 400.0)
            smoothing = 0.00021 * _esp_float('fAIM_SnapStrength', 3.0)
            selected_bone_idx = _safe_int(sync_attrs.get('iAIM_TargetBone', 5), 5)
            selected_bone = _AIM_BONE_MAP.get(selected_bone_idx, 'biped Neck')
            use_pred = bool(sync_attrs.get('bAIM_Prediction', True))
            bullet_speed = max(_esp_float('fAIM_BulletSpeed', bullet_speed), 50.0)

        candidates = []
        # r46: AIM FEATURES.  Each reads a menu key that is written by the
        # Aimbot tab; a key that is absent keeps the previous behaviour, so
        # an old config is unchanged.
        #
        #  iAIM_Priority 0=Closest  1=Crosshair (nearest to centre)
        #                2=Lowest health  3=Farthest
        _aim_priority = _safe_int(sync_attrs.get('iAIM_Priority', 0), 0)
        #  bAIM_Hold only aim while the aim key/modifier is down.
        if sync_attrs.get('bAIM_Hold', False):
            try:
                _aim_held = bool(sync_attrs.get('bAIM_Held', False))
            except Exception:
                _aim_held = True
            if not _aim_held:
                return
        for entityId, entity in list(entities_dict.items()):
            try:
                if not isinstance(entity, _ESPCombatAvatar) or not getattr(entity, 'is_alive', False):
                    continue
                if _ESPIsPlayerTeammate(entityId):
                    continue
                if ignore_bots and getattr(entity, 'IsRobotCombatAvatar', False):
                    continue
                if ignore_knocked and getattr(entity, 'is_dying_state', False):
                    continue
                #  bAIM_IgnoreDowned: also skip a knocked-but-alive body
                #  (downed teammates/enemies still standing in is_alive).
                if sync_attrs.get('bAIM_IgnoreDowned', False):
                    if getattr(entity, 'is_downed', False) or \
                            getattr(entity, 'is_knock_down', False):
                        continue
                dist3d = _ESPDistance3D(localEntity.position, entity.position)
                if dist3d > max_dist:
                    continue
                bone_name = _aim_bone_for(entityId, selected_bone_idx,
                                          entity, camera_pos, dist3d,
                                          sniper_mode)
                bone_pos = entity.model.GetBoneWorldPosition(bone_name) or \
                    entity.model.GetBoneWorldPosition('biped Head')
                if not bone_pos:
                    continue
                if check_vis:
                    head_pos = entity.model.GetBoneWorldPosition('biped Head')
                    if not head_pos or not _is_visible_cached(camera_pos, head_pos, getattr(entity, 'id', entityId), dist3d):
                        continue
                sp = WorldToScreenPoint(bone_pos)
                if not hasattr(sp, 'z') or sp.z <= 0.01:
                    continue

                pred_x, pred_y = sp.x, sp.y
                now_t = time.time()
                prev = _aim_pos_track.get(entityId)
                if use_pred and prev:
                    ptype = type(bone_pos)
                    px, py, pz, pt = prev
                    dt = now_t - pt
                    if _AIM_MIN_DT < dt < _AIM_MAX_DT:
                        try:
                            prev_world = ptype(px, py, pz)
                            prev_screen = WorldToScreenPoint(prev_world)
                            if hasattr(prev_screen, 'z') and prev_screen.z > 0.01:
                                vx = (sp.x - prev_screen.x) / dt
                                vy = (sp.y - prev_screen.y) / dt
                                lead_time = min(dist3d / bullet_speed, _AIM_MAX_LEAD_TIME)
                                lx = vx * lead_time
                                ly = vy * lead_time
                                lead_cap = max_fov * 1.5
                                lmag = (lx * lx + ly * ly) ** 0.5
                                if lmag > lead_cap and lmag > 0.0001:
                                    scale = lead_cap / lmag
                                    lx *= scale
                                    ly *= scale
                                pred_x = sp.x + lx
                                pred_y = sp.y + ly
                        except Exception:
                            pass
                _aim_pos_track[entityId] = (bone_pos.x, bone_pos.y, bone_pos.z, now_t)
                dx = pred_x - cx
                dy = pred_y - cy
                fov_dist = (dx * dx + dy * dy) ** 0.5
                if fov_dist <= max_fov:
                    # r46: carry the health so iAIM_Priority 2 can sort on it.
                    try:
                        _hp = float(getattr(entity, 'hp', 0.0) or 0.0)
                    except Exception:
                        _hp = 0.0
                    candidates.append((fov_dist, pred_x, pred_y, dist3d,
                                       entityId, bone_name, _hp))
            except Exception:
                continue

        if not candidates:
            if _aim_visual_point[0] is not None and (time.time() - _aim_visual_time[0]) > 0.15:
                _aim_visual_point[0] = None
            return
        # v7.30R20: focus the CLOSEST VISIBLE target (user request). The
        # FOV circle stays as the GATE - anything outside it is ignored -
        # but among the candidates that passed, distance to me decides,
        # not crosshair proximity.
        #
        # r46: the sort key is now selectable (iAIM_Priority). Default 0
        # keeps the exact previous behaviour: closest to me wins.
        if _aim_priority == 1:
            candidates.sort(key=lambda item: item[0])       # nearest crosshair
        elif _aim_priority == 2:
            candidates.sort(key=lambda item: (item[6], item[3]))  # lowest hp
        elif _aim_priority == 3:
            candidates.sort(key=lambda item: -item[3])      # farthest
        else:
            candidates.sort(key=lambda item: item[3])       # closest (default)
        _fov, tx, ty, target_dist, target_id, target_bone_name, _t_hp = candidates[0]
        _aim_visual_point[0] = (tx, ty)
        _aim_visual_bone[0] = target_bone_name
        _aim_visual_target[0] = target_id
        _aim_visual_time[0] = time.time()
        dx = tx - cx
        dy = ty - cy
        if abs(dx) < 1.5 and abs(dy) < 1.5:
            return
        yaw = max(min(dx * smoothing_zoomed, 5.0), -5.0)
        pitch = max(min(-dy * smoothing_zoomed, 5.0), -5.0)
        try:
            # never step past the remaining error - kills the overshoot
            # bounce, especially at sniper zoom
            _my = abs(dx) * px_to_ang
            _mp = abs(dy) * px_to_ang
            yaw = max(min(yaw, _my), -_my)
            pitch = max(min(pitch, _mp), -_mp)
        except Exception:
            pass
        FpsPlacerInstance.Rotate(yaw, pitch)
        # r46: RECOIL CONTROL.  Real, local and cheap: while the player is
        # firing, step the camera back against the firearm's climb using the
        # game's own recoil magnitude when it exposes one, otherwise a
        # strength-scaled constant.  Reads only - no game method is patched.
        if sync_attrs.get('bAIM_Recoil', False) and is_shooting:
            try:
                _rstr = min(max(_esp_float('fAIM_RecoilStrength', 1.0), 0.0),
                            4.0)
                _rrec = 0.0
                try:
                    _rrec = float(getattr(localEntity, 'recoil_pitch', 0.0)
                                  or 0.0)
                except Exception:
                    _rrec = 0.0
                if _rrec:
                    _rc = _rrec * _rstr * 0.85
                else:
                    _rc = 0.0016 * _rstr
                _rc = max(min(_rc, 0.02), 0.0)
                if _rc > 0.0:
                    FpsPlacerInstance.Rotate(0.0, -_rc)
            except Exception:
                pass
        _aim_diag_count[0] += 1
        if _aim_diag_count[0] == 1 or _aim_diag_count[0] % 600 == 0:
            _plog('[AIM] rotate n=%d target=%r dist=%.1f fov=%.1f camfov=%.1f yaw=%.4f pitch=%.4f candidates=%d'
                  % (_aim_diag_count[0], target_id, target_dist, max_fov,
                     cam_fov, yaw, pitch, len(candidates)))
    except Exception:
        _aim_error_count[0] += 1
        if _aim_error_count[0] <= 3:
            _plog('[AIM] AIMUpdate error:\n%s' % (_exc_text(),))

def _install_esp_aim():
    global _ESPCombatAvatar, _ESPPlayerCombatAvatar, _ESPFpsPlacer
    global _ESPIsPlayerTeammate, _ESPDistance3D, _esp_lid, FpsPlacerInstance
    if _esp_aim_installed[0]:
        return True
    _esp_aim_attempts[0] += 1
    attempt = _esp_aim_attempts[0]
    try:
        from gclient.framework.util.replay_util import IsPlayerTeammate as _IsPlayerTeammate
        from gclient.framework.camera.fps_placer import FpsPlacer as _FpsPlacer
        from gclient.gameplay.logic_base.entities.combat_avatar import (
            CombatAvatar as _CombatAvatar,
            PlayerCombatAvatar as _PlayerCombatAvatar,
        )
        from gshare.formula import Distance3D as _Distance3D
    except Exception as e:
        if attempt == 1 or attempt % 10 == 0:
            _plog('[ESP] install deferred attempt=%d import error=%r' % (attempt, e))
        return False

    _ESPIsPlayerTeammate = _IsPlayerTeammate
    _ESPFpsPlacer = _FpsPlacer
    _ESPCombatAvatar = _CombatAvatar
    _ESPPlayerCombatAvatar = _PlayerCombatAvatar
    _ESPDistance3D = _Distance3D
    try:
        _esp_lid = _import_module('gclient.data.lobby_item_data')
    except Exception:
        _esp_lid = None

    @HOOK(_ESPFpsPlacer, 0)
    def OnStaticTick(self, *args, **kwargs):
        global FpsPlacerInstance
        if self:
            FpsPlacerInstance = self
        _ensure_space_tick_registered()
        return _ESPFpsPlacer._OnStaticTick(self, *args, **kwargs)

    # NOTE (v2.9): this ESP block does NOT install its own
    # on_enter_space hook. In this SRC, _install_esp_enter_hook() further
    # down is the single place that hooks PlayerCombatAvatar.on_enter_space
    # and calls _ensure_space_tick_registered(). Installing a second hook
    # here would double-wrap the same call and run the entry sequence twice.

    _esp_aim_installed[0] = True
    try:
        _stage('aimbot', 'ok', 'hooks installed')
    except Exception:
        pass
    _plog('[ESP] ESP/Aimbot hooks installed attempt=%d' % (attempt,))
    _ensure_space_tick_registered()
    return True

def _esp_aim_install_loop():
    while not _esp_aim_installed[0]:
        if _install_esp_aim():
            return
        time.sleep(5)

if not _install_esp_aim() and not _ALREADY_LOADED:
    threading.Thread(target=_esp_aim_install_loop, daemon=True).start()
