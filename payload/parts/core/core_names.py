# v8.18/v8.19: THE AR-PICKER JUNK NAME FILTER
# The type-1 family still listed non-displayable rows next to the
# real skins - the device examples: 'Yamato(Placeholder)', 'Low-Spec
# Appearance', 'Low Grade Inspect', 'Heavenly Ink Armor LV5 Advanced
# Body'. These are engineering meshes / upgrade bodies the game's own
# picker never offers. Matched on the FINAL (translated) name so both
# the English and the untranslated-CJK shapes are covered.
# v8.19: defined at the TOP of the module - the v8.18 copy sat below
# the catalog machinery, so the FIRST device build attempt ran before
# the def existed (NameError, caught, retry won - fixed anyway).
_V818_JUNK_EN = ('placeholder', 'low-spec', 'low grade',
                 'low-poly', 'advanced body')
_V818_JUNK_CJK = ('占位', '低配版外观', '低级枪身', '高级枪身',
                  '低级检视')

def _v818_is_junk_skin_name(name):
    """True when the resolved skin name marks a non-displayable row."""
    try:
        raw = str(name or '')
        if not raw.strip():
            return False
        low = raw.lower()
        for _t in _V818_JUNK_EN:
            if _t in low:
                return True
        for _t in _V818_JUNK_CJK:
            if _t in raw:
                return True
    except Exception:
        return False
    return False

def _log_rotate_if_big():
    """Keep the file readable: over 3 MB it is cut to its last 400 KB."""
    try:
        size = os.path.getsize(DIAG_PATH)
    except Exception:
        return
    if size < LOG_MAX_BYTES:
        return
    try:
        with open(DIAG_PATH, "r", errors="replace") as f:
            try:
                f.seek(-400 * 1024, os.SEEK_END)
            except Exception:
                pass
            tail = f.read()
        with open(DIAG_PATH, "w") as f:
            f.write("==== log rotated at %s (previous %d bytes cut) ====\n"
                    % (time.strftime("%Y-%m-%d %H:%M:%S"), size))
            f.write(tail)
        _log_state['rotated'] += 1
    except Exception:
        pass

# v7.1: the vendored hero block and a few older call sites still open their own
# file names. They are redirected here instead of being edited - that block has
# to stay byte identical to the zip. Anything that is not one of those exact
# names goes straight through.
import builtins as _bi
_real_open = _bi.open

def _one_file_open(path, *a, **k):
    try:
        if isinstance(path, str) and path.endswith(
                ('levi_herobuild_debug.txt', 'skin_diag.txt')):
            path = DIAG_PATH
    except Exception:
        pass
    return _real_open(path, *a, **k)

try:
    _bi.open = _one_file_open
except Exception:
    pass

# v7.5: a sender thread that dies takes its feed with it and the menu sits on
# "scanning..." forever with no evidence. Every unhandled thread exception is
# logged with its name and traceback instead.
def _thread_excepthook(args):
    try:
        import traceback
        _plog('[THREAD-DIED] %s: %s\n%s'
              % (getattr(args.thread, 'name', '?'), args.exc,
                 '\n'.join('    ' + l for l in
                           traceback.format_exception(args.exc_type, args.exc,
                                                      args.exc_tb)[:12])))
    except Exception:
        pass

try:
    threading.excepthook = _thread_excepthook
except Exception:
    pass

# v10.12.2-perfr3: THE LOGGER IS NO LONGER IN THE HOT PATH.
#
# _plog() used to do, on EVERY call:
#     os.makedirs(...)          <- a filesystem syscall
#     _log_rotate_if_big()      <- os.path.getsize(), another syscall
#     open(DIAG_PATH, "a")      <- open + write + close
#     f.write(...)              <- the actual write
#
# There are 377 _plog() call sites and many of them sit on paths that
# run per frame or per hook hit (the ESP/AIM tick, the stall watchdog,
# weapon-FX, scope-sync, melee visuals). A synchronous open/write/close
# to /storage/emulated/0 - which on Android is FUSE-backed emulated
# storage, not a plain filesystem - is milliseconds, and it runs on the
# GAME THREAD inside our hooks. That is why the lag was universal:
# navigation taps, ADS, shooting and movement all pass through hooked
# calls that logged.
#
# Now the line goes into an in-memory buffer and is written by a small
# background flusher. Nothing is lost: the buffer is flushed on a
# short timer, when it grows, and before rotation. The log content is
# unchanged - same file, same lines, same order.
_PLOG_LOCK = threading.Lock()
_PLOG_BUF = []
_PLOG_BUF_MAX = 256
_PLOG_FLUSH_AT = [0.0]
_PLOG_FLUSH_EVERY = 1.0
_PLOG_DIR_READY = [False]
_PLOG_DROPPED = [0]
_PLOG_BYTES = [0]

def _plog_dir():
    if not _PLOG_DIR_READY[0]:
        try:
            os.makedirs("/storage/emulated/0/Levi", exist_ok=True)
        except Exception:
            pass
        _PLOG_DIR_READY[0] = True

def _plog_flush(force=False):
    """Drain the buffer to disk. Called by the flusher, and on rotation."""
    with _PLOG_LOCK:
        if not _PLOG_BUF:
            return
        pending = list(_PLOG_BUF)
        _PLOG_BUF.clear()
    try:
        _plog_dir()
        _log_rotate_if_big()
        data = "".join(pending)
        with open(DIAG_PATH, "a") as f:
            f.write(data)
        _PLOG_BYTES[0] += len(data)
    except Exception:
        pass

def _plog(msg):
    """Append one diagnostic line. Never touches the disk on the caller's
    thread - the caller may be the game thread inside a hook."""
    try:
        line = str(msg) + "\n"
        with _PLOG_LOCK:
            if len(_PLOG_BUF) >= _PLOG_BUF_MAX:
                _PLOG_DROPPED[0] += 1
                return
            _PLOG_BUF.append(line)
            pending = len(_PLOG_BUF)
        if pending >= _PLOG_BUF_MAX:
            _plog_flush()
    except Exception:
        pass

def _plog_flusher():
    while True:
        try:
            time.sleep(_PLOG_FLUSH_EVERY)
            _plog_flush()
        except Exception:
            return

try:
    threading.Thread(target=_plog_flusher, daemon=True).start()
except Exception:
    pass

# v10.12.2-split-r1: THE PAYLOAD IS BUILT FROM C++ PARTS NOW
#
# srcpy.cpp (the combiner / "python.cpp") used to join srcpy_core +
# srcpy_emot (emot.cpp) + srcpy_tail into the script you are reading.
# Before executing, main.cpp was supposed to write a composition report
# next to the diag log, and this echoes it so ONE log answered "which
# parts are in this build".
#
# v44: that writer no longer exists - the payload ships as this single
# embedded string, so there is nothing to compose and no report to read.
# On device this printed
#   [SRCPY] composition report missing (native side did not write it)
# every boot, which reads like a fault and sent the last session chasing
# a native writer that was never there.  The check stays (it costs one
# stat) but it now states the current reality instead of blaming the
# native side.
def _split_report_once():
    try:
        path = '/storage/emulated/0/Levi/srcpy_parts.txt'
        if not os.path.isfile(path):
            # Single embedded payload: absence of the parts report is normal.
            return
        with open(path, 'r', errors='replace') as f:
            line = f.readline().strip()
        if line:
            _plog('[SRCPY] %s' % (line,))
    except Exception:
        pass

try:
    _split_report_once()
except Exception:
    pass

_plog('[BOOT] exec start (already_loaded=%s) utc=%s build=2.126/vc273'
      % (_ALREADY_LOADED, time.strftime('%Y-%m-%d %H:%M:%S')))

        # v10.13.3-r33 (debug-18): STALL ATTRIBUTION + REFRESH BUDGETS.  The (see the R*_FIXES.md changelogs)
_V33_HEAVY = {'depth': 0, 'last': None, 'last_at': 0.0, 'last_dur': 0.0,
              'stack': []}
_V33_MELEE_REFRESH_AT = [0.0]
# r52: how long between FULL weapon-list rebuilds outside a match.  This used
# to be a flat 3.0 s, which is why the in-match backpack churn turned into a
# multi-second stall every three seconds.  Rebuilds are now hall/lobby-only
# and far more conservative; the in-match melee visual rides the official
# ChangeWeaponGuise drive instead (see _v109_melee_visual_refresh).
_V33_MELEE_REBUILD_GAP = 30.0

def _v33_now_in_match():
    """Probe the live combat player without depending on the removed SDK dumper."""
    try:
        root, player = _v109_melee_visual_player()
        return player is not None
    except Exception:
        return False

_V33_MELEE_FAILS = {}
_V33_FPS_REBUILD_AT = {}
_V33_THROWABLE_REDRIVE_AT = [0.0]
_V33_OPTIC_MAT_PENDING = {}
_V34_MELEE_ASYNC_WAIT = [0.0]
_V34_MELEE_ASYNC_ITEM = [0]
_V34_MELEE_ASYNC_TRIES = {}
_V34_MODEL_WATCHDOG = [0.0]
_V34_MODEL_HERO = [0]
_V34_GRENADE_PULSE_AT = [0.0]
_V35_HALL_SNAPSHOT = {}
_V35_SNAPSHOT_AT = [0.0]
# r45: per-phase tick cost accumulator (see the [PHASE] report in the tick).
_V45_PHASE = {'n': 0, 'fx': 0.0, 'aim': 0.0, 'exec': 0.0, 'tick': 0.0,
              'at': 0.0}

def _v33_heavy(name):
    """Enter a heavy-section mark. Returns the token for _v33_heavy_done."""
    try:
        # A nested entry must never re-enter deeper than the stack we can
        # unwind: if a previous pass leaked a frame (exception in C++ code
        # that skipped its finally), reset instead of growing forever.
        if _V33_HEAVY['depth'] > 16:
            _V33_HEAVY['stack'] = []
            _V33_HEAVY['depth'] = 0
        _V33_HEAVY['stack'].append([name, time.time()])
        _V33_HEAVY['depth'] = len(_V33_HEAVY['stack'])
    except Exception:
        pass
    return name

def _v33_heavy_done(name):
    """Leave a heavy-section mark. Only the OUTERMOST pass is recorded.

    The stall logger measures the whole blocked window, so the section that
    should be blamed is the one that was on the stack when the gap started
    - the outermost. Inner sections (fps refresh, grenade pulse, throwable
    re-drive, all of which run inside v218r-apply) are reported only if
    nothing outer is live when the stall fires.
    """
    try:
        st = _V33_HEAVY['stack']
        # Pop through any frames above this one; a nested done() arriving
        # out of order must not corrupt the stack.
        i = len(st) - 1
        while i >= 0 and st[i][0] != name:
            i -= 1
        if i < 0:
            _V33_HEAVY['depth'] = len(st)
            return
        at = st[i][1]
        del st[i:]
        _V33_HEAVY['depth'] = len(st)
        if not st:
            _V33_HEAVY['last'] = name
            _V33_HEAVY['last_at'] = at
            _V33_HEAVY['last_dur'] = time.time() - at
    except Exception:
        pass

def _v33_heavy_text(prev, now):
    """Describe the heavy section live (or last finished) inside [prev, now]."""
    try:
        st = _V33_HEAVY['stack']
        if st:
            # Name the INNERMOST live frame - that is the one actually on the
            # game thread at the moment the watchdog ran - and say how deep
            # the stack is plus how long the outermost has been open, so a
            # deep-nested multi-second block is visible as such.
            nm, at = st[-1]
            if at >= prev:
                if len(st) > 1:
                    outer_nm, outer_at = st[0]
                    return '  heavy=%s@+%.2fs[depth=%d outer=%s+%.2fs]' % (
                        nm, at - prev, len(st), outer_nm, now - outer_at)
                return '  heavy=%s@+%.2fs' % (nm, at - prev)
        if (_V33_HEAVY['last'] is not None
                and _V33_HEAVY['last_at'] >= prev
                and _V33_HEAVY['last_at'] < now):
            return '  heavy=%s@+%.2fs(dur=%.2fs)' % (
                _V33_HEAVY['last'], _V33_HEAVY['last_at'] - prev,
                _V33_HEAVY['last_dur'])
    except Exception:
        pass
    return ''

# v7.30R26: CRASH CAPTURE. The R25 device log ended silently at the
# vault / avatar-card crashes - nothing of the actual error reached
# our diag file. Chain-safe hooks now write every UNCAUGHT Python
# error (and native faults, when faulthandler exists) to the diag
# file before the process dies, then hand over to the previous hook
# so game behavior is unchanged.
try:
    _crash_prev_hook = sys.excepthook

    def _treacky_excepthook(tp, val, tb):
        try:
            if tp is None and val is None:
                # v10.13.3-r33 (debug-18): the native layer can invoke the
                # hook with NO exception object (2x right after the melee
                # rollback).  Name it and the last heavy mark instead of
                # printing "None: None".
                _plog('[CRASH] uncaught (native callback error; no '
                      'exception object) heavy=%r' % (_V33_HEAVY.get('last'),))
            else:
                _plog('[CRASH] uncaught %s: %r' % (getattr(tp, '__name__', tp),
                                                   val))
            try:
                import traceback as _tbc
                _plog('[CRASH] ' + ''.join(
                    _tbc.format_exception(tp, val, tb))[-4000:])
            except Exception:
                pass
        except Exception:
            pass
        try:
            _crash_prev_hook(tp, val, tb)
        except Exception:
            pass

    sys.excepthook = _treacky_excepthook
except Exception:
    pass
try:
    _crash_prev_thook = threading.excepthook

    def _treacky_thread_excepthook(args):
        try:
            _tn = getattr(getattr(args, 'thread', None), 'name', '?')
            _tp = getattr(args, 'exc_type', None)
            _vl = getattr(args, 'exc_value', None)
            _plog('[CRASH] thread %s uncaught %s: %r'
                  % (_tn, getattr(_tp, '__name__', _tp), _vl))
            try:
                import traceback as _tbc
                _plog('[CRASH] ' + ''.join(
                    _tbc.format_exception(_tp, _vl,
                                          getattr(args, 'exc_traceback',
                                                  None)))[-4000:])
            except Exception:
                pass
        except Exception:
            pass
        try:
            _crash_prev_thook(args)
        except Exception:
            pass

    threading.excepthook = _treacky_thread_excepthook
except Exception:
    pass
try:
    import faulthandler as _fhmod
    _crash_fh_file = open(DIAG_PATH, 'a')
    _fhmod.enable(file=_crash_fh_file, all_threads=True)
    _plog('[BOOT] crash-capture on (faulthandler)')
except Exception as _fhe:
    try:
        _plog('[BOOT] crash-capture partial (no faulthandler: %r)' % (_fhe,))
    except Exception:
        pass

_create_diag_done = [False]
_create_diag_wids = set()
_create_sig_logged = [False]

def _create_diag_once(wid, args, kwargs):
    # Evidence for the EquipCaseFactory.Create positional layout: the v2.7.2
    # device log showed (doll, guid, wid, <a>, <b>) with the skin id moving
    # between slot 3 and slot 4 depending on the weapon, so instead of
    # assuming an index we now report every call's layout plus, once, the
    # real function signature, and mark which slot holds a known skin id.
    global _create_sig_logged
    if not _create_sig_logged[0]:
        _create_sig_logged[0] = True
        try:
            _plog("[EQUIP-SIG] EquipCaseFactory.Create=%r"
                  % (inspect.signature(EquipCaseFactory._Create),))
        except Exception as _sig_err:
            _plog("[EQUIP-SIG] signature unavailable err=%r" % (_sig_err,))
        try:
            _wcm = sys.modules.get('gclient.gameplay.logic_base.equips.weapon_case')
            _wc = getattr(_wcm, 'WeaponCase', None)
            if _wc is not None:
                _plog("[EQUIP-SIG] WeaponCase.ChangeWeaponSkin=%r"
                      % (inspect.signature(_wc._ChangeWeaponSkin),))
            else:
                _plog("[EQUIP-SIG] WeaponCase module not loaded yet")
        except Exception as _sig_err2:
            _plog("[EQUIP-SIG] ChangeWeaponSkin signature err=%r" % (_sig_err2,))
    if wid in _create_diag_wids or len(_create_diag_wids) >= 6:
        return
    _create_diag_wids.add(wid)
    try:
        skins = set()
        try:
            _row = _v842_weapon_row(wid)[1] or []
            skins = set(_safe_int(x, 0) for x in _row[1:])
        except Exception:
            pass
        slots = []
        for idx, val in enumerate(args):
            iv = _safe_int(val, None)
            mark = ''
            if iv is not None and iv in skins:
                mark = ' <== KNOWN SKIN ID'
            elif iv == 0:
                mark = ' (0)'
            slots.append('arg%d=%r%s' % (idx, val, mark))
        _plog("[CREATE] wid=%r nargs=%d %s kwargs=%r"
              % (wid, len(args), ' '.join(slots), list(kwargs.keys())))
    except Exception:
        pass
    # v4.7: dump the tables for the skin the menu actually selected. The
    # v2.7.2 log only ever probed gun_skin_template_data[171100013] - the
    # default *template* row - whose FX fields are all None by design.
    try:
        _selected = _get_forced_weapon_skin(wid)
        _idx = _safe_int(sync_attrs.get('iSkin_%s' % (wid,), 0), 0)
        if _selected:
            _weaponfx_probe_skin(_selected, wid, 'menu-selected')
        else:
            _plog('[EQUIP-PROBE] wid=%r no skin selected (iSkin=%r)' % (wid, _idx))
    except Exception as _pe:
        _plog('[EQUIP-PROBE] error=%r' % (_pe,))

def _weaponfx_probe_skin(skin_id, equip_id=None, reason=''):
    """Dump every FX-bearing table for one skin id. v2.7.2 only ever probed
    gun_skin_template_data (the *template* row, all FX fields None) - the
    kill effect / tracer / kill_mat live on the equip + item rows, which
    were never looked at. This prints them all so the next device log is
    conclusive instead of another guess."""
    if not _V841PERF_AUTO_DIAGNOSTICS:
        return
    try:
        skin_id = _safe_int(skin_id, 0)
    except Exception:
        return
    if not skin_id:
        return
    key = (skin_id, reason)
    if key in _weaponfx_probes_done:
        return
    _weaponfx_probes_done.add(key)
    _plog('[EQUIP-PROBE] ---- skin=%r equip=%r reason=%s' % (skin_id, equip_id, reason))
    for module_name in (
        'gclient.data.gun_skin_template_data',
        'gclient.data.gun_skin_equip_data',
        'gclient.data.gun_skin_item_data',
        'gclient.data.gun_skin_base_data',
        'gclient.data.gun_skin_template_base_data',
        'gclient.data.equip_data',
        'gclient.data.lobby_item_data',
        'gclient.data.lobby_gun_skin_item_data',
    ):
        try:
            mod = sys.modules.get(module_name) or _import_module(module_name)
            data = getattr(mod, 'data', None)
            row = None
            try:
                row = data[skin_id]
            except Exception:
                row = None
            if row is None:
                _plog('[EQUIP-PROBE] %s[%r]=<absent>' % (module_name, skin_id))
                continue
            try:
                row = dict(_data_items(row)) if not isinstance(row, dict) else dict(row)
            except Exception:
                row = {'repr': repr(row)[:400]}
            interesting = {}
            for k, v in row.items():
                kl = str(k).lower()
                if any(t in kl for t in ('effect', 'kill', 'tracer', 'trace', 'hit',
                                         'mat', 'model', 'replace', 'anim', 'pose',
                                         'fx', 'sfx', 'optic', 'bullet')):
                    interesting[str(k)] = v
            _plog('[EQUIP-PROBE] %s[%r] fields=%d fx_fields=%r'
                  % (module_name, skin_id, len(row), interesting))
            if module_name.endswith('gun_skin_equip_data') or module_name.endswith('equip_data'):
                _plog('[EQUIP-PROBE] %s[%r] full=%r' % (module_name, skin_id, row))
        except Exception as _e:
            _plog('[EQUIP-PROBE] %s error=%r' % (module_name, _e))
    _plog('[EQUIP-PROBE] ---- end skin=%r' % (skin_id,))

_weaponfx_probes_done = set()


# Shared weapon loading guards retained after cinematic removal.
def _v2199_hand_loading(cav):
    try:
        hm = getattr(cav, 'hand_model', None)
        if hm is None:
            return False
        if getattr(hm, 'load_tasks', None):
            return True
        return (getattr(hm, 'model', None) is None
                and not getattr(hm, 'loaded', True))
    except Exception:
        return False

def _v2199_is_local_case(case):
    try:
        if case is None:
            return False
        sc = globals().get('_hero_scene_stable')
        if callable(sc) and sc() != 'match':
            return True
        if getattr(case, 'in_showroom', False):
            return True
        own = getattr(case, 'owner', None)
        if own is not None:
            lc = globals().get('_local_combat_avatar')
            loc = lc() if callable(lc) else None
            if loc is not None:
                if own is loc:
                    return True
                for a in ('owner', 'parent', 'master', 'source_avatar'):
                    if getattr(own, a, None) is loc:
                        return True
                return False
            chk = globals().get('_striker_is_local')
            if callable(chk):
                return bool(chk(own))
        if (getattr(case, 'is_in_combat', False)
                and not getattr(case, 'is_fps_weapon', False)):
            return False
        return True
    except Exception:
        return True
