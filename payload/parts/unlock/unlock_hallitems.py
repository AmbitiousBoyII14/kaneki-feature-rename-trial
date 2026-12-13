# v8.33: generic IHallItems unlock is retired.
# Legacy ownership wrappers are kept inert for compatibility: their broad
# item-ID/subtype handling could classify melee and unrelated cosmetics as
# owned. Preserve the Striker-specific unlock path in unlock_panel.py.
_COSM_CACHE = {}
_COSM_PREFIX = ('11', '12', '13', '14', '15', '16', '17', '20', '30', '31',
                '51', '52', '53', '54', '55', '60', '61', '62')

def _is_skin_item(item_id):
    # Fail closed to the dedicated weapon-skin tables. Generic lobby rows
    # also contain melee and unrelated cosmetics, so they are not eligible.
    try:
        if isinstance(item_id, bool):
            return False
        iid = int(item_id)
        if iid <= 0:
            return False
        for _name in ('gclient.data.lobby_gun_skin_item_data',
                      'gclient.data.gun_skin_item_data'):
            _mod = sys.modules.get(_name)
            if _mod is None:
                continue
            for _lookup in (
                    lambda m: m[iid],
                    lambda m: m.data[iid],
                    lambda m: m.data.get(iid),
                    lambda m: m.data.get(str(iid))):
                try:
                    if _lookup(_mod) is not None:
                        return True
                except Exception:
                    continue
    except Exception:
        pass
    return False

def _unlock_active():
    try:
        # The scoped native cosmetic candidate must not resurrect the retired
        # broad ownership predicate through a stale bUnlockAll saved setting.
        if globals().get('_V109_EMOTE_ONLY', False):
            return False
        return bool(sync_attrs.get('bUnlockAll', False))
    except Exception:
        return False

_zlunlock_notes = set()

def _zlunlock_log(msg):
    try:
        if msg not in _zlunlock_notes:
            _zlunlock_notes.add(msg)
            _plog('[ZLUNLOCK] %s' % (msg,))
    except Exception:
        pass

def _zlu_sig(meth, a):
    parts = []
    for _x in a[:5]:
        if isinstance(_x, bool):
            parts.append('b')
        elif isinstance(_x, int):
            parts.append(str(_x))
        else:
            try:
                parts.append(type(_x).__name__)
            except Exception:
                parts.append('?')
    return '%s(%s)' % (meth, ','.join(parts))

def _zlu_res(r):
    try:
        if r is None:
            return 'None'
        if isinstance(r, (list, tuple, set)):
            return 'len=%d' % len(r)
        if isinstance(r, dict):
            return 'dict(%d)' % len(r)
        return type(r).__name__
    except Exception:
        return '?'

_zlu_calls = {}
_zlu_subtypes = {}

def _zlu_note(meth, a, extra=''):
    """v8.30: bounded distinct-call logging - the v2.2 vault report
    ("weapons ain't showing, pistols/melees did, nothing equips")
    could not be diagnosed because the wraps were silent. First 60
    distinct (method, int args) per method land as [ZLU-CALL] lines."""
    try:
        seen = _zlu_calls.get(meth)
        if seen is None:
            seen = _zlu_calls[meth] = set()
        if len(seen) < 60:
            sig = _zlu_sig(meth, a)
            if sig not in seen:
                seen.add(sig)
                _plog('[ZLU-CALL] %s%s' % (sig, extra))
        for _x in a:
            if isinstance(_x, int) and not isinstance(_x, bool) \
                    and 0 < _x < 10000:
                st = _zlu_subtypes.get(meth)
                if st is None:
                    st = _zlu_subtypes[meth] = set()
                if _x not in st and len(st) < 60:
                    st.add(_x)
                    _plog('[ZLU-SUB] %s sub_type=%d' % (meth, _x))
                break
    except Exception:
        pass

def _zlu_scan():
    """v8.30: one-shot class scan of cimp_hall_item - the rt16 dump
    shows IHallParts/IHallSlots/IItemIdDict siblings live there too;
    log their predicate/getter surface so the next wrap round targets
    the right class."""
    try:
        _chi = sys.modules.get(
            'gclient.gamesystem.entities.avatarmembers.cimp_hall_item')
        names = []
        for _cn in dir(_chi):
            _co = getattr(_chi, _cn, None)
            if not isinstance(_co, type):
                continue
            _ms = [m for m in dir(_co)
                   if m.startswith(('Has', 'Get', 'Item', 'Iter', '_Has'))
                   and callable(getattr(_co, m, None))]
            if _ms:
                names.append('%s:[%s]' % (_cn, ','.join(_ms)))
        if names:
            _plog('[ZLU-SCAN] %s' % (' | '.join(names)[:1500],))
    except Exception as _e:
        _plog('[ZLU-SCAN] failed %r' % (_e,))

class _ZLVal(int):
    """An int that survives being CALLED like a method - the rt16 dump
    lists the IHallItem fields as methods, but property-style reads
    must work too. _ZLVal(5) == 5, _ZLVal(5)() == 5."""
    def __call__(self):
        return int(self)

class _ZLNullProto(object):
    """v8.32: stand-in when no real data row was found for a faked
    item. The v8.31 device log crashed the vault DIY panel
    (gun_diy_ui_component.RefreshItem:657) with "'NoneType' object
    has no attribute 'get'" - item_proto was a bare None. This
    answers .get()/.keys()/[] like an EMPTY row so game reads degrade
    to defaults instead of AttributeError."""
    def get(self, k, d=None):
        return d

    def keys(self):
        return ()

    def __contains__(self, k):
        return False

    def __getitem__(self, k):
        raise KeyError(k)

    def __bool__(self):
        return True

    def __getattr__(self, name):
        raise AttributeError(name)

_ZLU_PROTO_TABLES = (
    'gclient.data.lobby_item_data',
    'gclient.data.lobby_gun_skin_item_data',
    'gclient.data.gun_skin_item_data',
)

def _zlu_lookup_proto(item_id):
    """v8.32: find the REAL data row for a faked item id - try every
    plausible item table (module dict / .data / int + str keys)."""
    for _tname in _ZLU_PROTO_TABLES:
        try:
            _tm = sys.modules.get(_tname)
            if _tm is None:
                continue
            for _acc in (lambda m: m[item_id],
                         lambda m: m.data[item_id],
                         lambda m: m.data.get(item_id),
                         lambda m: m.data.get(str(item_id))):
                try:
                    _v = _acc(_tm)
                    if _v is not None:
                        return _v, _tname.rsplit('.', 1)[-1]
                except Exception:
                    continue
        except Exception:
            continue
    return None, 'none'

class _ZLFakeItem(object):
    """v8.31: a duck-typed IHallItem for an item the player does not
    own. Known accessors (rt16 dump) get owned/permanent values as
    _ZLVal; anything unknown falls through __getattr__ to a permissive
    _ZLVal(0) so game reads never AttributeError.
    v8.32: the real data row is looked up in THREE item tables and
    item_proto is never None (_ZLNullProto if the row was not found);
    unknown attribute reads proxy to the real row FIRST - the v8.31
    vault DIY crash proved the game reads fields our name-guess list
    never covered."""
    def __init__(self, item_id):
        self.item_id = item_id
        self.guid = 'zl%d' % (item_id,)
        proto, proto_src = _zlu_lookup_proto(item_id)
        self.item_proto = proto if proto is not None else _ZLNullProto()
        self._zl_proto_src = proto_src
        try:
            _st = self._pf(('sub_type', 'detail_sub_type'), 0)
            _gun = self._pf(('gun_id', 'equip_id', 'weapon_id'), 0)
            _sk = self._pf(('skin_id', 'gun_skin_id',
                            'skin_template_id', 'template_id',
                            'item_id'), item_id)
            _eq = self._pf(('equip_id', 'gun_id'), 0)
            _ml = self._pf(('melee_id',), 0)
            _q = self._pf(('quality', 'rarity'), 0)
        except Exception:
            _st, _gun, _sk, _eq, _ml, _q = 0, 0, item_id, 0, 0, 0
        self.sub_type = _ZLVal(_st)
        self.gun_id = _ZLVal(_gun)
        self.skin_id = _ZLVal(_sk)
        self.equip_id = _ZLVal(_eq)
        self.melee_id = _ZLVal(_ml)
        self.guise_id = _ZLVal(self._pf(('guise_id',), 0))
        self.hangings_id = _ZLVal(0)
        self.reticle_id = _ZLVal(0)
        self.reticle_template_id = _ZLVal(0)
        self.skin_optic_id = _ZLVal(0)
        self.skin_optic_part_id = _ZLVal(0)
        self.quality = _ZLVal(_q)
        self.mall_id = _ZLVal(0)
        self.begin_time = _ZLVal(0)
        self.bind_qualifying_expire_time = _ZLVal(0)
        self.expired = _ZLVal(0)          # falsy, callable -> 0
        self.bind_qualifying_expired = _ZLVal(0)
        self.is_experience_item = _ZLVal(0)
        self.is_bind_qualifying = _ZLVal(0)
        self.can_disassemble = _ZLVal(0)
        self.can_pileup = _ZLVal(1)       # truthy, callable -> 1
        self.can_reuse = _ZLVal(1)
        self.is_permanent = _ZLVal(1)
        self.is_begin = _ZLVal(1)

    def _pf(self, names, default):
        p = self.item_proto
        if p is None:
            return default
        for nm in names:
            try:
                v = getattr(p, nm, None)
                if v is None and callable(getattr(p, 'get', None)):
                    v = p.get(nm)
                if v is not None:
                    return v
            except Exception:
                continue
        return default

    def __getattr__(self, name):
        if name.startswith('__'):
            raise AttributeError(name)
        # v8.32: unknown reads go to the REAL data row first - the
        # game's DIY panel reads fields our name-guess list never
        # covered; the real row answers them with real values.
        try:
            p = self.__dict__.get('item_proto')
            if p is not None and not isinstance(p, _ZLNullProto):
                v = getattr(p, name, None)
                if v is None and callable(getattr(p, 'get', None)):
                    v = p.get(name)
                if v is not None:
                    return v
        except Exception:
            pass
        return _ZLVal(0)

    def __bool__(self):
        return True

    def __str__(self):
        return 'IHallItem<zl %d>' % (self.item_id,)

    def get_time(self):
        return 0

    def AddUseDay(self, *a, **k):
        return None

    def AddUseTime(self, *a, **k):
        return None

    def DecUseTime(self, *a, **k):
        return None

    def InExpireTimeWarningPeriod(self, *a, **k):
        return False

    def IsExpireTimeWarningItem(self, *a, **k):
        return False

    def Pack(self, *a, **k):
        return ''

    @property
    def mall_proto(self):
        return None

_zlu_fakes = {}
_zlu_fake_by_id = {}
_zlu_fake_ids = set()

def _zlu_fake_note(iid, proto_src='', row=''):
    try:
        if iid not in _zlu_fake_ids and len(_zlu_fake_ids) < 20:
            _zlu_fake_ids.add(iid)
            _plog('[ZLU-FAKE] GetItemByItemId(%d) -> fake owned item '
                  'proto=%s %s' % (iid, proto_src or 'none', row or ''))
    except Exception:
        pass

def _zl_fake_row_desc(it):
    """v8.32: one-line evidence - which table answered and which
    field names the real row carries (so a still-broken DIY panel
    can be mapped exactly from the next log)."""
    try:
        p = it.__dict__.get('item_proto')
        if p is None or isinstance(p, _ZLNullProto):
            return 'row=MISSING'
        if callable(getattr(p, 'keys', None)):
            ks = list(p.keys())
            if ks:
                return 'row=%r' % (ks[:18],)
        return 'row=%s' % (type(p).__name__,)
    except Exception:
        return 'row=?'

def _install_hall_item_hooks():
    """v8.33: REMOVED by user request - the IHallItems unlock-all
    feature (predicate overrides + owned-item fakes) is gone. This is
    now a permanent no-op; nothing wraps cimp_hall_item anymore.
    (The v8.30/v8.31 implementation follows for the record only.)"""
    return 0

def _install_hall_item_hooks_v832():
    """Retired legacy ownership hook; do not wrap generic item access."""
    # Its broad subtype predicate and fake-item getters treated melee and
    # unrelated cosmetic ids as owned. Preserve the name for old callers.
    return 0
    # v8.31: sys.modules ONLY - importing game modules from our own
    # threads raced the game's boot imports through its custom
    # importer and corrupted it for the whole session (the v2.3 boot
    # storm). The game loads this module itself; we wrap what is
    # already loaded.
    try:
        _chi = sys.modules.get(
            'gclient.gamesystem.entities.avatarmembers.cimp_hall_item')
        if _chi is None:
            return 0
    except Exception:
        return 0

    installed = 0
    try:
        cls = _chi.IHallItems
    except Exception:
        return 0

    # (method, his guard attr, override kind)
    _targets = (
        ('_HasItemById', '_orig__HasItemById', 'bool'),
        ('HasItemByItemId', '_orig_HasItemByItemId', 'bool'),
        ('ItemCountByItemId', '_orig_ItemCountByItemId', 'count'),
        ('HasItemsByDetailSubType', '_orig_HasItemsByDetailSubType', 'sub'),
    )

    def _mk(_prev, _kind, _label):
        def iwrapper(*a, **kw):
            try:
                _zlu_note(_label, a,
                          ' gate=ON' if _unlock_active() else ' gate=off')
            except Exception:
                pass
            try:
                if _unlock_active():
                    if _kind == 'sub':
                        for _x in a:
                            if (isinstance(_x, int)
                                    and not isinstance(_x, bool)
                                    and 0 < _x < 10000):
                                # v8.30: any plausible detail sub_type
                                # answers owned - his tuple had no
                                # weapon-skin sub_types.
                                return True
                    else:
                        for _x in a:
                            if isinstance(_x, int) \
                                    and not isinstance(_x, bool):
                                if _is_skin_item(_x):
                                    return 1 if _kind == 'count' else True
                                break
            except Exception:
                pass
            return _prev(*a, **kw)
        iwrapper._zlunlock = True
        iwrapper._label = _label
        return iwrapper

    # ---- his four predicates (override + logging) ----------------------
    try:
        for meth, guard, kind in _targets:
            try:
                if not hasattr(cls, meth) or hasattr(cls, guard):
                    continue
                static = inspect.getattr_static(cls, meth)
                if getattr(static, '_zlunlock', False):
                    continue
                prev = static.__func__ if isinstance(
                    static, (staticmethod, classmethod)) else static
                if not callable(prev):
                    continue
                setattr(cls, guard, prev)
                w = _mk(prev, kind, 'IHallItems.%s' % meth)
                if isinstance(static, staticmethod):
                    setattr(cls, meth, staticmethod(w))
                elif isinstance(static, classmethod):
                    setattr(cls, meth, classmethod(w))
                else:
                    setattr(cls, meth, w)
                installed += 1
            except Exception:
                continue
    except Exception:
        pass

    # ---- the getters (LOG-ONLY passthrough - the list/equip drivers) ---
    _getters = ('Get', 'GetItemByGuid', 'GetItemByItemId',
                'GetItemByMeleeGuiseId', 'GetItemsByDetailSubType',
                'GetItemsByDetailSubTypeList', 'GetItemsBySubType',
                'GetUpgradeItemInfo', 'IterItemsByDetailSubType')

    def _mk_get(_prev, _label):
        def gwrapper(*a, **kw):
            r = _prev(*a, **kw)
            try:
                _zlu_note(_label, a, ' -> %s' % _zlu_res(r))
            except Exception:
                pass
            # v8.31: the [ZLU-CALL] evidence - the weapon tab asks
            # GetItemByItemId(id) for every gun skin and gets len=0.
            # While the switch is ON, an EMPTY answer for a skin item
            # returns one duck-typed fake owned item; guid lookups
            # check the fake map first.
            try:
                if _unlock_active():
                    if _label.endswith('GetItemByItemId'):
                        _iid = None
                        for _x in a:
                            if isinstance(_x, int) \
                                    and not isinstance(_x, bool):
                                _iid = _x
                                break
                        if _iid is not None and _is_skin_item(_iid) and not r:
                            _it = _zlu_fake_by_id.get(_iid)
                            if _it is None:
                                _it = _ZLFakeItem(_iid)
                                _zlu_fake_by_id[_iid] = _it
                                _zlu_fakes[_it.guid] = _it
                                _zlu_fake_note(
                                    _iid,
                                    getattr(_it, '_zl_proto_src', ''),
                                    _zl_fake_row_desc(_it))
                            return [_it]
                    elif _label.endswith('.Get') or _label.endswith('GetItemByGuid'):
                        for _x in a:
                            if isinstance(_x, str):
                                _it = _zlu_fakes.get(_x)
                                if _it is not None:
                                    return _it
                                break
            except Exception:
                pass
            return r
        gwrapper._zlunlock = True
        gwrapper._label = _label
        return gwrapper

    try:
        for meth in _getters:
            try:
                if not hasattr(cls, meth) or hasattr(cls, '_origz_' + meth):
                    continue
                static = inspect.getattr_static(cls, meth)
                if getattr(static, '_zlunlock', False):
                    continue
                prev = static.__func__ if isinstance(
                    static, (staticmethod, classmethod)) else static
                if not callable(prev):
                    continue
                setattr(cls, '_origz_' + meth, prev)
                w = _mk_get(prev, 'IHallItems.%s' % meth)
                if isinstance(static, staticmethod):
                    setattr(cls, meth, staticmethod(w))
                elif isinstance(static, classmethod):
                    setattr(cls, meth, classmethod(w))
                else:
                    setattr(cls, meth, w)
                installed += 1
            except Exception:
                continue
    except Exception:
        pass

    if installed:
        _zlunlock_log('IHallItems wrapped=%d (4 predicates + getters, '
                      'gate: Unlock items switch)' % installed)
        try:
            _zlu_scan()
        except Exception:
            pass
    return installed

def _zlunlock_loop():
    """v8.33: REMOVED with the unlock-all feature - exits at once."""
    return

def _zlunlock_loop_v832():
    """v8.31: NEVER import here. Sleep out the boot storm (30 s), then
    watch sys.modules every 5 s; when the game itself has loaded
    cimp_hall_item, wrap the already-loaded class."""
    time.sleep(30.0)
    _seen = False
    while True:
        try:
            _mod = sys.modules.get(
                'gclient.gamesystem.entities.avatarmembers.cimp_hall_item')
            if _mod is not None:
                if not _seen:
                    _seen = True
                    _plog('[ZLUNLOCK] cimp_hall_item loaded by the game - '
                          'wrapping (no imports from our threads)')
                if _install_hall_item_hooks():
                    return
        except Exception:
            pass
        time.sleep(5.0)

try:
    threading.Thread(target=_zlunlock_loop, daemon=True).start()
except Exception:
    pass

UDP_EXEC_PORT = 50007
_exec_sock = [None]
_exec_stats = {'sent': 0, 'bytes': 0, 'errors': 0, 'last_error': None}

EXEC_PKG = {}      # hero_id(int) -> {'name': str, 'skins': [{idx,id,name,anim}]}
EXEC_PROTO = {}    # item_id(int) -> lobby item proto (for the proto hooks)
_exec_probe_done = [False]
_exec_probe_rows_done = [False]

_EXEC_ID_FIELDS = ('execution_item_id', 'lobby_item_id', 'item_id', 'id')
_EXEC_NAME_FIELDS = ('name', 'en_name', 'english_name', 'name_en', 'skin_name')
_EXEC_HNAME_FIELDS = ('hero_name', 'name', 'en_name', 'english_name', 'name_en')
_EXEC_ANIM_FIELDS = ('anims', 'anim', 'animation', 'esm', 'graph')

def _exec_plog(msg):
    try:
        _plog('[EXEC] %s' % (msg,))
    except Exception:
        pass

def _exec_is_mapping(v):
    """v8.27: the game's tables/rows are taggeddict objects, NOT dict
    subclasses - the v8.26 log proved it (probe item row type=
    taggeddict). Duck-type instead: has .keys() and .get()."""
    if isinstance(v, dict):
        return True
    try:
        return (callable(v.keys) and callable(v.get)
                and not isinstance(v, (str, bytes, list, tuple, set)))
    except Exception:
        return False

def _exec_first(info, fields):
    if not _exec_is_mapping(info):
        return None
    for f in fields:
        try:
            v = info.get(f)
        except Exception:
            v = None
        if v:
            return v
    return None

def _exec_data_get(data, key):
    """int-first, str-fallback lookup (these tables are int-keyed).
    v8.27: taggeddict-safe membership test."""
    if not _exec_is_mapping(data):
        return None
    for k in (key, str(key)):
        try:
            if k in data:
                return data[k]
        except Exception:
            pass
    return None

def _exec_build_catalog():
    """Retired execution-cosmetic catalog; retain an empty shared surface."""
    EXEC_PKG.clear()
    EXEC_PROTO.clear()
    return False
    # Historical catalog implementation retained below for reference only.
    """v8.25: TWO sources, both probed, nothing silent.

    The v8.24 device log (levi_debug 2026-10-28) proved:
      - hero_execution_data has 18 entries (one per hero) whose values are
        NOT dict-of-dicts (the v8.24 probe never fired) - parse adaptively.
      - 'execution_item_id' IS a real field name, but on WEAPON-SKIN rows
        (gun_skin_template_data), not on hero groups.
      - the emote catalog works by NAME-PREFIX scan of lobby_item_data
        ('Emote - ...', 274 items) - mirror that for executions.

    Source A: hero_execution_data, adaptive shape (flat row /
              dict-of-dicts / dict-of-scalars / list / bare item id).
    Source B: lobby_item_data name scan - 'Execution - '/'Exec - ' prefix,
              'execut'/'finish' substring (v5.7 rule), sub_type in (5, 4)
              (v5.7 subtypes). Grouped under hero 0 = 'All Heroes'.
    """
    EXEC_PKG.clear()
    EXEC_PROTO.clear()
    try:
        import gclient.data.lobby_item_data as lid
        import gclient.data.hero_data as hd
    except Exception as e:
        _exec_plog('import failed: %r' % (e,))
        return False
    lid_data = getattr(lid, 'data', None) or {}
    hd_data = getattr(hd, 'data', None) or {}

    def _hero_name_of(hid):
        hp = _exec_data_get(hd_data, hid)
        nm = _exec_first(hp, _EXEC_HNAME_FIELDS) if isinstance(hp, dict) else None
        return str(nm) if nm else ('Hero %s' % (hid,))

    # ---------- source A: hero_execution_data, adaptive ----------
    src_a = 0
    try:
        import gclient.data.hero_execution_data as hed
        hed_data = getattr(hed, 'data', None) or {}
        if hed_data and not _exec_probe_done[0]:
            _exec_probe_done[0] = True
            try:
                k0 = next(iter(hed_data))
                g0 = hed_data[k0]
                _exec_plog('probe table hero_key=%r group_type=%s group_repr=%s'
                           % (k0, type(g0).__name__, repr(g0)[:300]))
            except Exception:
                pass
        for hero_key, group in hed_data.items():
            hero_id = _safe_int(hero_key, 0)
            rows = []
            if _exec_is_mapping(group):                  # v8.27: taggeddict-safe
                if _exec_first(group, _EXEC_ID_FIELDS):
                    rows = [group]                       # flat row = the hero's execution
                else:
                    for _sub, val in group.items():
                        if _exec_is_mapping(val):        # v8.27: taggeddict rows
                            rows.append(val)
                        else:
                            iid = _safe_int(val, 0)      # dict-of-scalars: sub -> item id
                            if iid:
                                rows.append({'execution_item_id': iid})
            elif isinstance(group, (list, tuple)):
                for val in group:
                    if _exec_is_mapping(val):
                        rows.append(val)
                    else:
                        iid = _safe_int(val, 0)
                        if iid:
                            rows.append({'execution_item_id': iid})
            else:
                iid = _safe_int(group, 0)                # bare item id
                if iid:
                    rows = [{'execution_item_id': iid}]
            pkg = EXEC_PKG.setdefault(hero_id,
                                      {'name': _hero_name_of(hero_id), 'skins': []})
            for info in rows:
                if (not _exec_probe_rows_done[0] and _exec_is_mapping(info)
                        and len(list(info.keys())) > 1):
                    _exec_probe_rows_done[0] = True
                    try:
                        _exec_plog('probe row keys=%r sample=%r'
                                   % (sorted(info.keys()),
                                      dict(list(info.items())[:6])))
                    except Exception:
                        pass
                iid = _safe_int(_exec_first(info, _EXEC_ID_FIELDS), 0)
                if not iid:
                    continue
                lobby = _exec_data_get(lid_data, iid)
                nm = (_exec_first(lobby, _EXEC_NAME_FIELDS)
                      if _exec_is_mapping(lobby) else None) or str(iid)
                if _exec_is_mapping(lobby):
                    EXEC_PROTO.setdefault(iid, lobby)
                anim = _exec_first(info, _EXEC_ANIM_FIELDS) or ''
                if isinstance(anim, (list, tuple)):
                    anim = anim[0] if anim else ''
                pkg['skins'].append({'idx': 0, 'id': iid,
                                     'name': str(nm), 'anim': str(anim)})
                src_a += 1
        for hid in list(EXEC_PKG.keys()):                # drop empty groups
            if not EXEC_PKG[hid]['skins']:
                del EXEC_PKG[hid]
            else:
                for i, sk in enumerate(EXEC_PKG[hid]['skins'], start=1):
                    sk['idx'] = i
        if src_a:
            _exec_plog('source A (hero_execution_data): %d executions over %d heroes'
                       % (src_a, len(EXEC_PKG)))
        else:
            _exec_plog('source A (hero_execution_data): 0 - see probe table above')
    except Exception as e:
        _exec_plog('source A error: %r' % (e,))

    # ---------- source B: lobby name scan (the proven emote method) ----------
    src_b = 0
    try:
        pkg0 = EXEC_PKG.setdefault(0, {'name': 'All Heroes', 'skins': []})
        rule_counts = {'prefix': 0, 'substr': 0, 'subtype': 0}
        sample = []
        for item_id, proto in lid_data.items():
            name = _hero_proto_get(proto, 'name') or _hero_proto_get(proto, 'short_desc')
            nm = str(name or '').strip()
            sub = _safe_int(_hero_proto_get(proto, 'sub_type'), -1)
            hit = None
            if nm.startswith('Execution - ') or nm.startswith('Exec - '):
                hit = 'prefix'
            elif 'execut' in nm.lower() or 'finish' in nm.lower():
                hit = 'substr'
            elif sub in (5, 4):
                hit = 'subtype'
            if hit is None:
                continue
            rule_counts[hit] = rule_counts.get(hit, 0) + 1
            if item_id in EXEC_PROTO:
                continue                                  # already from source A
            EXEC_PROTO.setdefault(item_id, proto)
            pkg0['skins'].append({'idx': 0, 'id': item_id,
                                  'name': nm or str(item_id), 'anim': ''})
            src_b += 1
            if len(sample) < 4:
                sample.append((item_id, nm, sub))
        if src_b:
            _exec_plog('source B (lobby scan): %d items rules=%r sample=%r'
                       % (src_b, rule_counts, sample))
        else:
            _exec_plog('source B (lobby scan): 0 - no Execution-named items'
                       ' and no sub_type 5/4 rows')
    except Exception as e:
        _exec_plog('source B error: %r' % (e,))

    # v8.26: probe ONE catalog item row - the lobby rows may carry the
    # graph/anim linkage the play-side substitution needs.
    try:
        _pr_id, _pr = next(iter(EXEC_PROTO.items()))
        if _exec_is_mapping(_pr):                        # v8.27: taggeddict-safe
            _keys = sorted(_pr.keys())
            _sample = dict((k, str(_pr[k])[:60]) for k in _keys[:14])
        else:
            _keys = [a for a in dir(_pr) if not a.startswith('__')][:40]
            _sample = dict((a, str(getattr(_pr, a, ''))[:60]) for a in _keys[:14])
        _exec_plog('probe item row id=%s type=%s keys=%r sample=%r'
                   % (_pr_id, type(_pr).__name__, _keys, _sample))
    except Exception as _pre:
        _exec_plog('probe item row failed: %r' % (_pre,))

    if 0 in EXEC_PKG:                                     # number hero-0 skins
        for i, sk in enumerate(EXEC_PKG[0]['skins'], start=1):
            sk['idx'] = i
        if not EXEC_PKG[0]['skins']:
            del EXEC_PKG[0]

    total = sum(len(v['skins']) for v in EXEC_PKG.values())
    if not EXEC_PKG:
        _exec_plog('catalog EMPTY: both sources failed - see probes above')
    else:
        _exec_plog('catalog heroes=%d executions=%d (A=%d B=%d) sample=%r'
                   % (len(EXEC_PKG), total, src_a, src_b,
                      [(h, v['name'], len(v['skins']))
                       for h, v in list(EXEC_PKG.items())[:5]]))
    return bool(EXEC_PKG)

def _write_udp_exec(data):
    if _exec_sock[0] is None:
        try:
            import socket as _s
            _exec_sock[0] = _s.socket(_s.AF_INET, _s.SOCK_DGRAM)
            _exec_sock[0].setsockopt(_s.SOL_SOCKET, _s.SO_REUSEADDR, 1)
            try:
                _exec_sock[0].setsockopt(_s.SOL_SOCKET, _s.SO_SNDBUF, 2 * 1024 * 1024)
            except Exception:
                pass
        except Exception as _ee:
            _exec_sock[0] = False
            _exec_plog('UDP socket failed: %r' % (_ee,))
    if not _exec_sock[0]:
        return
    try:
        if isinstance(data, str):
            data = data.encode('utf-8')
        _exec_sock[0].sendto(data, ("127.0.0.1", UDP_EXEC_PORT))
        _exec_stats['bytes'] += len(data)
    except Exception as _ee:
        _exec_stats['errors'] += 1
        if _exec_stats['last_error'] != repr(_ee):
            _exec_stats['last_error'] = repr(_ee)
            _exec_plog('UDP send error: %r' % (_ee,))
        _exec_sock[0] = None

def _exec_send():
    # Execution cosmetics are retired; never publish an execution catalog.
    return False
    lines = ['BEGIN']
    for hero_id, pkg in EXEC_PKG.items():
        hname = str(pkg['name']).replace('|', ' ').replace('\n', ' ')
        lines.append('H|%d|%s' % (hero_id, hname))
        for sk in pkg['skins']:
            nm = str(sk['name']).replace('|', ' ').replace('\n', ' ')
            lines.append('X|%d|%d|%d|%s' % (hero_id, sk['idx'], sk['id'], nm))
    lines.append('END')
    data = ('\n'.join(lines) + '\n').encode('utf-8')
    start = 0
    while start < len(data):
        _write_udp_exec(data[start:start + 60000])
        start += 60000
    _exec_stats['sent'] += 1

def _exec_gate():
    # Execution cosmetics are retired; stale bExecHack settings are ignored.
    return False

def _exec_sel_ids():
    """hero_id -> selected item_id (only heroes with a live pick)."""
    out = {}
    for hero_id, pkg in EXEC_PKG.items():
        idx = _safe_int(sync_attrs.get('iExec_%d' % (hero_id,), 0), 0)
        if 0 < idx <= len(pkg['skins']):
            out[hero_id] = pkg['skins'][idx - 1]['id']
    return out

def _exec_forced_for(hero_id):
    if not _exec_gate():
        return None
    ids = _exec_sel_ids()
    if hero_id in ids and hero_id != 0:
        return ids[hero_id]
    if 0 in ids:           # the 'All Heroes' pick applies to every hero
        return ids[0]
    if len(ids) == 1:      # object's hero unknown - the single live pick
        return list(ids.values())[0]
    return None

def _exec_forced_proto_for(hero_id):
    sid = _exec_forced_for(hero_id)
    return EXEC_PROTO.get(sid) if sid else None

_EXEC_PROPS = ('execution_proto', 'cur_execution_proto', 'execution_item_proto')

def _exec_hook_property(cls, prop_name):
    orig_prop = None
    for base in getattr(cls, '__mro__', [cls]):
        found = base.__dict__.get(prop_name)
        if isinstance(found, property):
            orig_prop = found
            break
    if orig_prop is None or orig_prop.fget is None:
        return False
    orig_get = orig_prop.fget

    def _getter(self):
        result = orig_get(self)
        try:
            if _exec_gate():
                hid = _hero_id_deep(self)
                forced = _exec_forced_proto_for(hid) if hid else None
                if forced is not None:
                    return forced
        except Exception:
            pass
        return result

    setattr(cls, prop_name, property(_getter))
    return True

def _exec_candidate_classes():
    out = []
    try:
        import gclient.gamesystem.entities.hall_doll as _hd
        for n in ('Doll', 'DollLike', 'CalculationDoll', 'BigHeadCalculationDoll'):
            c = getattr(_hd, n, None)
            if c is not None:
                out.append(('hall_doll.' + n, c))
    except Exception:
        pass
    try:
        import gclient.gamesystem.models.hall_show_model as _hsm
        c = getattr(_hsm, 'HallShowModel', None)
        if c is not None:
            out.append(('HallShowModel', c))
    except Exception:
        pass
    for mod_name in ('gclient.gameplay.logic_base.entities.combat_avatar',
                     'gclient.gameplay.logic_gun_fight.combat_avatar_gun_fight',
                     'gclient.framework.entities.avatar'):
        try:
            mod = sys.modules.get(mod_name) or __import__(mod_name, fromlist=['x'])
        except Exception:
            continue
        for n in dir(mod):
            low = n.lower()
            if 'avatar' in low or 'hero' in low or 'execution' in low:
                c = getattr(mod, n)
                if isinstance(c, type):
                    out.append(('%s.%s' % (mod_name.split('.')[-1], n), c))
    return out
