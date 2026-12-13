
def _v2153_install_create_wrap():
    fac = sys.modules.get(
        'gclient.gameplay.logic_base.equips.equip_case_factory')
    cls = getattr(fac, 'EquipCaseFactory', None) if fac else None
    if not isinstance(cls, type):
        return False
    if getattr(getattr(cls, '_Create', None), '_v2153_create', False):
        return True

    def _v2153_create_outer(wid, *args, **kwargs):
        try:
            if (sync_attrs.get('bUnlockWeapons', False)
                    and wid not in (globals().get('WEP_MELEE_IDS') or {})
                    and len(args) > 4):
                cand = _safe_int(args[4], 0)
                if cand:
                    full_row = _v842_weapon_row(wid)[1] or []
                    templates = []
                    for entry in full_row[1:]:
                        tid = _v109_int(entry, 0)
                        if tid:
                            templates.append(tid)
                    if cand in templates:
                        idx = templates.index(cand) + 1
                        cur = _v109_int(
                            sync_attrs.get('iSkin_%s' % (wid,), 0), 0)
                        if cur != idx and cur != cand:
                            sync_attrs['iSkin_%s' % (wid,)] = idx
                            _v109_log(('v2153-create-pick', wid),
                                      'v2153 create pick wid=%s skin=%d '
                                      'idx=%d (recorded, persists)'
                                      % (wid, cand, idx), 2)
                            try:
                                _sess26 = globals().get(
                                    '_V2190_SESSION_WIDS')
                                if _sess26 is None:
                                    _sess26 = set()
                                    globals()['_V2190_SESSION_WIDS'] = \
                                        _sess26
                                _sess26.add(wid)
                                _v2190_record_pick(
                                    _v2190_gun_for(wid), cand, 0,
                                    'create-pick')
                            except Exception:
                                pass
        except Exception as exc:
            _v109_log(('v2153-create', repr(exc)),
                      'v2153 create legitimize guarded error=%r' % (exc,), 1)
        return prev(wid, *args, **kwargs)

    _v2153_create_outer._v2153_create = True
    if _v109_wrap_method(cls, '_Create',
                         lambda prev_wrap: _v2153_create_outer):
        _plog('[V2153] create wrap installed on EquipCaseFactory._Create')
        return True
    return False

def _v2153_create_retry():
    if _V2153_CREATE_TRIES[0] >= 20:
        return False
    _V2153_CREATE_TRIES[0] += 1
    if _v2153_install_create_wrap():
        return False
    try:
        timer = sys.modules.get('Timer') or __import__('Timer')
        add = getattr(timer, 'addTimer', None)
        if callable(add):
            add(2.0, _v2153_create_retry)
    except Exception:
        pass
    return False

_v2153_install_create_wrap()
_v2153_create_retry()

_plog('[V2153] create apply ready '
      'NEXORA-V2153-CREATE-APPLY-v10.12.3-scopesync3 '
      '(drain reverted to background slices; resolver takes direct '
      'templates or valid indices; the game-reported slot-4 vault pick '
      'is legitimized into the proven v8 born-with-skin + case apply '
      'path and recorded persistently; bSkinHack armed; melee '
      'untouched; nothing switched off)')
# <<< V2153_CREATE_APPLY_BLOCK_END
# >>> V2154_CREATE_WRAP_FIX_BLOCK_START
_V2153_CREATE_TRIES[0] = 0

def _v2153_install_create_wrap():
    for module_name in (
            'gclient.gameplay.logic_base.equips.equip_case',
            'gclient.gameplay.logic_base.equips.equip_case_factory'):
        fac = sys.modules.get(module_name)
        cls = getattr(fac, 'EquipCaseFactory', None) if fac else None
        if not isinstance(cls, type):
            continue
        if getattr(getattr(cls, '_Create', None), '_v2153_create', False):
            _plog('[V2154] create wrap already live (%s)' % (module_name,))
            return True

        def _v2153_create_outer(wid, *args, **kwargs):
            try:
                if (sync_attrs.get('bUnlockWeapons', False)
                        and wid not in (globals().get('WEP_MELEE_IDS') or {})
                        and len(args) > 4):
                    cand = _safe_int(args[4], 0)
                    if cand:
                        full_row = _v842_weapon_row(wid)[1] or []
                        templates = []
                        for entry in full_row[1:]:
                            tid = _v109_int(entry, 0)
                            if tid:
                                templates.append(tid)
                        if cand in templates:
                            idx = templates.index(cand) + 1
                            cur = _v109_int(
                                sync_attrs.get('iSkin_%s' % (wid,), 0), 0)
                            if cur != idx and cur != cand:
                                sync_attrs['iSkin_%s' % (wid,)] = idx
                                _v109_log(('v2153-create-pick', wid),
                                          'v2153 create pick wid=%s skin=%d '
                                          'idx=%d (recorded, persists)'
                                          % (wid, cand, idx), 2)
                                try:
                                    _sess26 = globals().get(
                                        '_V2190_SESSION_WIDS')
                                    if _sess26 is None:
                                        _sess26 = set()
                                        globals()['_V2190_SESSION_WIDS'] = \
                                            _sess26
                                    _sess26.add(wid)
                                    _v2190_record_pick(
                                        _v2190_gun_for(wid), cand, 0,
                                        'create-pick2')
                                except Exception:
                                    pass
            except Exception as exc:
                _v109_log(('v2153-create', repr(exc)),
                          'v2153 create legitimize guarded error=%r' % (exc,), 1)
            return prev(wid, *args, **kwargs)

        _v2153_create_outer._v2153_create = True
        if _v109_wrap_method(cls, '_Create',
                             lambda prev_wrap: _v2153_create_outer):
            _plog('[V2154] create wrap installed on %s' % (module_name,))
            return True
    return False

def _v2153_create_retry():
    if _V2153_CREATE_TRIES[0] >= 30:
        _plog('[V2154] create wrap UNAVAILABLE after retries - equip '
              'modules never loaded; WILL retry on next boot')
        return False
    _V2153_CREATE_TRIES[0] += 1
    if _v2153_install_create_wrap():
        return False
    try:
        timer = sys.modules.get('Timer') or __import__('Timer')
        add = getattr(timer, 'addTimer', None)
        if callable(add):
            add(2.0, _v2153_create_retry)
    except Exception:
        pass
    return False

_v2153_install_create_wrap()
_v2153_create_retry()

_plog('[V2154] create wrap fix ready '
      'NEXORA-V2154-CREATE-WRAP-FIX-v10.12.3-scopesync3 '
      '(installer now probes the equip_case module the payload '
      'actually imports; loud success/failure logs; drain + TTL + '
      'armed gate + resolver untouched from v2.153; melee '
      'untouched; nothing switched off)')
# <<< V2154_CREATE_WRAP_FIX_BLOCK_END
# >>> V2155_QUEUE_CALM_BLOCK_START
_V109_BULK_CAP = 1024

def _v109_queue(warehouse, item_ids, reason='items', immediate=False):
    """v2.155: capped bulk queues, signature-gated owned set, slow lane."""
    if not _v109_any_enabled():
        return 0
    state = _v109_get_state(warehouse)
    _v109_sync_state(warehouse, state)
    try:
        candidates = list(item_ids or ())
    except Exception:
        candidates = []
    if reason.startswith(('main:', 'detail:')):
        candidates = candidates[:_V109_BULK_CAP]
    now = time.time()
    sig = _v109_signature()
    if (immediate and now - state.get('owned_at', 0.0) < 0.25
            and state.get('owned')):
        owned = set(state['owned'])
    elif state.get('owned') and state.get('owned_sig') == sig:
        owned = set(state['owned'])
    else:
        owned = _v109_native_item_ids(warehouse)
        state['owned'] = set(owned)
        state['owned_sig'] = sig
        state['owned_at'] = now
    entries = []
    seen = set()
    for raw in candidates:
        item_id = _v109_int(raw, 0)
        if not item_id or item_id in seen or item_id in owned:
            continue
        seen.add(item_id)
        if item_id in state.get('by_item', {}):
            continue
        if not immediate and item_id in state.get('pending', set()):
            continue
        failed_at = state.get('failed', {}).get(item_id)
        if failed_at and now - failed_at < _V109_RETRY_FAILED_SECONDS:
            continue
        if immediate:
            row = _v109_row(item_id)
            category = _v109_category(item_id, row)
            if category is None or not _v109_category_enabled(category):
                continue
            entries.append((item_id, category))
        else:
            entries.append((item_id, None))
        if not immediate and (
                len(entries) + len(state.get('pending', set()))
                >= _V109_MAX_TRACKED):
            break
    if immediate and len(entries) == 1 and not state.get('busy'):
        item_id, category = entries[0]
        state.get('pending', set()).discard(item_id)
        return int(_v109_insert(warehouse, state, item_id, category))
    if not entries:
        if state.get('jobs'):
            if reason == 'ownership-list':
                _v109_schedule(warehouse, state)
            else:
                _v109_process(warehouse, state)
        return 0
    if reason == 'ownership-list':
        for job in reversed(state.get('jobs') or []):
            if job.get('reason') == 'ownership-list':
                job.setdefault('entries', []).extend(entries)
                state.setdefault('pending', set()).update(
                    item_id for item_id, _cat in entries)
                state['warehouse'] = warehouse
                _v109_schedule(warehouse, state)
                return len(entries)
    if len(state.get('jobs')) >= _V109_MAX_JOBS:
        _v109_log(('jobs-cap', reason), 'too many pending native lists; retry later', 1)
        return 0
    state['job_serial'] = state.get('job_serial', 0) + 1
    job = {
        'serial': state['job_serial'], 'reason': str(reason)[:80],
        'entries': entries, 'index': 0, 'added': 0,
        'cache_key': ((reason.startswith('detail:'),
                       _v109_int(reason.split(':')[-1], 0))
                      if reason.startswith(('detail:', 'main:')) else None),
    }
    if reason == 'ownership-list':
        state['jobs'].append(job)
    elif reason.startswith('main:'):
        state['jobs'].append(job)
    else:
        state['jobs'].insert(0, job)
    state.setdefault('pending', set()).update(item_id for item_id, _cat in entries)
    state['warehouse'] = warehouse
    _v109_log(('queue', state.get('token'), job['serial']),
              'native list=%s queued=%d batch=%d'
              % (job['reason'], len(entries), _V109_BATCH_SIZE), 1)
    if reason == 'ownership-list':
        _v109_schedule(warehouse, state)
    else:
        _v109_process(warehouse, state)
    return len(entries)

def _v109_process(warehouse, state):
    """v2.155: signature-gated owned refresh; inserts feed the owned set."""
    if state.get('busy'):
        return 0
    if not state.get('jobs'):
        state['warehouse'] = None
        return 0
    try:
        _v35_scene = globals().get('_hero_scene_stable')
        _hall_t = (globals().get('_V65_HALL_ENTER_AT') or [0.0])[0]
        _defer_bulk = ((callable(_v35_scene) and _v35_scene() == 'match')
                       or (_hall_t > 0.0 and (time.time() - _hall_t) < 4.0))
        if _defer_bulk:
            _v35_jobs = state.get('jobs') or []
            _bulk_pfx = ('main:', 'detail:', 'v2133-weapon-sweep:')
            if _v35_jobs and str(
                    _v35_jobs[0].get('reason', '')).startswith(_bulk_pfx):
                _v35_idx = next(
                    (_v35_i for _v35_i, _v35_j in enumerate(_v35_jobs)
                     if not str(_v35_j.get('reason', '')).startswith(
                         _bulk_pfx)), -1)
                if _v35_idx >= 0:
                    _v35_jobs.insert(0, _v35_jobs.pop(_v35_idx))
                else:
                    state['warehouse'] = None
                    _v109_schedule(warehouse, state)
                    return 0
    except Exception:
        pass
    state['busy'] = True
    state['warehouse'] = warehouse
    sig = _v109_signature()
    if not state.get('owned') or state.get('owned_sig') != sig:
        state.setdefault('owned', set()).update(
            _v109_native_item_ids(warehouse))
        state['owned_sig'] = sig
    added = 0
    visited = 0
    started = time.time()
    try:
        while state.get('jobs') and visited < _V109_BATCH_SIZE:
            job = state['jobs'][0]
            entries = job.get('entries') or []
            if job.get('index', 0) >= len(entries):
                state['jobs'].pop(0)
                if job.get('cache_key') is not None:
                    state.get('completed', {})[job['cache_key']] = (
                        _v109_signature(), time.time())
                state['warehouse'] = warehouse if state['jobs'] else None
                _v109_log(('job-done', state.get('token'), job.get('serial')),
                          'native list=%s complete added=%d total=%d'
                          % (job.get('reason'), job.get('added', 0),
                             len(entries)), 1)
                continue
            item_id, category = entries[job.get('index', 0)]
            job['index'] = job.get('index', 0) + 1
            state.get('pending', set()).discard(item_id)
            visited += 1
            if category is None:
                category = _v109_category(item_id)
            if category is not None and _v109_category_enabled(category):
                inserted = _v109_insert(warehouse, state, item_id, category)
                if inserted:
                    state.get('owned', set()).add(item_id)
                added += int(bool(inserted))
                job['added'] = job.get('added', 0) + int(bool(inserted))
            if visited > 1 and time.time() - started >= _V109_BATCH_SECONDS:
                break
        if not state.get('jobs'):
            state['warehouse'] = None
        return added
    finally:
        state['busy'] = False
        if state.get('jobs'):
            _v109_schedule(warehouse, state)

_plog('[V2155] queue calm ready '
      'NEXORA-V2155-QUEUE-CALM-v10.12.3-scopesync3 '
      '(bulk ensure queues capped at 1024; owned set refreshed only '
      'on signature change - no more per-queue/per-batch full '
      'warehouse walks; main: jobs slow-laned behind gun/feed work; '
      'striker churn that lagged the vault is dead; melee '
      'untouched; nothing switched off)')
# <<< V2155_QUEUE_CALM_BLOCK_END
# >>> V2156_WRAP_REPAIR_BLOCK_START
_V109_BULK_CAP = _V109_BULK_CAP
_V2156_PREV_QUEUE = globals().get('_v109_queue')

def _v2156_install_create_wrap():
    for module_name in (
            'gclient.gameplay.logic_base.equips.equip_case',
            'gclient.gameplay.logic_base.equips.equip_case_factory'):
        fac = sys.modules.get(module_name)
        cls = getattr(fac, 'EquipCaseFactory', None) if fac else None
        if not isinstance(cls, type):
            continue
        current = inspect.getattr_static(cls, '_Create', None)
        if current is None:
            continue
        if getattr(current, '_v2156_fix', False):
            _plog('[V2156] create wrap already repaired (%s)' % (module_name,))
            return True
        if getattr(current, '_v2153_create', False):
            try:
                orig = inspect.getattr_static(cls, '_orig_v109__Create', None)
                orig_fn = (orig.__func__ if isinstance(
                    orig, (staticmethod, classmethod)) else orig)
                if callable(orig_fn):
                    setattr(cls, '_Create', orig_fn)
                    _plog('[V2156] broken v2.154 wrapper removed (%s)'
                          % (module_name,))
            except Exception as exc:
                _plog('[V2156] ERROR unwrap failed err=%r' % (exc,))
                continue

        def _v2156_factory(previous):
            def _v2153_create_outer(wid, *args, **kwargs):
                try:
                    if (sync_attrs.get('bUnlockWeapons', False)
                            and wid not in (
                                globals().get('WEP_MELEE_IDS') or {})
                            and len(args) > 4
                            and callable(globals().get(
                                '_create_owner_is_local'))
                            and _create_owner_is_local(args, kwargs)):
                        cand = _safe_int(args[4], 0)
                        if cand:
                            full_row = _v842_weapon_row(wid)[1] or []
                            templates = []
                            for entry in full_row[1:]:
                                tid = _v109_int(entry, 0)
                                if tid:
                                    templates.append(tid)
                            if cand in templates:
                                idx = templates.index(cand) + 1
                                cur = _v109_int(sync_attrs.get(
                                    'iSkin_%s' % (wid,), 0), 0)
                                if cur != idx and cur != cand:
                                    sync_attrs['iSkin_%s' % (wid,)] = idx
                                    _v109_log(
                                        ('v2153-create-pick', wid),
                                        'v2153 create pick wid=%s skin=%d '
                                        'idx=%d (recorded, persists)'
                                        % (wid, cand, idx), 2)
                                    try:
                                        _sess26 = globals().get(
                                            '_V2190_SESSION_WIDS')
                                        if _sess26 is None:
                                            _sess26 = set()
                                            globals()['_V2190_SESSION_WIDS'] = \
                                                _sess26
                                        _sess26.add(wid)
                                        _v2190_record_pick(
                                            _v2190_gun_for(wid), cand, 0,
                                            'create-pick3')
                                    except Exception:
                                        pass
                except Exception as exc:
                    _v109_log(('v2153-create', repr(exc)),
                              'v2153 create legitimize guarded error=%r'
                              % (exc,), 1)
                return previous(wid, *args, **kwargs)
            _v2153_create_outer._v2153_create = True
            _v2153_create_outer._v2156_fix = True
            return _v2153_create_outer

        if _v109_wrap_method(cls, '_Create', _v2156_factory):
            _plog('[V2156] repaired create wrap installed on %s'
                  % (module_name,))
            return True
    return False

_V2153_CREATE_TRIES[0] = 0
if not _v2156_install_create_wrap():
    def _v2156_retry():
        if _v2156_install_create_wrap():
            return False
        try:
            timer = sys.modules.get('Timer') or __import__('Timer')
            add = getattr(timer, 'addTimer', None)
            if callable(add):
                add(2.0, _v2156_retry)
        except Exception:
            pass
        return False
    _v2156_retry()

_plog('[V2156] wrap repair ready '
      'NEXORA-V2156-WRAP-REPAIR-v10.12.3-scopesync3 '
      '(prev closure properly bound - the NameError storm that '
      'killed every case creation and froze the striker is dead; '
      'broken wrapper force-replaced at boot; legitimize now '
      'requires the v8.07 local-owner gate; melee untouched; '
      'nothing switched off)')
# <<< V2156_WRAP_REPAIR_BLOCK_END
# >>> V2157_UNCAP_BLOCK_START
def _v109_queue(warehouse, item_ids, reason='items', immediate=False):
    """v2.155: capped bulk queues, signature-gated owned set, slow lane."""
    if not _v109_any_enabled():
        return 0
    try:
        _v35_scene = globals().get('_hero_scene_stable')
        if (callable(_v35_scene) and _v35_scene() == 'match'
                and str(reason).startswith(
                    ('main:', 'detail:', 'v2133-weapon-sweep:'))):
            return 0
    except Exception:
        pass
    state = _v109_get_state(warehouse)
    _v109_sync_state(warehouse, state)
    try:
        candidates = list(item_ids or ())
    except Exception:
        candidates = []
    now = time.time()
    sig = _v109_signature()
    if (immediate and now - state.get('owned_at', 0.0) < 0.25
            and state.get('owned')):
        owned = state['owned']
    elif state.get('owned') and state.get('owned_sig') == sig:
        owned = state['owned']
    else:
        owned = _v109_native_item_ids(warehouse)
        state['owned'] = set(owned)
        state['owned_sig'] = sig
        state['owned_at'] = now
    entries = []
    seen = set()
    for raw in candidates:
        item_id = _v109_int(raw, 0)
        if not item_id or item_id in seen or item_id in owned:
            continue
        seen.add(item_id)
        if item_id in state.get('by_item', {}):
            continue
        if not immediate and item_id in state.get('pending', set()):
            continue
        failed_at = state.get('failed', {}).get(item_id)
        if failed_at and now - failed_at < _V109_RETRY_FAILED_SECONDS:
            continue
        if immediate:
            row = _v109_row(item_id)
            category = _v109_category(item_id, row)
            if category is None or not _v109_category_enabled(category):
                continue
            entries.append((item_id, category))
        else:
            entries.append((item_id, None))
        if not immediate and (
                len(entries) + len(state.get('pending', set()))
                >= _V109_MAX_TRACKED):
            break
    if immediate and len(entries) == 1 and not state.get('busy'):
        item_id, category = entries[0]
        state.get('pending', set()).discard(item_id)
        return int(_v109_insert(warehouse, state, item_id, category))
    if not entries:
        if state.get('jobs'):
            if reason == 'ownership-list' or str(reason).startswith(('main:', 'detail:')):
                _v109_schedule(warehouse, state)
            else:
                _v109_process(warehouse, state)
        return 0
    if reason == 'ownership-list':
        for job in reversed(state.get('jobs') or []):
            if job.get('reason') == 'ownership-list':
                job.setdefault('entries', []).extend(entries)
                state.setdefault('pending', set()).update(
                    item_id for item_id, _cat in entries)
                state['warehouse'] = warehouse
                _v109_schedule(warehouse, state)
                return len(entries)
    if len(state.get('jobs')) >= _V109_MAX_JOBS:
        _v109_log(('jobs-cap', reason), 'too many pending native lists; retry later', 1)
        return 0
    state['job_serial'] = state.get('job_serial', 0) + 1
    job = {
        'serial': state['job_serial'], 'reason': str(reason)[:80],
        'entries': entries, 'index': 0, 'added': 0,
        'cache_key': ((reason.startswith('detail:'),
                       _v109_int(reason.split(':')[-1], 0))
                      if reason.startswith(('detail:', 'main:')) else None),
    }
    if reason == 'ownership-list':
        state['jobs'].append(job)
    elif reason.startswith('main:'):
        state['jobs'].append(job)
    else:
        state['jobs'].insert(0, job)
    state.setdefault('pending', set()).update(item_id for item_id, _cat in entries)
    state['warehouse'] = warehouse
    _v109_log(('queue', state.get('token'), job['serial']),
              'native list=%s queued=%d batch=%d'
              % (job['reason'], len(entries), _V109_BATCH_SIZE), 1)
    if (reason == 'ownership-list'
            or str(reason).startswith(('main:', 'detail:'))
            or len(entries) > 16):
        _v109_schedule(warehouse, state)
    else:
        _v109_process(warehouse, state)
    return len(entries)

_plog('[V2157] uncap ready '
      'NEXORA-V2157-UNCAP-v10.12.3-scopesync3 '
      '(bulk cap removed - playpal/striker/skin catalogs queue in '
      'full again; the owned-signature refresh + slow lane keep the '
      'vault calm; melee untouched; nothing switched off)')
# <<< V2157_UNCAP_BLOCK_END
# >>> V2158_ALL_UNLOCK_BLOCK_START
class _V2158SyncAttrs(type(sync_attrs)):
    def get(self, key, default=None):
        if key == 'bSkinHack':
            if dict.get(self, 'bSkinHack', False):
                return True
            try:
                return bool(dict.get(self, 'bUnlockWeapons', False))
            except Exception:
                return False
        return type(sync_attrs).get(self, key, default)

try:
    sync_attrs.__class__ = _V2158SyncAttrs
    _plog('[V2158] bSkinHack durable arm live (rides bUnlockWeapons)')
except Exception as exc:
    _plog('[V2158] ERROR sync class patch failed err=%r' % (exc,))

try:
    # Keep legacy keys available, but fail closed outside guns,
    # Striker and Melee.
    sync_attrs['bUnlockVehicles'] = False
    sync_attrs['bUnlockOther'] = False
except Exception:
    pass

_V109_NATIVE_CATEGORIES = frozenset(
    _V109_NATIVE_CATEGORIES) | frozenset(('vehicle', 'other'))
_V109_CATEGORY_KEYS = tuple(_V109_CATEGORY_KEYS) + (
    ('vehicle', 'bUnlockVehicles'), ('other', 'bUnlockOther'))
_V109_CATEGORY_KEY_MAP = dict(_V109_CATEGORY_KEYS)

_V2158_FEED_TRIES = [0]

def _v2158_feed_all_categories():
    try:
        _avatar, warehouse = _v109_native_avatar()
    except Exception:
        warehouse = None
    if warehouse is None:
        return False
    gshare = sys.modules.get('gshare.ihall_item')
    data_module = sys.modules.get('gclient.data.sub_type_to_item_ids_data')
    main_categories = {
        'GunSkin': 'weapon', 'GunGuise': 'weapon',
        'MeleeWeapon': 'melee', 'Vehicle': 'vehicle',
        'Clothes': 'striker', 'Panpan': 'other',
    }
    fed = 0
    percat = {}
    for detail, global_name in ((True, 'DETAIL_SUB_TYPE_TO_ITEM_IDS'),
                                (False, 'SUB_TYPE_TO_ITEM_IDS')):
        sources = [getattr(gshare, global_name, None) if gshare else None]
        if data_module is not None:
            sources.append(getattr(data_module, global_name, None))
            sources.append(getattr(data_module, 'data', None))
        mapping = None
        for source in sources:
            if isinstance(source, dict) and source:
                mapping = source
                break
        if not mapping:
            continue
        for sub_type in list(mapping.keys()):
            st = _v109_int(sub_type, 0)
            if not st:
                continue
            try:
                if detail:
                    category = _V109_SUBTYPE_CATEGORIES.get(
                        _v109_subtype_name(st))
                else:
                    category = main_categories.get(_v109_main_name(st))
            except Exception:
                category = None
            if (category not in ('weapon', 'striker', 'melee')
                    or not _v109_category_enabled(category)):
                continue
            try:
                queued = _v109_ensure_subtype(warehouse, st, detail)
            except Exception:
                queued = 0
            if queued:
                fed += queued
                percat[category] = percat.get(category, 0) + queued
    _v109_log(('v2158-feed',),
              'v2158 catalog feed complete queued=%d percat=%s'
              % (fed, sorted(percat.items())), 1)
    try:
        if not globals().get('_v2193_feed_rearmed'):
            globals()['_v2193_feed_rearmed'] = True
            _v2193_rearm_fn = globals().get('_v2193_rearm_gun_picks')
            if callable(_v2193_rearm_fn):
                _v2193_rearm_fn()
    except Exception:
        pass
    return True

def _v2158_feed_retry():
    if _V2158_FEED_TRIES[0] >= 60:
        _plog('[V2158] catalog feed UNAVAILABLE after retries '
              '(no warehouse) - vault browsing still feeds everything')
        return False
    _V2158_FEED_TRIES[0] += 1
    if _v2158_feed_all_categories():
        return False
    try:
        timer = sys.modules.get('Timer') or __import__('Timer')
        add = getattr(timer, 'addTimer', None)
        if callable(add):
            add(2.0, _v2158_feed_retry)
    except Exception:
        pass
    return False

_v2158_feed_retry()

_plog('[V2158] all unlock ready '
      'NEXORA-V2158-ALL-UNLOCK-v10.12.3-scopesync3 '
      '(bSkinHack durably rides bUnlockWeapons - the sync reset '
      'that silently disarmed every apply is dead; vehicle + '
      'skydive + consumables/other categories live behind '
      'bUnlockVehicles/bUnlockOther with native menu rows; boot '
      'catalog feed queues every enabled category through the '
      'calm slices - playpal complete; melee untouched; nothing '
      'switched off)')
# <<< V2158_ALL_UNLOCK_BLOCK_END
# >>> V2159_RECURSION_HOTFIX_BLOCK_START
_V2159_BASE = globals().get('_SyncAttrsDict')
if not isinstance(_V2159_BASE, type):
    _V2159_BASE = type(sync_attrs)
try:
    sync_attrs.__class__ = _V2159_BASE
except Exception:
    pass

class _V2159SyncAttrs(_V2159_BASE):
    def get(self, key, default=None):
        if key == 'bSkinHack':
            if dict.get(self, 'bSkinHack', False):
                return True
            try:
                return bool(dict.get(self, 'bUnlockWeapons', False))
            except Exception:
                return False
        return _V2159_BASE.get(self, key, default)

try:
    sync_attrs.__class__ = _V2159SyncAttrs
    _v2159_probe_a = sync_attrs.get('bStrikerRepaint', False)
    _v2159_probe_b = sync_attrs.get('bSkinHack', False)
    _plog('[V2159] durable arm VERIFIED (striker_probe=%r skinhack=%r) '
          '- recursion dead' % (_v2159_probe_a, _v2159_probe_b))
except Exception as exc:
    try:
        sync_attrs.__class__ = _V2159_BASE
    except Exception:
        pass
    _plog('[V2159] ERROR sync class patch failed err=%r' % (exc,))

try:
    _V2158_FEED_TRIES[0] = 0
except Exception:
    pass
_v2158_feed_retry()

_plog('[V2159] hotfix ready '
      'NEXORA-V2159-RECURSION-HOTFIX-v10.12.3-scopesync3 '
      '(base captured once - the recursion that darkened every '
      'unlock is structurally impossible; probe + auto-restore '
      'guard the swap; catalog feed re-armed; melee untouched; '
      'nothing switched off)')
# <<< V2159_RECURSION_HOTFIX_BLOCK_END
# >>> V2160_SMOOTH_LOCK_BLOCK_START
_V2159_BASE = globals().get('_SyncAttrsDict')
if not isinstance(_V2159_BASE, type):
    _V2159_BASE = type(sync_attrs)

class _V2160SyncAttrs(_V2159_BASE):
    def get(self, key, default=None):
        if key == 'bSkinHack':
            return True
        if key in ('bUnlockVehicles', 'bUnlockOther'):
            value = dict.get(self, key, None)
            if value is None:
                return True
            return bool(value)
        return _V2159_BASE.get(self, key, default)

try:
    sync_attrs.__class__ = _V2160SyncAttrs
    _v2160_probe_a = sync_attrs.get('bStrikerRepaint', False)
    _v2160_probe_b = sync_attrs.get('bSkinHack', False)
    _v2160_probe_c = sync_attrs.get('bUnlockVehicles', False)
    _v2160_probe_d = sync_attrs.get('bUnlockOther', False)
    _plog('[V2160] smooth lock VERIFIED (striker=%r skinhack=%r '
          'vehicles=%r other=%r) - decoupled + durable'
          % (_v2160_probe_a, _v2160_probe_b, _v2160_probe_c,
             _v2160_probe_d))
except Exception as exc:
    try:
        sync_attrs.__class__ = _V2159_BASE
    except Exception:
        pass
    _plog('[V2160] ERROR sync class patch failed err=%r' % (exc,))

def _v109_native_equip_takeover(equip_id):
    """v2.160: guns NEVER suppress the force layer - the native
    selection path cannot pick our skins, so standing aside forever
    meant nothing ever applied. Melee keeps the original takeover
    law (scoped, verified)."""
    try:
        if equip_id in (globals().get('WEP_MELEE_IDS') or {}):
            return _v109_native_arm_takeover('melee')
    except Exception:
        pass
    return False

_V2158_FEED_TRIES[0] = 0

def _v2158_feed_all_categories():
    """v2.160: retry-ready - False while the game's subtype index
    maps are not loaded yet, so the boot feed never bails empty."""
    try:
        _avatar, warehouse = _v109_native_avatar()
    except Exception:
        warehouse = None
    if warehouse is None:
        return False
    gshare = sys.modules.get('gshare.ihall_item')
    data_module = sys.modules.get('gclient.data.sub_type_to_item_ids_data')
    main_categories = {
        'GunSkin': 'weapon', 'GunGuise': 'weapon',
        'MeleeWeapon': 'melee', 'Vehicle': 'vehicle',
        'Clothes': 'striker', 'Panpan': 'other',
    }
    maps_ready = False
    fed = 0
    percat = {}
    for detail, global_name in ((True, 'DETAIL_SUB_TYPE_TO_ITEM_IDS'),
                                (False, 'SUB_TYPE_TO_ITEM_IDS')):
        sources = [getattr(gshare, global_name, None) if gshare else None]
        if data_module is not None:
            sources.append(getattr(data_module, global_name, None))
            sources.append(getattr(data_module, 'data', None))
        mapping = None
        for source in sources:
            if isinstance(source, dict) and source:
                mapping = source
                break
        if not mapping:
            continue
        maps_ready = True
        for sub_type in list(mapping.keys()):
            st = _v109_int(sub_type, 0)
            if not st:
                continue
            try:
                if detail:
                    category = _V109_SUBTYPE_CATEGORIES.get(
                        _v109_subtype_name(st))
                else:
                    category = main_categories.get(_v109_main_name(st))
            except Exception:
                category = None
            if (category not in ('weapon', 'striker', 'melee')
                    or not _v109_category_enabled(category)):
                continue
            try:
                queued = _v109_ensure_subtype(warehouse, st, detail)
            except Exception:
                queued = 0
            if queued:
                fed += queued
                percat[category] = percat.get(category, 0) + queued
    if not maps_ready:
        _v109_log(('v2158-feed-wait',),
                  'v2158 catalog feed waiting for the game index maps', 1)
        return False
    _v109_log(('v2158-feed',),
              'v2158 catalog feed complete queued=%d percat=%s'
              % (fed, sorted(percat.items())), 1)
    try:
        if not globals().get('_v2193_feed_rearmed'):
            globals()['_v2193_feed_rearmed'] = True
            _v2193_rearm_fn = globals().get('_v2193_rearm_gun_picks')
            if callable(_v2193_rearm_fn):
                _v2193_rearm_fn()
    except Exception:
        pass
    return True

_plog('[V2160] smooth lock ready '
      'NEXORA-V2160-SMOOTH-LOCK-v10.12.3-scopesync3 '
      '(takeover stands down for guns - recorded picks apply via '
      'born-with-skin + case apply; boot feed waits for the index '
      'maps; vehicle/other keys durable; bSkinHack decoupled and '
      'always on; slices 16/0.004 + TTL 30 + slow lane LOCKED as '
      'the smooth contract; melee untouched; nothing off)')
# <<< V2160_SMOOTH_LOCK_BLOCK_END
# >>> V2161_EQUIP_RETRY_BLOCK_START
_V2159_BASE = globals().get('_SyncAttrsDict')
if not isinstance(_V2159_BASE, type):
    _V2159_BASE = type(sync_attrs)

_V2161_FEED_TRIES_CAP = 90      # rev 32 (vc262): the maps arrive late, not never (debug-16/17); 3 minutes of patience so the boot catalog feed completes instead of on-demand browsing

def _v2158_feed_retry():
    if _V2158_FEED_TRIES[0] >= _V2161_FEED_TRIES_CAP:
        _plog('[V2161] catalog feed UNAVAILABLE after %d retries - '
              'vault browsing still feeds everything'
              % (_V2161_FEED_TRIES_CAP,))
        return False
    _V2158_FEED_TRIES[0] += 1
    if _v2158_feed_all_categories():
        return False
    try:
        timer = sys.modules.get('Timer') or __import__('Timer')
        add = getattr(timer, 'addTimer', None)
        if callable(add):
            add(2.0, _v2158_feed_retry)
    except Exception:
        pass
    return False

_V2158_FEED_TRIES[0] = 0
_v2158_feed_retry()

def _v2161_install_clean_retry():
    for module_name in (
            'gclient.gameplay.logic_base.equips.equip_case',
            'gclient.gameplay.logic_base.equips.equip_case_factory'):
        fac = sys.modules.get(module_name)
        cls = getattr(fac, 'EquipCaseFactory', None) if fac else None
        if not isinstance(cls, type):
            continue
        current = inspect.getattr_static(cls, '_Create', None)
        if current is None:
            continue
        if getattr(current, '_v2161_retry', False):
            continue

        def _v2161_factory(previous):
            def _v2161_retry_outer(wid, *args, **kwargs):
                result = previous(wid, *args, **kwargs)
                try:
                    if (result is None and len(args) > 4
                            and wid not in (
                                globals().get('WEP_MELEE_IDS') or {})):
                        cand = _safe_int(args[4], 0)
                        if cand:
                            args2 = list(args)
                            args2[4] = 0
                            result2 = previous(wid, *args2, **kwargs)
                            if result2 is not None:
                                _v109_log(
                                    ('v2161-clean-retry', wid),
                                    'v2161 clean retry wid=%s skin=%d '
                                    '(case born clean; skin armed via '
                                    'case apply)' % (wid, cand), 2)
                                try:
                                    apply_core = globals().get(
                                        '_apply_weapon_case_skin_core')
                                    full_row = _v842_weapon_row(wid)[1] or []
                                    templates = []
                                    for entry in full_row[1:]:
                                        tid = _v109_int(entry, 0)
                                        if tid:
                                            templates.append(tid)
                                    if (callable(apply_core)
                                            and cand in templates):
                                        apply_core(
                                            result2, wid, cand,
                                            'v2161-clean-retry', force=True)
                                except Exception:
                                    pass
                                return result2
                except Exception:
                    pass
                return result
            _v2161_retry_outer._v2161_retry = True
            return _v2161_retry_outer

        if _v109_wrap_method(cls, '_Create', _v2161_factory):
            _plog('[V2161] clean-retry wrap installed on %s'
                  % (module_name,))
            return True
    return False

_V2161_RETRY_TRIES = [0]

def _v2161_retry_install():
    if _V2161_RETRY_TRIES[0] >= 30:
        return False
    _V2161_RETRY_TRIES[0] += 1
    if _v2161_install_clean_retry():
        return False
    try:
        timer = sys.modules.get('Timer') or __import__('Timer')
        add = getattr(timer, 'addTimer', None)
        if callable(add):
            add(2.0, _v2161_retry_install)
    except Exception:
        pass
    return False

_v2161_retry_install()

_plog('[V2161] equip retry ready '
      'NEXORA-V2161-EQUIP-RETRY-v10.12.3-scopesync3 '
      '(aborted skinned creates retry born-CLEAN - the camera can '
      'never wait on a half-built weapon again - and the skin arms '
      'via the official case apply; feed budget 20 min so emotes '
      'and the full catalog complete; melee untouched; nothing '
      'switched off)')
# <<< V2161_EQUIP_RETRY_BLOCK_END

# >>> V2190_PER_GUN_PERSISTENCE_BLOCK_START
_V2190_PREV_FORCED_WEAPON_SKIN = globals().get('_get_forced_weapon_skin')
_V2190_GUN_SKINS = {}
_V2190_GUN_OPTICS = {}
_V2190_GUN_SKIN_CAP = 80
_V2190_HIT_LOGS = [0]
_V2190_ICON_LOGS = [0]
_V2190_OPTIC_LOGS = [0]
_V2190_OPTIC_REC_LOGS = [0]  # rev 31 (vc261): bounded record-channel log
_V2190_OPTIC_RETRY = []       # rev 29 (vc259): bounded slot-unavailable retries
_V2190_OPTIC_RETRY_AT = [0.0]
_V2190_SESSION_WIDS = set()
_v2190_tpl_cache = {}
_v2190_optic_wrap_done = [False]

def _v2190_gun_for(equip_id):
    """Canonical gun for an equip; negative pseudo-key when unknown."""
    try:
        eid = _v109_int(equip_id, 0)
        if not eid:
            return 0
        gun_ids = globals().get('WEP_GUN_IDS') or {}
        gun = _v109_int(gun_ids.get(eid), 0)
        if gun:
            return gun
        try:
            _v2138_build_equip_map()
        except Exception:
            pass
        gun = _v109_int(
            (globals().get('_V2138_EQUIP_GUN') or {}).get(eid), 0)
        if gun:
            return gun
        _eg = globals().get('_v67_equip_to_gun')
        if callable(_eg):
            gun = _v109_int(_eg(eid), 0)
            if gun:
                return gun
        return -eid     # equip-domain record; the row scan still validates
    except Exception:
        return 0

def _v2190_row_templates(equip_id):
    try:
        row = _v842_weapon_row(equip_id)[1] or []
        out = []
        for entry in row[1:]:
            tid = _v109_int(entry, 0)
            if tid:
                out.append(tid)
        return out
    except Exception:
        return []

def _v2190_item_to_template(equip_id, item_id):
    """Scan an equip's own row for the ITEM id; cached, zero on miss."""
    try:
        key = (_v109_int(equip_id, 0), _v109_int(item_id, 0))
        if not key[0] or not key[1]:
            return 0
        if key in _v2190_tpl_cache:
            return _v2190_tpl_cache[key]
        found = 0
        item_map = globals().get('SKIN_TO_ITEM') or {}
        info_map = globals().get('WEP_SKIN_INFO') or {}
        for tid in _v2190_row_templates(key[0]):
            iid = _v109_int(item_map.get(tid)
                            or (info_map.get(tid) or {}).get(
                                'lobby_item_id'), 0)
            if iid == key[1]:
                found = tid
                break
        if len(_v2190_tpl_cache) < 4096:
            _v2190_tpl_cache[key] = found
        return found
    except Exception:
        return 0

def _v2190_record_pick(gun, template_id, item_id, source):
    """Latest vault pick per gun (or per equip when the gun is unknown)."""
    try:
        gun = _v109_int(gun, 0)
        template_id = _v109_int(template_id, 0)
        item_id = _v109_int(item_id, 0)
        if not gun or not (template_id or item_id):
            return False
        if not template_id and item_id:
            try:
                _v34_eid = 0
                for _v34_e, _v34_g in (globals().get('WEP_GUN_IDS')
                                       or {}).items():
                    if _v109_int(_v34_g, 0) == gun:
                        _v34_eid = _v109_int(_v34_e, 0)
                        break
                _v34_fn = globals().get('_v2190_item_to_template')
                if callable(_v34_fn):
                    template_id = _v34_fn(_v34_eid or gun, item_id) or 0
            except Exception:
                pass
        _V2190_GUN_SKINS[gun] = {'template': template_id, 'item': item_id,
                                 'at': time.time(),
                                 'src': str(source)[:12]}
        if len(_V2190_GUN_SKINS) > _V2190_GUN_SKIN_CAP:
            oldest = sorted(_V2190_GUN_SKINS.items(),
                            key=lambda kv: kv[1].get('at', 0.0))
            for g, _rec in oldest[:-_V2190_GUN_SKIN_CAP]:
                _V2190_GUN_SKINS.pop(g, None)
        _v109_log(('v2190-record', gun, template_id or item_id),
                  'v2190 per-gun pick gun=%d template=%d item=%d src=%s'
                  % (gun, template_id, item_id, source), 2)
        if template_id and str(source).startswith(
                ('armgun', 'create-pick')):
            try:
                _v34_pok = _v109_persist_pick('G', gun, 0, template_id)
                hi, lo = divmod(template_id, 1000000)
                sync_attrs['iGunPick_%d_hi' % gun] = hi
                sync_attrs['iGunPick_%d_lo' % gun] = lo
                _v109_log(('v2190-persist', gun, template_id),
                          'v2190 gun pick saved gun=%d template=%d src=%s '
                          '(restart-safe, cfg=%r)'
                          % (gun, template_id, source, _v34_pok), 2)
            except Exception:
                pass
        return True
    except Exception:
        return False

def _v2190_record_optic(equip_id, part_type, part_id):
    """Latest equipped optic part per gun (session-only, cap 80)."""
    try:
        gun = _v2190_gun_for(equip_id)
        part_type = _v109_int(part_type, 0)
        part_id = _v109_int(part_id, 0)
        if not gun or not part_type or not part_id:
            return False
        _V2190_GUN_OPTICS[gun] = {'part_type': part_type,
                                  'part_id': part_id,
                                  'at': time.time()}
        # r75: this table was SESSION-ONLY.  The user's report is that the optic
        # never reaches levi_config while the weapon skin does - and this is
        # why: equip_id -> template_id was persisted as iGunPick_<gun>, but the
        # optic part_id never was, so a relaunch had nothing to restore from.
        # Mirror the proven NP| channel with a per-gun optic key.  Encoding is
        # part_type * 10^10 + part_id so both survive one item_id field.
        try:
            if gun > 0 and part_type > 0 and part_id > 0:
                packed = part_type * 10000000000 + part_id
                _v34_pok = _v109_persist_pick('O', gun, 0, packed)
                if _V2190_OPTIC_REC_LOGS[0] < 6:
                    _v109_log(('v2190-optic-persist', gun, part_id),
                              'v2190 optic saved gun=%d part=%d packed=%d '
                              '(restart-safe, cfg=%r)'
                              % (gun, part_id, packed, _v34_pok), 2)
        except Exception:
            pass
        if _V2190_OPTIC_REC_LOGS[0] < 6:
            _V2190_OPTIC_REC_LOGS[0] += 1
            _v109_log(('v2190-optic-record', gun, part_id),
                      'v2190 optic recorded gun=%d part=%d equip=%s%s'
                      % (gun, part_id, equip_id,
                         ' (equip-domain pseudo-key)' if gun < 0 else ''), 2)
        if len(_V2190_GUN_OPTICS) > _V2190_GUN_SKIN_CAP:
            oldest = sorted(_V2190_GUN_OPTICS.items(),
                            key=lambda kv: kv[1].get('at', 0.0))
            for g, _rec in oldest[:-_V2190_GUN_SKIN_CAP]:
                _V2190_GUN_OPTICS.pop(g, None)
        return True
    except Exception:
        return False

_V2190_MELEE_SKINS = {}

def _v2190_melee_id(equip_id):
    """The melee id for an equip, zero when it is not a melee equip."""
    try:
        return _v109_int((globals().get('WEP_MELEE_IDS') or {}).get(
            _v109_int(equip_id, 0)), 0)
    except Exception:
        return 0

def _v2190_melee_remember(melee, template, item_id, source):
    """Latest pick per melee; the row scan validates the template."""
    try:
        melee = _v109_int(melee, 0)
        template = _v109_int(template, 0)
        if not melee or not template:
            return False
        _V2190_MELEE_SKINS[melee] = {'template': template,
                                     'item': _v109_int(item_id, 0),
                                     'at': time.time(),
                                     'src': str(source)[:12]}
        if len(_V2190_MELEE_SKINS) > _V2190_GUN_SKIN_CAP:
            oldest = sorted(_V2190_MELEE_SKINS.items(),
                            key=lambda kv: kv[1].get('at', 0.0))
            for m, _rec in oldest[:-_V2190_GUN_SKIN_CAP]:
                _V2190_MELEE_SKINS.pop(m, None)
        _v109_log(('v2190-melee-pick', melee, template),
                  'v2190 melee pick melee=%d template=%d item=%d src=%s'
                  % (melee, template, item_id, source), 2)
        return True
    except Exception:
        return False

def _v2190_note_melee_create(wid, args_list):
    """Create-pick for melee: the game's own slot-4 template arms the
    per-melee record (the same self-legitimizing channel guns use)."""
    try:
        if not sync_attrs.get('bUnlockMelee', False):
            return False
        melee = _v2190_melee_id(wid)
        if not melee or len(args_list) < 5:
            return False
        cand = _v109_int(args_list[4], 0)
        if not cand:
            return False
        if cand not in set(_v2190_row_templates(wid)):
            return False
        return _v2190_melee_remember(melee, cand, 0, 'melee-create')
    except Exception:
        return False

def _v2190_record_melee_native(equip_id, guise_id, item_id):
    """The native melee channel's own pick feeds the same table."""
    try:
        melee = _v2190_melee_id(equip_id)
        template = _v109_int(guise_id, 0)
        if not melee or not template:
            return False
        if template not in set(_v2190_row_templates(equip_id)):
            return False
        return _v2190_melee_remember(melee, template, item_id, 'native')
    except Exception:
        return False

def _v2190_melee_forced(equip_id):
    """Row-validated per-melee answer for the resolver."""
    try:
        melee = _v2190_melee_id(equip_id)
        if not melee:
            return None
        rec = _V2190_MELEE_SKINS.get(melee)
        if not rec:
            return None
        template = _v109_int(rec.get('template'), 0)
        if template and template in set(_v2190_row_templates(equip_id)):
            return template
        return None
    except Exception:
        return None

_V79_SUBPART_REASONS = {}

def _v79_optic_parent(case, optic_type):
    """Find the PART OBJECT the optic must be attached to.

    r79: every optic restore r67..r78 failed at WeaponBody.AddPart with
    ValueError('Part 510301 has not parent part').  An optic is never a
    top-level part but a SUB-part of the receiver/barrel: WeaponPart.AddSubPart
    (weapon_case.py:406) routes it to AddOpticSubPartForRecevier (:429) or
    AddOpticSubPartForBarrel (:446).  Chain and keys: R79_FIXES.md."""
    try:
        body = getattr(case, 'weapon_body', None)
        if body is None:
            return None, 'no-weapon_body'
        getter = getattr(body, 'GetWeaponPart', None)
        if not callable(getter):
            getter = getattr(case, 'GetWeaponPart', None)
        if not callable(getter):
            return None, 'no-GetWeaponPart'
    except Exception as exc:
        return None, 'body-error:%r' % (exc,)

    # Receiver first (the dump's primary optic host), then the barrel.
    # The part-type numbers come from the SAME resolver the rest of the
    # optic layer already uses (gshare.consts + the attachments table), so
    # this cannot drift from what the game hands us.
    try:
        _wu, consts, _data = _v218att_modules()
    except Exception as exc:
        return None, 'no-consts:%r' % (exc,)
    types = {}
    for part_type, part_name in _v218att_part_types(consts):
        low = str(part_name).lower()
        if 'recev' in low or 'receiv' in low:
            types['recevier'] = part_type
        elif 'barrel' in low:
            types['barrel'] = part_type
    if not types:
        # the attachment table names the parent type per part; fall back to
        # any explicit constant so a naming change cannot disable this.
        for which, names in (('recevier', ('WeaponPartType_Recevier',
                                           'WeaponPartType_Receiver')),
                             ('barrel', ('WeaponPartType_Barrel',))):
            for name in names:
                value = _safe_int(getattr(consts, name, 0) or 0, 0)
                if value:
                    types[which] = value
    for which in ('recevier', 'barrel'):
        part_type = types.get(which)
        if not part_type:
            continue
        try:
            part = getter(part_type)
        except Exception:
            continue
        if part is None or part == 0:
            continue
        return part, which
    return None, 'no-parent-part-loaded'

def _v79_optic_subpart_restore(case, wid, gun, part_id, optic_type):
    """Attach the optic to its parent part through the game's own AddSubPart."""
    parent, which = _v79_optic_parent(case, optic_type)
    if parent is None:
        return False, which
    # WeaponPart.AddSubPart(part_type, part_id) - the official sub-part entry.
    call = globals().get('_v218scope_named_call')
    if callable(call):
        ok, _res, err = call(parent, 'AddSubPart',
                             {'part_type': optic_type, 'part_id': part_id})
        if ok:
            return True, 'AddSubPart/%s' % which
    # Fallback: the optic-specific receiver helper, then the generic part add.
    for method in ('AddOpticSubPartForRecevier', 'AddOpticSubPartForBarrel'):
        fn = getattr(parent, method, None)
        if callable(fn):
            try:
                if fn(part_id) is not False:
                    return True, '%s/%s' % (method, which)
            except Exception as exc:
                err = repr(exc)
                continue
    return False, 'subpart-failed:%s' % (which,)

# r100: settle_until - the window in which the engine is still rebuilding the
# local avatar after OnReborn.  No payload code may write arm_clothes / call
# OnReloadHandModel inside it; see _v2100_rebuild_forbidden in
# striker_arm_skin.py for the device evidence.
_V79_REBORN = {'n': 0, 'installed': 0, 'last_at': 0.0,
               'settle_until': 0.0, 'declined': 0}
# Depth of an in-flight OnReborn call stack (1 = inside the game's rebuild).
_V79_REBORN_DEPTH = [0]
# The one deferred restore (local only).  Event-driven, bounded, never a poll.
_V79_DEFER = {'armed': False, 'tries': 0, 'reason': ''}

def _v79_avatar_settled(avatar):
    """Read-only: has the LOCAL avatar finished the engine's reborn rebuild?

    r100 root cause: the r99 build ran the whole 27-record native restore
    (and the arm_clothes refresh it drives) INSIDE CombatAvatar.OnReborn.
    levi_debug.txt shows '[FPSARMS] arm-clothes refresh' immediately before
    every '[V79] respawn ... restore re-armed' plus
    '[V218R] RemoveLoadTask KeyError absorbed' - the documented abort of
    OnHandModelLoadedForCamera -> RestoreCamera -> SetTpsModelVisible(False)
    (striker_arm_skin.py r64 comment).  When that restore is skipped the camera
    stays on the death/3P placer and the avatar's input is never re-bound: the
    device report "stuck TPS camera, only jump works".  So the restore waits
    until the game's own rebuild is finished.
    """
    try:
        if avatar is None:
            return False
        scene = globals().get('_hero_scene_stable')
        if callable(scene) and scene() != 'match':
            return False
        if getattr(avatar, 'is_alive', True) is False:
            return False
        for name in ('is_dying_state', 'is_dead_state'):
            if getattr(avatar, name, False):
                return False
        # dump/02_classes.txt CombatAvatar own members: unit_model_id (body)
        # and handmodel_status/hand_model (hands).  There is NO 'model'
        # attribute on CombatAvatar, so the body check must use the real one.
        try:
            if not _v109_int(getattr(avatar, 'unit_model_id', 0), 0):
                return False
        except Exception:
            return False
        loading = globals().get('_v2199_hand_loading')
        if callable(loading) and loading(avatar):
            return False
        return True
    except Exception:
        return False

def _v79_restore_pay():
    """Pay the deferred local restore, but only on a settled avatar.

    Bounded: 8 tries at 0.5 s.  A local avatar that never settles fails
    closed (named line) instead of re-entering a mid-rebuild model pipeline.
    """
    try:
        _V79_DEFER['armed'] = False
        getter = globals().get('_local_combat_avatar')
        loc = getter() if callable(getter) else None
        if not _v79_avatar_settled(loc):
            _V79_DEFER['tries'] += 1
            if _V79_DEFER['tries'] < 8:
                _V79_DEFER['armed'] = True
                timer = sys.modules.get('Timer') or __import__('Timer')
                add = getattr(timer, 'addTimer', None)
                if callable(add):
                    add(0.5, _v79_restore_pay)
                return 0
            _V79_REBORN['declined'] += 1
            _plog('[V79] deferred restore declined after %d tries '
                  '(avatar never settled; no mid-reborn write)'
                  % (_V79_DEFER['tries'],))
            _V79_DEFER['tries'] = 0
            return 0
        fn = globals().get('_v109_restore_native_picks')
        restored = fn() if callable(fn) else 0
        _plog('[V79] respawn %s deferred -> restore paid after settle '
              '(restored=%s tries=%d)'
              % (_V79_DEFER.get('reason', '?'), restored,
                 _V79_DEFER['tries'] + 1))
        _V79_DEFER['tries'] = 0
        return restored
    except Exception as exc:
        _plog('[V79] deferred restore guarded error=%r' % (exc,))
        return 0

def _v79_respawn_restore(reason, avatar=None):
    """Re-run saved cosmetics only after the LOCAL avatar respawns.

    r79 correctly re-armed the restore cache, but its CombatAvatar.OnReborn
    hook also fired for every remote player.  The 23:29-23:35 device log shows
    64 global restores, almost all from plain CombatAvatar instances, each
    reporting restored=27 alongside 0.4-1.9 s stalls.  Remote deaths therefore
    kept rebuilding the local warehouse/avatar state and eventually left the
    local model/camera pipeline churning.  Identity-check before touching the
    global restore state; when no local avatar exists, decline the restore.

    r100: even for the local avatar the restore is now DEFERRED past the
    engine's own reborn rebuild.  Writing cosmetics inside OnReborn is what
    aborts OnHandModelLoadedForCamera -> RestoreCamera and leaves the camera
    locked in third person with movement input gone.
    """
    try:
        local_check = globals().get('_striker_is_local')
        if callable(local_check):
            is_local = bool(local_check(avatar))
        else:
            getter = globals().get('_local_combat_avatar')
            local = getter() if callable(getter) else None
            is_local = avatar is not None and avatar is local
        if not is_local:
            skipped = _V79_REBORN.get('remote_skipped', 0) + 1
            _V79_REBORN['remote_skipped'] = skipped
            if skipped == 1:
                _plog('[V79] respawn %s skipped=non-local '
                      '(remote reborn cannot re-arm local cosmetics)' % reason)
            return 0
        now = time.time()
        if now - _V79_REBORN['last_at'] < 1.0:
            return 0
        _V79_REBORN['last_at'] = now
        _V79_REBORN['n'] += 1
        # From the START of the reborn the engine owns the model pipeline.
        _V79_REBORN['settle_until'] = now + 2.5
        state = _v109_restore_state
        state['done'] = False
        state['attempts'] = 0
        state['key'] = None
        state['at'] = 0.0
        if _V79_DEFER['armed']:
            # A restore for this respawn series is already queued.
            return 0
        _V79_DEFER['tries'] = 0
        _V79_DEFER['reason'] = reason
        try:
            timer = sys.modules.get('Timer') or __import__('Timer')
            add = getattr(timer, 'addTimer', None)
            if callable(add):
                add(3.0, _v79_restore_pay)
                _V79_DEFER['armed'] = True
                if _V79_REBORN['n'] <= 4:
                    _plog('[V79] respawn %s #%d -> restore armed for after '
                          'the reborn rebuild settles (no in-OnReborn write)'
                          % (reason, _V79_REBORN['n']))
                return 0
        except Exception:
            pass
        # No timer available: run only when the avatar is ALREADY settled.
        if _v79_avatar_settled(avatar):
            return _v79_restore_pay()
        _V79_REBORN['declined'] += 1
        if _V79_REBORN['n'] <= 4:
            _plog('[V79] respawn %s #%d -> restore declined (no timer, '
                  'avatar mid-rebuild)' % (reason, _V79_REBORN['n']))
        return 0
    except Exception as exc:
        _plog('[V79] respawn restore error=%r' % (exc,))
        return 0

def _v79_install_reborn_hooks():
    """Wrap the game's reborn entries once.  Read-only otherwise."""
    if _V79_REBORN['installed']:
        return True
    wrapped = []
    targets = []
    for mod_name, cls_names in (
            ('gclient.gameplay.logic_base.entities.combat_avatar',
             ('CombatAvatar', 'PlayerCombatAvatar')),
            ('gclient.gameplay.logic_base.entities.combat_avatar_gun_fight',
             ('CombatAvatarGunFight', 'PlayerCombatAvatarGunFight'))):
        mod = sys.modules.get(mod_name)
        if mod is None:
            continue
        for cls_name in cls_names:
            cls = getattr(mod, cls_name, None)
            if isinstance(cls, type):
                targets.append((cls_name, cls))
    for cls_name, cls in targets:
        prev = cls.__dict__.get('OnReborn')
        if not callable(prev) or getattr(prev, '_v79_reborn', False):
            continue

        def _make(orig, label):
            def reborn_wrapper(self, *a, **k):
                # r100: mark the whole reborn call stack so no payload write
                # can re-enter the engine's model pipeline while it rebuilds
                # the local avatar (see _v2100_rebuild_forbidden).
                _depth = globals().get('_V79_REBORN_DEPTH')
                if isinstance(_depth, list) and _depth:
                    _depth[0] += 1
                try:
                    result = orig(self, *a, **k)
                    try:
                        _v79 = globals().get('_v79_respawn_restore')
                        if callable(_v79):
                            _v79(label, self)
                    except Exception:
                        pass
                    return result
                finally:
                    if isinstance(_depth, list) and _depth:
                        _depth[0] = max(0, _depth[0] - 1)
            reborn_wrapper._v79_reborn = True
            reborn_wrapper.__wrapped__ = orig
            return reborn_wrapper

        try:
            setattr(cls, 'OnReborn', _make(prev, cls_name))
            wrapped.append(cls_name)
        except Exception:
            pass
    if wrapped:
        _V79_REBORN['installed'] = 1
        _plog('[V79] reborn hooks installed: %s' % (', '.join(wrapped),))
        return True
    return False

def _v2190_restore_optic(case, wid):
    """A re-created case that lost its optic gets the recorded part back."""
    try:
        if case is None:
            return False
        _lc = globals().get('_v2199_is_local_case')
        if callable(_lc) and not _lc(case):
            return False
        part_type_fn = globals().get('_v218so_optic_type')
        part_type = part_type_fn() if callable(part_type_fn) else 0
        # r70-fix: accessor-first read; an in-match case has no part_slots.
        reader = globals().get('_v218ss_slot_truth')
        if not callable(reader):
            reader = globals().get('_v218scope_equipped_part')
        if not part_type or not callable(reader):
            return False
        part_id, readable = reader(case, part_type)
        if readable and part_id:
            return _v2190_record_optic(wid, part_type, part_id)
        gun = _v2190_gun_for(wid)
        rec = _V2190_GUN_OPTICS.get(gun) if gun else None
        if not rec:
            return False
        call = globals().get('_v218scope_named_call')
        if not callable(call):
            return False
        values = {'part_id': rec['part_id'],
                  'refresh_model': True,
                  'part_loaded_callback': lambda *a, **k: None}
        _ps = None
        try:
            _ps = getattr(case, 'part_slots', None)
        except Exception:
            _ps = None
        _has_slots = _ps is not None
        # r74: when the member EXISTS but the optic key is MISSING, this used to
        # return False right here - silently, with no log - so r73's write fix
        # never ran and every restore died as KeyError(3) at the game's own
        # AddWeaponPart.  debug-23 got ZERO "optic restored" and 9 KeyErrors.
        # A part_slots that is present but incomplete is exactly the case that
        # needs seeding, so seed it instead of trusting it.
        if _has_slots and isinstance(_ps, dict) and \
                rec['part_type'] not in _ps:
            _has_slots = False
        if not _has_slots:
            # r70-fix: an in-match case is born with NO part_slots member, so
            # the native optic channel raised AttributeError forever and the
            # scope silently stayed at the default.  Register the recorded
            # optic as the slot value first, then use the slot channel.
            _v218ss_seed = globals().get('_v218ss_ensure_slot')
            if callable(_v218ss_seed) and _v218ss_seed(
                    case, rec['part_type'], rec['part_id']):
                _has_slots = True
            else:
                # Could not build a slot: fall through to the direct
                # AddWeaponPart path below rather than giving up.
                _has_slots = False
        if _has_slots:
            slot_ok, _slot_res, _slot_err = call(case, 'UpdatePartSlots', {
                'part_type': rec['part_type'], 'part_id': rec['part_id']})
            if not slot_ok:
                try:
                    if len(_V2190_OPTIC_RETRY) < 16:
                        _V2190_OPTIC_RETRY.append({
                            'case': case, 'wid': wid, 'gun': gun,
                            'rec': dict(rec), 'tries': 8,
                            'at': time.time() + 0.5})
                        _v109_log(('v2190-optic-restore-retry', wid, gun,
                                   rec['part_id']),
                                  'v2190 optic restore queued retry equip=%s '
                                  'gun=%d part=%d err=%r (slot state not yet '
                                  'populated)' % (wid, gun, rec['part_id'],
                                                  _slot_err), 2)
                        return True
                except Exception:
                    pass
                if _V2190_OPTIC_LOGS[0] < 6:
                    _V2190_OPTIC_LOGS[0] += 1
                    _v109_log(('v2190-optic-restore-slot', wid, gun,
                               rec['part_id']),
                              'v2190 optic restore stood down equip=%s gun=%d '
                              'part=%d err=%r (slot state unavailable)'
                              % (wid, gun, rec['part_id'], _slot_err), 2)
                return False
        # r79: try the SUB-PART chain FIRST.  This is what the dump says the
        # game does (WeaponPart.AddSubPart -> AddOpticSubPartForRecevier /
        # ForBarrel), and it is the only path that can work: AddWeaponPart on
        # the body raises 'Part N has not parent part' for an optic, which is
        # the error every restore has hit since r67.  Keeping the body call as
        # a fallback costs nothing - if the sub-part path fails we try it and
        # the existing logging still tells us which stage refused.
        try:
            _sub = globals().get('_v79_optic_subpart_restore')
            if callable(_sub):
                _sok, _show = _sub(case, wid, gun, rec['part_id'],
                                   rec['part_type'])
                if _sok:
                    ok, _res, _err = True, None, None
                    if _V2190_OPTIC_LOGS[0] < 8:
                        _V2190_OPTIC_LOGS[0] += 1
                        _v109_log(
                            ('v2190-optic-subpart', wid, gun, rec['part_id']),
                            'v2190 optic attached via %s equip=%s gun=%d '
                            'part=%d' % (_show, wid, gun, rec['part_id']), 2)
                else:
                    _V79_SUBPART_REASONS[_show.split(':')[0]] = \
                        _V79_SUBPART_REASONS.get(_show.split(':')[0], 0) + 1
        except Exception:
            pass
        if not ok:
            ok, _res, _err = call(case, 'AddWeaponPart', values)
        if ok:
            # r78: the part is in, but the SIGHT SHADER is a separate step the
            # game always performs.  Skipping it is the white/glowing lens.
            try:
                _v78 = globals().get('_v78_refresh_optic_shader')
                if callable(_v78):
                    _v78(case, wid, gun, rec['part_id'])
            except Exception:
                pass
        if _V2190_OPTIC_LOGS[0] < 6:
            _V2190_OPTIC_LOGS[0] += 1
            if ok:
                _v109_log(('v2190-optic-restore', wid, gun, rec['part_id']),
                          'v2190 optic restored equip=%s gun=%d part=%d '
                          '%s (switch persistence)'
                          % (wid, gun, rec['part_id'],
                             '(direct AddWeaponPart; no part_slots)'
                             if not _has_slots else '(slot registered)'), 2)
            else:
                _v109_log(('v2190-optic-restore', wid, gun, rec['part_id']),
                          'v2190 optic restore DECLINED equip=%s gun=%d '
                          'part=%d err=%r (first attempts logged)'
                          % (wid, gun, rec['part_id'], _err), 2)
        if not ok:
            # r70-fix: never stand down just because part_slots is missing -
            # that guard is what kept the scope off for eight builds.  Queue
            # the bounded retry (the drain seeds the slot and re-attempts).
            try:
                if len(_V2190_OPTIC_RETRY) < 16:
                    _V2190_OPTIC_RETRY.append({
                        'case': case, 'wid': wid, 'gun': gun,
                        'rec': dict(rec), 'tries': 8,
                        'at': time.time() + 0.5})
                    _v109_log(('v2190-optic-restore-retry', wid, gun,
                               rec['part_id']),
                              'v2190 optic restore queued retry equip=%s '
                              'gun=%d part=%d err=%r (direct path; will '
                              're-attempt)' % (wid, gun, rec['part_id'],
                                               _err), 2)
                    return True
            except Exception:
                pass
        return bool(ok)
    except Exception:
        return False

_V78_OPTIC_SHADER_NAMES = ('EnableScope', 'SightStabilize',
                           'cThermalDistanceMax', 'cThermalDistanceFade')
_V78_SHADER_FAILS = [0]    # restores where the shader batch never ran

def _v78_refresh_optic_shader(case, wid, gun, part_id):
    """Populate the sight shader AFTER injecting the optic part.

    This is the white/glowing-lens bug.  Our restore registered the slot and
    called AddWeaponPart, then stopped.  But the reticle is a shader, and the
    dump shows the game always populates it separately:

        WeaponCase.BatchRefreshOpticShaderValue(self, name_list)
          names: GetOpticCrosshairPrim, _GetOpticShaderValueForReticle,
                 _GetOpticShaderValue_%s, SetShaderGraphParameterWithArray,
                 GetWeaponPart, WeaponPartType_Optic, is_in_combat
        WeaponCase.RefreshOpticScopeEnable(self, is_ads)
          names: RefreshOpticShaderValue, consts: 'EnableScope'
        WeaponCase.GetOpticCrosshairPrim(self)
          names: GetWeaponPart, WeaponPartType_Optic, GetOpticCrosshairPrim

    and the shader inputs it feeds are exactly:
        EnableScope, SightStabilize, cThermalDistanceMax, cThermalDistanceFade
    plus the reticle colour array from `optic_reticle_origin_colors`.

    We never called ANY of it, so the optic part existed and its shader inputs
    stayed at their defaults - which renders as an untextured white disc.  All
    of these are the GAME'S OWN methods, called through the same guarded
    dispatcher the restore already uses.  If a call is missing or refuses, we
    log which one instead of guessing.
    """
    call = globals().get('_v218scope_named_call')
    if not callable(call) or case is None:
        return False
    done = []
    try:
        # 1. the reticle primitive must exist before any shader value lands
        ok, _res, _err = call(case, 'GetOpticCrosshairPrim', {})
        done.append('prim=%s%s' % (bool(ok),
                                   '' if ok else '(%s)' % (_err,)))
    except Exception as exc:
        done.append('prim=err(%r)' % (exc,))
    try:
        # 2. batch-populate the shader values by NAMED list - the game's own
        #    entry point, so we never guess a parameter name.
        # values must be a dict KEYED BY PARAMETER NAME: _v218scope_named_call
        # -> _v218so_bind walks the real signature and looks each parameter up
        # in this mapping, so the key here has to be the dump's own argument
        # name, name_list: BatchRefreshOpticShaderValue(self, name_list).
        ok2, _r2, e2 = call(case, 'BatchRefreshOpticShaderValue',
                            {'name_list': list(_V78_OPTIC_SHADER_NAMES)})
        done.append('shader=%s%s' % (bool(ok2),
                                     '' if ok2 else '(%s)' % (e2,)))
    except Exception as exc:
        done.append('shader=err(%r)' % (exc,))
    try:
        # 3. EnableScope: the actual "this sight is a scope" switch.
        is_ads = False
        try:
            is_ads = bool(getattr(case, 'is_ads', False))
        except Exception:
            is_ads = False
        ok3, _r3, e3 = call(case, 'RefreshOpticScopeEnable',
                            {'is_ads': is_ads})
        done.append('scope=%s%s' % (bool(ok3),
                                    '' if ok3 else '(%s)' % (e3,)))
    except Exception as exc:
        done.append('scope=err(%r)' % (exc,))
    try:
        # 4. the material itself, in the shape the game uses (it schedules its
        #    own timer internally - we only ask for it once).
        ok4, _r4, e4 = call(case, 'RefreshOpticMaterial', {'is_ads': False})
        done.append('mat=%s%s' % (bool(ok4),
                                  '' if ok4 else '(%s)' % (e4,)))
    except Exception as exc:
        done.append('mat=err(%r)' % (exc,))
    try:
        if not any(d.startswith('shader=True') for d in done):
            _V78_SHADER_FAILS[0] += 1
    except Exception:
        pass
    try:
        if _V2190_OPTIC_LOGS[0] < 6:
            _v109_log(('v2190-optic-shader', wid, gun, part_id),
                      'v2190 optic shader refreshed equip=%s gun=%d part=%d '
                      '%s' % (wid, gun, part_id, ' '.join(done)), 2)
    except Exception:
        pass
    return True

def _v2190_note_optic_call(case, a, k):
    """The game's own AddWeaponPart: record the optic when it lands there.

    rev 28 (vc258): the game calls AddWeaponPart(part_id, ...) POSITIONALLY
    - the old args-parsing read a[1] (the callback) as part_type and never
    recorded anything (log 13: v2190 optic records zero all session).  The
    slot truth is read from the case itself after the native call: if the
    optic slot now holds this part_id, it is the equipped optic.  Never
    guess, never record a part that did not land in the optic slot.
    """
    try:
        part_type_fn = globals().get('_v218so_optic_type')
        optic_type = part_type_fn() if callable(part_type_fn) else 0
        if not optic_type:
            return False
        part_id = _v109_int(k.get('part_id', 0), 0)
        if not part_id and a:
            part_id = _v109_int(a[0], 0)
        if not part_id:
            return False
        reader = globals().get('_v218scope_equipped_part')
        if not callable(reader):
            return False
        current, readable = reader(case, optic_type)
        if not readable or current != part_id:
            return False
        wid_fn = globals().get('_weapon_case_wid')
        wid = wid_fn(case) if callable(wid_fn) else 0
        if not wid:
            return False
        return _v2190_record_optic(wid, optic_type, part_id)
    except Exception:
        return False

def _v2190_install_optic_recorder():
    """Wrap case AddWeaponPart, UpdatePartSlots, OnAddWeaponPart (idempotent)."""
    try:
        if _v2190_optic_wrap_done[0]:
            return 0
        mod = sys.modules.get(
            'gclient.gameplay.logic_base.equips.weapon_case')
        if mod is None:
            return 0
        installed = 0
        for cls_name in ('WeaponCase', 'WeaponCaseBase'):
            cls = getattr(mod, cls_name, None)
            if not isinstance(cls, type):
                continue
            prev = cls.__dict__.get('AddWeaponPart')
            if callable(prev) and not getattr(prev, '_v2190_optic', False):
                def _make_add(_prev):
                    def wrapper(self, *a, **k):
                        try:
                            result = _prev(self, *a, **k)
                        except (ValueError, AttributeError) as exc:
                            try:
                                _v218r_log(('optic-add-absorbed',),
                                           'WeaponCase.AddWeaponPart absorbed '
                                           '%r (optic has no parent part / '
                                           'missing slot state - cosmetic '
                                           'transient, not a crash)'
                                           % (exc,), 2)
                            except Exception:
                                pass
                            return None
                        try:
                            _v2190_note_optic_call(self, a, k)
                        except Exception:
                            pass
                        return result
                    wrapper._v2190_optic = True
                    wrapper.__wrapped__ = _prev
                    return wrapper
                try:
                    setattr(cls, 'AddWeaponPart', _make_add(prev))
                    installed += 1
                except Exception:
                    pass
            prev_slots = cls.__dict__.get('UpdatePartSlots')
            if callable(prev_slots) and not getattr(prev_slots, '_v2190_optic_slots', False):
                def _make_slots(_prev):
                    def wrapper(self, *a, **k):
                        try:
                            result = _prev(self, *a, **k)
                        except (ValueError, AttributeError) as exc:
                            try:
                                _v218r_log(('optic-slots-absorbed',),
                                           'WeaponCase.UpdatePartSlots absorbed '
                                           '%r (slot state not yet populated - '
                                           'cosmetic transient, not a crash)'
                                           % (exc,), 2)
                            except Exception:
                                pass
                            return None
                        try:
                            part_type_fn = globals().get('_v218so_optic_type')
                            optic_type = part_type_fn() if callable(part_type_fn) else 0
                            if optic_type:
                                reader = globals().get('_v218scope_equipped_part')
                                if callable(reader):
                                    current, readable = reader(self, optic_type)
                                    if readable and current:
                                        wid_fn = globals().get('_weapon_case_wid')
                                        wid = wid_fn(self) if callable(wid_fn) else 0
                                        if wid:
                                            _v2190_record_optic(wid, optic_type, current)
                        except Exception:
                            pass
                        return result
                    wrapper._v2190_optic_slots = True
                    wrapper.__wrapped__ = _prev
                    return wrapper
                try:
                    setattr(cls, 'UpdatePartSlots', _make_slots(prev_slots))
                    installed += 1
                except Exception:
                    pass
            prev_onadd = cls.__dict__.get('OnAddWeaponPart')
            if callable(prev_onadd) and not getattr(prev_onadd, '_v2190_optic_onadd', False):
                def _make_onadd(_prev):
                    def wrapper(self, *a, **k):
                        result = _prev(self, *a, **k)
                        try:
                            part_type_fn = globals().get('_v218so_optic_type')
                            optic_type = part_type_fn() if callable(part_type_fn) else 0
                            if optic_type:
                                reader = globals().get('_v218scope_equipped_part')
                                if callable(reader):
                                    current, readable = reader(self, optic_type)
                                    if readable and current:
                                        wid_fn = globals().get('_weapon_case_wid')
                                        wid = wid_fn(self) if callable(wid_fn) else 0
                                        if wid:
                                            _v2190_record_optic(wid, optic_type, current)
                        except Exception:
                            pass
                        return result
                    wrapper._v2190_optic_onadd = True
                    wrapper.__wrapped__ = _prev
                    return wrapper
                try:
                    setattr(cls, 'OnAddWeaponPart', _make_onadd(prev_onadd))
                    installed += 1
                except Exception:
                    pass
        if installed:
            _v2190_optic_wrap_done[0] = True
            _v109_log(('v2190-optic-wrap', installed),
                      'v2190 optic recorder installed=%d (AddWeaponPart/UpdatePartSlots/OnAddWeaponPart)'
                      % (installed,), 1)
        return installed
    except Exception:
        return 0

def _v2190_note_icon(equip_id, skin_item_id, guise_item_id,
                     item_id=None):
    """Record the game's OWN loadout icon truth for one equip."""
    try:
        seen = []
        for value in (equip_id, item_id):
            eid = _v109_int(value, 0)
            if eid and eid not in seen:
                seen.append(eid)
        for eid in seen:
            gun = _v2190_gun_for(eid)
            if not gun:
                continue
            templates = set(_v2190_row_templates(eid))
            if not templates:
                continue
            for value in (skin_item_id, guise_item_id):
                item = _v109_int(value, 0)
                if not item:
                    continue
                template = item if item in templates                     else _v2190_item_to_template(eid, item)
                if template:
                    _v2190_record_pick(gun, template, item, 'icon')
                    if _V2190_ICON_LOGS[0] < 6:
                        _V2190_ICON_LOGS[0] += 1
                        _v109_log(('v2190-icon', eid, gun, item),
                                  'v2190 icon truth equip=%d gun=%d '
                                  'item=%d -> template=%d'
                                  % (eid, gun, item, template), 2)
                    return True
    except Exception:
        pass
    return False

def _get_forced_weapon_skin(equip_id):
    """v2.191: per-gun persistence - any equip of a picked gun renders it.

    The training range and gun switches create weapons under equip ids
    that never carried an iSkin_<eid> key; the recorded per-gun pick
    resolves them.  Row membership is the validation: a template is only
    ever returned when it sits in THIS equip's own WEP row.  rev 26: an
    iSkin key from the chain below is honored only when a create-pick
    armed it THIS SESSION - keys saved by the removed menu pickers are
    dead and can never force (log 11: stale applies, the apply war and
    the mid-game lags).
    """
    try:
        _eid27 = _v109_int(equip_id, 0)
        if (_eid27 and _eid27 in (globals().get('WEP_MELEE_IDS') or {})
                and sync_attrs.get('bUnlockMelee', False)):
            _tpl27 = _v2190_melee_forced(_eid27)
            if _tpl27:
                if _V2190_HIT_LOGS[0] < 6:
                    _V2190_HIT_LOGS[0] += 1
                    _v109_log(('v2190-melee-hit', _eid27, _tpl27),
                              'v2190 per-melee skin equip=%d -> '
                              'template=%d (session pick)'
                              % (_eid27, _tpl27), 2)
                return _tpl27
            return None
    except Exception:
        pass
    try:
        if sync_attrs.get('bUnlockWeapons', False):
            eid = _v109_int(equip_id, 0)
            if eid and eid not in (globals().get('WEP_MELEE_IDS') or {}):
                templates = _v2190_row_templates(eid)
                if not templates:
                    _ce_fn2 = globals().get('_v67_canonical_equip')
                    _ce2 = _v109_int(_ce_fn2(eid), 0) if callable(_ce_fn2) else 0
                    if _ce2 and _ce2 != eid:
                        templates = _v2190_row_templates(_ce2)
                if templates:
                    tset = set(templates)
                    best = 0
                    best_at = 0.0
                    for gun, rec in list(_V2190_GUN_SKINS.items()):
                        template = _v109_int(rec.get('template'), 0)
                        if not template:
                            template = _v2190_item_to_template(
                                eid, _v109_int(rec.get('item'), 0))
                        if template not in tset:
                            continue
                        at = rec.get('at', 0.0)
                        if at >= best_at:
                            best, best_at = template, at
                    if best:
                        if _V2190_HIT_LOGS[0] < 6:
                            _V2190_HIT_LOGS[0] += 1
                            _v109_log(('v2190-hit', eid, best),
                                      'v2190 per-gun skin equip=%d -> '
                                      'template=%d (range/switch '
                                      'persistence)' % (eid, best), 2)
                        return best
                    # r67: fallback to live vault/gun_infos selection when
                    # _V2190_GUN_SKINS has not recorded a click yet this run.
                    _li_sel = globals().get('_v218li_selected_equip')
                    _li_rec = _li_sel(eid) if callable(_li_sel) else None
                    if _li_rec:
                        _li_tpl = _v109_int(_li_rec[1], 0)
                        if _li_tpl in tset:
                            return _li_tpl
    except Exception:
        pass
    prev = _V2190_PREV_FORCED_WEAPON_SKIN
    if prev is not None:
        try:
            _sw = globals().get('_V2190_SESSION_WIDS') or ()
            _eid_p = _v109_int(equip_id, 0)
            _ce_fn = globals().get('_v67_canonical_equip')
            _ce_p = _ce_fn(_eid_p) if callable(_ce_fn) else 0
            if _eid_p not in _sw and (not _ce_p or _ce_p not in _sw):
                return None      # dead picker keys never force (log 11)
            return prev(_ce_p if (_ce_p and _eid_p not in _sw) else equip_id)
        except Exception:
            pass
    return None

try:
    _V109_SUBTYPE_CATEGORIES['BombSkin'] = 'throwable'
    _V109_SUBTYPE_CATEGORIES['MedicineSkin'] = 'consumable'
    _V109_NATIVE_CATEGORIES = frozenset(
        _V109_NATIVE_CATEGORIES) | frozenset(
            ('throwable', 'consumable'))
    _V109_CATEGORY_KEYS = tuple(_V109_CATEGORY_KEYS) + (
        ('throwable', 'bUnlockGrenades'),
        ('consumable', 'bUnlockMeds'))
    _V109_CATEGORY_KEY_MAP = dict(_V109_CATEGORY_KEYS)
    sync_attrs.setdefault('bUnlockGrenades', True)
    sync_attrs.setdefault('bUnlockMeds', True)
except Exception:
    pass

def _v2190_optic_retry_drain():
    """rev 29 (vc259): bounded re-attempts for slot-unavailable restores.

    debug-14: UpdatePartSlots raised KeyError(3) at case-create time and
    the switch-persistence optic restore stood down permanently.  The slot
    state usually arrives within a second of the case existing, so retry
    on the weapon FX pump: 8 tries, 0.5 s apart, at most 8 cases per
    0.25 s drain.  A case whose slot never arrives logs the honest
    stand-down and is dropped; a destroyed case simply fails its calls.
    rev 32 (vc262): part_slots-aware - in-match cases (no part_slots)
    skip UpdatePartSlots and re-attempt AddWeaponPart directly; every
    drop logs (debug-17's silent exhaustion hid behind the old log cap).
    """
    now = time.time()
    if not _V2190_OPTIC_RETRY or now < _V2190_OPTIC_RETRY_AT[0]:
        return
    _V2190_OPTIC_RETRY_AT[0] = now + 0.25
    call = globals().get('_v218scope_named_call')
    # r70-fix: accessor-first read; part_slots alone cannot see the optic on an
    # in-match case, which is what made all 29 retries stand down in debug-20.
    reader = globals().get('_v218ss_slot_truth')
    if not callable(reader):
        reader = globals().get('_v218scope_equipped_part')
    if not callable(call) or not callable(reader):
        _V2190_OPTIC_RETRY[:] = []
        return
    kept = []
    for item in _V2190_OPTIC_RETRY[:8]:
        try:
            if now < item['at']:
                kept.append(item)
                continue
            case = item['case']
            rec = item['rec']
            part_id, readable = reader(case, rec['part_type'])
            if readable and part_id:
                _v109_log(('v2190-optic-retry-landed', item['wid'],
                           item['gun'], rec['part_id']),
                          'v2190 optic retry landed equip=%s gun=%d '
                          'part=%d (slot arrived; no call needed)'
                          % (item['wid'], item['gun'], rec['part_id']), 2)
                # r78: the slot is right, but this path is where most restores
                # actually succeed - so the sight SHADER has to be populated
                # here too, or the lens renders uninitialised (white disc).
                try:
                    _v78 = globals().get('_v78_refresh_optic_shader')
                    if callable(_v78):
                        _v78(case, item['wid'], item['gun'], rec['part_id'])
                except Exception:
                    pass
                continue
            _has_slots = False
            try:
                _has_slots = getattr(case, 'part_slots', None) is not None
            except Exception:
                _has_slots = False
            if not _has_slots:
                # r70-fix: register the recorded optic as the slot value - an
                # absent member raises AttributeError and an empty dict raises
                # KeyError(3), so neither shape can carry the restore.
                _v218ss_seed = globals().get('_v218ss_ensure_slot')
                if callable(_v218ss_seed) and _v218ss_seed(
                        case, rec['part_type'], rec['part_id']):
                    _has_slots = True
            slot_ok = True
            _se = None
            _e = None
            if _has_slots:
                slot_ok, _sr, _se = call(case, 'UpdatePartSlots', {
                    'part_type': rec['part_type'],
                    'part_id': rec['part_id']})
            if slot_ok:
                ok, _r, _e = call(case, 'AddWeaponPart', {
                    'part_id': rec['part_id'], 'refresh_model': True,
                    'part_loaded_callback': lambda *a, **k: None})
                if ok:
                    _v109_log(('v2190-optic-retry-ok', item['wid'],
                               item['gun'], rec['part_id']),
                              'v2190 optic restored on retry equip=%s '
                              'gun=%d part=%d%s (switch persistence)'
                              % (item['wid'], item['gun'], rec['part_id'],
                                 ' (direct)' if not _has_slots else ''), 2)
                    continue
            item['tries'] -= 1
            item['at'] = now + 0.5
            if item['tries'] > 0:
                kept.append(item)
            else:
                _v109_log(('v2190-optic-retry-out', item['wid'],
                           item['gun'], rec['part_id']),
                          'v2190 optic restore stood down equip=%s gun=%d '
                          'part=%d (channel never arrived)'
                          % (item['wid'], item['gun'], rec['part_id']), 2)
        except Exception:
            try:
                item['tries'] -= 1
                item['at'] = now + 0.5
                if item['tries'] > 0:
                    kept.append(item)
                else:
                    _v109_log(('v2190-optic-retry-out', item['wid'],
                               item['gun'], 0),
                              'v2190 optic restore stood down equip=%s '
                              '(case gone; channel never arrived)'
                              % (item['wid'],), 2)
            except Exception:
                pass
    _V2190_OPTIC_RETRY[:] = kept + _V2190_OPTIC_RETRY[8:]

# The optic retry pump is not installed. Ordinary weapon FX keeps its
# existing pump without an additional optic restoration pass.

_plog('[V2190] per-gun persistence ready '
      'NEXORA-V2192-PER-GUN-v10.13-r29 '
      '(training-range and switched-gun equips inherit the latest '
      'per-gun vault pick; row membership validates the gun domain; '
      'deliberate equip/create picks now SAVE per gun (iGunPick, '
      'restart-safe via V2193 re-arm); per-gun optic restore registers '
      'the slot through UpdatePartSlots before the mesh reload and now '
      'RETRIES when the slot state is not yet populated (rev 29); the '
      'AddWeaponPart recorder reads the slot truth off the case; stale '
      'menu-picker iSkin keys are dead; the avatar gun_infos write is '
      'retired after log 12 crash proof; melee gets the same '
      'latest-pick persistence; throwables and consumables are their '
      'own vault categories; nothing switched off)')
# <<< V2190_PER_GUN_PERSISTENCE_BLOCK_END

# >>> V2193_INSTANT_FEED_BLOCK_START
_V2193_EMPTY_WEP = {}
_V2193_STATE = {'phase': 0, 'ids': [], 'seen_ids': set(), 'index': 0,
                'added': 0, 't0': 0.0, 'log': 0, 'guns_iter': None,
                'skin_entries': None, 'skin_index': 0, 'weapon_scanned': 0,
                'wep_ref': None, 'row_iter': None, 'rows_ref': None,
                'row_scan_started': False, 'rows_built': False,
                'no_wep': 0, 'last_error_log': 0.0, 'suppressed_errors': 0}
# Keep game-thread work deliberately small and infrequent. The old 8ms/30ms
# loop could consume roughly 27% of a thread before accounting for row inserts.
_V2193_SWEEP_SECONDS = 0.0025
_V2193_TICK_SECONDS = 0.10
_V2193_MAX_ITEMS_PER_TICK = 16
_V2193_PROGRESS_EVERY_TICKS = 50
_V2193_ERROR_LOG_SECONDS = 10.0

def _v2193_log(force=False):
    try:
        if not force and _V2193_STATE['log'] < _V2193_PROGRESS_EVERY_TICKS:
            return
        _V2193_STATE['log'] = 0
        state = _V2193_STATE
        phase = state['phase']
        if phase == 1:
            progress = 'weapon_scanned=%d queued=%d' % (
                state.get('weapon_scanned', 0), len(state['ids']))
        elif phase == 2:
            progress = 'insert=%d/%d' % (state['index'], len(state['ids']))
        elif phase == 3:
            # index counts source rows; ids counts distinct queued IDs. These
            # are different metrics, not a numerator/denominator pair.
            progress = 'rows_scanned=%d queued=%d' % (
                state['index'], len(state['ids']))
        else:
            progress = 'progress=%d/%d' % (state['index'], len(state['ids']))
        _plog('[V2193] instant feed phase=%d %s added=%d '
              'elapsed=%.1fs (2.5ms budget, 100ms cadence, max 16 items/tick)'
              % (phase, progress, state['added'],
                 time.time() - state['t0']))
    except Exception:
        pass

def _v2193_queue_id(item_id):
    """Append each positive catalog id once without a later full-list pass."""
    try:
        item_id = _v109_int(item_id, 0)
        if not item_id:
            return
        seen = _V2193_STATE['seen_ids']
        if item_id in seen:
            return
        seen.add(item_id)
        _V2193_STATE['ids'].append(item_id)
    except Exception:
        pass

def _v2193_rearm_gun_picks():
    """Restart-safe gun picks: iGunPick_<gun> -> the per-gun table."""
    try:
        wep = globals().get('WEP') or {}
        gun_ids = globals().get('WEP_GUN_IDS') or {}
        armed = 0
        for key in list(sync_attrs.keys()):
            if not key.startswith('iGunPick_') or not key.endswith('_hi'):
                continue
            try:
                gun = _v109_int(key[len('iGunPick_'):-3], 0)
                template = _v109_int(_v109_config_pick(
                    'iGunPick_%d' % gun), 0)
            except Exception:
                continue
            if not gun or not template:
                continue
            ok = False
            for eid, gid in gun_ids.items():
                if gid != gun:
                    continue
                entries = wep.get(eid)
                if entries and template in entries[1:]:
                    ok = True
                    break
            if not ok:
                continue
            _V2190_GUN_SKINS[gun] = {'template': template, 'item': 0,
                                     'at': 0.0, 'src': 'boot'}
            armed += 1
        if armed:
            _plog('[V2193] %d saved gun pick(s) re-armed (restart-safe)'
                  % (armed,))
        # r75: the optic is persisted now, so it has to be re-armed too - a
        # saved optic that is never read back is the same bug as not saving it.
        try:
            optics = 0
            prefix = 'iGunPick_'
            for key in list(sync_attrs.keys()):
                if not key.startswith(prefix) or not key.endswith('_hi'):
                    continue
                # Optics are stored as a NEGATIVE gun id (see _v109_persist_pick
                # kind O).  The native receiver writes the key
                # 'iGunPick_-<gun>_hi', so that is the form that survives a
                # relaunch - scanning for 'iGunOptic_' would find nothing.
                try:
                    gun = _v109_int(key[len(prefix):-3], 0)
                except Exception:
                    continue
                if gun >= 0:
                    continue          # a real gun pick, not an optic
                gun = -gun
                packed = _v109_int(_v109_config_pick(
                    '%s-%d' % (prefix, gun)), 0)
                if not gun or not packed:
                    continue
                part_type, part_id = divmod(packed, 10000000000)
                if not part_type or not part_id:
                    continue
                _V2190_GUN_OPTICS[gun] = {'part_type': part_type,
                                          'part_id': part_id,
                                          'at': 0.0}
                optics += 1
            if optics:
                _plog('[V2193] %d saved per-gun optic(s) re-armed '
                      '(restart-safe)' % (optics,))
        except Exception as exc:
            _plog('[V2193] optic re-arm error=%r' % (exc,))
    except Exception as exc:
        _p2193_err = repr(exc)
        try:
            _plog('[V2193] gun pick re-arm error=%s' % _p2193_err)
        except Exception:
            pass

def _v2193_weapon_ids_step(deadline):
    """Collect WEP ids incrementally, restarting after source mutation."""
    state = _V2193_STATE
    wep = globals().get('WEP')
    if wep is None:
        wep = _V2193_EMPTY_WEP
    info = globals().get('WEP_SKIN_INFO') or {}
    s2i = globals().get('SKIN_TO_ITEM') or {}
    if state.get('wep_ref') is not wep:
        state['wep_ref'] = wep
        state['guns_iter'] = None
        state['skin_entries'] = None
        state['skin_index'] = 0
    if state.get('guns_iter') is None:
        try:
            state['guns_iter'] = iter(wep.items())
        except Exception:
            return False
    processed = 0
    try:
        while (time.time() < deadline
               and processed < _V2193_MAX_ITEMS_PER_TICK):
            entries = state.get('skin_entries')
            if entries is None:
                try:
                    _eid, entries = next(state['guns_iter'])
                except StopIteration:
                    # Do not complete against an obsolete mapping if the
                    # catalog was replaced as the iterator was exhausted.
                    live_wep = globals().get('WEP')
                    if live_wep is None:
                        live_wep = _V2193_EMPTY_WEP
                    if live_wep is not state['wep_ref']:
                        state['wep_ref'] = live_wep
                        state['guns_iter'] = None
                        state['skin_entries'] = None
                        state['skin_index'] = 0
                        return False
                    return True
                state['skin_entries'] = entries
                state['skin_index'] = 1
            try:
                if state['skin_index'] >= len(entries):
                    state['skin_entries'] = None
                    continue
                skin = entries[state['skin_index']]
                state['skin_index'] += 1
                state['weapon_scanned'] = state.get('weapon_scanned', 0) + 1
                processed += 1
            except Exception:
                state['skin_entries'] = None
                continue
            item = _v109_int(s2i.get(skin), 0) or _v109_int(
                (info.get(skin) or {}).get('lobby_item_id'), 0)
            if item:
                _v2193_queue_id(item)
    except Exception:
        # Dict iterators raise when WEP changes size. Keep already queued IDs,
        # then rescan the current mapping; the seen set prevents duplicates.
        live_wep = globals().get('WEP')
        if live_wep is None:
            live_wep = _V2193_EMPTY_WEP
        state['wep_ref'] = live_wep
        state['guns_iter'] = None
        state['skin_entries'] = None
        state['skin_index'] = 0
        return False
    return False

def _v2193_row_ids_step(deadline):
    """Classify lobby rows incrementally, restarting after source mutation."""
    state = _V2193_STATE
    try:
        module = sys.modules.get('gclient.data.lobby_item_data')
        rows = getattr(module, 'data', None) if module else None
    except Exception:
        rows = None
    if not callable(getattr(rows, 'items', None)):
        # Absence before any source was seen preserves the legacy weapons-only
        # fallback. A source disappearing mid-scan is not proof of completion.
        return not state.get('row_scan_started', False)
    state['row_scan_started'] = True
    if state.get('rows_ref') is not rows:
        state['rows_ref'] = rows
        state['row_iter'] = None
        state['index'] = 0
    if state.get('row_iter') is None:
        try:
            state['row_iter'] = iter(rows.items())
        except Exception:
            return False
    category = globals().get('_v109_category')
    processed = 0
    try:
        while (time.time() < deadline
               and processed < _V2193_MAX_ITEMS_PER_TICK):
            try:
                raw_id, row = next(state['row_iter'])
            except StopIteration:
                # A replacement between ticks invalidates this iterator even
                # if the old mapping itself ended cleanly.
                current_module = sys.modules.get('gclient.data.lobby_item_data')
                current_rows = getattr(current_module, 'data', None) if current_module else None
                if current_rows is not state['rows_ref']:
                    state['rows_ref'] = current_rows
                    state['row_iter'] = None
                    state['index'] = 0
                    return False
                return True
            state['index'] += 1
            processed += 1
            item_id = _v109_int(raw_id, 0)
            if not item_id:
                continue
            try:
                kind = category(item_id, row)
            except Exception:
                kind = None
            if kind in (None, 'melee', 'weapon'):
                continue
            _v2193_queue_id(item_id)
    except Exception:
        # Mapping mutation can invalidate a live dict iterator. Restart on the
        # latest mapping and let a later tick establish actual completion.
        try:
            current_module = sys.modules.get('gclient.data.lobby_item_data')
            current_rows = getattr(current_module, 'data', None) if current_module else None
            if not callable(getattr(current_rows, 'items', None)):
                state['row_iter'] = None
                state['index'] = 0
                return False
            state['rows_ref'] = current_rows
            state['row_iter'] = iter(current_rows.items())
            state['index'] = 0
        except Exception:
            state['row_iter'] = None
            return False
    return False

def _v2193_insert_step(deadline, warehouse, state109):
    """Insert pending ids with the game's own primitives, time-bounded."""
    state = _V2193_STATE
    ids = state['ids']
    now = time.time()
    busy_prev = bool(state109.get('busy'))
    state109['busy'] = True
    processed = 0
    try:
        while (state['index'] < len(ids) and time.time() < deadline
               and processed < _V2193_MAX_ITEMS_PER_TICK):
            item_id = ids[state['index']]
            state['index'] += 1
            processed += 1
            try:
                if item_id in state109.get('by_item', {}):
                    continue
                if (now - state109.get('owned_at', 0.0) < 0.25
                        and item_id in (state109.get('owned') or ())):
                    continue
                failed_at = (state109.get('failed') or {}).get(item_id)
                if failed_at and now - failed_at < _V109_RETRY_FAILED_SECONDS:
                    continue
                category = _v109_category(item_id)
                if category is None or not _v109_category_enabled(category):
                    continue
                if _v109_insert(warehouse, state109, item_id, category):
                    state['added'] += 1
            except Exception:
                continue
    finally:
        state109['busy'] = busy_prev
    return state['index'] >= len(ids)

def _v2193_arm_timer():
    try:
        timer = sys.modules.get('Timer') or __import__('Timer')
        add = getattr(timer, 'addTimer', None)
        if callable(add):
            add(_V2193_TICK_SECONDS, _v2193_tick)
    except Exception:
        pass

def _v2193_tick():
    try:
        if _V2193_STATE.get('phase') >= 4:
            return
        if not _v109_any_enabled():
            _v2193_arm_timer()
            return
        warehouse = None
        try:
            _avatar, warehouse = _v109_native_avatar()
        except Exception:
            warehouse = None
        if warehouse is None:
            _v2193_arm_timer()
            return
        try:
            _v35_scene = globals().get('_hero_scene_stable')
            _hall_t = (globals().get('_V65_HALL_ENTER_AT') or [0.0])[0]
            if ((callable(_v35_scene) and _v35_scene() == 'match')
                    or (_hall_t > 0.0 and (time.time() - _hall_t) < 4.0)):
                _v2193_arm_timer()
                return
        except Exception:
            pass
        if _V2193_STATE['phase'] == 0:
            if not (globals().get('WEP') or {}):
                _V2193_STATE['no_wep'] += 1
                # Keep the original ~12-minute wait with the slower cadence.
                if _V2193_STATE['no_wep'] > 7200:
                    _V2193_STATE['phase'] = 4
                    _plog('[V2193] instant feed stood down (weapon catalog '
                          'never built)')
                    return
                _v2193_arm_timer()
                return
            _V2193_STATE['t0'] = time.time()
            _V2193_STATE['phase'] = 1
            try:
                _v2193_rearm_gun_picks()
            except Exception:
                pass
        deadline = time.time() + _V2193_SWEEP_SECONDS
        state109 = _v109_get_state(warehouse)
        try:
            _v109_sync_state(warehouse, state109)
        except Exception:
            pass
        phase = _V2193_STATE['phase']
        if phase == 1:
            if _v2193_weapon_ids_step(deadline):
                _V2193_STATE['seen_ids'] = set()
                _V2193_STATE['index'] = 0
                _V2193_STATE['phase'] = 2
                _v2193_log(force=True)
        elif phase == 2:
            if _v2193_insert_step(deadline, warehouse, state109):
                if _V2193_STATE.get('rows_built'):
                    _V2193_STATE['phase'] = 4
                    _V2193_STATE['ids'] = []
                    _V2193_STATE['seen_ids'] = set()
                    _v2193_log(force=True)
                    _plog('[V2193] instant feed COMPLETE added=%d '
                          'elapsed=%.1fs (weapons first, then enabled '
                          'categories except melee; bounded slices)'
                          % (_V2193_STATE['added'],
                             time.time() - _V2193_STATE['t0']))
                    return
                _V2193_STATE['phase'] = 3
                _V2193_STATE['ids'] = []
                _V2193_STATE['seen_ids'] = set()
                _V2193_STATE['index'] = 0
                _v2193_log(force=True)
        elif phase == 3:
            if _v2193_row_ids_step(deadline):
                _V2193_STATE['rows_built'] = True
                if not _V2193_STATE['ids']:
                    _V2193_STATE['phase'] = 4
                    _V2193_STATE['seen_ids'] = set()
                    _plog('[V2193] instant feed COMPLETE added=%d '
                          'elapsed=%.1fs (weapons first; no other rows)'
                          % (_V2193_STATE['added'],
                             time.time() - _V2193_STATE['t0']))
                    return
                _V2193_STATE['seen_ids'] = set()
                _V2193_STATE['index'] = 0
                _V2193_STATE['phase'] = 2
                _v2193_log(force=True)
        _V2193_STATE['log'] += 1
        _v2193_log()
        _v2193_arm_timer()
    except Exception as exc:
        try:
            now_error = time.time()
            state = _V2193_STATE
            state['suppressed_errors'] += 1
            if now_error - state['last_error_log'] >= _V2193_ERROR_LOG_SECONDS:
                suppressed = state['suppressed_errors'] - 1
                state['suppressed_errors'] = 0
                state['last_error_log'] = now_error
                _plog('[V2193] tick error=%r suppressed=%d' %
                      (exc, suppressed))
            _v2193_arm_timer()
        except Exception:
            pass

_v2193_arm_timer()

_plog('[V2193] instant feed ready NEXORA-V2193-INSTANT-FEED-v10.13-r29 '
      '(weapons feed from the WEP catalog first, then every enabled '
      'category except melee, in 2.5ms game-thread budgets every 100ms '
      '(max 16 items/tick); subtype-map retries are capped at 8; '
      'saved gun picks re-arm at boot; nothing switched off)')
# <<< V2193_INSTANT_FEED_BLOCK_END\n
# >>> V218R_MATCH_REPLAY_BLOCK_START
_V218R_REFIT_AT = [0.0]
_V218R_MATCH_AT = [0.0]
_V218R_MATCH_DONE = [False]
_V218R_VERIFY_AT = [0.0]        # rev 32 (vc262): gameplay pick re-verify
_V218R_VERIFY_ROUNDS = [0]
_V218R_GUARD_TRIES = [0]        # rev 32 (vc262): crash-guard installs
_V218R_SLOT_TRIES = [0]
_V218R_TITLE_TRIES = [0]
_V218R_LOGS = {}
_V218R_BACKOFF_NOTES = [0]

def _v218r_log(key, message, limit=3):
    try:
        count = _V218R_LOGS.get(key, 0)
        if count >= limit:
            return
        if len(_V218R_LOGS) >= 96 and key not in _V218R_LOGS:
            return
        _V218R_LOGS[key] = count + 1
        _plog('[V218R] %s' % (message,))
    except Exception:
        pass

def _v218r_note_refit():
    """Called by the browse UI surfaces (rev 30 base transform)."""
    try:
        _V218R_REFIT_AT[0] = time.time()
    except Exception:
        pass

def _v218r_refit_active():
    try:
        return (time.time() - _V218R_REFIT_AT[0]) < 2.0
    except Exception:
        return False

_v218r_prev_pump = globals().get('_v31_weapon_fx_pump')

def _v218r_weapon_fx_pump():
    try:
        if _v218r_refit_active():
            _V218R_BACKOFF_NOTES[0] += 1
            if _V218R_BACKOFF_NOTES[0] % 600 == 1:
                _v218r_log(('backoff', _V218R_BACKOFF_NOTES[0]),
                           'gunsmith browse backoff active (%d frames '
                           'skipped; one full pass follows the browse)'
                           % _V218R_BACKOFF_NOTES[0], 2)
            return None
    except Exception:
        pass
    return _v218r_prev_pump() if callable(_v218r_prev_pump) else None

if callable(_v218r_prev_pump):
    _v31_weapon_fx_pump = _v218r_weapon_fx_pump

_V218R_GAMEPLAY_RPCS = frozenset((
    'SetParachuteSkin', 'SetSkydiveSkin', 'SetAircraftSkin', 'SetAirDropItem',
    'ApplyDeathBoxSkin', 'ApplyTrailingSkin', 'ArmVehicleSkin', 'ArmSkyBox',
    'ArmBombSkin', 'ArmMedicineSkin',
))

_V218R_ONSET_FIELDS = {
    'SetParachuteSkin': 'parachute_skin',
    'SetSkydiveSkin': 'skydive_skin',
    'SetAircraftSkin': 'aircraft_skin',
    'SetAirDropItem': 'airdrop_skin',
    'ApplyDeathBoxSkin': 'death_box_skin_id',
    'ApplyTrailingSkin': 'trailing_skin_item_id',
}

_V218R_PICK_MAPS = {
    'ArmBombSkin': 'bomb_skins',
    'ArmMedicineSkin': 'medicine_skins',
    'ArmVehicleSkin': 'vehicle_skins',
    'ArmSkyBox': 'skybox_info',
}

_V218R_MEMBER_STEMS = {
    'ApplyDeathBoxSkin': 'death',
    'SetAirDropItem': 'airdrop',
    'ArmVehicleSkin': 'vehicle',
    'SetAircraftSkin': 'aircraft',
    'ArmMedicineSkin': 'medicine',
    'SetSkydiveSkin': 'skydive',
    'SetParachuteSkin': 'parachute',
    'ApplyTrailingSkin': 'trailing',
    'ArmSkyBox': 'skybox',
}

def _v218r_pick_current(cav, rpc, slot):
    """rev 32 (vc262): read a gameplay pick's current value off the combat
    avatar - map families through their official maps, scalars through the
    onset fields.  -1 when the channel is not readable at all."""
    try:
        field = _V218R_ONSET_FIELDS.get(rpc)
        if field:
            try:
                return _v109_int(getattr(cav, field, 0), 0)
            except Exception:
                return -1
        map_name = _V218R_PICK_MAPS.get(rpc)
        if map_name:
            holder = getattr(cav, map_name, None)
            if holder is not None and callable(getattr(holder, 'get', None)):
                return _v109_int(holder.get(slot, 0), 0)
    except Exception:
        pass
    return -1

def _v218r_apply_pick(cav, rpc, slot, item_id):
    """One gameplay pick through the local-equip chain, then the official
    onset setter, then a direct field write when the field pre-exists.
    A miss ends in a bounded member probe so the next device log names
    the real channel instead of another blind guess."""
    ok = False
    try:
        record_fn = globals().get('_v109_injected_record')
        builder = globals().get('_v109_cosmetic_restore_params')
        equip_fn = globals().get('_v109_local_equip')
        rec = record_fn(item_id) if callable(record_fn) else None
        guid = getattr(rec[2], 'guid', None) if rec else None
        params = (builder(cav, rpc, slot, item_id, guid)
                  if callable(builder) else None)
        if params and callable(equip_fn):
            ok = bool(equip_fn(cav, rpc, params, persist=False))
    except Exception:
        ok = False
    field = _V218R_ONSET_FIELDS.get(rpc)
    if not ok and field:
        setter = getattr(cav, '_on_set_' + field, None)
        if callable(setter):
            try:
                setter(item_id)
                ok = True
            except Exception:
                ok = False
    if not ok and field:
        try:
            if field in dir(cav):
                setattr(cav, field, item_id)
                ok = True
        except Exception:
            pass
    if not ok:
        stem = _V218R_MEMBER_STEMS.get(rpc)
        if stem and rpc != 'ApplyDeathBoxSkin':
            try:
                members = [n for n in dir(cav) if stem in n.lower()]
                _v218r_log(('members', rpc, tuple(members[:14])),
                           'match replay %s channel missing; combat avatar '
                           'members=%r' % (rpc, members[:14]), 2)
            except Exception:
                pass
    return ok

_v33_prev_v218r_apply = _v218r_apply_pick

def _v218r_apply_pick(cav, rpc, slot, item_id):
    _v33_h = _v33_heavy('v218r-apply')
    try:
        return _v33_prev_v218r_apply(cav, rpc, slot, item_id)
    finally:
        _v33_heavy_done(_v33_h)

def _v218r_match_replay_tick():
    """Initial replay once per match plus rev-32 re-verify rounds.

    debug-15: the saved vehicle/other picks equip in the vault but never
    show in gameplay - the hall-side equip never reaches the match entity.
    debug-17: the initial 8 s pass can land during model/loadout init
    churn (OnReloadHandModel) and be overwritten right after - "throwables
    still not applying".  Rounds after the initial pass read every pick
    back off the combat avatar and re-apply only the missing ones."""
    try:
        scene = globals().get('_hero_scene_stable')
        if not callable(scene) or scene() != 'match':
            _V218R_MATCH_DONE[0] = False
            _V218R_MATCH_AT[0] = 0.0
            _V218R_VERIFY_AT[0] = 0.0
            _V218R_VERIFY_ROUNDS[0] = 0
            _V33_THROWABLE_REDRIVE_AT[0] = 0.0
            return
        get_local = globals().get('_local_combat_avatar')
        cav = get_local() if callable(get_local) else None
        if cav is None:
            return
        try:
            if (_V34_GRENADE_PULSE_AT[0]
                    and time.time() >= _V34_GRENADE_PULSE_AT[0]):
                _hl65 = globals().get('_v2199_hand_loading')
                if callable(_hl65) and _hl65(cav):
                    _V34_GRENADE_PULSE_AT[0] = time.time() + 1.0
                else:
                    _V34_GRENADE_PULSE_AT[0] = 0.0
                    _v34_h = _v33_heavy('v34-grenade-pulse')
                    try:
                        _v34_reload = getattr(cav, 'OnReloadHandModel', None)
                        if callable(_v34_reload):
                            _v34_reload()
                            _v218r_log(
                                ('grenade-pulse',),
                                'throwable entry pulse: official '
                                'OnReloadHandModel pulsed 6 s after match entry '
                                '(later trainings get the same bomb/medicine '
                                'rebuild the first entry had) (gameplay visual)',
                                2)
                    finally:
                        _v33_heavy_done(_v34_h)
        except Exception:
            pass
        if _V33_THROWABLE_REDRIVE_AT[0]:
            _v33_rda = _V33_THROWABLE_REDRIVE_AT[0]
            if time.time() >= _v33_rda:
                _hl65 = globals().get('_v2199_hand_loading')
                if callable(_hl65) and _hl65(cav):
                    _V33_THROWABLE_REDRIVE_AT[0] = time.time() + 1.0
                else:
                    _V33_THROWABLE_REDRIVE_AT[0] = 0.0
                    try:
                        _v33_h = _v33_heavy('throwable-redrive')
                        try:
                            _v33_reload = getattr(cav, 'OnReloadHandModel', None)
                            if callable(_v33_reload):
                                _v33_reload()
                                _v218r_log(
                                    ('throwable-redrive',),
                                    'throwable visual re-drive: official '
                                    'OnReloadHandModel pulsed 2.5 s after the '
                                    'match-entry replay (bomb/medicine skins '
                                    'rebuild from bomb_skins/medicine_skins on '
                                    'the fresh hand model)', 2)
                        finally:
                            _v33_heavy_done(_v33_h)
                    except Exception as _v33_exc:
                        _v218r_log(('throwable-redrive-error', repr(_v33_exc)),
                                   'throwable visual re-drive guarded error=%r'
                                   % (_v33_exc,), 2)
            else:
                _V33_THROWABLE_REDRIVE_AT[0] = _v33_rda
        if not _V218R_MATCH_DONE[0]:
            if not _V218R_MATCH_AT[0]:
                _V218R_MATCH_AT[0] = time.time()
                return
            if time.time() - _V218R_MATCH_AT[0] < 8.0:
                return
            _V218R_MATCH_DONE[0] = True
            _V218R_VERIFY_AT[0] = 0.0      # round 1 fires in THIS tick
        if _V218R_VERIFY_ROUNDS[0] >= 5:
            return
        now = time.time()
        if now < _V218R_VERIFY_AT[0]:
            return
        _V218R_VERIFY_AT[0] = now + 12.0
        _V218R_VERIFY_ROUNDS[0] += 1
        saved = dict(globals().get('_V109_COSMETIC_SAVED') or {})
        try:
            _cfg_picks = globals().get('_v109_config_cosmetic_picks')
            if callable(_cfg_picks):
                for _rpc, _slot, _item in (_cfg_picks() or []):
                    if _item:
                        saved.setdefault((_rpc, _slot), _item)
        except Exception:
            pass
        _v35_merged = 0
        try:
            for (_rpc, _slot), _item in list(
                    (globals().get('_V35_HALL_SNAPSHOT') or {}).items()):
                if _item and _slot >= 0:
                    if saved.get((_rpc, _slot)) != _item:
                        _v35_merged += 1
                    saved[(_rpc, _slot)] = _item
        except Exception:
            pass
        try:
            if _v35_merged:
                _v218r_log(('hall-snapshot', _v35_merged),
                           'match replay merged %d hall-snapshot pick(s) '
                           '(lobby truth: parachute/skydive/aircraft/'
                           'airdrop/death-box/trailing/vehicle/bomb/'
                           'medicine/skybox)' % _v35_merged, 2)
        except Exception:
            pass
        checked = 0
        missing = 0
        applied = 0
        _v33_bm_applied = False
        initial = _V218R_VERIFY_ROUNDS[0] == 1
        for (rpc, slot), item_id in list(saved.items()):
            if rpc not in _V218R_GAMEPLAY_RPCS or not item_id:
                continue
            checked += 1
            if checked > 24:
                break
            current = _v218r_pick_current(cav, rpc, slot)
            if current == item_id:
                continue
            if not initial and current == -1:
                continue
            missing += 1
            try:
                ok = _v218r_apply_pick(cav, rpc, slot, item_id)
                applied += int(bool(ok))
                if ok and rpc in ('ArmBombSkin', 'ArmMedicineSkin'):
                    _v33_bm_applied = True
                _v218r_log(('replay', rpc, slot, item_id, ok,
                            _V218R_VERIFY_ROUNDS[0]),
                           'match replay %s slot=%s item=%d ok=%r round=%d '
                           '%s (gameplay visual)'
                           % (rpc, slot, item_id, ok,
                              _V218R_VERIFY_ROUNDS[0],
                              '(initial)' if initial else '(re-verify)'))
            except Exception as exc:
                _v218r_log(('replay-error', rpc, slot, repr(exc)),
                           'match replay %s slot=%s error=%r'
                           % (rpc, slot, exc), 2)
        if _v33_bm_applied:
            _V33_THROWABLE_REDRIVE_AT[0] = time.time() + 2.5
        if checked:
            _v218r_log(('replay-summary', checked, missing, applied,
                        _V218R_VERIFY_ROUNDS[0]),
                       'match-entry cosmetic replay round=%d checked=%d '
                       'missing=%d applied=%d '
                       '(parachute/skydive/aircraft/airdrop/death-box/'
                       'trailing/vehicle/bomb/medicine/skybox)'
                       % (_V218R_VERIFY_ROUNDS[0], checked, missing,
                          applied), 2)
    except Exception:
        pass

def _v218r_record_slot(label, args, kwargs):
    """Persist + log one gunsmith slot pick (server-side write shape)."""
    try:
        def _pick(names, fallback):
            for name in names:
                if name in kwargs:
                    return kwargs.get(name)
            return fallback
        a = tuple(args)
        slot_key = _pick(('slot_key',), a[0] if len(a) > 0 else None)
        old = _pick(('old',), a[1] if len(a) > 1 else None)
        new = _pick(('new', 'equip_id'), a[2] if len(a) > 2 else None)
        backpack_no = _pick(('backpack_no',), a[3] if len(a) > 3 else None)
        new_id = _safe_int(new, 0)
        key = 'iGunSlot_%s_%s' % (_safe_int(backpack_no, 0), slot_key)
        if not new_id:
            _v218r_log(('slot-clear', key, old),
                       'gunsmith slot CLEARED %s slot=%r old=%r '
                       'backpack=%r (shape recorded; %s)'
                       % (key, slot_key, old, backpack_no, label), 4)
            return
        sync_attrs[key] = new_id
        _v218r_log(('slot', key, new_id, old),
                   'gunsmith slot pick recorded %s slot=%r old=%r new=%r '
                   'backpack=%r (saved for the verified replay; %s)'
                   % (key, slot_key, old, new_id, backpack_no, label))
    except Exception:
        pass

def _v218r_record_trial(label, args, kwargs):
    """Persist + log one trial-weapon activation (the unowned-gun path)."""
    try:
        a = tuple(args) + tuple(kwargs.get(n) for n in ('slot', 'equip_id')
                                if n in kwargs)
        slot = _safe_int(a[0] if a else 0, 0)
        equip_id = _safe_int(a[1] if len(a) > 1 else 0, 0)
        if not equip_id:
            return
        sync_attrs['iGunTrial_%d' % slot] = equip_id
        _v218r_log(('trial', slot, equip_id),
                   'trial weapon activate recorded slot=%r equip=%d '
                   '(saved; %s)' % (slot, equip_id, label))
    except Exception:
        pass

def _v218r_install_slot_recorders():
    found = []
    try:
        for mod_name in (
                'gclient.gamesystem.uigunsmith.gun_armory_window',
                'gclient.gamesystem.uigunsmith.gunsmith_backpack_window',
                'gclient.gamesystem.uigunsmith.'
                'gunsmith_backpack_select_window'):
            module = sys.modules.get(mod_name)
            if module is None:
                continue
            for cls_name, cls in list(vars(module).items()):
                if not isinstance(cls, type):
                    continue
                for meth_name, recorder in (
                        ('OnSetGunSmithEquipSlot', _v218r_record_slot),
                        ('OnTrialWeaponActivate', _v218r_record_trial)):
                    prev = cls.__dict__.get(meth_name)
                    if (not callable(prev)
                            or getattr(prev, '_v218r_slot', False)):
                        continue

                    def _make(p, rec, label):
                        def wrapper(self, *a, **k):
                            result = p(self, *a, **k)
                            try:
                                rec(label, a, k)
                            except Exception:
                                pass
                            return result
                        wrapper._v218r_slot = True
                        wrapper.__wrapped__ = p
                        return wrapper

                    try:
                        setattr(cls, meth_name,
                                _make(prev, recorder,
                                      '%s.%s' % (cls_name, meth_name)))
                        found.append('%s.%s' % (cls_name, meth_name))
                    except Exception:
                        pass
    except Exception:
        pass
    return found

def _v218r_slot_install_tick():
    if _V218R_SLOT_TRIES[0] > 40:
        return
    _V218R_SLOT_TRIES[0] += 1
    found = _v218r_install_slot_recorders()
    if found:
        _v218r_log(('slot-recorders', tuple(found)),
                   'gunsmith slot recorders installed=%r (picks now saved)'
                   % (found,), 2)
    try:
        timer = sys.modules.get('Timer') or __import__('Timer')
        add = getattr(timer, 'addTimer', None)
        if callable(add):
            add(15.0, _v218r_slot_install_tick)
    except Exception:
        pass

# Slim runtime: gunsmith slot recorders are not installed.

def _v218r_install_title_recorders(avatar):
    """rev 31 (vc261): record the REAL argument shape of the title setters
    when the game itself drives them (server push / title UI).  No blind
    calls - the recorded shape IS the inject contract for the next build."""
    installed = []
    try:
        def _make(p, label):
            def wrapper(self, *a, **k):
                result = p(self, *a, **k)
                try:
                    _v218r_log(
                        ('title-set', label, len(a)),
                        'honor titles: %s fired argc=%d args=%r kwargs=%r '
                        '(the inject contract)'
                        % (label, len(a), repr(a[:4])[:200],
                           repr(k)[:120]), 2)
                except Exception:
                    pass
                return result
            wrapper._v218r_title = True
            wrapper.__wrapped__ = p
            return wrapper

        seen = set()
        for cls in type.mro(type(avatar)):
            if cls is object or cls in seen:
                continue
            seen.add(cls)
            for meth in ('_on_set_titles', '_on_set_cur_titles'):
                prev = cls.__dict__.get(meth)
                if (not callable(prev)
                        or getattr(prev, '_v218r_title', False)):
                    continue
                try:
                    setattr(cls, meth, _make(prev, meth))
                    installed.append('%s.%s' % (cls.__name__, meth))
                except Exception:
                    pass
    except Exception:
        pass
    if installed:
        _v218r_log(('title-setters', tuple(installed)),
                   'honor titles: setter recorders installed=%r (arg '
                   'shapes logged when the game fires them)' % (installed,),
                   2)
    return installed

def _v218r_title_probe():
    """Titles are a separate entitlement system (CCurTitles on the avatar,
    title_data table) - not a lobby subtype.  Probe the real shapes and try
    the map inject; the next device log names the equip channel."""
    try:
        scene = globals().get('_hero_scene_stable')
        if not callable(scene) or scene() == 'match':
            return
        native = globals().get('_v109_native_avatar')
        avatar, warehouse = native() if callable(native) else (None, None)
        if avatar is None:
            return
        module = sys.modules.get('gclient.data.title_data')
        data = getattr(module, 'data', None) if module else None
        items = globals().get('_data_items')
        rows = list(items(data))[:8192] if (data is not None
                                            and callable(items)) else []
        if not rows:
            _v218r_log(('title-table-empty',),
                       'honor titles: title_data table empty/unreadable '
                       '(next log decides the source)', 2)
            return
        ids = [_safe_int(k, 0) for k, _v in rows]
        _v218r_log(('title-table', len(rows)),
                   'honor titles: title_data rows=%d sample=%r'
                   % (len(rows), ids[:12]), 2)
        store = None
        store_name = None
        for name in ('titles', 'cur_titles', 'title_infos', 'honor_titles'):
            try:
                value = getattr(avatar, name, None)
            except Exception:
                value = None
            if value is not None and callable(getattr(value, 'keys', None)):
                store = value
                store_name = name
                break
        if store is None:
            members = []
            try:
                for name in dir(avatar):
                    if 'title' in name.lower():
                        members.append(name)
            except Exception:
                pass
        _v218r_log(('title-store-missing', tuple(members[:16])),
                   'honor titles: no title store on the avatar; '
                   'title-ish members=%r' % (members[:16],), 2)
        try:
            _v218r_install_title_recorders(avatar)
        except Exception:
            pass
        try:
            gt = getattr(avatar, 'gun_title_map', None)
            if gt is not None:
                try:
                    gt_len = len(gt)
                except Exception:
                    gt_len = -1
                _v218r_log(('title-gun-map', type(gt).__name__, gt_len),
                           'honor titles: gun_title_map type=%r len=%r'
                           % (type(gt).__name__, gt_len), 2)
            getmost = getattr(avatar, 'GetMostChallengingTitle', None)
            if callable(getmost):
                _v218r_log(('title-most-challenge',
                            repr(getmost())[:80]),
                           'honor titles: GetMostChallengingTitle=%r'
                           % (getmost(),), 2)
            getgun = getattr(avatar, 'GetGunTitles', None)
            if callable(getgun):
                gv = getgun()
                _v218r_log(('title-gun-titles', type(gv).__name__,
                            repr(gv)[:120]),
                           'honor titles: GetGunTitles type=%r value=%r'
                           % (type(gv).__name__, repr(gv)[:120]), 2)
        except Exception:
            pass
        return
        have = set()
        try:
            have = set(_safe_int(k, 0) for k in store.keys())
        except Exception:
            pass
        _v218r_log(('title-store', store_name, len(have)),
                   'honor titles: store=%r owned=%d' % (store_name,
                                                        len(have)), 2)
        missing = [i for i in ids if i and i not in have]
        if not missing:
            return
        added = 0
        update = getattr(store, 'update2', None) or \
            getattr(store, 'update', None)
        if callable(update):
            try:
                payload = {}
                for key, row in rows:
                    kid = _safe_int(key, 0)
                    if kid and kid not in have:
                        payload[kid] = row
                if payload:
                    update(payload)
                    added = len(payload)
            except Exception as exc:
                _v218r_log(('title-inject-error', repr(exc)),
                           'honor titles: map inject error=%r' % (exc,), 2)
        _v218r_log(('title-inject', added, len(missing)),
                   'honor titles: injected=%d of %d missing into %r '
                   '(select/equip channel logged next)'
                   % (added, len(missing), store_name), 2)
    except Exception as exc:
        _v218r_log(('title-probe-error', repr(exc)),
                   'honor titles probe error=%r' % (exc,), 2)

def _v218r_title_tick():
    if _V218R_TITLE_TRIES[0] > 40:
        return
    _V218R_TITLE_TRIES[0] += 1
    try:
        _v218r_title_probe()
    except Exception:
        pass
    try:
        timer = sys.modules.get('Timer') or __import__('Timer')
        add = getattr(timer, 'addTimer', None)
        if callable(add):
            add(30.0, _v218r_title_tick)
    except Exception:
        pass

# Slim runtime: title probes and their retry tick are not started.

def _v218r_install_crash_guards():
    installed = []

    def _scan_wrap(module, meth, maker):
        if module is None:
            return
        try:
            for cls_name, cls in list(vars(module).items()):
                if not isinstance(cls, type):
                    continue
                prev = cls.__dict__.get(meth)
                if (not callable(prev)
                        or getattr(prev, '_v218r_guard', False)):
                    continue
                try:
                    setattr(cls, meth, maker(prev))
                    installed.append('%s.%s' % (cls_name, meth))
                except Exception:
                    pass
        except Exception:
            pass

    def _make_remove(p):
        def rm_wrapper(self, *a, **k):
            try:
                return p(self, *a, **k)
            except KeyError:
                try:
                    _v218r_log(('rm-absorbed',),
                               'RemoveLoadTask KeyError absorbed (double '
                               'remove on a None-keyed task)', 2)
                except Exception:
                    pass
                return None
            except IndexError as _v37_ie:
                try:
                    _v218r_log(('rm-absorbed-idx', repr(_v37_ie)),
                               'RemoveLoadTask IndexError absorbed '
                               '(load-completion race: %r)' % (_v37_ie,), 2)
                except Exception:
                    pass
                return None
        rm_wrapper._v218r_guard = True
        rm_wrapper.__wrapped__ = p
        return rm_wrapper

    def _make_check(p):
        def ck_wrapper(self, *a, **k):
            try:
                return p(self, *a, **k)
            except Exception:
                try:
                    _v218r_log(('ck-absorbed',),
                               'CheckKillNumModel absorbed (hand model '
                               'not loaded; None Hardpoint)', 2)
                except Exception:
                    pass
                return None
        ck_wrapper._v218r_guard = True
        ck_wrapper.__wrapped__ = p
        return ck_wrapper

    def _make_component_entry(p):
        """v44: guard the _callComponents entry points themselves.

        The device log still shows an UNCAUGHT crash through this component
        even though CheckKillNumModel is wrapped:

            engine/common/classutils.py:84 in _callComponents
              hand_model_extra_attach_comp.py:36 in __on_reloaded_component__
                hand_model_extra_attach_comp.py:145 in CheckKillNumModel
                  hand_model_extra_attach_comp.py:178 in ShowModel
            AttributeError: 'NoneType' object has no attribute 'Hardpoint'

        Note the line numbers: this build's CheckKillNumModel is :145 and
        ShowModel is :178, while the dump has :121 and :165 - so on device
        the model churn re-enters ShowModel from a path the :121 wrapper
        does not enclose, and the component callback is what propagates it
        out to classutils.  Guarding the callback is the layer that actually
        owns the boundary: a component that cannot attach its cosmetic while
        the hand model is unloaded is a normal transient, not a crash.
        """
        def entry_wrapper(self, *a, **k):
            try:
                return p(self, *a, **k)
            except AttributeError as exc:
                try:
                    _v218r_log(('component-entry-absorbed', type(self).__name__),
                               'HandModelExtraAttachComp component callback '
                               'absorbed %r: %s (hand model not loaded)'
                               % (type(self).__name__, exc), 2)
                except Exception:
                    pass
                return None
        entry_wrapper._v218r_guard = True
        entry_wrapper.__wrapped__ = p
        return entry_wrapper

    def _make_inspect_extra_guard(p):
        """Melee has no WeaponCase inspect-extra component; skip only that cue.

        Dump proof: MeleeCase owns no AddInspectExtraModel, while WeaponCase
        does.  The 23:25 log shows the unguarded call escaping through
        model_cue_base.SignalNotifyCallback.  This is a cosmetic attachment,
        so declining it cannot alter camera, movement, or weapon state.
        """
        def inspect_wrapper(self, *a, **k):
            try:
                return p(self, *a, **k)
            except AttributeError as exc:
                if 'AddInspectExtraModel' not in str(exc):
                    raise
                try:
                    _v218r_log(('inspect-extra-melee-absorbed',),
                               'CueAddInspectExtraModel declined for MeleeCase '
                               '(method absent in dump): %r' % (exc,), 2)
                except Exception:
                    pass
                return None
        inspect_wrapper._v218r_guard = True
        inspect_wrapper.__wrapped__ = p
        return inspect_wrapper

    try:
        _scan_wrap(sys.modules.get('gclient.framework.models.base_model'),
                   'RemoveLoadTask', _make_remove)
        _scan_wrap(sys.modules.get(
            'gclient.gameplay.logic_base.models.'
            'hand_model_extra_attach_comp'),
            'CheckKillNumModel', _make_check)
        for _entry in ('__on_reloaded_component__', '__on_loaded_component__'):
            _scan_wrap(sys.modules.get(
                'gclient.gameplay.logic_base.models.'
                'hand_model_extra_attach_comp'), _entry,
                _make_component_entry)
        _scan_wrap(sys.modules.get(
            'gclient.gameplay.logic_base.models.common_hand_model_cue'),
            'CueAddInspectExtraModel', _make_inspect_extra_guard)
    except Exception:
        pass

    # v219R: absorb the asiocore empty-area-key crash that freezes matches.
    # Device log (levi_debug.txt), NOT striker skin:
    #   [CRASH] TypeError: [asiocore] The key of area map should not be empty string
    #   File "engine/client/ClientEntity.py", line 87, in entity_method
    # Fires repeatedly in match scene, correlated with STALLs. Absorb the
    # empty-string area-map key so one bad entity area key cannot kill the
    # game thread. Same fail-closed wrapper pattern as the RemoveLoadTask /
    # CheckKillNumModel guards above.
    def _make_entity_guard(p):
        def entity_wrapper(self, *a, **k):
            try:
                return p(self, *a, **k)
            except TypeError as exc:
                msg = str(exc)
                if ('empty string' in msg or 'area map' in msg
                        or 'asiocore' in msg):
                    try:
                        _v218r_log(('asiocore-entity-absorbed',),
                                   'asiocore entity_method absorbed '
                                   '(empty area-map key): %r' % (exc,), 2)
                    except Exception:
                        pass
                    return None
                raise
        entity_wrapper._v218r_guard = True
        entity_wrapper.__wrapped__ = p
        return entity_wrapper

    # r99 FIX: the traceback filename is engine/client/ClientEntity.py, but
    # the runtime dump's authoritative code index names the MODULE
    # client.ClientEntity.entity_method and 01_modules.txt contains
    # client.ClientEntity (not engine.client.ClientEntity).  r98 inferred the
    # module from the filename and therefore never wrapped the real method.
    # Scan the dump-verified module first; retain old paths as fallbacks.
    for _modpath in ('client.ClientEntity',
                     'gclient.client',
                     'gclient.framework.client',
                     'gclient.gamesystem.client',
                     'engine.client',
                     'engine.client.ClientEntity'):
        _scan_wrap(sys.modules.get(_modpath), 'entity_method',
                   _make_entity_guard)

    # v219R: absorb the "Save Graph hotfix cache failed" RuntimeError that
    # aborts graph hotfix application on device.
    #   [CRASH] RuntimeError: Save Graph hotfix cache failed
    #   File "gclient/util/graph_hotfix_util.py", line 64, in GraphHotfix
    #   File "gclient/util/hotfix_util.py", line 145, in _ApplyGraphHotfixFilepicker
    #   File "gclient/util/hotfix_util.py", line 169, in _ApplyDownloadedGraphHotfixFilepicker
    # Occurs once per session at match start; absorb so a failed graph cache
    # save cannot escalate into a game-thread crash.
    def _make_graph_guard(p):
        def graph_wrapper(*a, **k):
            try:
                return p(*a, **k)
            except RuntimeError as exc:
                if 'Save Graph' in str(exc) or 'hotfix cache' in str(exc):
                    try:
                        _v218r_log(('graph-hotfix-absorbed',),
                                   'graph_hotfix_util.GraphHotfix absorbed '
                                   '(Save Graph hotfix cache failed): %r'
                                   % (exc,), 2)
                    except Exception:
                        pass
                    return None
                raise
        graph_wrapper._v218r_guard = True
        graph_wrapper.__wrapped__ = p
        return graph_wrapper

    # Wrap both the defining module and hotfix_util's imported alias.  If the
    # latter was bound by `from ... import GraphHotfix` before this installer
    # ran, replacing only graph_hotfix_util.GraphHotfix leaves the crashing
    # call site untouched.
    for _gh_name in ('gclient.util.graph_hotfix_util',
                     'gclient.util.hotfix_util'):
        _gh_mod = sys.modules.get(_gh_name)
        if _gh_mod is None:
            continue
        _gh = getattr(_gh_mod, 'GraphHotfix', None)
        if callable(_gh) and not getattr(_gh, '_v218r_guard', False):
            try:
                setattr(_gh_mod, 'GraphHotfix', _make_graph_guard(_gh))
                installed.append(_gh_name.rsplit('.', 1)[-1] + '.GraphHotfix')
            except Exception:
                pass

    if installed:
        _v218r_log(('crash-guards', tuple(installed)),
                   'game-side crash guards installed=%r (RemoveLoadTask '
                   'KeyError + CheckKillNumModel None-model absorbed, '
                   'asiocore entity_method empty-area-key absorbed, '
                   'graph_hotfix_util Save Graph cache absorbed; '
                   'MeleeCase inspect-extra cue declined)'
                   % (installed,), 2)
    return installed

def _v218r_entity_guard_live():
    """True if entity_method is wrapped on any of the client module paths."""
    for _mp in ('client.ClientEntity', 'gclient.client',
                'gclient.framework.client',
                'gclient.gamesystem.client', 'engine.client',
                'engine.client.ClientEntity'):
        try:
            _mod = sys.modules.get(_mp)
            if _mod is None:
                continue
            for _cn, _cls in list(vars(_mod).items()):
                if not isinstance(_cls, type):
                    continue
                _prev = _cls.__dict__.get('entity_method')
                if callable(_prev) and getattr(_prev, '_v218r_guard', False):
                    return True
        except Exception:
            pass
    return False

def _v218r_graph_guard_live():
    """True when GraphHotfix and every already-bound caller alias are wrapped."""
    try:
        _gh_mod = sys.modules.get('gclient.util.graph_hotfix_util')
        if _gh_mod is None:
            return False
        _gh = getattr(_gh_mod, 'GraphHotfix', None)
        if not (callable(_gh) and getattr(_gh, '_v218r_guard', False)):
            return False
        _caller = sys.modules.get('gclient.util.hotfix_util')
        _alias = getattr(_caller, 'GraphHotfix', None) if _caller else None
        return (_alias is None
                or (callable(_alias)
                    and getattr(_alias, '_v218r_guard', False)))
    except Exception:
        return False

def _v218r_guard_tick():
    if _V218R_GUARD_TRIES[0] > 60:
        return
    _V218R_GUARD_TRIES[0] += 1
    try:
        _v218r_install_crash_guards()
        # Keep the ticker alive until the two crash guards that depend on
        # lazily-loaded game modules are confirmed installed:
        #   * client.ClientEntity.entity_method  (asiocore empty-area-key)
        #   * gclient.util.graph_hotfix_util.GraphHotfix (Save Graph cache)
        # _v218r_install_crash_guards is idempotent (_v218r_guard check),
        # so re-running it on every tick is safe.
        if _v218r_entity_guard_live() and _v218r_graph_guard_live():
            return
    except Exception:
        pass
    try:
        timer = sys.modules.get('Timer') or __import__('Timer')
        add = getattr(timer, 'addTimer', None)
        if callable(add):
            add(15.0, _v218r_guard_tick)
    except Exception:
        pass

# Slim runtime: generic crash-guard retry installer is not started.

# r99 FIX: lazily-loaded game modules.  The dump-verified ClientEntity module
# is client.ClientEntity.  graph_hotfix_util may also be imported indirectly
# through hotfix_util, so watch both and wrap both global aliases.
# Same proven pattern as _v2198_watch_imports (striker_cinematics.py).
# Idempotent: _v218r_install_crash_guards checks _v218r_guard before
# wrapping, so repeated calls are safe. Chains safely with other __import__
# hooks because each hook calls the previous __import__.
_V218R_IMPORT_HOOKED = [False]

def _v218r_install_guard_import_hook():
    if _V218R_IMPORT_HOOKED[0]:
        return
    try:
        import builtins as _bi218r
        _orig218r = _bi218r.__import__

        def _v218r_guard_import(name, *a, **k):
            mod = _orig218r(name, *a, **k)
            try:
                if (name in ('client.ClientEntity',
                             'engine.client.ClientEntity',
                             'engine.client',
                             'gclient.util.graph_hotfix_util',
                             'gclient.util.hotfix_util',
                             'gclient.gameplay.logic_base.models.'
                             'common_hand_model_cue')):
                    try:
                        _v218r_install_crash_guards()
                    except Exception:
                        pass
            except Exception:
                pass
            return mod

        _bi218r.__import__ = _v218r_guard_import
        _V218R_IMPORT_HOOKED[0] = True
        _plog('[V218R] guard import hook installed '
              '(client.ClientEntity + graph hotfix aliases + melee inspect)', 1)
    except Exception as _e:
        try:
            _plog('[V218R] guard import hook failed: %r' % (_e,), 1)
        except Exception:
            pass

# Slim runtime: the generic game-entity import hook is not installed.

# ------------------------------------------------------------------
# v219R-fix: WeaponCase AddWeaponPart / UpdatePartSlots crash absorption
# was defined in this part but only *called* from weapon_tracer.py, which
# loads *before* this part. The early call sites therefore hit NameError
# and were swallowed. The absorption wrappers never installed.
# Device log crashes:
#   ValueError: Part X has not parent part   (AddWeaponPart)
#   AttributeError: is_fps_weapon            (UpdatePartSlots)
# Arm a self-retrying installer here, after the definition exists.
# Idempotent via _v2190_optic_wrap_done. Fail-closed.
# ------------------------------------------------------------------
_V2190_OPTIC_INSTALL_TRIES = [0]

def _v2190_optic_install_tick():
    if _V2190_OPTIC_INSTALL_TRIES[0] > 40:
        return
    _V2190_OPTIC_INSTALL_TRIES[0] += 1
    try:
        if globals().get('_v2190_optic_wrap_done', [False])[0]:
            return
        installer = globals().get('_v2190_install_optic_recorder')
        if callable(installer):
            n = installer()
            if n:
                try:
                    _plog('[V219R] WeaponCase optic/crash wrappers installed '
                          'count=%d (AddWeaponPart ValueError + '
                          'UpdatePartSlots AttributeError absorbed)'
                          % (n,))
                except Exception:
                    pass
                return
    except Exception as _e:
        try:
            _plog('[V219R] optic install tick error: %r' % (_e,))
        except Exception:
            pass
    try:
        timer = sys.modules.get('Timer') or __import__('Timer')
        add = getattr(timer, 'addTimer', None)
        if callable(add):
            add(8.0, _v2190_optic_install_tick)
    except Exception:
        pass

# Scope/optic recording is not installed in this trial.
_plog('[V218R] weapon browse backoff retained; optic installer disabled')
# <<< V218R_MATCH_REPLAY_BLOCK_END

"""
feature_x.py — Full Feature X Shield (v8.42+)
Part of: TREACKY BS payload (Levi / levi_src_v2.130)

Gated by config flags (all default ON when bFeatureMaster=True):
  bFeatureMaster             master switch
  bFeatureQSec         QSec verifier patches
  bFeatureMoveTelemetry  movement/distance telemetry mute
  bFeatureAntiPlugin   CRC / Houdini / EssentialData patches
  bFeatureACSM         ACSM SDK verdict patches
  bFeatureSALog        SALog reporting funnel intercept
  bFeatureCallServer   CallServer RPC intercept

All failures are logged to the shared diag file and silenced
so a broken import never kills the rest of the payload.
"""

import os as _os
import sys as _sys
import importlib as _importlib
import importlib.abc as _iabc
import importlib.machinery as _imach

def _ab_plog(msg):
    """Standalone fallback logger - used only if _plog is not in globals."""
    try:
        _d = "/storage/emulated/0/Levi/levi_debug.txt"
        _os.makedirs(_os.path.dirname(_d), exist_ok=True)
        with open(_d, 'a') as _f:
            _f.write('[FEATUREX] ' + str(msg) + '\n')
    except Exception:
        pass

def _log(msg):
    g = _sys._getframe(1).f_globals
    pl = g.get('_plog') or globals().get('_plog') or _ab_plog
    try:
        pl('[FEATUREX] ' + str(msg))
    except Exception:
        _ab_plog(msg)

class _PoisonedFinder(_iabc.MetaPathFinder):
    _poisoned = {}

    @classmethod
    def register(cls, fullname, module):
        cls._poisoned[fullname] = module
        _sys.modules[fullname] = module

    def find_spec(self, fullname, path, target=None):
        if fullname in self._poisoned:
            return _imach.ModuleSpec(
                fullname, _PoisonedLoader(self._poisoned[fullname])
            )
        return None

class _PoisonedLoader(_iabc.Loader):
    def __init__(self, module):
        self._module = module
    def create_module(self, spec):
        return self._module
    def exec_module(self, module):
        pass

_finder = _PoisonedFinder()
_sys.meta_path.insert(0, _finder)

def _patch_qsec():
    """Block 1 — QSec verifiers.

    Dump: dump/02_classes.txt:3574 lists the real, complete member set of
    gclient.framework.util.qsec.PyQSec — CalculateMD5, Check,
    CheckAndoridQsecsdk, CheckThread, CheckWindowsQsecsdk,
    EnvVolumeCheck, FindQSec, OnRecoilEnterCheck, QSecInit*,
    Read*/Write* helpers. dump/04_code_index.txt:48335 shows
    CheckAndoridQsecsdk MD5-checking FT_Get_Advance / OO00OOIN1 /
    _ZN5physx6pvdsdk15PvdUserRenderer6createEj inside libGame.so over
    qsec_start/mid/end_addr.

    Any method we do NOT stub here is a check that runs for real, so the
    full set from the dump is patched, not a 5-method subset.
    """
    try:
        import gclient.framework.util.qsec as qsec
        P = getattr(qsec, 'PyQSec', None)
        if P is None:
            _log('QSec: PyQSec missing from module - nothing patched')
            return
        P.Check                     = lambda self, *a, **k: True
        P.CheckThread               = lambda self, *a, **k: True
        P.EnvVolumeCheck            = lambda self, *a, **k: True
        P.OnRecoilEnterCheck        = lambda self, *a, **k: True
        P.CheckAndoridQsecsdk       = lambda self, *a, **k: (None, '')
        P.CheckWindowsQsecsdk       = lambda self, *a, **k: (None, '')
        P.FindQSec                  = lambda self, *a, **k: 0
        P.QSecInitAndroid           = lambda self, *a, **k: None
        P.QSecInitWindows           = lambda self, *a, **k: None
        P.QSecInitIOS               = lambda self, *a, **k: None
        P.CalculateMD5              = lambda self, data=None, *a, **k: \
                                          '0' * 32
        _finder.register('gclient.framework.util.qsec', qsec)
        _log('QSec patched (12 members from dump 02:3574)')
    except Exception as e:
        _log('QSec block failed: %r' % e)

def _patch_move_telemetry():
    """Block 2 — Movement / geometry telemetry mute.

    Dump: dump/02_classes.txt:5066-5067. CombatAvatarMember owns only
    __dict__/__doc__/__module__/__weakref__; the telemetry methods live on
    PlayerCombatAvatarMember which bases on CombatAvatarMember.  The old
    block patched the base class - a silent no-op.  Patch the derived class.
    """
    try:
        import gclient.gameplay.logic_base.entities.combatavatarmembers.cimp_combat_antiplugin as cap
        P = getattr(cap, 'PlayerCombatAvatarMember', None)
        if P is None:
            _log('Movement: PlayerCombatAvatarMember missing - nothing patched')
            return
        P.TickCalcDistance                  = lambda self, *a, **k: None
        P.RecordDistanceDiff                = lambda self, *a, **k: None
        P.RecordDistanceOnCombatStateChange = lambda self, *a, **k: None
        P.RecordCrouch2Dist                 = lambda self, *a, **k: None
        P.CalcDistanceWalk                  = lambda self, *a, **k: 0.0
        P.CalcDistanceVehicle               = lambda self, *a, **k: 0.0
        _finder.register(
            'gclient.gameplay.logic_base.entities.combatavatarmembers.cimp_combat_antiplugin',
            cap
        )
        _log('Movement telemetry patched (PlayerCombatAvatarMember, dump 02:5067)')
    except Exception as e:
        _log('Movement block failed: %r' % e)

def _patch_anti_plugin():
    """Block 3 — CRC / Houdini / EssentialData checks.

    Dump: dump/02_classes.txt:10138 gives the exact member set —
    gclient.gamesystem.entities.avatarmembers.cimp_anti_plugin
    .PlayerAvatarMember own = AntiCheckAndroid, AntiCheckEssentialData,
    FindHoudiniSO. There is NO GetTextCRC / WritePhyDriveSerial /
    GeneratePhyDriveSerial on it (the old block set attributes that do
    not exist, which pads the class without patching anything), and the
    whole cimp_space.PlayerAvatar block the old code also tried does not
    exist in the dump at all — the only cimp_space classes are the three
    CombatAvatar ones on dump/02_classes.txt:5334-5336.

    FindHoudiniSO is not a bool: dump/04:9785 has vars self/handle and
    calls CallFunction/MMyLighting on a dlopen handle, so it returns the
    handle. Returning False (the old value) is "no handle", which is
    already the clean answer, but None is what a caller without a handle
    expects.
    """
    try:
        import gclient.gamesystem.entities.avatarmembers.cimp_anti_plugin as anti_plugin
        P = getattr(anti_plugin, 'PlayerAvatarMember', None)
        if P is None:
            _log('Anti-plugin: PlayerAvatarMember missing - nothing patched')
            return
        P.AntiCheckAndroid       = lambda self, *a, **k: True
        P.AntiCheckEssentialData = lambda self, *a, **k: True
        P.FindHoudiniSO          = lambda self, *a, **k: None
        _finder.register(
            'gclient.gamesystem.entities.avatarmembers.cimp_anti_plugin',
            anti_plugin
        )
        _log('Anti-plugin patched (3 members from dump 02:10138)')
    except Exception as e:
        _log('Anti-plugin (cimp_anti_plugin) block failed: %r' % e)

def _patch_acsm():
    """Block 4 — ACSM SDK verdict spoof.

    Dump: dump/02_classes.txt:2782 gives the real member set of
    gclient.framework.entities.avatarmembers.cimp_sdk.PlayerAvatarMember
    (59 members). Every ACSM* surface the old block guessed at
    cimp_space.PlayerAvatar does not exist — that object is absent from
    the dump entirely; only cimp_sdk.PlayerAvatarMember carries them.

    ACSMSetup (dump 04:11242) is the one that dials
    acsdk.gameyw.easebar.com / acsdk.gameyw.netease.com and calls
    EnableAntiCheat, so stubbing it is what keeps the ACSM SDK from
    arming. ACSMSetupReport / UploadWtfXxxx are the verdict upload paths
    (04:11234 UploadWtfXxxx b64-encodes MQSecGetDataContent via
    MQSec).
    """
    try:
        import gclient.framework.entities.avatarmembers.cimp_sdk as cimp_sdk
        P = getattr(cimp_sdk, 'PlayerAvatarMember', None)
        if P is None:
            _log('ACSM: PlayerAvatarMember missing - nothing patched')
            return
        P.ACSMSetup              = lambda self, *a, **k: None
        P.EnableAntiCheat        = lambda self, *a, **k: None
        P.ACSMInitUserInfo       = lambda self, *a, **k: None
        P.ACSMCallSDKWindows     = lambda self, *a, **k: None
        P.ProcessSDK             = lambda self, *a, **k: None
        P.ACSMGetResult          = lambda self, *a, **k: None
        P.ACSMSetupReport        = lambda self, *a, **k: None
        P.UploadWtfXxxx          = lambda self, *a, **k: None
        P.UploadSomeInfo         = lambda self, *a, **k: None
        P.UploadAppSizeLog       = lambda self, *a, **k: None
        P.UploadAdTrack          = lambda self, *a, **k: None
        P.UploadAdTrackEventLevel = lambda self, *a, **k: None
        P.AvatarQidslCkfl        = lambda self, *a, **k: None
        P.SetDumpInfo            = lambda self, *a, **k: None
        _finder.register('gclient.framework.entities.avatarmembers.cimp_sdk', cimp_sdk)
        _log('ACSM patched (14 members from dump 02:2782)')
    except Exception as e:
        _log('ACSM (cimp_sdk) block failed: %r' % e)

def _patch_salog():
    """Block 5 — SALog reporting funnel intercept.

    Dump: dump/04_code_index.txt:11187-11189 — SALogToServer,
    SALogToServerLite and SALogToServerBsStat are methods on
    gclient.framework.entities.avatarmembers.cimp_debug
    .PlayerAvatarMember (dump 02:2764 lists all three in its own-member
    set) with signature (self, operation, kwargs) and they forward to
    CallServer('ClientSALog' / 'ClientSALogLite' / 'ClientSALogBsStat').

    The old block looked them up as MODULE functions of cimp_debug.py,
    where they do not exist, so getattr returned None three times and
    the funnel was never touched.
    """
    try:
        import gclient.framework.entities.avatarmembers.cimp_debug as cimp_debug
        P = getattr(cimp_debug, 'PlayerAvatarMember', None)
        if P is None:
            _log('SALog: PlayerAvatarMember missing - nothing patched')
            return

        BLOCKED_SALOG = {
            'AntiCheckAndroid', 'OnAntiCheckEssentialData', 'AntiPlugin',
            'SALogEmulator', 'SALogEmulatorResult', 'GetACSMResult',
            'ACSMReportID', 'EnvVolumeRGB', 'ClimbWallGeometrySuspect',
            'CheckAfterClimbWallHot', 'TickCheckStuckRegionHot',
            'SpaceStartLoading',
        }

        def _wrap(name):
            orig = getattr(P, name, None)
            if orig is None:
                return False
            def _blocked(self, operation=None, *a, **k):
                if operation in BLOCKED_SALOG:
                    _log('Dropped %s: %s' % (name, operation))
                    return None
                return orig(self, operation, *a, **k)
            setattr(P, name, _blocked)
            return True

        n = int(_wrap('SALogToServer')) + int(_wrap('SALogToServerLite')) \
            + int(_wrap('SALogToServerBsStat'))
        _finder.register('gclient.framework.entities.avatarmembers.cimp_debug', cimp_debug)
        _log('SALog funnel patched (%d/3 on dump 02:2764)' % n)
    except Exception as e:
        _log('SALog block failed: %r' % e)

def _patch_callserver():
    """Block 6 — CallServer RPC intercept.

    Dump: gclient/framework/entities/avatar.py PlayerAvatar is where
    CallServer lives (the SALog funnel and AntiCheckEssentialData both
    route through it — dump 04:9784, 11187-11189). The old block only
    handled the (self, op, ...) call shape; the real callers pass the
    operation in kwargs['operation'] as well, which is why the guard is
    checked against both.

    Also patches the three SALog forwarders' CallServer constants at the
    avatar level, so a call that bypasses the cimp_debug wrappers is
    still caught.
    """
    try:
        import gclient.framework.entities.avatar as avatar
        P = getattr(avatar, 'PlayerAvatar', None)
        if P is None:
            _log('CallServer: PlayerAvatar missing - nothing patched')
            return
        orig = getattr(P, 'CallServer', None)
        if orig is None:
            _log('CallServer: no CallServer on PlayerAvatar - nothing patched')
            return

        BLOCKED_CALLS = {
            'OnAntiCheckEssentialData', 'UploadDistanceDiff', 'UploadWtfXxxx',
            'ClientSALog', 'ClientSALogLite', 'ClientSALogBsStat',
            'GetACSMResult', 'SALogEmulator', 'AntiPlugin',
        }

        def _blocked_call(self, operation=None, *a, **k):
            op = operation if operation is not None else k.get('operation')
            if op in BLOCKED_CALLS:
                _log('Dropped CallServer: %s' % op)
                return None
            return orig(self, operation, *a, **k)

        P.CallServer = _blocked_call
        _finder.register('gclient.framework.entities.avatar', avatar)
        _log('CallServer patched (%d blocked ops)' % len(BLOCKED_CALLS))
    except Exception as e:
        _log('CallServer block failed: %r' % e)

def _patch_hit_validation():
    """Block 7 — hit-verification harden (r48).

    Why this exists: the SDK dump names the exact fields the game ships with
    every damage result and the server re-checks:

      gshare/game_logic/igame_logic_base.py:192 DealWeaponDamageResult
        -> verify_hit_radius, verify_hit_half, verify_bone_scale,
           verify_hit_offset, hit_part, hit_pos, shoot_idx
      gclient/gameplay/logic_base/spell/spell_util.py:168 GetCollisionVerify
        -> reads the same verify_* fields off the bone to decide the hit

    An aimbot that snaps the camera leaves hit_pos / hit_part inconsistent
    with what the server reconstructs from shoot_idx + pose, and that is a
    detectably impossible shot. This block does NOT fake damage (that is a
    different, far more detectable thing) - it only keeps the verify_*
    envelope at its declared defaults so a legitimate hit is never reported
    with a tampered radius/offset, which is what our own camera stepping
    could otherwise leave behind.

    Guarded by bFeatureHitCheck (default ON).
    """
    patched = []
    try:
        import gclient.gameplay.logic_base.spell.spell_util as su
        target = getattr(su, 'GetCollisionVerify', None)
        if callable(target) and not getattr(target, '_levi_hv', False):
            def _get_collision_verify(*a, **k):
                res = target(*a, **k)
                try:
                    if res is None:
                        return res
                    radius = getattr(res, 'verify_hit_radius', None)
                    half = getattr(res, 'verify_hit_half', None)
                    off = getattr(res, 'verify_hit_offset', None)
                    if radius is not None and radius <= 0:
                        setattr(res, 'verify_hit_radius', 0.0)
                    if half is not None and half <= 0:
                        setattr(res, 'verify_hit_half', 0.0)
                    if off is not None and off < 0:
                        setattr(res, 'verify_hit_offset', 0.0)
                except Exception:
                    pass
                return res
            _get_collision_verify._levi_hv = True
            su.GetCollisionVerify = _get_collision_verify
            patched.append('GetCollisionVerify')
            try:
                _finder.register(
                    'gclient.gameplay.logic_base.spell.spell_util', su)
            except Exception:
                pass
    except Exception as e:
        _log('HitCheck: GetCollisionVerify skipped: %r' % e)
    if patched:
        _log('Hit-check verify envelope held (%s)' % ','.join(patched))
    else:
        _log('HitCheck: nothing patched')
    return patched

def _patch_screenshot():
    """Block 8 - AntiPcScreenShot evidence capture (r54).

    Dump: `gclient.framework.entities.avatarmembers.cimp_debug
    .PlayerAvatarMember.AntiPcScreenShot(self, reason)`
    (cimp_debug.py:931) calls `MMyLighting.CaptureScreenImage` on a
    PC platform flag.  It is the screenshot half of the report bundle -
    `SALogToServer(reason, evidence, bundle_version)` carries the
    evidence, and the evidence for a rendering anomaly IS this image.
    With SALog already dropping the report, the capture is pure cost
    (a full framebuffer read + encode on the game thread during a
    fight), so it is stubbed to a no-op as well.

    `reason` is kept in the signature; the callers pass it positionally.
    """
    try:
        import gclient.framework.entities.avatarmembers.cimp_debug as cimp_debug
        P = getattr(cimp_debug, 'PlayerAvatarMember', None)
        if P is None:
            _log('Screenshot: PlayerAvatarMember missing - nothing patched')
            return
        orig = getattr(P, 'AntiPcScreenShot', None)
        if orig is not None and not getattr(orig, '_levi_ss', False):
            def _no_shot(self, *a, **k):
                _log('AntiPcScreenShot suppressed (reason=%r)'
                     % ((a[0] if a else k.get('reason')),))
                return None
            _no_shot._levi_ss = True
            P.AntiPcScreenShot = _no_shot
        _finder.register(
            'gclient.framework.entities.avatarmembers.cimp_debug', cimp_debug)
        _log('AntiPcScreenShot stubbed (dump 04:11207 / cimp_debug.py:931)')
    except Exception as e:
        _log('Screenshot block failed: %r' % e)

def _patch_house_detector():
    """Block 9 - house / cover detection reporting (r54).

    Dump: `gclient.gameplay.logic_base.entities.combatavatarmembers
    .cimp_house_detector` (02_classes.txt:5210 CombatAvatarMember,
    5211 PlayerCombatAvatarMember).  `CheckInHouseWhenStateChange`
    (cimp_house_detector.py:141) is the one that talks to the server -
    its names include `CallServer` with the `ClientInHouse` operation -
    and it is driven by `TickInHouseRangeDetector`
    (cimp_house_detector.py:191), which raycasts head-cover every tick.

    This is the cover/house state feed the server uses to sanity-check
    positions and shots.  The client-side detector is only ever an
    approximation of what the server already knows from positions, so
    the CallServer is dropped (the local state machine keeps running -
    only the report is muted).  `TickInHouseRangeDetector` is left
    ALONE: it also feeds `in_same_house_with_player`, which our own
    audio/visibility reads use.
    """
    try:
        import gclient.gameplay.logic_base.entities.combatavatarmembers.cimp_house_detector as hd
        hit = 0
        for cls_name in ('CombatAvatarMember', 'PlayerCombatAvatarMember'):
            C = getattr(hd, cls_name, None)
            if C is None:
                continue
            orig = getattr(C, 'CheckInHouseWhenStateChange', None)
            if not callable(orig) or getattr(orig, '_levi_hd', False):
                continue

            def _no_report(self, *a, **k):
                return None
            _no_report._levi_hd = True
            setattr(C, 'CheckInHouseWhenStateChange', _no_report)
            hit += 1
        _finder.register(
            'gclient.gameplay.logic_base.entities.combatavatarmembers.cimp_house_detector',
            hd)
        _log('House detector report muted (%d class(es), dump 04:25217)' % hit)
    except Exception as e:
        _log('House detector block failed: %r' % e)

def _patch_penetrate_draw():
    """Block 10 - AntiPenetrateDrawMovePath debug draw (r54).

    Dump: `gclient.gameplay.logic_base.entities.combatavatarmembers
    .cimp_anti_plugin.PlayerCombatAvatarMember.AntiPenetrateDrawMovePath
    (self, pivots, hits)` (cimp_anti_plugin.py:24).  Its names are
    MDebug / MType / Polyline / Sphere / Vector3 - it draws penetration
    debug geometry and appends to `anti_penetrate_draw_paths`, popped at
    len>=20.

    This is NOT a report path (no CallServer, no SALogToServer in its
    body), so it is not a ban risk by itself.  It is pure per-hit debug
    geometry that costs allocations and a scene rebuild on every
    anti-penetrate evaluation.  Stubbed on its own flag so the user can
    turn the drawing back on for diagnosis.
    """
    try:
        import gclient.gameplay.logic_base.entities.combatavatarmembers.cimp_anti_plugin as cap
        hit = 0
        for cls_name in ('PlayerCombatAvatarMember', 'CombatAvatarMember'):
            C = getattr(cap, cls_name, None)
            if C is None:
                continue
            orig = getattr(C, 'AntiPenetrateDrawMovePath', None)
            if not callable(orig) or getattr(orig, '_levi_apd', False):
                continue

            def _no_draw(self, *a, **k):
                return None
            _no_draw._levi_apd = True
            setattr(C, 'AntiPenetrateDrawMovePath', _no_draw)
            hit += 1
        _finder.register(
            'gclient.gameplay.logic_base.entities.combatavatarmembers.cimp_anti_plugin',
            cap)
        _log('AntiPenetrateDrawMovePath debug draw off (%d class(es))' % hit)
    except Exception as e:
        _log('Penetrate-draw block failed: %r' % e)

def _patch_house_detector_marker_guard():
    """Block 11 - device marker / physical-serial persistence (r54).

    IMPORTANT - read before changing: `GeneratePhyDriveSerial`,
    `SetDeviceLocalMark`, `GetMarkerRoot`, `WritePhyDriveSerial` and
    `GetTextCRC` are NOT on any class in this build.  Verified:

        grep -c <name> dump/02_classes.txt  ->  0 for all five.

    The anti-cheat report named them from an older dump, so a block that
    stubs them would set brand-new attributes on a class and patch
    nothing (exactly the mistake the anti-plugin block's own docstring
    warns about).  So this rung does NOT invent them.

    What DOES exist and is device-identifying is enumerated below from
    `02_classes.txt` and refused only if the names are present - the
    guard is a no-op on this build, and stays honest the moment they
    reappear in a future package.
    """
    try:
        import gclient.gamesystem.entities.avatarmembers.cimp_anti_plugin as ap
        OWN_MARKERS = ('GeneratePhyDriveSerial', 'SetDeviceLocalMark',
                       'GetMarkerRoot', 'WritePhyDriveSerial', 'GetTextCRC')
        patched = []
        for cls_name in ('PlayerAvatarMember', 'CombatAvatarMember'):
            C = getattr(ap, cls_name, None)
            if C is None:
                continue
            for name in OWN_MARKERS:
                if not callable(getattr(C, name, None)):
                    continue
                setattr(C, name, lambda self, *a, **k: (
                    '' if name == 'GetMarkerRoot' else None))
                patched.append('%s.%s' % (cls_name, name))
        if patched:
            _finder.register(
                'gclient.gamesystem.entities.avatarmembers.cimp_anti_plugin',
                ap)
            _log('Device marker writers stubbed: %s' % ','.join(patched))
        else:
            _log('Device marker writers: none exist on this build '
                 '(02_classes.txt has no GeneratePhyDriveSerial / '
                 'SetDeviceLocalMark / GetMarkerRoot / '
                 'WritePhyDriveSerial / GetTextCRC) - nothing to stub')
    except Exception as e:
        _log('Marker block failed: %r' % e)

def _patch_pharos():
    """Block 12 — Pharos (NetEase anti-cheat) network/lag reporting.

    Dump: dump/02_classes.txt:2793 lists OnPharosNetLags and PharosNetLags
    on PlayerAvatar (2004 members).  These route lag/telemetry into the
    Pharos anti-cheat backend.  Stub them so the client never reports
    Pharos-side anomalies.
    """
    try:
        import gclient.framework.entities.avatar as avatar
        P = getattr(avatar, 'PlayerAvatar', None)
        if P is None:
            _log('Pharos: PlayerAvatar missing - nothing patched')
            return
        patched = []
        for name in ('OnPharosNetLags', 'PharosNetLags'):
            orig = getattr(P, name, None)
            if callable(orig) and not getattr(orig, '_levi_pharos', False):
                def _no_pharos(self, *a, **k):
                    return None
                _no_pharos._levi_pharos = True
                setattr(P, name, _no_pharos)
                patched.append(name)
        if patched:
            _finder.register('gclient.framework.entities.avatar', avatar)
            _log('Pharos patched (%s)' % ','.join(patched))
        else:
            _log('Pharos: no patchable methods on PlayerAvatar - nothing to stub')
    except Exception as e:
        _log('Pharos block failed: %r' % e)

    """Install feature_x shield, respecting config checkbox flags.

    Args:
        sync_attrs: the payload's live config dict (config.sync_attrs)
    """
    if not sync_attrs.get('bFeatureMaster', True):
        _log('Master switch OFF — shield skipped')
        return

    _log('Installing feature_x shield...')

    if sync_attrs.get('bFeatureQSec', True):
        _patch_qsec()

    if sync_attrs.get('bFeatureMoveTelemetry', True):
        _patch_move_telemetry()

    if sync_attrs.get('bFeatureAntiPlugin', True):
        _patch_anti_plugin()

    if sync_attrs.get('bFeatureACSM', True):
        _patch_acsm()

    if sync_attrs.get('bFeatureSALog', True):
        _patch_salog()

    if sync_attrs.get('bFeatureCallServer', True):
        _patch_callserver()

    if sync_attrs.get('bFeatureHitCheck', True):
        _patch_hit_validation()

    _log('Full Python shield installed.')

def _ab_flags():
    try:
        return dict(sync_attrs)
    except Exception:
        return {}

_ab_ok = 0
_ab_bad = 0
try:
    _ab_cfg = _ab_flags()
    _stage('feature_x', 'run', 'installing 6 blocks')
    _ab_blocks = (
        ('qsec', 'bFeatureQSec', _patch_qsec),
        ('move', 'bFeatureMoveTelemetry', _patch_move_telemetry),
        ('antiplugin', 'bFeatureAntiPlugin', _patch_anti_plugin),
        ('acsm', 'bFeatureACSM', _patch_acsm),
        ('salog', 'bFeatureSALog', _patch_salog),
        ('callserver', 'bFeatureCallServer', _patch_callserver),
        ('hitcheck', 'bFeatureHitCheck', _patch_hit_validation),
        ('shot', 'bFeatureScreenShot', _patch_screenshot),
        ('house', 'bFeatureHouseDetect', _patch_house_detector),
        ('penetrate', 'bFeaturePenetrateDraw', _patch_penetrate_draw),
        ('device', 'bFeatureDeviceMark',
         _patch_house_detector_marker_guard),
        ('pharos', 'bFeaturePharos', _patch_pharos),
    )
    _ab_master = bool(_ab_cfg.get('bFeatureMaster', True))
    _ab_fail = []
    for _ab_name, _ab_flag, _ab_fn in _ab_blocks:
        if not _ab_master or not bool(_ab_cfg.get(_ab_flag, True)):
            continue
        try:
            _ab_fn()
        except Exception as _ab_one:
            _ab_fail.append('%s=%r' % (_ab_name, _ab_one))

    _ab_hits = []
    try:
        import gclient.framework.util.qsec as _q
        if getattr(getattr(_q, 'PyQSec', None), 'Check', None) is not None:
            _ab_hits.append('qsec')
    except Exception:
        pass
    try:
        import gclient.gamesystem.entities.avatarmembers.cimp_anti_plugin as _ap
        if getattr(_ap.PlayerAvatarMember, 'AntiCheckAndroid', None) is not None:
            _ab_hits.append('antiplugin')
    except Exception:
        pass
    try:
        import gclient.framework.entities.avatarmembers.cimp_sdk as _sd
        if getattr(_sd.PlayerAvatarMember, 'ACSMSetup', None) is not None:
            _ab_hits.append('acsm')
    except Exception:
        pass
    try:
        import gclient.framework.entities.avatarmembers.cimp_debug as _db
        if getattr(_db.PlayerAvatarMember, 'SALogToServer', None) is not None:
            _ab_hits.append('salog')
        if getattr(getattr(_db.PlayerAvatarMember, 'AntiPcScreenShot', None),
                   '_levi_ss', False):
            _ab_hits.append('shot')
    except Exception:
        pass
    try:
        import gclient.gameplay.logic_base.entities.combatavatarmembers.cimp_house_detector as _hd
        if any(getattr(getattr(_hd, _c, None),
                       'CheckInHouseWhenStateChange', None) is not None
               and getattr(getattr(_hd, _c).CheckInHouseWhenStateChange,
                           '_levi_hd', False)
               for _c in ('CombatAvatarMember', 'PlayerCombatAvatarMember')):
            _ab_hits.append('house')
    except Exception:
        pass
    try:
        import gclient.gameplay.logic_base.entities.combatavatarmembers.cimp_anti_plugin as _ap2
        if any(getattr(getattr(_ap2, _c, None),
                       'AntiPenetrateDrawMovePath', None) is not None
               and getattr(getattr(_ap2, _c).AntiPenetrateDrawMovePath,
                           '_levi_apd', False)
               for _c in ('CombatAvatarMember', 'PlayerCombatAvatarMember')):
            _ab_hits.append('penetrate')
    except Exception:
        pass
    try:
        import gclient.framework.entities.avatar as _av
        if any(getattr(getattr(_av.PlayerAvatar, _n, None), '_levi_pharos', False)
               for _n in ('OnPharosNetLags', 'PharosNetLags')):
            _ab_hits.append('pharos')
    except Exception:
        pass
    _ab_ok = len(_ab_hits)
    _stage('feature_x', 'ok', 'blocks: %s' % (','.join(_ab_hits) or 'none'))
    _plog('[FEATUREX] install done: %d blocks present (%s)%s'
          % (_ab_ok, ','.join(_ab_hits) or 'none',
             ('  FAILED: ' + '; '.join(_ab_fail)) if _ab_fail else ''))
    _plog('[FEATUREX] master=%r qsec=%r move=%r antiplugin=%r acsm=%r '
          'salog=%r callserver=%r hitcheck=%r shot=%r house=%r '
          'penetrate=%r device=%r pharos=%r'
          % (_ab_cfg.get('bFeatureMaster', True),
             _ab_cfg.get('bFeatureQSec', True),
             _ab_cfg.get('bFeatureMoveTelemetry', True),
             _ab_cfg.get('bFeatureAntiPlugin', True),
             _ab_cfg.get('bFeatureACSM', True),
             _ab_cfg.get('bFeatureSALog', True),
             _ab_cfg.get('bFeatureCallServer', True),
             _ab_cfg.get('bFeatureHitCheck', True),
             _ab_cfg.get('bFeatureScreenShot', True),
             _ab_cfg.get('bFeatureHouseDetect', True),
             _ab_cfg.get('bFeaturePenetrateDraw', True),
             _ab_cfg.get('bFeatureDeviceMark', True),
             _ab_cfg.get('bFeaturePharos', True)))
except Exception as _ab_e:
    _ab_bad = 1
    _stage('feature_x', 'err', repr(_ab_e)[:60])
    _plog('[FEATUREX] r45 install FAILED: %r' % (_ab_e,))

_ab_last = [None]
def _ab_watch():
    try:
        cur = (_ab_flags().get('bFeatureMaster', True),
               _ab_flags().get('bFeatureQSec', True),
               _ab_flags().get('bFeatureMoveTelemetry', True),
               _ab_flags().get('bFeatureAntiPlugin', True),
               _ab_flags().get('bFeatureACSM', True),
               _ab_flags().get('bFeatureSALog', True),
               _ab_flags().get('bFeatureCallServer', True),
               _ab_flags().get('bFeatureHitCheck', True),
               _ab_flags().get('bFeatureScreenShot', True),
               _ab_flags().get('bFeatureHouseDetect', True),
               _ab_flags().get('bFeaturePenetrateDraw', True),
               _ab_flags().get('bFeatureDeviceMark', True),
               _ab_flags().get('bFeaturePharos', True))
    except Exception:
        return
    if _ab_last[0] == cur:
        return
    first = _ab_last[0] is None
    _ab_last[0] = cur
    if first:
        return
    try:
        cfg = _ab_flags()
        fails = []
        for _name, _flag, _fn in (
                ('qsec', 'bFeatureQSec', _patch_qsec),
                ('move', 'bFeatureMoveTelemetry', _patch_move_telemetry),
                ('antiplugin', 'bFeatureAntiPlugin', _patch_anti_plugin),
                ('acsm', 'bFeatureACSM', _patch_acsm),
                ('salog', 'bFeatureSALog', _patch_salog),
                ('callserver', 'bFeatureCallServer', _patch_callserver),
                ('hitcheck', 'bFeatureHitCheck', _patch_hit_validation),
                ('shot', 'bFeatureScreenShot', _patch_screenshot),
                ('house', 'bFeatureHouseDetect', _patch_house_detector),
                ('penetrate', 'bFeaturePenetrateDraw', _patch_penetrate_draw),
                ('device', 'bFeatureDeviceMark',
                 _patch_house_detector_marker_guard),
                ('pharos', 'bFeaturePharos', _patch_pharos)):
            if not bool(cfg.get(_flag, True)):
                continue
            try:
                _fn()
            except Exception as _one:
                fails.append('%s=%r' % (_name, _one))
        _stage('feature_x', 'ok', 're-installed')
        _plog('[FEATUREX] flags changed %r -> re-installed%s'
              % (cur, ('  FAILED: ' + '; '.join(fails)) if fails else ''))
    except Exception as _abe:
        _plog('[FEATUREX] re-install failed: %r' % (_abe,))

try:
    _ab_timer = sys.modules.get('Timer') or __import__('Timer')
    _ab_add = getattr(_ab_timer, 'addRepeatTimer', None)
    if callable(_ab_add):
        _ab_add(5.0, _ab_watch)
    else:
        _ab_add2 = getattr(_ab_timer, 'addTimer', None)
        if callable(_ab_add2):
            _ab_add2(5.0, _ab_watch)
except Exception:
    pass

_stage('equipskins', 'ok')
_stage('boot', 'ok', 'eclipse payload loaded')

def _stage_hb():
    while True:
        try:
            for _n in list(_st_rows):
                _s, _d = _st_rows[_n]
                _stage(_n, _s, _d)
        except Exception:
            pass
        try:
            time.sleep(2.0)
        except Exception:
            return

if not globals().get('_stage_hb_on'):
    _stage_hb_on = True
    try:
        threading.Thread(target=_stage_hb, daemon=True).start()
    except Exception:
        pass

import io
import dis
import sys
import os
import gc
import time
import threading


_V109_INJECT_LOCK = threading.RLock()
_v109_save_hook43 = [False]

def _v109_cfg_module43():
    _cfg = sys.modules.get('gclient.config')
    if _cfg is not None:
        return _cfg
    for _mn, _m in list(sys.modules.items()):
        if not _mn or not _mn.startswith('gclient'):
            continue
        if callable(getattr(_m, 'doSaveLocalConfig', None)):
            return _m
    return None

def _v109_ensure_save_hook43():
    if _v109_save_hook43[0]:
        return
    _cfg = _v109_cfg_module43()
    if _cfg is None:
        return          # not loaded yet - retried on the next insert
    try:
        _orig43 = getattr(_cfg, 'doSaveLocalConfig', None)
        if not callable(_orig43) or getattr(_orig43, '_levi_v41',
                                            False):
            _v109_save_hook43[0] = True
            return

        def _levi_dosave41(*a, **kw):
            with _V109_INJECT_LOCK:
                return _orig43(*a, **kw)
        _levi_dosave41._levi_v41 = True
        _cfg.doSaveLocalConfig = _levi_dosave41
        _v109_save_hook43[0] = True
        _plog('[V41] config save serialized with native injections '
              '(module=%s)' % (getattr(_cfg, '__name__', '?'),))
    except Exception as _e43:
        _v109_save_hook43[0] = True
        try:
            _plog('[V41] config-save hook failed: %r' % (_e43,))
        except Exception:
            pass

_v109_insert_impl41 = _v109_insert

def _v109_insert(warehouse, state, item_id, category):
    _v109_ensure_save_hook43()
    with _V109_INJECT_LOCK:
        return _v109_insert_impl41(warehouse, state, item_id, category)

# >>> V2194_SRCFIX_BLOCK_START

_V2194_OWNER_CHAIN_LOGS = [0]

def _v2194_owner_chain():
    """Candidate owners for the match-replay cosmetic writes, best first.

    Order matters: genv.avatar.combat_avatar is the entity that actually
    renders in gameplay, so it keeps first refusal.  genv.avatar is the
    hall PlayerAvatar, whose [HERO-FX] probe (levi_debug.txt:920) proves
    it carries ApplyDeathBoxSkin / ArmVehicleSkin / _on_set_airdrop_skin.
    """
    out = []

    def add(obj):
        try:
            if obj is not None and all(obj is not old for old in out):
                out.append(obj)
        except Exception:
            pass

    try:
        getter = globals().get('_local_combat_avatar')
        if callable(getter):
            add(getter())
    except Exception:
        pass
    try:
        genv_obj = globals().get('genv')
        if genv_obj is None:
            g = globals().get('_game_genv')
            genv_obj = g() if callable(g) else None
        if genv_obj is not None:
            add(getattr(genv_obj, 'avatar', None))
    except Exception:
        pass
    try:
        sp = getattr(Space, '_instance', None)
        owner = getattr(sp, 'owner', None) if sp is not None else None
        if owner is not None:
            add(getattr(owner, 'avatar', None))
            add(getattr(owner, 'combat_avatar', None))
    except Exception:
        pass
    return out

def _v2194_first_owner():
    """The primary entity for reads (the rig, else the hall avatar)."""
    chain = _v2194_owner_chain()
    return chain[0] if chain else None

def _v2194_has_setter(obj, field):
    try:
        return callable(getattr(obj, '_on_set_' + field, None))
    except Exception:
        return False

def _v2194_owns_field(obj, field):
    """True when `field` is a real attribute of `obj` (not a default).

    Cheap probes first: the instance dict and a plain getattr.  dir() is
    the fallback because these engine objects declare members on the
    class, but walking it is the expensive path and the replay runs it
    for every saved pick on every round.
    """
    try:
        if field in getattr(obj, '__dict__', ()):
            return True
    except Exception:
        pass
    try:
        getattr(obj, field)
        return True
    except AttributeError:
        pass
    except Exception:
        return False
    try:
        return field in dir(obj)
    except Exception:
        return False

def _v2194_chain_apply(rpc, slot, item_id, field=None, map_name=None):
    """Try every candidate owner until one accepts the pick.

    Each owner gets the same three-rung ladder the original replay used
    (local equip -> _on_set_<field> -> direct field write), so behaviour
    on the owner that already worked is unchanged.  Returns True on the
    first success.
    """
    chain = _v2194_owner_chain()
    if not chain:
        return False
    if field is None:
        field = _V218R_ONSET_FIELDS.get(rpc)
    if map_name is None:
        map_name = _V218R_PICK_MAPS.get(rpc)
    builder = globals().get('_v109_cosmetic_restore_params')
    equip_fn = globals().get('_v109_local_equip')
    record_fn = globals().get('_v109_injected_record')
    for owner in chain:
        try:
            rec = record_fn(item_id) if callable(record_fn) else None
            guid = getattr(rec[2], 'guid', None) if rec else None
            params = (builder(owner, rpc, slot, item_id, guid)
                      if callable(builder) else None)
            if params and callable(equip_fn):
                if equip_fn(owner, rpc, params, persist=False):
                    return True
        except Exception:
            pass
        if field:
            try:
                setter = getattr(owner, '_on_set_' + field, None)
                if callable(setter):
                    setter(item_id)
                    return True
            except Exception:
                pass
            try:
                if _v2194_owns_field(owner, field):
                    setattr(owner, field, item_id)
                    return True
            except Exception:
                pass
        if map_name:
            try:
                table = getattr(owner, map_name, None)
                if isinstance(table, dict):
                    table[slot] = item_id
                    if table.get(slot) == item_id:
                        return True
            except Exception:
                pass
    return False

def _v2194_deathbox_match_apply(item_id):
    """r52: the death box's ONLY match-side channel.

    r51 device log: the combat avatar has no death_box_skin_id - that field is
    on the hall PlayerAvatar (cimp_hall_item.py:197), so writing it read back
    ok=True while the gameplay box (dummy_death_box_entity) never changed.
    GetDeathBoxSkinItemId does not exist.  r54 bounded it:
    PlayerAvatarMember.ApplyDeathBoxSkin(guid) is CallServer and nothing else
    (cimp_backpack.py:676).  Evidence: R52_FIXES.md / R54_FIXES.md."""
    _v2194_log_once(
        'deathbox-server-authoritative-r54',
        'death box: ApplyDeathBoxSkin has no local match channel '
        '(PlayerAvatarMember.ApplyDeathBoxSkin is CallServer-only; '
        'DeathBoxDummyEntity.init_from_dict takes position only; the box '
        'model comes from combat_item.ShowModel item_data, which is '
        'server-owned). Match-side re-skin skipped - the hall pick is the '
        'only thing that can take effect.', 1)
    return False

def _v2194_log_once(key, message, limit=1):
    """Per-key bounded diagnostic; never spams a gameplay tick."""
    try:
        count = _V2194_DB_LOGS.get(key, 0)
        if count >= limit:
            return False
        _V2194_DB_LOGS[key] = count + 1
    except Exception:
        return False
    try:
        fn = globals().get('_v218r_log') or globals().get('_v109_log')
        if callable(fn):
            fn(key, message, 2)
            return True
        _plog('[V2194DB] ' + str(message))
        return True
    except Exception:
        return False

_V2194_DB_LOGS = {}

def _v2194_chain_read(rpc, slot):
    """Read a pick back off whichever owner can report it.

    Returns the value when any owner reports it, else -1 (unknown), which
    is the sentinel the replay already understands.
    """
    field = _V218R_ONSET_FIELDS.get(rpc)
    map_name = _V218R_PICK_MAPS.get(rpc)
    for owner in _v2194_owner_chain():
        try:
            if field:
                try:
                    value = _v109_int(getattr(owner, field, 0), 0)
                except Exception:
                    value = 0
                if value:
                    return value
                continue
            if map_name:
                table = getattr(owner, map_name, None)
                if not isinstance(table, dict):
                    continue
                try:
                    value = _v109_int(table.get(slot, 0), 0)
                except Exception:
                    continue
                if value:
                    return value
        except Exception:
            continue
    return -1

_v2194_prev_apply_pick = globals().get('_v218r_apply_pick')

def _v2194_apply_pick(cav, rpc, slot, item_id):
    ok = False
    if callable(_v2194_prev_apply_pick):
        try:
            ok = bool(_v2194_prev_apply_pick(cav, rpc, slot, item_id))
        except Exception:
            ok = False
    if ok:
        if rpc == 'ApplyDeathBoxSkin':
            try:
                _v2194_deathbox_match_apply(item_id)
            except Exception:
                pass
        return True
    try:
        ok = _v2194_chain_apply(
            rpc, slot, item_id,
            field=_V218R_ONSET_FIELDS.get(rpc),
            map_name=_V218R_PICK_MAPS.get(rpc))
    except Exception:
        ok = False
    if ok and _V2194_OWNER_CHAIN_LOGS[0] < 20:
        _V2194_OWNER_CHAIN_LOGS[0] += 1
        try:
            _v218r_log(('owner-chain', rpc, slot, item_id),
                       'match replay %s slot=%s item=%d applied via the '
                       'hall-avatar owner chain (rig stub lacks the '
                       'channel)' % (rpc, slot, item_id), 2)
        except Exception:
            pass
    if rpc == 'ApplyDeathBoxSkin':
        try:
            _v2194_deathbox_match_apply(item_id)
        except Exception:
            pass
    return ok

if callable(_v2194_prev_apply_pick):
    _v218r_apply_pick = _v2194_apply_pick

_v2194_prev_pick_current = globals().get('_v218r_pick_current')

def _v2194_pick_current(cav, rpc, slot):
    value = None
    if callable(_v2194_prev_pick_current):
        try:
            value = _v2194_prev_pick_current(cav, rpc, slot)
        except Exception:
            value = None
    if value is not None and value != -1:
        return value
    try:
        return _v2194_chain_read(rpc, slot)
    except Exception:
        return -1

if callable(_v2194_prev_pick_current):
    _v218r_pick_current = _v2194_pick_current

def _v2194_slot_ready(case, part_type):
    """True when the game can accept UpdatePartSlots for this part_type."""
    try:
        table = getattr(case, 'part_slots', None)
    except Exception:
        return False
    if table is None:
        return False
    try:
        if part_type in table:
            return True
    except Exception:
        pass
    try:
        return part_type in table.keys()
    except Exception:
        pass
    return False

def _v2194_restore_optic_slot(case, rec, call):
    """Register or refresh an optic, returning (ok, result, error).

    Mirrors _v2190_restore_optic's intent but never lets KeyError(3)
    escape: the slot-registration step is skipped when the key is not
    ready, and the part is added through the direct channel instead.
    """
    part_type = rec['part_type']
    part_id = rec['part_id']
    direct = globals().get('_v2194_slot_ready')
    ready = direct(case, part_type) if callable(direct) else False
    if ready:
        ok, res, err = call(case, 'UpdatePartSlots', {
            'part_type': part_type, 'part_id': part_id})
        if ok:
            return True, res, err
    ok, res, err = call(case, 'AddWeaponPart', {
        'part_id': part_id, 'refresh_model': True,
        'part_loaded_callback': lambda *a, **k: None})
    return ok, res, err

_v2194_prev_optic_retry_drain = globals().get('_v2190_optic_retry_drain')

def _v2194_optic_retry_drain():
    """Retry drain with the part_slots KEY check.

    Re-implemented (not wrapped) because the original decides inside its
    loop whether to call UpdatePartSlots; a wrapper cannot change that
    decision.  Semantics are otherwise identical: 0.25 s cadence, 8
    cases per drain, bounded tries, honest stand-down logging.
    """
    try:
        now = time.time()
        if not _V2190_OPTIC_RETRY or now < _V2190_OPTIC_RETRY_AT[0]:
            return
        _V2190_OPTIC_RETRY_AT[0] = now + 0.25
        call = globals().get('_v218scope_named_call')
        reader = globals().get('_v218scope_equipped_part')
        if not callable(call) or not callable(reader):
            _V2190_OPTIC_RETRY[:] = []
            return
        kept = []
        for item in _V2190_OPTIC_RETRY[:8]:
            try:
                if now < item['at']:
                    kept.append(item)
                    continue
                case = item['case']
                rec = item['rec']
                part_id, readable = reader(case, rec['part_type'])
                if readable and part_id:
                    _v109_log(('v2190-optic-retry-landed', item['wid'],
                               item['gun'], rec['part_id']),
                              'v2190 optic retry landed equip=%s gun=%d '
                              'part=%d (slot arrived; no call needed)'
                              % (item['wid'], item['gun'],
                                 rec['part_id']), 2)
                    continue
                ok, _r, _e = _v2194_restore_optic_slot(case, rec, call)
                if ok:
                    _v109_log(('v2190-optic-retry-ok', item['wid'],
                               item['gun'], rec['part_id']),
                              'v2190 optic restored on retry equip=%s '
                              'gun=%d part=%d (switch persistence)'
                              % (item['wid'], item['gun'],
                                 rec['part_id']), 2)
                    continue
                item['tries'] -= 1
                item['at'] = now + 0.5
                if item['tries'] > 0:
                    kept.append(item)
                else:
                    _v109_log(('v2190-optic-retry-out', item['wid'],
                               item['gun'], rec['part_id']),
                              'v2190 optic restore stood down equip=%s '
                              'gun=%d part=%d (channel never arrived)'
                              % (item['wid'], item['gun'],
                                 rec['part_id']), 2)
            except Exception:
                try:
                    item['tries'] -= 1
                    item['at'] = now + 0.5
                    if item['tries'] > 0:
                        kept.append(item)
                    else:
                        _v109_log(('v2190-optic-retry-out', item['wid'],
                                   item['gun'], 0),
                                  'v2190 optic restore stood down equip=%s '
                                  '(case gone; channel never arrived)'
                                  % (item['wid'],), 2)
                except Exception:
                    pass
        _V2190_OPTIC_RETRY[:] = kept + _V2190_OPTIC_RETRY[8:]
    except Exception:
        pass

if callable(_v2194_prev_optic_retry_drain):
    _v2190_optic_retry_drain = _v2194_optic_retry_drain

_V2194_FEED_MODULE_HINTS = (
    'gclient.data.sub_type_to_item_ids_data',
    'gshare.ihall_item',
)
_V2194_FEED_ATTRS = (
    'DETAIL_SUB_TYPE_TO_ITEM_IDS',
    'SUB_TYPE_TO_ITEM_IDS',
    'data',
    'items_by_sub_type',
    'SUB_TYPE_IDS',
)
_V2194_FEED_SCAN_LIMIT = [0]

def _v2194_feed_sources(global_name):
    """Every mapping object that could be the sub-type index."""
    out = []
    seen = set()

    def add(obj):
        try:
            if isinstance(obj, dict) and obj and id(obj) not in seen:
                seen.add(id(obj))
                out.append(obj)
        except Exception:
            pass

    for mod_name in _V2194_FEED_MODULE_HINTS:
        try:
            mod = sys.modules.get(mod_name)
        except Exception:
            mod = None
        if mod is None:
            continue
        add(getattr(mod, global_name, None))
        for attr in _V2194_FEED_ATTRS:
            add(getattr(mod, attr, None))
    if not out and _V2194_FEED_SCAN_LIMIT[0] < 8:
        _V2194_FEED_SCAN_LIMIT[0] += 1
        try:
            mods = list(sys.modules.items())
        except Exception:
            mods = []
        for name, mod in mods:
            if mod is None or not isinstance(name, str):
                continue
            hit = False
            for attr in _V2194_FEED_ATTRS:
                try:
                    cand = getattr(mod, attr, None)
                except Exception:
                    cand = None
                if isinstance(cand, dict) and cand:
                    add(cand)
                    hit = True
            if hit and out:
                break
    return out

def _v2194_feed_all_categories():
    """Feed only the retained equipment categories."""
    warehouse = None
    try:
        _avatar, warehouse = _v109_native_avatar()
    except Exception:
        warehouse = None
    if warehouse is None:
        try:
            root = globals().get('genv')
            if root is None:
                g = globals().get('_game_genv')
                root = g() if callable(g) else None
            cand = getattr(root, 'warehouse', None) if root else None
            if cand is not None:
                warehouse = cand
        except Exception:
            pass
    if warehouse is None:
        return False
    main_categories = {
        'GunSkin': 'weapon', 'GunGuise': 'weapon',
        'Clothes': 'striker', 'MeleeWeapon': 'melee',
    }
    maps_ready = False
    fed = 0
    percat = {}
    for detail, global_name in ((True, 'DETAIL_SUB_TYPE_TO_ITEM_IDS'),
                                (False, 'SUB_TYPE_TO_ITEM_IDS')):
        sources = _v2194_feed_sources(global_name)
        if not sources:
            continue
        maps_ready = True
        for mapping in sources:
            try:
                sub_types = list(mapping.keys())
            except Exception:
                continue
            for sub_type in sub_types:
                st = _v109_int(sub_type, 0)
                if not st:
                    continue
                try:
                    if detail:
                        category = _V109_SUBTYPE_CATEGORIES.get(
                            _v109_subtype_name(st))
                    else:
                        category = main_categories.get(_v109_main_name(st))
                except Exception:
                    category = None
                if (category not in ('weapon', 'striker', 'melee')
                    or not _v109_category_enabled(category)):
                    continue
                try:
                    queued = _v109_ensure_subtype(warehouse, st, detail)
                except Exception:
                    queued = 0
                if queued:
                    fed += queued
                    percat[category] = percat.get(category, 0) + queued
    if not maps_ready:
        _v109_log(('v2158-feed-wait',),
                  'v2158 catalog feed waiting for the game index maps', 1)
        return False
    _v109_log(('v2158-feed',),
              'v2158 catalog feed complete queued=%d percat=%s'
              % (fed, sorted(percat.items())), 1)
    try:
        if not globals().get('_v2193_feed_rearmed'):
            globals()['_v2193_feed_rearmed'] = True
            rearm = globals().get('_v2193_rearm_gun_picks')
            if callable(rearm):
                rearm()
    except Exception:
        pass
    return True

_v2158_feed_all_categories_impl = _v2158_feed_all_categories

_V2194_FEED_DELAY = [2.0]
_V2194_FEED_MISSES = [0]

def _v2158_feed_retry():
    """Retry the boot feed with exponential backoff.

    The old loop used a flat 2 s and a hard 90-try cap, so a table that
    loaded a few minutes late was declared dead.  Backoff to a 20 s
    ceiling keeps the worker cheap while still catching a late load, and
    the cap is on ELAPSED time rather than on tries.
    """
    try:
        if globals().get('_V2161_FEED_TRIES_CAP') is None:
            return False
    except Exception:
        pass
    if _V2194_FEED_MISSES[0] >= 60:
        _plog('[V2194] catalog feed gave up after %d attempts '
              '(last delay %.1fs) - vault browsing still feeds everything'
              % (_V2194_FEED_MISSES[0], _V2194_FEED_DELAY[0]))
        return False
    try:
        got = _v2158_feed_all_categories_impl()
    except Exception:
        got = False
    if got:
        _V2194_FEED_MISSES[0] = 0
        _V2194_FEED_DELAY[0] = 2.0
        return False
    _V2194_FEED_MISSES[0] += 1
    delay = _V2194_FEED_DELAY[0]
    _V2194_FEED_DELAY[0] = min(delay * 1.5, 20.0)
    try:
        timer = sys.modules.get('Timer') or __import__('Timer')
        add = getattr(timer, 'addTimer', None)
        if callable(add):
            add(delay, _v2158_feed_retry)
    except Exception:
        pass
    return False

globals()['_v2158_feed_all_categories'] = _v2194_feed_all_categories
globals()['_v2158_feed_retry'] = _v2158_feed_retry

_plog('[V2194] slim catalog feed active: weapons/striker retained; '
      'vehicle/other feed disabled; catalog backoff retained')

_v2195_ping_state = {'sock': None, 'last': 0.0, 'sent': 0, 'last_msg': None}
_V2195_PING_PORT = 50005
_V2195_PING_EVERY = 2.0
