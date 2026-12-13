# WEAPON FX  -  tracer / muzzle / kill broadcast  (v5.0)
# v4.9 shipped this behind three checkboxes and it never ran:
#   * every call raised UnboundLocalError on _fx_pools (a missing
#     `global`, so the name was local to the function and read before
#     assignment) - 8,720 of them, 0 skins seeded
#   * so even with the toggles on, nothing was ever patched
#
# v5.0 does what the kill-animation fix does:
#   * NO toggles. It rides with bSkinHack, exactly like
#     _ensure_kill_effect_data, and always runs when a skin is forced.
#   * the skin's OWN row is the primary source. The v4.9 device probe
#     proved gun_skin_template_data[331199011] already carries real FX:
#       fps_tracer_bullet_id 1330117 / tps_tracer_bullet_id 1330115 /
#       fps_adstracer_bullet_id 1330118 / fps_simple_* 1330119,13301110 /
#       skin_hit_object_effect_id {..}, skin_optic_id 233011
#     The gap was never missing data - it was that those values were
#     never copied onto the weapon case the runtime reads during a shot.
#   * donors (harvested from the game's own rows) only fill fields the
#     skin genuinely lacks. Real field names/values from the v4.9 log:
#       tracer   : fps_tracer_bullet_id 110117 (20 rows), tps_* 110115,
#                  extra_ballistic_tracer_bullet_id 1101129, fps_ads* 110118
#       broadcast: kill_tip_icon_replace 5100101105 (40 rows),
#                  kill_avatar_effect 14300947, kill_tip_icon_2_replace
#   * muzzle: the skin tables carry NO muzzle flash *effect id* - only
#     skin_fire_sfx_id_replace / skin_fire_ads_sfx_id_replace (sound) and
#     the model replace ids. Those are mirrored under their own names
#     (a sound id into a sound field - never an id into the wrong field),
#     and the muzzle flash itself comes from the model replace the game
#     already applies. The log says so instead of pretending otherwise.
#
# Audio fields ending in a bare 'sfx_id' are excluded from donor pooling:
# those are the template's own sounds, not skin FX. '*_replace' skin-level
# replacements are kept because that is what a gun skin actually changes.

# r45: this feed used to share 50004 with the _stage() telemetry feed, and
# the menu's LeviStages receiver binds 50004.  Nothing on the C++ side ever
# read the FX feed (the ESP renderer it belonged to was dropped in rev 39),
# so its per-frame sendto() was pure garbage into the stage receiver's
# 512-byte socket buffer - the handful of stage datagrams sent at boot were
# overwritten before the rx thread ever recvfrom()'d them.  The Info tab sat
# on "(waiting for payload stages...)" for the whole session with ZERO
# [STAGE] rows in levi_debug.txt.  Give the dead feed its own port so it can
# never starve the live one.
UDP_FX_PORT = 50006

FX_KIND_TOKENS = {
    'tracer':    (('tracer',), ('trail',)),
    'muzzle':    (('muzzle',), ('fire', 'effect'), ('fire', 'fx'), ('gunfire',),
                  ('fire', 'sfx', 'replace'), ('muzzle', 'sfx')),
    'broadcast': (('broadcast',), ('racer',), ('kill_tip',), ('kill', 'effect'),
                  ('kill', 'avatar'), ('kill', 'icon')),
}

FX_SOURCE_MODULES = (
    'gclient.data.gun_skin_template_data',
    'gclient.data.gun_skin_equip_data',
    'gclient.data.gun_skin_item_data',
    'gclient.data.gun_skin_base_data',
)

# fields mirrored from the skin's own row onto the case even when the
# substring tables above would not classify them
FX_ALWAYS_MIRROR = (
    'fps_tracer_bullet_id', 'fps_adstracer_bullet_id',
    'fps_simple_tracer_bullet_id', 'fps_simple_adstracer_bullet_id',
    'tps_tracer_bullet_id', 'tps_simple_tracer_bullet_id',
    'extra_ballistic_tracer_bullet_id',
    'skin_hit_object_effect_id', 'skin_optic_id',
    'model_id1_replace_id', 'optic_b_model_replace_id',
    'optic_f_off_model_replace_id', 'optic_b_off_model_replace_id',
    'skin_upper_rail_model_id', 'gun_skin_part_model_list',
    'skin_fire_sfx_id_replace', 'skin_fire_ads_sfx_id_replace',
    'kill_tip_icon_replace', 'kill_avatar_effect',
    'gun_skin_permanent_show_sfx', 'gun_skin_permanent_sfx',
)

_fx_pools = {}          # kind -> {field -> {value: count}}
_fx_scanned = [False]
_fx_logged = [False]
_fx_applied = set()
_fx_stats_pushed = [False]

def _fx_value_ok(value):
    if value is None or isinstance(value, bool):
        return False
    if isinstance(value, (int, float)):
        return value > 0
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, tuple, dict, set)):
        return len(value) > 0
    return False

def _fx_classify(field):
    low = str(field).lower()
    # a bare template sound id is audio, not an effect
    if low.endswith('sfx_id') and not low.endswith('_replace'):
        return None
    for kind, rules in FX_KIND_TOKENS.items():
        for tokens in rules:
            if not all(t in low for t in tokens):
                continue
            if kind == 'muzzle' and len(tokens) == 1 and tokens[0] == 'fire':
                continue
            return kind
    return None

def _fx_build_pools(force=False):
    """Scan the game's skin tables once and pool every FX-ish value."""
    global _fx_pools                      # <- the v4.9 bug: without this,
    if _fx_scanned[0] and not force:      #    _fx_pools was local and every
        return bool(_fx_pools)            #    call raised UnboundLocalError
    pools = {}
    rows_seen = 0
    found_values = 0
    for module_name in FX_SOURCE_MODULES:
        try:
            mod = sys.modules.get(module_name) or _import_module(module_name)
        except Exception:
            continue
        data = getattr(mod, 'data', None)
        if data is None:
            continue
        try:
            for _rid, row in _data_items(data):
                rows_seen += 1
                if row is None:
                    continue
                for field, value in _data_items(row):
                    if not _fx_value_ok(value):
                        continue
                    kind = _fx_classify(field)
                    if kind is None:
                        continue
                    bucket = pools.setdefault(kind, {}).setdefault(str(field), {})
                    try:
                        bucket[value] = bucket.get(value, 0) + 1
                    except TypeError:          # unhashable (dict/list) values
                        continue
                    found_values += 1
        except Exception:
            continue
    _fx_pools = pools
    _fx_scanned[0] = True
    if not _fx_logged[0] and pools:
        _fx_logged[0] = True
        counts = ','.join('%s=%d' % (k, len(pools.get(k) or {}))
                          for k in ('tracer', 'muzzle', 'broadcast'))
        _plog('[FX] donor scan rows=%d values=%d fields=[%s]'
              % (rows_seen, found_values, counts))
        for kind in ('tracer', 'muzzle', 'broadcast'):
            for field, values in sorted((pools.get(kind) or {}).items()):
                try:
                    best = max(values.items(), key=lambda kv: kv[1])
                except Exception:
                    continue
                _plog('[FX] donor kind=%s field=%s best=%r rows=%d'
                      % (kind, field, best[0], best[1]))
        if not (pools.get('muzzle') or {}):
            _plog('[FX] note: the skin tables carry no muzzle flash effect id; '
                  'muzzle comes from the model replace fields')
    return bool(_fx_pools)

def _fx_donor_values():
    """field -> most common real value across the whole table."""
    out = {}
    for kind, fields in (_fx_pools or {}).items():
        for field, values in fields.items():
            try:
                out[field] = max(values.items(), key=lambda kv: kv[1])[0]
            except Exception:
                continue
    return out

def _fx_row(module_name, skin_id):
    try:
        mod = sys.modules.get(module_name) or _import_module(module_name)
    except Exception:
        return None
    data = getattr(mod, 'data', None)
    if data is None:
        return None
    try:
        return _data_get(data, skin_id, None)
    except Exception:
        return None

def _fx_seed_row(skin_id):
    """Step 1 - runs BEFORE the game reads the data. Fills only fields the
    skin genuinely lacks, and creates the row when a forced skin has none
    (same create-if-missing rule as _ensure_kill_effect_data)."""
    if not skin_id:
        return []
    try:
        _fx_build_pools()
    except Exception as e:
        _plog('[FX] pool error=%r' % (e,))
        return []
    donors = _fx_donor_values()
    filled = []
    row = None
    for module_name in FX_SOURCE_MODULES:
        row = _fx_row(module_name, skin_id)
        if row is not None:
            break
    if row is None and donors:
        try:
            mod = sys.modules.get('gclient.data.gun_skin_template_data') \
                  or _import_module('gclient.data.gun_skin_template_data')
            data = getattr(mod, 'data', None)
            if data is not None and hasattr(data, '__setitem__'):
                seed = {'id': skin_id}
                seed.update(donors)
                data[skin_id] = seed
                row = _data_get(data, skin_id, None)
                filled.append('created')
        except Exception:
            row = None
    if row is None:
        return filled
    for field, value in donors.items():
        try:
            if _proto_get(row, field, None) in (None, 0):
                _mapping_set(row, field, value)
                filled.append(field)
        except Exception:
            continue
    try:
        # v7.21: one-shot full key dump per skin - this is how we find the
        # tier/level fields that decide whether a skin renders its MAX
        # effects (the case already gets upgrade_level=10).
        if skin_id not in _fx_row_keys_done:
            _fx_row_keys_done.add(skin_id)
            _keys = [str(_k) for _k, _v in _data_items(row)[:64]]
            _lvls = [(str(_k), _v) for _k, _v in _data_items(row)[:64]
                     if any(_t in str(_k).lower()
                            for _t in ('level', 'tier', 'star', 'stage'))]
            _plog('[FXROW] skin=%s keys=%r levels=%r' % (skin_id, _keys, _lvls))
    except Exception:
        pass
    if filled:
        # v7.20: fast modes rebuild weapon cases nonstop (ArmsRace upgrades
        # every kill) - the v7.19 device log printed this line 157 times in
        # one match. The fill itself stays; the noise does not.
        try:
            _fx_seed_logged[skin_id] = _fx_seed_logged.get(skin_id, 0) + 1
            _n = _fx_seed_logged[skin_id]
            if _n <= 2 or _n % 50 == 0:
                _plog('[FX] seed skin=%s filled=%d fields=%r'
                      % (skin_id, len(filled), filled[:12]))
        except Exception:
            pass
    return filled

def _fx_mirror_case(case, skin_id):
    """Step 2 - runs AFTER the case exists. This is the actual gap: the
    skin row already holds real tracer / hit / model ids, they were simply
    never copied onto the weapon case the runtime reads during a shot."""
    if case is None or not skin_id:
        return []
    row = None
    for module_name in FX_SOURCE_MODULES:
        row = _fx_row(module_name, skin_id)
        if row is not None:
            break
    if row is None:
        return []
    names = list(FX_ALWAYS_MIRROR)
    try:
        for field, value in _data_items(row):
            if not _fx_value_ok(value):
                continue
            if field in names:
                continue
            if _fx_classify(field) is not None:
                names.append(str(field))
    except Exception:
        pass
    mirrored = []
    for field in names:
        try:
            value = _proto_get(row, field, None)
            if not _fx_value_ok(value):
                continue
            _set_case_attr(case, field, value)
            mirrored.append(field)
        except Exception:
            continue
    # the same unconditional flags the kill fix sets
    try:
        _set_case_attr(case, 'show_guise_bullet_trace', True)
        _set_case_attr(case, 'show_guise_hit_effect', True)
        _set_case_attr(case, 'show_hit_effect', True)
    except Exception:
        pass
    key = (skin_id, len(mirrored))
    if key not in _fx_applied:
        _fx_applied.add(key)
        _plog('[FX] mirror skin=%s fields=%d %r'
              % (skin_id, len(mirrored), mirrored[:14]))
    return mirrored

_FX_HEALTH_FIELDS = (
    'fps_tracer_bullet_id', 'tps_tracer_bullet_id',
    'fps_adstracer_bullet_id', 'skin_hit_object_effect_id',
    'kill_tip_icon_replace',
)
_fx_health = [None]
_fx_last_force = [0.0]
_fx_drift_reported = set()
# r48: identities of cases we actually seeded FX onto.  _fx_state_is_healthy
# uses this to tell "the game rebuilt the case" (normal, handled by
# _fx_mirror_case on creation) apart from "we never applied anything yet"
# (the one case where re-applying is correct).
_fx_seeded_cases = set()

def _fx_case_state(case, skin_id):
    """Cheap snapshot of the fields the runtime reads. Used to catch the
    game wiping our values, which is the 'works / stops / works' flicker."""
    if case is None or not skin_id:
        return None
    parts = []
    for field in _FX_HEALTH_FIELDS:
        try:
            parts.append(_safe_int(getattr(case, field, None), 0) or str(getattr(case, field, '') or ''))
        except Exception:
            parts.append('')
    return (id(case), skin_id, tuple(parts))

def _fx_state_is_healthy(skin_id):
    """True when the current case still carries the values we set.

    Conservative on purpose: if we cannot observe the avatar or the case,
    it reports healthy, so the pump never re-applies in a loop. Only a
    case we actually seeded and can still see may report drift.
    """
    state = _fx_health[0]
    if state is None:
        return True                      # nothing observed yet
    if state[1] != skin_id:
        return False                     # different skin -> must (re)apply
    try:
        ca = _local_combat_avatar()
    except Exception:
        ca = None
    if ca is None:
        return True
    try:
        cases = _current_weapon_cases(ca)
    except Exception:
        cases = []
    if not cases:
        # r48: an EMPTY case list is not drift.  In combat GetCurWeapon /
        # GetWeaponCase transiently return nothing (weapon swap, respawn,
        # dying frame), and treating that as drift forced the entire
        # 11-method apply chain to re-run WHILE THE PLAYER WAS SHOOTING.
        # That is the per-shot lag: '[WEAPONFX] apply ms=8-43' bursts the
        # moment you fire.  Nothing observed == nothing to be unhealthy
        # about; the next real case gets checked normally.
        return True
    seen = False
    for case in cases:
        current = _fx_case_state(case, skin_id)
        if current is None:
            continue
        if current[0] == state[0]:        # this is the case we seeded
            seen = True
            if current[2] != state[2]:
                if skin_id not in _fx_drift_reported:
                    _fx_drift_reported.add(skin_id)
                    _plog('[FX] drift skin=%s -> re-applying (game wiped the '
                          'fields we set)' % (skin_id,))
                return False
    if not seen:
        # r48: the seeded case is gone because the game REBUILT it, which is
        # normal on every weapon raise.  A rebuild is handled by
        # _fx_mirror_case on creation - the pump does not need to re-run the
        # whole chain for it.  Only report drift while we have never seeded
        # a case for this skin at all.
        if not _fx_seeded_cases:
            if skin_id not in _fx_drift_reported:
                _fx_drift_reported.add(skin_id)
                _plog('[FX] drift skin=%s -> no seeded case observed yet, '
                      're-applying once' % (skin_id,))
            return False
        return True
    return True

def _fx_remember_state(case, skin_id):
    try:
        state = _fx_case_state(case, skin_id)
        _fx_health[0] = state
        # r48: record that this case identity has been seeded, so
        # _fx_state_is_healthy can tell a normal game rebuild apart from
        # "nothing applied yet".
        try:
            if state is not None and state[0] is not None:
                _fx_seeded_cases.add((str(state[0]), skin_id))
                if len(_fx_seeded_cases) > 64:
                    _fx_seeded_cases.clear()
                    _fx_seeded_cases.add((str(state[0]), skin_id))
        except Exception:
            pass
    except Exception:
        pass

def _fx_case_is_seeded(case, skin_id):
    try:
        state = _fx_case_state(case, skin_id)
        if state is None or state[0] is None:
            return False
        return (str(state[0]), skin_id) in _fx_seeded_cases
    except Exception:
        return False

def _fx_send_stats():
    try:
        _fx_build_pools()
        lines = ['BEGIN\n']
        for kind in ('tracer', 'muzzle', 'broadcast'):
            fields = _fx_pools.get(kind) or {}
            parts = []
            for field in sorted(fields):
                try:
                    best = max(fields[field].items(), key=lambda kv: kv[1])
                    parts.append('%s=%r' % (field, best[0]))
                except Exception:
                    continue
            lines.append('F|%s|%d|%s\n' % (kind, len(fields), ';'.join(parts[:6])))
        lines.append('END\n')
        _write_udp_chunked(_write_udp_fx, ''.join(lines))
    except Exception as e:
        _plog('[FX] stats error=%r' % (e,))

_fx_sock = None

def _write_udp_fx(data):
    global _fx_sock
    try:
        if _fx_sock is None:
            _fx_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            _fx_sock.setblocking(False)
        if isinstance(data, str):
            data = data.encode('utf-8')
        _fx_sock.sendto(data, ("127.0.0.1", UDP_FX_PORT))
    except Exception:
        _fx_sock = None
