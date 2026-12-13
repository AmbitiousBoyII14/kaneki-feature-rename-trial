# v2.18-killcast: exact game-module panel_kill bridge
# Broadcast-only.  Log 14 proved that the record was enriched, but the panel
# installer never found a panel.  The original PushKillRecord function keeps
# the authoritative `genv` in ITS module globals; searching the payload's
# globals can select a different object.  Resolve only that original context.
_v218kbc_local = threading.local()
_v218kbc_log_seen = {}
_v218kbc_log_total = [0]

def _v218kbc_log(key, message, limit=2):
    try:
        marker = (key, limit)
        count = _v218kbc_log_seen.get(marker, 0)
        if count >= limit or _v218kbc_log_total[0] >= 180:
            return
        _v218kbc_log_seen[marker] = count + 1
        _v218kbc_log_total[0] += 1
        _plog('[KBCONLY] ' + message)
    except Exception:
        pass

def _v218kbc_context():
    ctx = getattr(_v218kbc_local, 'value', None)
    if ctx is None:
        ctx = {}
        _v218kbc_local.value = ctx
    return ctx

def _v218kbc_raw_record(cls):
    try:
        for base in getattr(cls, '__mro__', (cls,)):
            raw = vars(base).get('_actual_skin_original_push_kill_record')
            if not callable(raw):
                continue
            if not hasattr(raw, '__globals__'):
                raw = getattr(raw, '__func__', raw)
            return raw
    except Exception:
        pass
    return None

def _v218kbc_prepare(cls, raw_hint=None):
    ctx = _v218kbc_context()
    raw = raw_hint if callable(raw_hint) else _v218kbc_raw_record(cls)
    namespace = getattr(raw, '__globals__', None)
    module_name = getattr(raw, '__module__', '') if raw is not None else ''
    module = sys.modules.get(module_name) if module_name else None
    if module is None:
        module = sys.modules.get(
            'gclient.gameplay.uicomponents.hud_killrecord_comp')
    if not isinstance(namespace, dict):
        namespace = getattr(module, '__dict__', {})
    game_genv = namespace.get('genv')
    if game_genv is None and module is not None:
        game_genv = getattr(module, 'genv', None)
    player = getattr(game_genv, 'player', None) if game_genv is not None else None
    panel = getattr(player, 'panel_kill', None) if player is not None else None
    ctx.update({'cls': cls, 'raw': raw, 'genv': game_genv,
                'player': player, 'panel': panel})
    if panel is None:
        try:
            kill_apis = [name for name in dir(player)
                         if 'kill' in name.lower()][:24] if player is not None else []
        except Exception:
            kill_apis = []
        _v218kbc_log(
            ('missing', cls, type(game_genv), type(player), tuple(kill_apis)),
            'exact panel unavailable class=%s raw=%s genv=%s player=%s player_kill_apis=%r'
            % (getattr(cls, '__name__', repr(cls)),
               ('%s.%s' % (module_name, getattr(raw, '__name__', '?')))
               if raw is not None else None,
               type(game_genv).__name__ if game_genv is not None else None,
               type(player).__name__ if player is not None else None,
               kill_apis), 2)
    return panel

def _v218kbc_hook_panel(panel):
    if panel is None:
        return 0
    class_result = 0
    instance_result = 0
    own_push = False
    if isinstance(panel, type):
        class_result = _v218m_wrap_panel_class(panel)
    else:
        class_result = _v218m_wrap_panel_class(type(panel))
        try:
            own_push = 'Push' in vars(panel)
        except Exception:
            own_push = False
        if own_push or not class_result:
            instance_result = _v218a_wrap_panel_instance(panel)
    installed = int(bool(class_result or instance_result))
    cls = panel if isinstance(panel, type) else type(panel)
    if installed:
        _v218kbc_log(
            ('installed', cls, own_push),
            'exact game genv panel hooked class=%s module=%s class_hook=%s instance_hook=%s own_Push=%s'
            % (cls.__name__, getattr(cls, '__module__', ''),
               bool(class_result), bool(instance_result), own_push), 2)
    else:
        _v218kbc_log(
            ('not-callable', cls, own_push),
            'exact panel found but Push was not hookable class=%s module=%s own_Push=%s'
            % (cls.__name__, getattr(cls, '__module__', ''), own_push), 2)
    return installed

_v218kbc_install_candidate = _v218m_install_panel
_v218kbc_previous_install = getattr(
    _v218kbc_install_candidate, '_v218kbc_original',
    _v218kbc_install_candidate)

def _v218kbc_install_panel():
    if not sync_attrs.get('bSkinHack', False):
        return 0
    ctx = _v218kbc_context()
    if ctx.get('active'):
        panel = ctx.get('panel')
        if panel is None and ctx.get('cls') is not None:
            panel = _v218kbc_prepare(ctx.get('cls'), ctx.get('raw'))
        if panel is None:
            return 0
        try:
            return _v218kbc_hook_panel(panel)
        except Exception as exc:
            _v218kbc_log(('install-error', repr(exc)),
                         'exact panel install failed: %r' % (exc,), 2)
            return 0
    # Preserve the established installer for calls outside a kill record.
    try:
        return _v218kbc_previous_install()
    except Exception:
        return 0

_v218kbc_install_panel._v218kbc_original = _v218kbc_previous_install
_v218m_install_panel = _v218kbc_install_panel

def _v218kbc_wrap_record_class(cls):
    if cls is None:
        return 0
    guard = '_orig_v218kbc_push_kill_record'
    try:
        if guard in vars(cls):
            return 1
        static = inspect.getattr_static(cls, 'PushKillRecord')
        previous = (static.__func__ if isinstance(
            static, (staticmethod, classmethod)) else static)
        if not callable(previous):
            return 0
        raw = _v218kbc_raw_record(cls)
        has_subject = not isinstance(static, staticmethod)

        def wrapper(*args, **kwargs):
            info = kwargs.get('info')
            index = 1 if has_subject else 0
            if info is None and len(args) > index:
                info = args[index]
            owner = args[0] if has_subject and args else cls
            record_cls = (type(owner) if has_subject and not isinstance(owner, type)
                          else owner if isinstance(owner, type) else cls)
            if not sync_attrs.get('bSkinHack', False) or info is None:
                return previous(*args, **kwargs)
            ctx = _v218kbc_context()
            old = dict(ctx)
            try:
                ctx['active'] = True
                _v218kbc_prepare(record_cls, raw)
                _v218kbc_install_panel()
                # The established wrapper still performs all record enrichment;
                # this bridge neither rewrites the record nor calls the game raw.
                return previous(*args, **kwargs)
            finally:
                ctx.clear()
                ctx.update(old)

        setattr(cls, guard, previous)
        if isinstance(static, staticmethod):
            setattr(cls, 'PushKillRecord', staticmethod(wrapper))
        elif isinstance(static, classmethod):
            setattr(cls, 'PushKillRecord', classmethod(wrapper))
        else:
            setattr(cls, 'PushKillRecord', wrapper)
        _v218kbc_log(
            ('record-bridge', cls),
            'record bridge installed class=%s raw=%s'
            % (cls.__name__,
               ('%s.%s' % (getattr(raw, '__module__', ''),
                           getattr(raw, '__name__', '?')))
               if raw is not None else None), 1)
        return 1
    except Exception as exc:
        _v218kbc_log(('record-error', cls, repr(exc)),
                     'record bridge skipped class=%s: %r'
                     % (getattr(cls, '__name__', repr(cls)), exc), 1)
        return 0

def _v218kbc_install_records():
    module = sys.modules.get(
        'gclient.gameplay.uicomponents.hud_killrecord_comp')
    if module is None:
        return 0
    installed = 0
    for name in ('HudKillRecordComp', 'HudKillRecordCompPC', 'HudKillRecordCompV2'):
        installed += int(bool(_v218kbc_wrap_record_class(
            getattr(module, name, None))))
    return installed

_v218kbc_refresh_candidate = globals().get('_v842g_refresh_kill_feed')
_v218kbc_previous_refresh = getattr(
    _v218kbc_refresh_candidate, '_v218kbc_original',
    _v218kbc_refresh_candidate)

def _v218kbc_refresh_kill_feed():
    result = (_v218kbc_previous_refresh()
              if callable(_v218kbc_previous_refresh) else 0)
    try:
        _v218kbc_install_records()
    except Exception:
        pass
    return result

if callable(_v218kbc_previous_refresh):
    _v218kbc_refresh_kill_feed._v218kbc_original = _v218kbc_previous_refresh
    _v842g_refresh_kill_feed = _v218kbc_refresh_kill_feed

# Independent bounded evidence that the exact panel was entered and returned.
_v218kbc_invoke_candidate = _v218m_panel_invoke
_v218kbc_previous_invoke = getattr(
    _v218kbc_invoke_candidate, '_v218kbc_original',
    _v218kbc_invoke_candidate)

def _v218kbc_panel_invoke(previous, args, kwargs, has_subject):
    info = kwargs.get('info')
    if info is None:
        index = 1 if has_subject else 0
        if len(args) > index:
            info = args[index]
    try:
        brief = _v218m_panel_brief(info) if info is not None else None
    except Exception:
        brief = None
    key = (getattr(previous, '__module__', ''),
           getattr(previous, '__name__', '?'), repr(brief))
    _v218kbc_log(('push-enter', key),
                 'panel Push enter raw=%s.%s info_type=%s values=%r'
                 % (key[0], key[1], type(info).__name__ if info is not None else None,
                    brief), 2)
    try:
        result = _v218kbc_previous_invoke(previous, args, kwargs, has_subject)
    except Exception as exc:
        _v218kbc_log(('push-error', key, repr(exc)),
                     'panel Push raised raw=%s.%s error=%r'
                     % (key[0], key[1], exc), 2)
        raise
    _v218kbc_log(('push-return', key, type(result).__name__),
                 'panel Push return raw=%s.%s result=%s'
                 % (key[0], key[1], repr(result)[:160]), 2)
    return result

_v218kbc_panel_invoke._v218kbc_original = _v218kbc_previous_invoke
_v218m_panel_invoke = _v218kbc_panel_invoke

try:
    _v218kbc_install_records()
except Exception:
    pass

_plog('[KBCONLY] exact original-module genv kill-broadcast bridge ready')

# Live panel recovery for the authentic kill broadcast.  This is deliberately
# independent of the model/FX paths: it only discovers PanelKill.Push, observes
# whether the game's record path called it, and supplies the same authentic
# enriched record for a confirmed local kill when that call was skipped.
_v218bc2_log_seen = {}
_v218bc2_calls = [0]
_v218bc2_gc_done = [False]
_v218bc2_panel_cache = [None]

def _v218bc2_log(key, text):
    try:
        count = _v218bc2_log_seen.get(key, 0)
        if count < 4:
            _plog('[BC2] %s %s' % (key, text))
        _v218bc2_log_seen[key] = count + 1
    except Exception:
        pass

def _v218bc2_panel(value, hint=''):
    if value is None or isinstance(value, type):
        return None
    try:
        push = getattr(value, 'Push', None)
        if not callable(push):
            return None
        cls = type(value)
        ident = ('%s.%s %s' % (getattr(cls, '__module__', ''),
                               getattr(cls, '__name__', ''), hint)).lower()
        if 'kill' in ident and ('panel' in ident or 'hud' in ident):
            return value
    except Exception:
        pass
    return None

def _v218bc2_cache_panel(panel):
    if panel is None:
        return None
    try:
        _v218bc2_panel_cache[0] = weakref.ref(panel)
    except Exception:
        # Some engine UI proxies are not weak-referenceable.  Keep only this
        # one authentic panel, never a collection of scene objects.
        _v218bc2_panel_cache[0] = panel
    return panel

def _v218bc2_cached_panel():
    value = _v218bc2_panel_cache[0]
    if value is None:
        return None
    try:
        panel = value() if isinstance(value, weakref.ref) else value
        if panel is not None and _v218bc2_panel(panel, 'cached.panel_kill') is not None:
            return panel
    except Exception:
        pass
    _v218bc2_panel_cache[0] = None
    return None

def _v218bc2_roots(record_owner):
    roots = [(record_owner, 'record')]
    try:
        roots.append((Space._instance, 'Space'))
    except Exception:
        pass
    try:
        roots.append((_local_combat_avatar(), 'local_avatar'))
    except Exception:
        pass
    try:
        cls = (record_owner if isinstance(record_owner, type)
               else type(record_owner))
        raw = _v218kbc_raw_record(cls)
    except Exception:
        raw = None
    if raw is not None:
        try:
            namespace = getattr(raw, '__globals__', {})
            roots.append((namespace.get('genv'), 'raw_globals.genv'))
            builtins = namespace.get('__builtins__')
            if isinstance(builtins, dict):
                roots.append((builtins.get('genv'), 'raw_builtins.genv'))
            else:
                roots.append((getattr(builtins, 'genv', None),
                              'raw_builtins.genv'))
            module = sys.modules.get(getattr(raw, '__module__', ''))
            roots.append((module, 'raw_module'))
            if module is not None:
                roots.append((getattr(module, 'genv', None),
                              'raw_module.genv'))
        except Exception:
            pass
    try:
        roots.append((_game_genv(), 'module_genv'))
    except Exception:
        pass
    try:
        for name, module in list(sys.modules.items()):
            if name == 'genv' or name.endswith('.genv'):
                roots.append((module, name))
    except Exception:
        pass
    try:
        roots.append((sys.modules.get(
            'gclient.gameplay.uicomponents.hud_killrecord_comp'),
            'killrecord_module'))
    except Exception:
        pass
    return roots

def _v218bc2_walk_panel(record_owner):
    attrs = ('player', 'main_player', 'avatar', 'combat_avatar', 'owner',
             'space', 'ui', 'ui_manager', 'hud', 'hud_manager', 'panel',
             'panel_kill', '_panel_kill', 'kill_panel', '_player', '_owner',
             '_space', '_avatar')
    queue = []
    seen = set()
    for root, path in _v218bc2_roots(record_owner):
        if root is not None and id(root) not in seen:
            seen.add(id(root))
            queue.append((root, path, 0))
    pos = 0
    while pos < len(queue) and pos < 128:
        value, path, depth = queue[pos]
        pos += 1
        panel = _v218bc2_panel(value, path)
        if panel is not None:
            _v218bc2_log('panel-found', 'path=%s type=%s' %
                         (path, type(value).__name__))
            return panel
        if depth >= 5 or isinstance(value, (str, bytes, int, float, bool,
                                            tuple, list, dict, set)):
            continue
        for attr in attrs:
            try:
                child = getattr(value, attr, None)
            except Exception:
                continue
            if child is None or id(child) in seen:
                continue
            seen.add(id(child))
            queue.append((child, path + '.' + attr, depth + 1))
            if len(queue) >= 128:
                break
    return None

def _v218bc2_gc_panel():
    # One bounded recovery scan, only after a local enriched record and only
    # when every authentic owner root failed.  Filter class/module identity
    # before reading Push so unrelated dynamic properties are never invoked.
    if _v218bc2_gc_done[0]:
        return None
    _v218bc2_gc_done[0] = True
    candidates = []
    scanned = 0
    try:
        import gc
        for value in gc.get_objects():
            scanned += 1
            try:
                if isinstance(value, type):
                    continue
                cls = type(value)
                ident = ('%s.%s' % (getattr(cls, '__module__', ''),
                                    getattr(cls, '__name__', ''))).lower()
                if 'kill' not in ident or ('panel' not in ident and
                                           'hud' not in ident):
                    continue
                if len(candidates) < 20:
                    candidates.append(ident)
                panel = _v218bc2_panel(value)
                if panel is not None:
                    _v218bc2_log('gc-panel', 'type=%s scanned=%d' %
                                 (ident, scanned))
                    return panel
            except Exception:
                continue
    except Exception as exc:
        _v218bc2_log('gc-error', repr(exc))
    _v218bc2_log('gc-miss', 'scanned=%d candidates=%s' %
                 (scanned, ','.join(candidates[:12])))
    return None

def _v218bc2_hook_panel(panel):
    """Count the exact live Push surface without changing its call contract.

    The record is already enriched by the established local-kill wrapper.
    Therefore this counter calls the current original/wrapped Push directly;
    it does not add another enrichment or FX layer.
    """
    if panel is None:
        return False
    try:
        storage = vars(panel)
    except Exception:
        storage = {}
    own_push = 'Push' in storage
    try:
        cls = type(panel)
        static = None
        if own_push:
            previous = storage.get('Push')
            has_subject = False
        else:
            static = inspect.getattr_static(cls, 'Push')
            previous = (static.__func__ if isinstance(
                static, (staticmethod, classmethod)) else static)
            has_subject = not isinstance(static, staticmethod)
        if not callable(previous) and not own_push:
            previous = getattr(panel, 'Push', None)
            own_push = callable(previous)
            has_subject = False
        if not callable(previous):
            return False
        if getattr(previous, '_v218bc2_panel_wrapper', False):
            return True

        def invoke(*args, **kwargs):
            _v218bc2_calls[0] += 1
            return previous(*args, **kwargs)

        invoke._v218bc2_panel_wrapper = True
        if own_push:
            setattr(panel, 'Push', invoke)
            kind = 'instance'
        else:
            if isinstance(static, staticmethod):
                setattr(cls, 'Push', staticmethod(invoke))
            elif isinstance(static, classmethod):
                setattr(cls, 'Push', classmethod(invoke))
            else:
                setattr(cls, 'Push', invoke)
            kind = 'class'
        _v218bc2_log('panel-hook', 'kind=%s class=%s.%s' %
                     (kind, getattr(cls, '__module__', '?'),
                      getattr(cls, '__name__', '?')))
        return True
    except Exception as exc:
        _v218bc2_log('panel-hook-error', repr(exc))
        return False

def _v218bc2_local_kill(info):
    """Same local caster/current-weapon contract as the established feed hook."""
    if info is None:
        return False
    try:
        ca = _local_combat_avatar()
        if ca is None:
            space = getattr(Space, '_instance', None)
            owner = getattr(space, 'owner', None) if space else None
            ca = getattr(owner, 'combat_avatar', None) if owner else None
        if ca is None:
            return False
        my_ids = set()
        for attr in ('id', 'entity_id', 'guid', 'entityid'):
            value = getattr(ca, attr, None)
            if value is not None:
                my_ids.add(value)
                my_ids.add(str(value))
        caster = None
        for key in ('caster_id', 'killer_id', 'attacker_id', 'source_id',
                    'owner_id', 'caster', 'killer'):
            caster = _mapping_get(info, key, None)
            if caster is not None:
                break
        weapon_guid = _mapping_get(info, 'weapon_guid', None)
        try:
            weapon = ca.GetCurWeapon()
            current_guid = getattr(weapon, 'guid', None) if weapon else None
        except Exception:
            current_guid = None
        return bool(
            (caster is not None and
             (caster in my_ids or str(caster) in my_ids)) or
            (weapon_guid is not None and current_guid is not None and
             str(weapon_guid) == str(current_guid)))
    except Exception:
        return False

def _v218bc2_record_template(info):
    """Read only authentic template/item identity from the enriched record."""
    for key in ('guise_id', 'guise_item_id'):
        try:
            value = _safe_int(_mapping_get(info, key, 0), 0)
            template = _safe_int(ITEM_TO_SKIN.get(value, value), 0)
            if template and template in WEP_SKIN_INFO:
                return template
        except Exception:
            continue
    return 0

def _v218bc2_wrap_record_class(cls):
    guard = '_orig_v218bc2_pushkillrecord'
    try:
        if cls is None:
            return False
        if guard in vars(cls):
            return True
        static = inspect.getattr_static(cls, 'PushKillRecord')
        previous = (static.__func__ if isinstance(
            static, (staticmethod, classmethod)) else static)
        if not callable(previous):
            return False
        has_subject = not isinstance(static, staticmethod)

        def pushkillrecord(*args, **kwargs):
            info = kwargs.get('info')
            index = 1 if has_subject else 0
            if info is None and len(args) > index:
                info = args[index]
            if not sync_attrs.get('bSkinHack', False) or info is None:
                return previous(*args, **kwargs)
            owner = args[0] if has_subject and args else cls
            if not _v218bc2_local_kill(info):
                return previous(*args, **kwargs)
            panel = _v218bc2_cached_panel()
            if panel is None:
                panel = _v218bc2_cache_panel(_v218bc2_walk_panel(owner))
            if panel is not None:
                _v218bc2_hook_panel(panel)
            before = _v218bc2_calls[0]
            result = previous(*args, **kwargs)
            if _v218bc2_calls[0] != before:
                _v218bc2_log('observed', 'authentic panel Push observed')
                return result
            template = _v218bc2_record_template(info)
            if not template:
                _v218bc2_log('no-template', 'local record has no authentic '
                             'selected-skin identity; no direct Push')
                return result
            if panel is None:
                # The game call may have constructed the panel.  Hook it now,
                # but defer direct invocation so an unobserved original Push
                # can never be duplicated.  The next local record is observed.
                panel = _v218bc2_cache_panel(_v218bc2_walk_panel(owner))
                if panel is None:
                    panel = _v218bc2_cache_panel(_v218bc2_gc_panel())
                if panel is not None and _v218bc2_hook_panel(panel):
                    _v218bc2_log('deferred', 'panel discovered after record; '
                                 'next local kill can be observed')
                return result
            try:
                push_result = panel.Push(info)
                _v218bc2_log('direct', 'local skipped Push recovered skin=%d '
                             'ret=%r' % (template, push_result))
            except Exception as exc:
                _v218bc2_log('direct-error', repr(exc))
            return result

        pushkillrecord._v218bc2_record_wrapper = True
        setattr(cls, guard, previous)
        if isinstance(static, staticmethod):
            setattr(cls, 'PushKillRecord', staticmethod(pushkillrecord))
        elif isinstance(static, classmethod):
            setattr(cls, 'PushKillRecord', classmethod(pushkillrecord))
        else:
            setattr(cls, 'PushKillRecord', pushkillrecord)
        return True
    except Exception as exc:
        _v218bc2_log('record-hook-error', repr(exc))
        return False

def _v218bc2_install_records():
    module = sys.modules.get(
        'gclient.gameplay.uicomponents.hud_killrecord_comp')
    if module is None:
        return 0
    installed = 0
    for name in ('HudKillRecordComp', 'HudKillRecordCompPC',
                 'HudKillRecordCompV2'):
        try:
            if _v218bc2_wrap_record_class(getattr(module, name, None)):
                installed += 1
        except Exception:
            continue
    return installed

_v218bc2_refresh_candidate = globals().get('_v842g_refresh_kill_feed')
_v218bc2_previous_refresh = getattr(
    _v218bc2_refresh_candidate, '_v218bc2_original',
    _v218bc2_refresh_candidate)

def _v218bc2_refresh_kill_feed():
    result = (_v218bc2_previous_refresh()
              if callable(_v218bc2_previous_refresh) else 0)
    try:
        _v218bc2_install_records()
    except Exception:
        pass
    return result

_v218bc2_refresh_kill_feed._v218bc2_original = _v218bc2_previous_refresh
_v842g_refresh_kill_feed = _v218bc2_refresh_kill_feed

try:
    _v218bc2_records = _v218bc2_install_records()
    _plog('[BC2] live panel recovery ready records=%d' % _v218bc2_records)
except Exception:
    pass

# Genuine local weapon-icon consumers.  The range/loadout hook above remains
# unchanged.  These wrappers add the historically observed gunsmith/armory
# callers and local weapon/backpack HUD callers, then propagate the wrapped
# helper only where a module imported that exact same function object.
_v218ui_log_seen = {}
_v218ui_existing_refs_done = set()
_V218UI_EXCLUDED = ('nearby', 'lobby_member', 'lobbyplayers', 'visitor',
                    'other_player', 'otherplayer')

def _v218ui_caller():
    try:
        frame = sys._getframe(2)
        for _ in range(16):
            if frame is None:
                break
            name = str(frame.f_globals.get('__name__', '?'))
            label = '%s.%s' % (name, frame.f_code.co_name)
            low = name.lower()
            if any(part in low for part in _V218UI_EXCLUDED):
                return label, 'excluded'
            if 'uigunsmith' in low:
                return label, 'new'
            local_ui = (low.startswith('gclient.gamesystem.') or
                        low.startswith('gclient.gameplay.uicomponents.') or
                        # r57: the IN-MATCH HUD lives in `logic_moba`, not in
                        # `uicomponents`.  `moba_hud_backpack_comp.WeaponNode
                        # .UpdatePanel` (moba_hud_backpack_comp.py:1129) is the
                        # panel that paints the weapon icon on the HUD/controls
                        # slot, and it calls GetRealGunSkinIcon.
                        # Before r57 this module matched none of the prefixes,
                        # so `_v218ui_caller` walked 16 frames, returned
                        # ('?', ''), `scope != 'new'` sent the call down
                        # `_v218pair_invoke`, and the icon stayed DEFAULT for
                        # every HUD slot.  That is the "HUD/controls icons show
                        # the default art" report.
                        low.startswith('gclient.gameplay.logic_moba.') or
                        # r61: the bottom-arms HUD comps live in
                        # `logic_base.ui` (hud_bottom_arms_base_comp and its
                        # v2).  Without this prefix their frames classify as
                        # native ('?') and the r61 world-loot gate below would
                        # default the bottom-HUD weapon icons again.
                        low.startswith('gclient.gameplay.logic_base.ui.'))
            if (local_ui and any(part in low for part in
                                 ('gun', 'weapon', 'backpack', 'arms')) and
                    'kill' not in low):
                if ('gunrefit' in low or 'hud_backpack_select' in low):
                    return label, 'existing'
                return label, 'new'
            frame = frame.f_back
    except Exception:
        pass
    return '?', ''

def _v218ui_record(values):
    """Resolve only explicit real equip/gun/item identity to a selected row."""
    try:
        for key in ('equip_id', 'item_id'):
            value = _safe_int(values.get(key), 0)
            if value in WEP_GUN_IDS:
                # This also validates that record[0] is the same equip row.
                return _v218li_selected_equip(value)
        item_id = _safe_int(values.get('item_id'), 0)
        template = _safe_int(ITEM_TO_SKIN.get(item_id, 0), 0)
        if not template and item_id in SKIN_TO_ITEM:
            template = item_id
        if template:
            equip_id = _safe_int(SKIN_TO_EQUIP.get(template, 0), 0)
            if equip_id in WEP_GUN_IDS:
                record = _v218li_selected_equip(equip_id)
                if (record and _safe_int(record[1], 0) == template and
                        (record[2] == item_id or item_id == template)):
                    return record
            return None
        for key in ('gun_id', 'item_id', 'equip_id'):
            value = _safe_int(values.get(key), 0)
            if value in WEP_GUN_IDS.values():
                return _v843l_selected_record(value)
        # No current-selection fallback: grid rows for other weapons must stay
        # honest, and an arbitrary lobby item is never guessed as an equip id.
        return None
    except Exception:
        return None

def _v218ui_log(caller, helper, values, record, result):
    try:
        count = _v218ui_log_seen.get(caller, 0)
        if count < 4 or count % 100 == 0:
            _plog('[UIICON] caller=%s helper=%s values=%s record=%s result=%s' %
                  (caller, helper,
                   ','.join('%s=%s' % item for item in values.items()),
                   repr(record), repr(result)[:100]))
        _v218ui_log_seen[caller] = count + 1
    except Exception:
        pass

def _v218ui_set_argument(args, kwargs, offset, index, name, value):
    mutable = list(args)
    position = offset + index
    if len(mutable) > position:
        mutable[position] = value
    else:
        kwargs[name] = value
    return tuple(mutable), kwargs

# v2.18-ui4: keep the authenticated pair fallback inside the ui2 wrapper.
# Log 17's native calls still passed through that exact function object while
# the ui3 outer layer recorded no applications.  Integrating here avoids
# relying on native code or importers acquiring a newly added outer reference.
_v218pair_log_seen = {}
_v218pair_catalog_cache = {'sig': None, 'records': {}}

def _v2195_gun_pick(gun_id):
    """The user's OWN persisted skin pick for one gun (r54).

    `_V2190_GUN_SKINS[gun]` is the single authoritative "the user deliberately
    picked this skin for this gun" record: it is written by
    `_v2190_record_pick` from the deliberate create/armgun channels
    (`src=create-pick3`, `src=armgun2`), persisted as `iGunPick_<gun>` in the
    config channel, and re-armed at boot by `_v2193_rearm_gun_picks`
    (`src=boot`).  Nothing else in the payload represents a user choice.

    Returns (template_id, item_id) or None.  Passive reads (icon lookups that
    happen to pass an equip id) never write this table, so it cannot be
    contaminated by the very UI it protects.
    """
    try:
        gun_id = _safe_int(gun_id, 0)
        if not gun_id:
            return None
        table = globals().get('_V2190_GUN_SKINS')
        if not isinstance(table, dict):
            return None
        rec = table.get(gun_id)
        if not isinstance(rec, dict):
            return None
        template_id = _safe_int(rec.get('template'), 0)
        item_id = _safe_int(rec.get('item'), 0)
        if not template_id and not item_id:
            return None
        return template_id, item_id
    except Exception:
        return None

def _v2195_pair_touched(equip_id, template_id, item_id):
    """True only when this exact skin pair is the stored pick for this gun.

    r54 - the weapon-card / loot-box leak.  `_v218pair_catalog_record` used to
    validate a base+item pair against the WEP catalog ALONE, deliberately
    "independent of the current menu selection".  That is correct for
    authenticity but wrong for scope: every gun whose skin row happens to
    contain the item then resolved to the modded pair, so loot boxes, death
    boxes and enemy weapons all rendered the user's cosmetic.

    The user's rule is "only for guns I have picked up and dropped".  That set
    is exactly `_V2190_GUN_SKINS`, so require the pair to BE the stored pick
    for this gun.  A gun the user never touched has no entry and keeps the
    default skin.
    """
    try:
        equip_id = _safe_int(equip_id, 0)
        template_id = _safe_int(template_id, 0)
        item_id = _safe_int(item_id, 0)
        if not equip_id or not (template_id or item_id):
            return False
        gun_ids = globals().get('WEP_GUN_IDS') or {}
        gun_id = _safe_int(gun_ids.get(equip_id), 0)
        if not gun_id:
            # Equip-domain pseudo-identity (see _v2190_gun_for); the pick table
            # is keyed by the same negative pseudo-key, so look it up directly.
            gun_id = -equip_id
        pick = _v2195_gun_pick(gun_id)
        if not pick:
            return False
        pick_template, pick_item = pick
        if template_id and pick_template and template_id != pick_template:
            return False
        if item_id and pick_item and item_id != pick_item:
            return False
        return True
    except Exception:
        return False

def _v218pair_log(key, message, limit=1):
    try:
        count = _v218pair_log_seen.get(key, 0)
        if count >= limit:
            return
        if len(_v218pair_log_seen) >= 160 and key not in _v218pair_log_seen:
            return
        _plog('[PAIRICON] %s' % message)
        _v218pair_log_seen[key] = count + 1
    except Exception:
        pass

def _v2195_skin_quality(template_id, item_id=0):
    """Real skin quality for one template/item, 0 when unknown.

    r54.  `GetRealGunSkinIcon` (gun_skin_util.py:690) resolves the HUD icon
    from `lobby_item_data[<skin_item>]`, and `gun_skin_util.py:1301` from
    `small_icon_id` - both are the COLOURED skin art.  The game itself gates
    that art by quality (`WEAPON_QUALITY_2_ICON_LEVEL*` constants in every
    consumer), which is why a low-tier skin gets the plain icon upstream.
    Reproduce that gate locally instead of pushing a coloured icon onto it.

    Sources, in order: WEP_SKIN_INFO[template]['skin_quality'], the live
    lobby row's own 'quality'/'skin_quality', then its raw effect fields.
    """
    try:
        template_id = _safe_int(template_id, 0)
        item_id = _safe_int(item_id, 0)
        info = (globals().get('WEP_SKIN_INFO') or {}).get(template_id)
        if isinstance(info, dict):
            quality = _safe_int(info.get('skin_quality'), 0)
            if quality:
                return quality
        proto = None
        rows = None
        try:
            module = sys.modules.get('gclient.data.lobby_item_data')
            rows = getattr(module, 'data', None) if module is not None else None
        except Exception:
            rows = None
        for key in (item_id, template_id):
            if not key or proto is not None:
                continue
            row = _proto_get(rows, key, None) if rows is not None else None
            if row is not None:
                proto = row
        if proto is None:
            return 0
        for name in ('quality', 'skin_quality', 'rarity', 'grade'):
            quality = _safe_int(_proto_get(proto, name, None), 0)
            if quality:
                return quality
        raw = _proto_get(proto, 'raw_effect_fields', None)
        if raw is not None:
            for name in ('quality', 'skin_quality', 'rarity', 'grade'):
                quality = _safe_int(_proto_get(raw, name, None), 0)
                if quality:
                    return quality
    except Exception:
        pass
    return 0

# r56: r54's `_V2195_ICON_MIN_QUALITY` / `_v2195_icon_admitted` pair is deleted.
# It gated the HUD icon on "Ultra tier or above", which was wrong twice over:
# `hud_backpack_select_comp.RefreshInfo` has no quality gate of its own (it
# calls GetRealGunSkinIcon and paints img_gun), and `_v2195_skin_quality`'s
# lobby-row fallback returns the HERO-skin `quality` (cosmetic rarity, e.g. 6 on
# 3001010028) which is a different ladder from `_v218so_tiers` (5 Ultra ..
# 8 Xtreme).  So the gate evaluated 6 >= 5 and admitted everything while
# looking like it did work - the device log carried zero tier lines.  The
# user's rule is per-gun scope only, enforced by `_v2195_pair_touched`.
# `_v2195_skin_quality` is kept: it is still the honest answer to "what is this
# template's quality" and is used by the diagnostics.

def _v218pair_catalog_record(equip_id, lobby_item):
    """Authentic base+item pair, admitted ONLY for the gun's own stored pick.

    This used to be "deliberately independent of the current menu selection",
    which is fine for authenticity but leaks the modded skin onto every gun
    whose catalog row contains the same item - loot boxes, death boxes and
    other players' weapons all rendered the user's cosmetic (r54 report).
    The pair must now BE the per-gun pick in `_V2190_GUN_SKINS` (written only
    by deliberate equip/create and re-armed at boot), so an untouched gun
    keeps its default skin.  A real item from another weapon, a template ID,
    or an unmapped number still never qualifies.
    """
    try:
        equip_id = _safe_int(equip_id, 0)
        lobby_item = _safe_int(lobby_item, 0)
        gun_ids = globals().get('WEP_GUN_IDS') or {}
        wep = globals().get('WEP') or {}
        skin_to_item = globals().get('SKIN_TO_ITEM') or {}
        skin_to_equip = globals().get('SKIN_TO_EQUIP') or {}
        skin_info = globals().get('WEP_SKIN_INFO') or {}
        if (not equip_id or not lobby_item or equip_id not in gun_ids
                or equip_id not in wep):
            return None
        sig = (id(wep), id(skin_to_item), id(skin_info), len(wep),
               len(skin_to_item), len(skin_info))
        cache = _v218pair_catalog_cache
        if cache.get('sig') != sig:
            cache['sig'] = sig
            cache['records'] = {}
        key = (equip_id, lobby_item)
        cached = cache['records'].get(key)
        if cached:
            template_id = cached[1]
            info = skin_info.get(template_id) or {}
            current_item = _safe_int(
                skin_to_item.get(template_id)
                or info.get('lobby_item_id'), 0)
            if (template_id in list(wep.get(equip_id) or [])[1:]
                    and current_item == lobby_item
                    and _v2195_pair_touched(equip_id, template_id,
                                            lobby_item)):
                return cached
            cache['records'].pop(key, None)
        row = list(wep.get(equip_id) or ())
        for template_id in row[1:]:
            try:
                template_id = _safe_int(template_id, 0)
                if not template_id:
                    continue
                actual_equip = _safe_int(
                    skin_to_equip.get(template_id, equip_id), 0)
                if actual_equip != equip_id:
                    continue
                info = skin_info.get(template_id) or {}
                if not info:
                    continue
                item_id = _safe_int(
                    skin_to_item.get(template_id)
                    or info.get('lobby_item_id'), 0)
                if item_id != lobby_item:
                    continue
                if not _v2195_pair_touched(equip_id, template_id, item_id):
                    continue
                record = (equip_id, template_id, lobby_item)
                if len(cache['records']) < 512:
                    cache['records'][key] = record
                return record
            except Exception:
                continue
    except Exception:
        pass
    return None

def _v218pair_record(values):
    """Accept a selected pair or a catalog-authenticated base+item pair."""
    try:
        equip_id = _safe_int(values.get('item_id'), 0)
        lobby_item = _safe_int(values.get('equip_id'), 0)
        if equip_id not in WEP_GUN_IDS or not lobby_item:
            return None
        record = _v218li_selected_equip(equip_id)
        if record and _safe_int(record[2], 0) == lobby_item:
            return record
        return _v218pair_catalog_record(equip_id, lobby_item)
    except Exception:
        return None

def _v218pair_native_equip_record(values):
    """Resolve an opaque/missing native item + documented equip argument.

    Log21 supplied opaque integer first values.  The same-run Pairicon1 device
    log additionally proved a None first value for selected native rows.  None
    is admitted only after the same per-equip selected-record check; numeric
    zero, known catalog identities, explicit cosmetics, and missing selections
    still fail closed.  The first value is never guessed as a weapon identity.
    """
    try:
        raw_item = values.get('item_id')
        item_id = _safe_int(raw_item, 0)
        equip_id = _safe_int(values.get('equip_id'), 0)
        gun_ids = globals().get('WEP_GUN_IDS') or {}
        item_to_skin = globals().get('ITEM_TO_SKIN') or {}
        skin_to_item = globals().get('SKIN_TO_ITEM') or {}
        if (equip_id not in gun_ids
                or (raw_item is not None and not item_id)
                or item_id in gun_ids or item_id in item_to_skin
                or item_id in skin_to_item
                or _safe_int(values.get('skin_item_id'), 0)
                or _safe_int(values.get('guise_item_id'), 0)):
            return None
        return _v218li_selected_equip(equip_id)
    except Exception:
        return None

def _v218pair_cosmetic_kind(record):
    """Read the real lobby row's skin/guise branch without import or I/O."""
    try:
        protos = globals().get('SKIN_LOBBY_PROTO') or {}
        proto = protos.get(record[1])
        if proto is None:
            # The catalog normally has this row cached.  Already-loaded game
            # data is a bounded O(1) fallback; never import a module here.
            for module_name in ('gclient.data.lobby_item_data',
                                'gclient.data.lobby_gun_skin_item_data'):
                module = sys.modules.get(module_name)
                data = getattr(module, 'data', None) if module is not None else None
                if data is None:
                    continue
                proto = _data_get(data, record[2], None)
                if proto is not None:
                    break
        if proto is None:
            return ''
        if _proto_get(proto, 'guise', None):
            return 'guise'
        if _proto_get(proto, 'skin', None):
            return 'skin'
    except Exception:
        pass
    return ''

def _v218pair_canonical_call(previous, offset, args, kwargs, record, kind):
    """Call the authentic helper with exactly one real cosmetic argument.

    Offset comes from the existing descriptor-aware installer; no CItem or
    subject guessing is involved.  Replacing a positional argument also drops
    its stale keyword copy, preventing duplicate-keyword TypeErrors.
    """
    mutable = list(args)
    named = dict(kwargs)
    values = (
        ('item_id', None),
        ('equip_id', record[0]),
        ('skin_item_id', record[2] if kind == 'skin' else 0),
        ('guise_item_id', record[2] if kind == 'guise' else 0),
    )
    for index, (name, value) in enumerate(values):
        position = offset + index
        if len(mutable) > position:
            mutable[position] = value
            named.pop(name, None)
        else:
            named[name] = value
    return previous(*mutable, **named)

def _v218pair_local_surface_allowed(equip_id):
    """r61 world-loot rule: prove a LOCAL surface before applying art.

    The user's rule: a weapon shows the modded icon only on the player's own
    surfaces - held/backpack panels, gunsmith, bottom HUD - and world loot /
    death boxes always show the DEFAULT art until the weapon is picked up.
    The r60 device log showed the native pair path applying picks with
    caller='?' (no Python frame from any known UI module) - unreachable by
    the r57 owner gate, which only sees the wrapped drop surfaces.

    Proof accepted here (fail-closed otherwise):
      1. a wrapped local surface is rendering right now (the display or
         refresh stack window), for this same equip;
      2. the scene is not a match (lobby/hall renders are the player's own
         loadout/profile - no world loot exists there).
    An in-match native caller with no window is exactly the world-loot,
    death-box and kill-feed render: it keeps the default art.
    """
    try:
        resolver = globals().get('_v218display_current_record')
        record = resolver() if callable(resolver) else None
        if record is not None:
            try:
                want = _safe_int(equip_id, 0)
                have = _safe_int(record[0], 0)
                if want and have and want != have:
                    return False
            except Exception:
                pass
            return True
        if _v218li_refresh_stack:
            return True
        scene = globals().get('_hero_scene_stable')
        if callable(scene) and scene() != 'match':
            return True
    except Exception:
        pass
    return False

def _v218pair_invoke(previous, offset, args, kwargs, caller, scope):
    # Confirmed new ui2 consumers keep their established order and behavior.
    if scope == 'new':
        return previous(*args, **kwargs)
    if scope == 'existing':
        # Preserve the established working chain: the inner wrapper owns the
        # rewrite when it is present.  Canonicalize only an outer-only saved
        # reference; feeding a None-first canonical call through the legacy
        # inner descriptor heuristic would shift its argument positions.
        previous_function = getattr(previous, '__func__', previous)
        if getattr(previous_function, '_v218li_wrap', False):
            return previous(*args, **kwargs)
        # Pairicon4 device evidence showed that a loaded Backpack reference
        # can reach this outer wrapper without reaching the inner loadout
        # wrapper.  Cover that real reference shape as well as inner-only
        # aliases.  Only a selected record + empty cosmetics is admitted;
        # explicit cosmetics, unknown rows and unselected bases fail closed.
        values = {}
        for index, name in enumerate(('item_id', 'equip_id', 'skin_item_id',
                                      'guise_item_id')):
            position = offset + index
            values[name] = (args[position] if len(args) > position else
                            kwargs.get(name))
        record_resolver = globals().get('_v218ui_record')
        record = (record_resolver(values)
                  if callable(record_resolver) else None)
        if record is None:
            try:
                record = (_v218li_refresh_stack[-1]
                          if _v218li_refresh_stack else None)
            except Exception:
                record = None
        if (record is not None
                and not _safe_int(values.get('skin_item_id'), 0)
                and not _safe_int(values.get('guise_item_id'), 0)):
            # r56: the r54 Ultra-tier gate is removed here too.  A selected
            # record already means "this pair IS the user's per-gun pick"
            # (`_v218ui_record` -> `_v218li_selected_equip` ->
            # `_v2195_pair_touched`), which is the whole scope rule.  The
            # quality gate only added a wrong-ladder read on top of it.
            kind = _v218pair_cosmetic_kind(record)
            if kind in ('skin', 'guise'):
                result = _v218pair_canonical_call(
                    previous, offset, args, kwargs, record, kind)
                _v218pair_log(
                    ('apply', caller, scope, record[0], record[2]),
                    'applied caller=%s scope=existing base=%d real_item=%d '
                    'template=%d shape=existing:%s result=%s'
                    % (caller, record[0], record[2], record[1], kind,
                       repr(result)[:80]))
                return result
        return previous(*args, **kwargs)
    if scope == 'excluded':
        lowered = caller.lower()
        other_exclusion = any(
            part in lowered for part in _V218UI_EXCLUDED if part != 'nearby')
        # Only the local Nearby panel is re-admitted, and only for its own
        # explicit authentic base+item pair.  Other-player surfaces stay out.
        if 'nearby' not in lowered or other_exclusion:
            return previous(*args, **kwargs)
    # r61: every apply below this line runs with no frame-proven local UI
    # caller (native '?' callers and the Nearby fall-through).  Gate on live
    # local-surface proof; world loot, death boxes and kill feeds keep the
    # default art (bounded evidence for the next device log).
    # r63: if a verified local-drop PickupItem.LoadData window is active on
    # _v218display_stack (pushed ONLY when the ground combatitem's guid is in
    # _v218display_drop_records OR its positive non-empty owner_id equals the
    # local player's ID — per gshare/icombat_item.py:289 CreateCombatItemByBackpackItem),
    # honour that exact drop record directly.  World loot (no owner_id) and
    # enemy drops / death boxes (other owner_id) push NOTHING and stay default.
    _drop_ctx = None
    try:
        _stk = globals().get('_v218display_stack')
        if _stk and isinstance(_stk[-1], dict) and _stk[-1].get('mode') == 'drop':
            _drop_ctx = _stk[-1]
    except Exception:
        _drop_ctx = None
    if _drop_ctx and _drop_ctx.get('record'):
        _drec = _drop_ctx['record']
        _dkind = _v218pair_cosmetic_kind(_drec)
        if _dkind in ('skin', 'guise'):
            _dres = _v218pair_canonical_call(
                previous, offset, args, kwargs, _drec, _dkind)
            _v218pair_log(
                ('apply-drop', _drec[0], _drec[2]),
                'applied drop-card equip=%d real_item=%d template=%d kind=%s '
                'result=%s' % (_drec[0], _drec[2], _drec[1], _dkind,
                               repr(_dres)[:80]), 2)
            return _dres
    gate_equip = (args[offset + 1] if len(args) > offset + 1
                  else kwargs.get('equip_id'))
    if not _v218pair_local_surface_allowed(gate_equip):
        result = previous(*args, **kwargs)
        _v218pair_log(
            ('declined-world', caller, scope, gate_equip),
            'declined caller=%s scope=%s base=%r equip=%r '
            'reason=no-local-surface (world loot keeps default art)'
            % (caller, scope or 'native',
               (args[offset] if len(args) > offset
                else kwargs.get('item_id')), gate_equip), 3)
        return result
    values = {}
    for index, name in enumerate(('item_id', 'equip_id', 'skin_item_id',
                                  'guise_item_id')):
        position = offset + index
        values[name] = (args[position] if len(args) > position else
                        kwargs.get(name))
    record = _v218pair_record(values)
    shape = 'base+item'
    if record is None and not scope and caller in ('?', ''):
        record = _v218pair_native_equip_record(values)
        shape = 'native-equip'
    if record is None:
        result = previous(*args, **kwargs)
        _v218pair_log(
            ('miss', caller, scope, values.get('item_id'),
             values.get('equip_id')),
            'miss caller=%s scope=%s base=%r item=%r skin=%r result=%s' %
            (caller, scope or 'native', values.get('item_id'),
             values.get('equip_id'), values.get('skin_item_id'),
             repr(result)[:80]))
        return result
    kind = _v218pair_cosmetic_kind(record)
    # r56: r54's Ultra-tier gate used to sit here (and on native/Nearby
    # shapes).  Removed - `_v218pair_catalog_record` already requires the pair
    # to BE this gun's stored pick, which is the exact scope the user asked for.
    if shape == 'native-equip' and kind not in ('skin', 'guise'):
        # This native shape had no established rewrite.  Without the real row
        # there is no safe new behavior to apply, so preserve the original.
        result = previous(*args, **kwargs)
        _v218pair_log(
            ('native-row-miss', caller, record[0], record[2]),
            'miss caller=%s scope=native base=%d item=%r '
            'reason=unverified-cosmetic-row result=%s' %
            (caller, record[0], values.get('item_id'), repr(result)[:80]))
        return result
    if kind in ('skin', 'guise'):
        result = _v218pair_canonical_call(
            previous, offset, args, kwargs, record, kind)
        shape += ':' + kind
    else:
        # Preserve the established ordinary-pair behavior when the real row
        # is unavailable; an unknown branch is never guessed as a guise.
        new_args, new_kwargs = _v218ui_set_argument(
            args, kwargs, offset, 2, 'skin_item_id', record[2])
        result = previous(*new_args, **new_kwargs)
        shape += ':unverified-row'
    _v218pair_log(
        ('apply', caller, record[0], record[2]),
        'applied caller=%s scope=%s base=%d real_item=%d template=%d '
        'shape=%s result=%s' % (caller, scope or 'native', record[0],
                               record[2], record[1], shape,
                               repr(result)[:80]))
    return result

def _v218ui_real_icon_factory(previous, offset):
    def getrealgunskinicon(*args, **kwargs):
        if not sync_attrs.get('bSkinHack', False):
            return previous(*args, **kwargs)
        caller, scope = _v218ui_caller()
        if scope != 'new':
            pair_invoke = globals().get('_v218pair_invoke')
            if callable(pair_invoke):
                return pair_invoke(previous, offset, args, kwargs,
                                   caller, scope)
            return previous(*args, **kwargs)
        values = {}
        for index, name in enumerate(('item_id', 'equip_id', 'skin_item_id',
                                      'guise_item_id')):
            position = offset + index
            values[name] = (args[position] if len(args) > position else
                            kwargs.get(name))
        record = _v218ui_record(values)
        if record is None:
            result = previous(*args, **kwargs)
            _v218ui_log(caller, 'GetRealGunSkinIcon', values, None, result)
            return result
        # r56: r54's HUD-icon Ultra-tier gate is removed.  A selected record
        # already means "this pair IS the user's per-gun pick", which is the
        # whole scope rule; the tier gate read the hero-skin `quality` ladder
        # instead of the weapon ladder and admitted everything anyway.
        # Pairicon6: local new-UI/HUD callers can pass a selected base or
        # equip in item_id instead of the gunsmith's None shape.  Whenever a
        # verified selected record has both cosmetic arguments empty, use the
        # authentic row's own skin/guise branch.  Explicit cosmetics and the
        # established unverified-row fallback keep their prior behavior.
        if (not _safe_int(values.get('skin_item_id'), 0)
                and not _safe_int(values.get('guise_item_id'), 0)):
            resolver = globals().get('_v218pair_cosmetic_kind')
            kind = resolver(record) if callable(resolver) else ''
            if kind in ('skin', 'guise'):
                result = _v218pair_canonical_call(
                    previous, offset, args, kwargs, record, kind)
                _v218ui_log(caller, 'GetRealGunSkinIcon', values, record,
                            result)
                return result
        new_args, new_kwargs = _v218ui_set_argument(
            args, kwargs, offset, 2, 'skin_item_id', record[2])
        result = previous(*new_args, **new_kwargs)
        _v218ui_log(caller, 'GetRealGunSkinIcon', values, record, result)
        return result
    getrealgunskinicon._v218ui_wrapper = True
    return getrealgunskinicon

def _v218ui_gun_icon_factory(previous, offset):
    def getguniconbyskinguiseitemid(*args, **kwargs):
        if not sync_attrs.get('bSkinHack', False):
            return previous(*args, **kwargs)
        caller, scope = _v218ui_caller()
        # Existing Backpack/bottom-HUD consumers may use this helper instead
        # of GetRealGunSkinIcon.  Admit the same verified local UI scopes;
        # other-player and unknown native callers remain exact passthroughs.
        if scope not in ('new', 'existing'):
            return previous(*args, **kwargs)
        position = offset
        item_id = (args[position] if len(args) > position else
                   kwargs.get('item_id'))
        values = {'item_id': item_id}
        record = _v218ui_record(values)
        if record is None:
            result = previous(*args, **kwargs)
            _v218ui_log(caller, 'GetGunIconBySkinGuiseItemId', values, None,
                        result)
            return result
        # r56: the r54 Ultra-tier gate that used to sit here is removed - this
        # helper reads `small_icon_id` (gun_skin_util.py:1301), and the record
        # resolver already confines the rewrite to the per-gun pick.
        new_args, new_kwargs = _v218ui_set_argument(
            args, kwargs, offset, 0, 'item_id', record[2])
        result = previous(*new_args, **new_kwargs)
        _v218ui_log(caller, 'GetGunIconBySkinGuiseItemId', values, record,
                    result)
        return result
    getguniconbyskinguiseitemid._v218ui_wrapper = True
    return getguniconbyskinguiseitemid

def _v218ui_wrap_target(target, name, factory):
    guard = '_orig_v218ui_' + name
    # r61: a space change re-executes gclient.util.gun_skin_util.  The module
    # dict KEEPS our guard attribute while the helper is rebound to its
    # pristine function, so `hasattr(guard)` alone locked every retry out -
    # the r60 device log shows the exact fingerprint
    #   [UIICON] local consumer hooks real=(0, 0) gun=(0, 0)
    # after the space change, while HUD/backpack icons fell back to default.
    # The target counts as wrapped only while the BOUND function is our
    # wrapper; a pristine rebind re-wraps and refreshes the guard.
    try:
        raw = inspect.getattr_static(target, name)
    except Exception:
        return None
    bound = getattr(raw, '__func__', raw)
    if getattr(bound, '_v218ui_wrapper', False):
        return None
    try:
        if isinstance(raw, staticmethod):
            previous = raw.__func__
            wrapped = factory(previous, 0)
            setattr(target, name, staticmethod(wrapped))
        elif isinstance(raw, classmethod):
            previous = raw.__func__
            wrapped = factory(previous, 1)
            setattr(target, name, classmethod(wrapped))
        elif isinstance(target, type):
            previous = getattr(target, name)
            wrapped = factory(previous, 1)
            setattr(target, name, wrapped)
        else:
            previous = getattr(target, name)
            wrapped = factory(previous, 0)
            setattr(target, name, wrapped)
        setattr(target, guard, previous)
        return previous, wrapped
    except Exception:
        return None

def _v218ui_targets():
    module = sys.modules.get('gclient.util.gun_skin_util')
    return _v841m2_gun_skin_targets(module) if module is not None else []

def _v218ui_install_name(name, factory):
    replacements = {}
    keepalive = []
    try:
        targets = _v218ui_targets()
    except Exception:
        targets = []
    for target in targets:
        wrapped = _v218ui_wrap_target(target, name, factory)
        if wrapped is None:
            continue
        previous, replacement = wrapped
        old_references = [previous, getattr(previous, '__func__', None)]
        # A UI module may have imported the raw helper before any of the older
        # hook layers ran.  Those authentic saved originals are identity-safe
        # to propagate too; unrelated same-name functions remain untouched.
        for guard in ('_orig_v841m2_' + name, '_orig_v839_' + name):
            old_references.append(getattr(target, guard, None))
        for old in old_references:
            if old is not None:
                replacements[id(old)] = replacement
                keepalive.append(old)
        keepalive.append(replacement)
    patched = 0
    if replacements:
        try:
            for module in list(sys.modules.values()):
                if module is None:
                    continue
                module_name = str(getattr(module, '__name__', '')).lower()
                if any(part in module_name for part in _V218UI_EXCLUDED):
                    continue
                try:
                    reference = getattr(module, name, None)
                    base = getattr(reference, '__func__', reference)
                    replacement = replacements.get(id(base))
                    if replacement is not None and reference is not replacement:
                        setattr(module, name, replacement)
                        patched += 1
                except Exception:
                    continue
        except Exception:
            pass
    return len(keepalive), patched

def _v218ui_propagate_existing(name):
    if name in _v218ui_existing_refs_done:
        return 0
    replacements = {}
    keepalive = []
    try:
        targets = _v218ui_targets()
    except Exception:
        targets = []
    for target in targets:
        try:
            replacement = getattr(target, name, None)
            if not callable(replacement):
                continue
            candidates = [getattr(target, '_orig_v841m2_' + name, None),
                          getattr(target, '_orig_v839_' + name, None)]
            for old in candidates:
                old = getattr(old, '__func__', old)
                if old is not None and old is not replacement:
                    replacements[id(old)] = replacement
                    keepalive.append(old)
            keepalive.append(replacement)
        except Exception:
            continue
    patched = 0
    if replacements:
        _v218ui_existing_refs_done.add(name)
        for module in list(sys.modules.values()):
            try:
                module_name = str(getattr(module, '__name__', '')).lower()
                if any(part in module_name for part in _V218UI_EXCLUDED):
                    continue
                reference = getattr(module, name, None)
                base = getattr(reference, '__func__', reference)
                replacement = replacements.get(id(base))
                if replacement is not None and reference is not replacement:
                    setattr(module, name, replacement)
                    patched += 1
            except Exception:
                continue
    return patched

def _v218ui_install():
    try:
        real = _v218ui_install_name('GetRealGunSkinIcon',
                                    _v218ui_real_icon_factory)
        gun = _v218ui_install_name('GetGunIconBySkinGuiseItemId',
                                   _v218ui_gun_icon_factory)
        backpack = _v218ui_propagate_existing('GetBackpackGunSkinItemId')
        _install_log_key = ('install-status', tuple(real), tuple(gun), backpack)
        _install_log_count = _v218ui_log_seen.get(_install_log_key, 0)
        if _install_log_count < 2:
            _plog('[UIICON] local consumer hooks real=%s gun=%s backpack_refs=%d' %
                  (real, gun, backpack))
        _v218ui_log_seen[_install_log_key] = _install_log_count + 1
        return real[0] + gun[0] + backpack
    except Exception:
        return 0

_v218ui_previous_install = _v218li_install

def _v218ui_install_with_previous():
    # Preserve the established installer's return contract (its real-icon
    # target count); the additional consumers have their own bounded log.
    count = _v218ui_previous_install()
    _v218ui_install()
    return count

_v218li_install = _v218ui_install_with_previous
try:
    _v218li_install()
except Exception:
    pass
_plog('[UIICON] authentic local icon propagation ready')

# v2.18-ui4 is integrated in _v218ui_real_icon_factory above.  There is no
# additional outer helper reference to lose between installation and a native
# call.  The existing installer and its return contract remain unchanged.
_plog('[PAIRICON] in-wrapper catalog/native/Nearby icon pairs ready')

# v10.5-displaysync1: keep one authentic selected appearance coherent across
# the native consumers that do not call GetRealGunSkinIcon.  These are scoped,
# per-call display views, not server-backed item mutation and not a global
# CItem/property override.  Attachment containers, GUID ownership, gameplay
# state, magnification and the established WeaponCase/FX path pass through.
_v218display_log_seen = {}
_v218display_stack = []
_v218display_drop_records = {}
_V218DISPLAY_PRIMITIVES = (str, bytes, int, float, bool, type(None))

def _v218display_log(key, message, limit=1):
    try:
        count = _v218display_log_seen.get(key, 0)
        if count >= limit:
            return
        if len(_v218display_log_seen) >= 100 and key not in _v218display_log_seen:
            return
        _plog('[DISPLAYSYNC] %s' % message)
        _v218display_log_seen[key] = count + 1
    except Exception:
        pass

def _v218display_field(value, name, default=None):
    """Read one native/mapping field without invoking an unbounded lookup."""
    if value is None or isinstance(value, _V218DISPLAY_PRIMITIVES):
        return default
    try:
        result = getattr(value, name, None)
        if result is not None:
            return result
    except Exception:
        pass
    try:
        getter = getattr(value, 'get', None)
        if callable(getter):
            result = getter(name, default)
            if result is not None:
                return result
    except Exception:
        pass
    try:
        return value[name]
    except Exception:
        return default

def _v218display_int(value, default=0):
    try:
        return int(value)
    except Exception:
        return default

def _v218display_drop_snapshot(equip, guid, forced=0):
    """Capture only a proven local drop; later menu changes do not rewrite it."""
    try:
        guid = str(guid or '')
        equip = int(equip or 0)
        if not guid or not equip:
            return
        record = _v218li_selected_equip(equip)
        if not record or (forced and int(record[1]) != int(forced)):
            _v218display_drop_records.pop(guid, None)
            return
        if len(_v218display_drop_records) >= 128:
            _v218display_drop_records.pop(next(iter(
                _v218display_drop_records)), None)
        _v218display_drop_records[guid] = (equip, record, time.time())
        _v218display_log(('drop-snapshot', guid, record[1], record[2]),
                         'drop snapshot guid=%s equip=%d template=%d item=%d'
                         % (guid, equip, record[1], record[2]), 1)
    except Exception:
        pass

def _v218display_norm_owner_id(val):
    """Normalize int or IdManager str owner id; 0 / '' / None -> None."""
    if val is None or isinstance(val, bool):
        return None
    if isinstance(val, int):
        return val if val > 0 else None
    if isinstance(val, (bytes, bytearray)):
        try:
            val = val.decode('utf-8', 'ignore')
        except Exception:
            return None
    if isinstance(val, str):
        s = val.strip()
        if not s or s == '0':
            return None
        try:
            iv = int(s)
            return iv if iv > 0 else None
        except Exception:
            return s
    return None

def _v218display_local_owner_ids():
    """Exact set of non-empty IDs identifying the local player (int + str)."""
    ids = set()
    try:
        cands = []
        getter = globals().get('_local_combat_avatar')
        if callable(getter):
            loc = getter()
            if loc is not None:
                cands.append(loc)
        g = globals().get('genv') or getattr(
            sys.modules.get('gclient.client_env'), 'genv', None)
        if g is not None:
            p = getattr(g, 'player', None)
            if p is not None:
                cands.append(p)
        for obj in cands:
            for attr in ('id', 'entity_id', 'player_id', 'owner_id', 'aid', 'uid'):
                nid = _v218display_norm_owner_id(getattr(obj, attr, None))
                if nid is not None:
                    ids.add(nid)
    except Exception:
        pass
    return ids

def _v218display_put_drop_record(guid, eq, rec, stamp=None):
    """Store guid -> (eq, rec, ts) in _v218display_drop_records (bounded 128)."""
    try:
        g = str(guid or '')
        if not g or not rec:
            return
        if len(_v218display_drop_records) >= 128 and g not in _v218display_drop_records:
            now = float(stamp if stamp is not None else time.time())
            stale = [k for k, v in list(_v218display_drop_records.items())
                     if now - float(v[2]) > 900.0]
            for k in stale:
                _v218display_drop_records.pop(k, None)
            if len(_v218display_drop_records) >= 128:
                oldest = sorted(_v218display_drop_records.items(),
                                key=lambda kv: float(kv[1][2]))[:32]
                for k, _ in oldest:
                    _v218display_drop_records.pop(k, None)
        _v218display_drop_records[g] = (
            int(eq or 0), rec, float(stamp if stamp is not None else time.time()))
    except Exception:
        pass

def _v218display_drop_ids(value):
    """Collect candidate string/entity guids from value, value.data, item_data."""
    out = []
    for obj in (value,
                _v218display_field(value, 'data', None),
                _v218display_field(value, 'item_data', None)):
        if obj is None or isinstance(obj, _V218DISPLAY_PRIMITIVES):
            continue
        for fld in ('guid', 'weapon_guid', 'item_guid', 'id'):
            raw = _v218display_field(obj, fld, None)
            if raw is None or isinstance(raw, bool):
                continue
            # CCombatItem.id is a string entity/item GUID; ignore small numeric
            # template/table row ids so item_data['id'] never collides.
            if fld == 'id' and isinstance(raw, int):
                continue
            s = str(raw)
            if s and s not in out:
                out.append(s)
    return out

def _v218display_extract_owner_ids(value):
    """Read non-empty owner_id / dye_owner_id from value, data, or item_data."""
    found = []
    for obj in (value,
                _v218display_field(value, 'data', None),
                _v218display_field(value, 'item_data', None)):
        if obj is None or isinstance(obj, _V218DISPLAY_PRIMITIVES):
            continue
        for field in ('owner_id', 'dye_owner_id'):
            nid = _v218display_norm_owner_id(_v218display_field(obj, field, None))
            if nid is not None and nid not in found:
                found.append(nid)
    return found

def _v218display_drop_equip_id(value):
    """Resolve equip_id for a ground CombatItem / CombatItemEntity."""
    for obj in (value,
                _v218display_field(value, 'data', None),
                _v218display_field(value, 'item_data', None)):
        if obj is None or isinstance(obj, _V218DISPLAY_PRIMITIVES):
            continue
        eq = _v218display_int(_v218display_field(obj, 'equip_id', 0))
        if eq:
            return eq
        proto = _v218display_field(obj, 'item_proto', None)
        if proto is not None:
            eq = _v218display_int(_v218display_field(proto, 'equip_id', 0))
            if eq:
                return eq
        iid = _v218display_int(_v218display_field(obj, 'item_id', 0))
        if iid:
            for mname in ('gclient.data.combat_item_data',
                          'gshare.data.combat_item_data'):
                mod = sys.modules.get(mname)
                data = getattr(mod, 'data', None) if mod is not None else None
                row = _data_get(data, iid, None) if data is not None else None
                if row is not None:
                    eq = _v218display_int(_proto_get(row, 'equip_id', 0))
                    if eq:
                        return eq
    return 0

def _v218display_in_local_backpack(value):
    """True when value is currently held inside the local player's backpack."""
    try:
        if value is None or isinstance(value, _V218DISPLAY_PRIMITIVES):
            return False
        _gl = globals().get('_local_combat_avatar')
        local = _gl() if callable(_gl) else None
        if local is None:
            return False
        guid = str(_v218display_field(value, 'guid', '')
                   or _v218display_field(value, 'weapon_guid', '')
                   or _v218display_field(value, 'item_guid', '') or '')
        bp = getattr(local, 'backpack', None)
        if bp is not None:
            if guid:
                for fn_name in ('Get', 'get'):
                    fn = getattr(bp, fn_name, None)
                    if callable(fn):
                        try:
                            if fn(guid) is not None:
                                return True
                        except Exception:
                            pass
            if isinstance(bp, dict) and guid and guid in bp:
                return True
            try:
                slots = getattr(bp, 'slots', None)
                if slots is not None:
                    vals = slots.values() if hasattr(slots, 'values') else slots
                    for it in vals:
                        if it is value:
                            return True
                        if guid and str(getattr(it, 'guid', '') or '') == guid:
                            return True
            except Exception:
                pass
        try:
            cur = local.GetCurWeapon()
            if cur is value or (guid and str(getattr(cur, 'guid', '') or '') == guid):
                return True
        except Exception:
            pass
    except Exception:
        pass
    return False

def _v218display_foreign_owner(value):
    """True when this weapon object belongs to SOMEBODY ELSE (loot / death box)."""
    try:
        owners = _v218display_extract_owner_ids(value)
        if not owners:
            return False
        mine = _v218display_local_owner_ids()
        if not mine:
            return False
        for oid in owners:
            if oid in mine:
                return False
        return True
    except Exception:
        return False

def _v218display_resolve(value, drop=False, depth=0, seen=None):
    """Return (selected_record, explicit_weapon_identity), fail-closed."""
    if value is None or isinstance(value, _V218DISPLAY_PRIMITIVES) or depth > 2:
        return None, False
    if seen is None:
        seen = set()
    marker = id(value)
    if marker in seen:
        return None, False
    seen.add(marker)

    guid = _v218display_field(value, 'guid', '') or \
        _v218display_field(value, 'weapon_guid', '') or \
        _v218display_field(value, 'item_guid', '')
    if drop:
        # r63 (dump-verified gshare/icombat_item.py:289 CreateCombatItemByBackpackItem):
        # When the local player drops a held weapon onto the ground, the server
        # creates a NEW CombatItem guid via IdManager.genid() AND stamps the
        # local player's owner_id onto it.  World loot / crates / floor spawns
        # carry NO owner_id (0/None/''); enemy drops / death boxes carry the
        # enemy's owner_id.
        # Admit ONLY:
        #   (1) exact local GUID captured in _v218display_drop_records, OR
        #   (2) positive non-empty owner_id / dye_owner_id strictly matching
        #       the local player's ID -> local selected skin for that equip_id.
        # Everything else fails closed to (None, True) -> 100% DEFAULT ART.
        try:
            cand_ids = _v218display_drop_ids(value)
            if guid and str(guid) not in cand_ids:
                cand_ids.insert(0, str(guid))
            now = time.time()
            actual_equip = _v218display_drop_equip_id(value)
            for gid in cand_ids:
                entry = _v218display_drop_records.get(gid)
                if not entry:
                    continue
                equip, record, stamp = entry
                if now - float(stamp) > 1800.0:
                    _v218display_drop_records.pop(gid, None)
                    continue
                if actual_equip and int(equip) and actual_equip != int(equip):
                    cfn = globals().get('_v67_canonical_equip')
                    if not (callable(cfn) and _safe_int(cfn(actual_equip), 0) == _safe_int(cfn(equip), 0)):
                        continue
                return record, True
            owners = _v218display_extract_owner_ids(value)
            if owners:
                mine = _v218display_local_owner_ids()
                if mine and any(oid in mine for oid in owners):
                    eq = actual_equip
                    if eq:
                        rec = _v218li_selected_equip(eq)
                        if not rec:
                            cfn = globals().get('_v67_canonical_equip')
                            ce = _safe_int(cfn(eq), 0) if callable(cfn) else 0
                            if ce and ce != eq:
                                rec = _v218li_selected_equip(ce)
                        if rec:
                            for gid in cand_ids:
                                _v218display_put_drop_record(gid, eq, rec, now)
                            return rec, True
            # r68: match freshly dropped / swapped-out world guns recorded by
            # Backpack.on_setattr / IBackpack.Remove / OnExchangeSlot / DropItem.
            # World loot & enemy drops without a local removal still fail closed.
            mfn = globals().get('_v2200_match_drop_item')
            if callable(mfn):
                mrec = mfn(value, actual_equip, cand_ids)
                if mrec:
                    return mrec, True
        except Exception:
            pass
        return None, True

    # r57: loot box / enemy death box gate.  This object belongs to somebody
    # else, so it shows its DEFAULT skin no matter what the loadout says.  The
    # moment the user picks it up it stops being foreign (the local player owns
    # it), and if they then drop it again `_v218display_drop_snapshot` records
    # the appearance for that GUID and the 'drop' surfaces paint it.  Picking up
    # a DIFFERENT copy later, or finding the same weapon in another crate, is a
    # different object -> foreign again -> default again, which is exactly the
    # rule the user asked for.
    if _v218display_foreign_owner(value) and not _v218display_in_local_backpack(value):
        return None, True

    equip = _v218display_int(_v218display_field(value, 'equip_id', 0))
    gun = _v218display_int(_v218display_field(value, 'gun_id', 0))
    if gun:
        # Authentic RefreshInfo fixtures and device objects use both actual
        # gun IDs and equip-slot IDs in this field.
        record = _v843l_selected_record(gun)
        if not record and gun in WEP_GUN_IDS:
            record = _v218li_selected_equip(gun)
        if record:
            return record, True
    if not equip and gun in WEP_GUN_IDS:
        equip = gun
    if equip:
        record = _v218li_selected_equip(equip)
        if record:
            return record, True
    try:
        gun_identity = bool(gun and (
            gun in WEP_GUN_IDS or gun in WEP_GUN_IDS.values()))
    except Exception:
        gun_identity = bool(gun and gun in WEP_GUN_IDS)
    if equip in WEP_GUN_IDS or gun_identity:
        return None, True

    # Native protos commonly expose only ``id`` rather than equip_id/gun_id.
    equip_proto = _v218display_field(value, 'equip_proto', None)
    if equip_proto is not None:
        proto_equip = _v218display_int(
            _v218display_field(equip_proto, 'equip_id', 0)
            or _v218display_field(equip_proto, 'id', 0))
        if proto_equip:
            record = _v218li_selected_equip(proto_equip)
            if record:
                return record, True
            if proto_equip in WEP_GUN_IDS:
                return None, True
    gun_proto = _v218display_field(value, 'gun_proto', None)
    if gun_proto is not None:
        proto_gun = _v218display_int(
            _v218display_field(gun_proto, 'gun_id', 0)
            or _v218display_field(gun_proto, 'id', 0))
        if proto_gun:
            record = _v843l_selected_record(proto_gun)
            if record:
                return record, True
            return None, True

    for field_name in ('skin_template_id', 'guise_template_id'):
        template = _v218display_int(
            _v218display_field(value, field_name, 0))
        template_equip = int(SKIN_TO_EQUIP.get(template, 0) or 0)
        if template_equip:
            record = _v218li_selected_equip(template_equip)
            if record and int(record[1]) == template:
                return record, True
            return None, True

    for field_name in ('item_id', 'skin_item_id', 'guise_item_id'):
        item_id = _v218display_int(_v218display_field(value, field_name, 0))
        if item_id in WEP_GUN_IDS:
            return _v218li_selected_equip(item_id), True
        template = int(ITEM_TO_SKIN.get(item_id, 0) or 0)
        item_equip = int(SKIN_TO_EQUIP.get(template, 0) or 0)
        if item_equip:
            record = _v218li_selected_equip(item_equip)
            if record and int(record[1]) == template and int(record[2]) == item_id:
                return record, True
            return None, True

    # Some panels receive a proto or wrapper instead of the CItem itself.
    # Recurse only through known weapon containers and only to depth two.
    for field_name in ('info', 'data', 'gun_info', '_gun_info', 'equipment',
                       'item', 'gun', 'cur_gun', 'current_gun', 'avatar_weapon',
                       'bind_item', 'combatitem', 'equip_proto', 'item_proto',
                       'gun_proto'):
        nested = _v218display_field(value, field_name, None)
        if nested is None or nested is value or isinstance(
                nested, _V218DISPLAY_PRIMITIVES):
            continue
        record, explicit = _v218display_resolve(
            nested, drop=False, depth=depth + 1, seen=seen)
        if record or explicit:
            return record, explicit
    return None, False

def _v218display_refresh_record(panel, args, kwargs):
    """Explicit row identity first; never paint an unselected row from self."""
    if not sync_attrs.get('bSkinHack', False):
        return None
    for value in tuple(args) + tuple(kwargs.values()):
        record, explicit = _v218display_resolve(value)
        if record:
            return record
        if explicit:
            return None
    record, unused_explicit = _v218display_resolve(panel)
    return record

def _v218display_visual_values(record, hud=False):
    """Only authentic visual fields are overridden in the temporary view."""
    try:
        equip, template, item_id = record
        kind = _v218pair_cosmetic_kind(record)
        if kind not in ('skin', 'guise'):
            return {}, ''
        if kind == 'guise':
            values = {
                'skin_item_id': 0,
                'guise_item_id': item_id,
                'display_skin_item_id': 0,
                'display_guise_item_id': item_id,
                'skin_template_id': 0,
                'guise_template_id': template,
                'display_skin_template_id': 0,
                'display_guise_template_id': template,
            }
            name = str(WEP_SKIN_INFO.get(template, {}).get('name', '') or '')
            if name:
                values['guise_name'] = name
        else:
            values = {
                'skin_item_id': item_id,
                'guise_item_id': 0,
                'display_skin_item_id': item_id,
                'display_guise_item_id': 0,
                'skin_template_id': template,
                'guise_template_id': 0,
                'display_skin_template_id': template,
                'display_guise_template_id': 0,
            }
            if hud:
                # hud_bottom_arms_base_comp.SetAvatarWeapon chooses its
                # selected/default HUD icon specifically from the guise
                # template row.  Supply the authentic selected skin template
                # only to this display consumer; raw cosmetic IDs remain in
                # their authentic skin/guise namespace.
                values['guise_template_id'] = template
                values['display_guise_template_id'] = template
        return values, kind
    except Exception:
        return {}, ''

def _v218display_ultra_proto_values(record):
    """Authentic quality-5 lobby icon fallback for the bottom HUD only.

    EVO/Xtreme template rows normally provide icon_outline_replace and keep
    the v10.4 path byte-for-byte.  Ultra rows without that replacement fall
    back to item_proto.icon_outline in WeaponNodeBase.SetAvatarWeapon.  Supply
    only the selected lobby row's own icon fields; never borrow another skin.
    """
    try:
        equip, template, item_id = record
        info = (globals().get('WEP_SKIN_INFO') or {}).get(template) or {}
        proto = (globals().get('SKIN_LOBBY_PROTO') or {}).get(template)
        if proto is None:
            # Bounded O(1) reads of already-loaded authentic data; no import,
            # catalog scan, downloader, or native icon-helper recursion.
            for module_name in ('gclient.data.lobby_item_data',
                                'gclient.data.lobby_gun_skin_item_data'):
                module = sys.modules.get(module_name)
                data = getattr(module, 'data', None) if module is not None else None
                if data is None:
                    continue
                proto = _data_get(data, item_id, None)
                if proto is not None:
                    break
        quality = _safe_int(info.get('skin_quality'), 0)
        if not quality:
            quality = _safe_int(_proto_get(
                proto, 'quality', _proto_get(proto, 'rarity', 0)), 0)
        if quality != 5:  # existing special-optics tier map: 5 = Ultra
            return {}
        # r64: NEVER fall back to lobby icon / icon_id / small_icon_id (those
        # are 10/11-digit colored lobby skin cards, not HUD silhouettes).
        # Return only authentic icon_outline / icon_outline_2; skins without a
        # silhouette leave item_proto['icon_outline'] (base weapon white outline).
        outline = _proto_get(proto, 'icon_outline', None)
        outline_2 = _proto_get(proto, 'icon_outline_2', None)
        if not outline and not outline_2:
            return {}
        out = {}
        if outline:
            out['icon_outline'] = outline
        if outline_2 or outline:
            out['icon_outline_2'] = outline_2 or outline
        return out
    except Exception:
        return {}

class _V218DisplayProxy(object):
    """Read-only visual overlay; all other state forwards to the real object.

    r51: __class__ spoofing REMOVED.  It used to report the target's class:

        @property
        def __class__(self):
            return object.__getattribute__(self, '_target').__class__

    That is what crashed the device.  The traceback was

        File "gclient/gameplay/uicomponents/uigunrefit/
              hud_gunrefit_backpack_comp.py", line 161, in RefreshInfo
        File "<string>", line 26057, in wrapper        <- our shim
        SystemError: .../Objects/tupleobject.c:927: bad argument to
                     internal function

    A __class__ property only lies to PYTHON-level isinstance().  Any
    C-level check - PyObject_TypeCheck, PyTuple/PyList fast paths,
    vectorcall argument validation - sees the real type (a plain
    _V218DisplayProxy) while the object claims to be a CItem, so the
    engine hands it to a routine that expects the native layout and the
    interpreter aborts the call.  A proxy is only safe as long as it
    never claims to be something it is not.
    """
    __slots__ = ('_target', '_visual_values', '_record', '_kind')

    def __init__(self, target, values, record, kind):
        object.__setattr__(self, '_target', target)
        object.__setattr__(self, '_visual_values', values)
        object.__setattr__(self, '_record', record)
        object.__setattr__(self, '_kind', kind)

    def __getattr__(self, name):
        values = object.__getattribute__(self, '_visual_values')
        if name in values:
            return values[name]
        return getattr(object.__getattribute__(self, '_target'), name)

    def __setattr__(self, name, value):
        if name in _V218DisplayProxy.__slots__:
            object.__setattr__(self, name, value)
        else:
            setattr(object.__getattribute__(self, '_target'), name, value)

    def get(self, name, default=None):
        values = object.__getattribute__(self, '_visual_values')
        if name in values:
            return values[name]
        return _v218display_field(
            object.__getattribute__(self, '_target'), name, default)

    def __getitem__(self, name):
        values = object.__getattribute__(self, '_visual_values')
        if name in values:
            return values[name]
        return object.__getattribute__(self, '_target')[name]

    def __setitem__(self, name, value):
        object.__getattribute__(self, '_target')[name] = value

    def __contains__(self, name):
        values = object.__getattribute__(self, '_visual_values')
        if name in values:
            return True
        return name in object.__getattribute__(self, '_target')

    def __iter__(self):
        return iter(object.__getattribute__(self, '_target'))

    def __len__(self):
        return len(object.__getattribute__(self, '_target'))

    def __repr__(self):
        return '<V218DisplayProxy %r>' % (
            object.__getattribute__(self, '_target'),)

def _v218display_proxy(value, record, hud=False):
    if not record or value is None or isinstance(value, _V218DISPLAY_PRIMITIVES):
        return value
    if type(value) is _V218DisplayProxy:
        return value
    values, kind = _v218display_visual_values(record, hud=hud)
    if not values:
        return value
    if hud:
        ultra_values = _v218display_ultra_proto_values(record)
        if ultra_values:
            item_proto = _v218display_field(value, 'item_proto', None)
            if item_proto is not None:
                values = dict(values)
                values['item_proto'] = _V218DisplayProxy(
                    item_proto, ultra_values, record, kind)
                _v218display_log(
                    ('ultra-hud-icon', record,
                     ultra_values.get('icon_outline')),
                    '[DISPLAYSYNC] ultra-hud-icon equip=%s template=%s '
                    'item=%s icon=%s' % (
                        record[0], record[1], record[2],
                        ultra_values.get('icon_outline')), 1)
    return _V218DisplayProxy(value, values, record, kind)

def _v218display_restore_panel(panel, proxies):
    """Do not let a native-stored temporary proxy outlive its refresh call."""
    if not proxies:
        return
    try:
        dictionary = getattr(panel, '__dict__', None)
        if isinstance(dictionary, dict):
            for name, current in list(dictionary.items()):
                if type(current) is _V218DisplayProxy:
                    setattr(panel, name, object.__getattribute__(
                        current, '_target'))
    except Exception:
        pass
    for name in ('avatar_weapon', 'combatitem', 'bind_item', 'weapon',
                 'item', 'info', 'data', 'gun_info', 'cur_gun', 'current_gun'):
        try:
            current = getattr(panel, name, None)
            if type(current) is _V218DisplayProxy:
                setattr(panel, name, object.__getattribute__(current, '_target'))
        except Exception:
            pass

_V218DISPLAY_BROWSE_SURFACES = frozenset((
    # rev 30 (vc260): the UIs that rebuild display cases while the user
    # browses.  A live browse means the game is churning the same thread;
    # our apply/optic machinery must back off until it goes quiet.
    'gunsmith-backpack', 'gunsmith-config', 'armory-grid',
    'backpack-select', 'gun-select-grid', 'backpack-weapon',
))

def _v218display_method_factory(surface, mode='held', hud=False):
    def factory(previous):
        def wrapper(self, *args, **kwargs):
            # rev 30 (vc260): stamp the browse so the weapon FX pump can
            # back off (debug-15: 0.59-0.83 s apply passes against preview
            # case rebuilds, stalls to 3.35 s, one logout).
            if surface in _V218DISPLAY_BROWSE_SURFACES:
                try:
                    _stamp = globals().get('_v218r_note_refit')
                    if callable(_stamp):
                        _stamp()
                except Exception:
                    pass
            if not sync_attrs.get('bSkinHack', False):
                return previous(self, *args, **kwargs)
            record = None
            if mode == 'drop':
                for value in tuple(args) + tuple(kwargs.values()):
                    record, unused_explicit = _v218display_resolve(
                        value, drop=True)
                    if record:
                        break
            else:
                record = _v218display_refresh_record(self, args, kwargs)
            if not record:
                return previous(self, *args, **kwargs)

            # r51: NO argument proxying.  See _V218DisplayProxy - a Python
            # object claiming another __class__ aborts C-level call paths
            # (SystemError tupleobject.c:927, raised from RefreshInfo).
            # The panel's own attributes carry the visual overlay; the
            # engine call gets the real objects unchanged.
            context = {'record': record, 'surface': surface, 'mode': mode}
            _v218display_stack.append(context)
            _v218display_log((surface, record[0], record[1], record[2]),
                             '%s equip=%d template=%d item=%d mode=%s'
                             % (surface, record[0], record[1], record[2], mode),
                             1)
            try:
                _res = previous(self, *args, **kwargs)
                if hud:
                    try:
                        _v218display_apply_hud_outline(self, record, surface, args)
                    except Exception:
                        pass
                return _res
            finally:
                try:
                    if _v218display_stack and _v218display_stack[-1] is context:
                        _v218display_stack.pop()
                    else:
                        for index in range(len(_v218display_stack) - 1, -1, -1):
                            if _v218display_stack[index] is context:
                                _v218display_stack.pop(index)
                                break
                except Exception:
                    pass
        wrapper._v218display_method = surface
        return wrapper
    return factory

def _v218display_resolve_outline_icon(record, weapon_obj=None):
    """Resolve authentic bottom-HUD weapon silhouette icon (dump-verified).

    Matches SpectatorWeaponNode.Refresh (hud_spectator_comp.py:91) and
    GunSmithBackpackSideBarItem.SetNodeInfo (gunsmith_backpack_window.py:82):
      gun_skin_template_data.data.get(template) ->
        'icon_outline_2_replace' (dual) or 'icon_outline_replace'.
    Falls back to authentic lobby 'icon_outline' / 'icon_outline_2' only.
    """
    try:
        equip, template, item_id = record
        is_dual = False
        if weapon_obj is not None:
            try:
                is_dual = bool(getattr(weapon_obj, 'is_dual_weapon', False))
                if not is_dual:
                    wutil = sys.modules.get('gshare.weapon_util')
                    fn = getattr(wutil, 'IsWeaponDualWielding', None) if wutil else None
                    ps = getattr(weapon_obj, 'part_slots', None)
                    if callable(fn) and ps is not None:
                        is_dual = bool(fn(equip, ps))
            except Exception:
                is_dual = False
        mod = sys.modules.get('gclient.data.gun_skin_template_data')
        data = getattr(mod, 'data', None) if mod is not None else None
        row = _data_get(data, template, None) if data is not None else None
        if row is not None:
            keys = (('icon_outline_2_replace', 'icon_outline_replace')
                    if is_dual else ('icon_outline_replace',))
            for k in keys:
                val = _proto_get(row, k, None)
                if val:
                    return val
        ultra = _v218display_ultra_proto_values(record)
        if ultra:
            val = ((ultra.get('icon_outline_2') if is_dual else None)
                   or ultra.get('icon_outline'))
            if val:
                return val
    except Exception:
        pass
    return None

def _v218display_paint_weapon_node(node, record, surface, fallback_weapon=None):
    """Paint one WeaponNode's image_weapon.texture if authentic outline icon exists."""
    widget = getattr(node, 'image_weapon', None)
    if widget is None or not hasattr(widget, 'texture'):
        return False
    weapon_obj = getattr(node, 'avatar_weapon', None)
    if weapon_obj is None:
        weapon_obj = fallback_weapon
    if (weapon_obj is not None and _v218display_foreign_owner(weapon_obj)
            and not _v218display_in_local_backpack(weapon_obj)):
        return False
    if record is None and weapon_obj is not None:
        record, _ = _v218display_resolve(weapon_obj, drop=False)
    if not record:
        return False
    icon_val = _v218display_resolve_outline_icon(record, weapon_obj)
    if not icon_val:
        return False
    widget.texture = icon_val
    _v218display_log(
        ('hud-outline', surface, record[0], record[1], icon_val),
        'hud-outline applied surface=%s equip=%d template=%d icon=%r'
        % (surface, record[0], record[1], icon_val), 2)
    return True

def _v218display_apply_hud_outline(panel, record, surface, args=()):
    """Paint self.image_weapon.texture on bottom-HUD weapon nodes (dump-verified)."""
    try:
        if panel is None:
            return
        if hasattr(panel, 'image_weapon'):
            _v218display_paint_weapon_node(
                panel, record, surface, fallback_weapon=(args[0] if args else None))
            return
        nodes = getattr(panel, 'panel_weapons', None)
        if nodes:
            for node in nodes:
                if node is not None and hasattr(node, 'image_weapon'):
                    _v218display_paint_weapon_node(node, None, surface)
    except Exception:
        pass

def _v218display_current_record():
    if not sync_attrs.get('bSkinHack', False):
        return None
    if _v218display_stack:
        return _v218display_stack[-1].get('record')
    if _v218li_refresh_stack:
        return _v218li_refresh_stack[-1]
    return None

def _v218display_realtime_factory(previous):
    """UIBakeTexture.LoadGunRealtimeIcon(self,equip,skin,guise,parts,...)."""
    def wrapper(self, *args, **kwargs):
        record = _v218display_current_record()
        if not record:
            return previous(self, *args, **kwargs)
        values, kind = _v218display_visual_values(record)
        if not values:
            return previous(self, *args, **kwargs)
        skin_template = values.get('skin_template_id', 0)
        guise_template = values.get('guise_template_id', 0)
        call_args = list(args)
        call_kwargs = dict(kwargs)
        # Preserve every authentic positional/keyword shape.  In particular,
        # do not pad positional args when equip_id/parts arrived by keyword:
        # doing so would duplicate equip_id and change the native contract.
        if len(call_args) > 1:
            call_args[1] = skin_template
            call_kwargs.pop('skin_id', None)
        else:
            call_kwargs['skin_id'] = skin_template
        if len(call_args) > 2:
            call_args[2] = guise_template
            call_kwargs.pop('guise_id', None)
        else:
            call_kwargs['guise_id'] = guise_template
        _v218display_log(('realtime', record[0], record[1], record[2], kind),
                         'realtime equip=%d skin=%d guise=%d parts=preserved'
                         % (record[0], skin_template, guise_template), 1)
        return previous(self, *call_args, **call_kwargs)
    wrapper._v218display_realtime = True
    return wrapper

def _v218display_install():
    count = 0
    # Runtime-dump qualified names are required here.  v10.3's shortened
    # module labels matched host fakes but not sys.modules on the device.
    specs = (
        ('gclient.gamesystem.uigunsmith.gunsmith_backpack_window',
         'BackpackGunNode', 'RefreshInfo', 'gunsmith-backpack', 'held', False),
        ('gclient.gamesystem.uigunsmith.gunsmith_backpack_window',
         'GunSmithBackpackGunNode', 'RefreshInfo', 'gunsmith-backpack',
         'held', False),
        ('gclient.gamesystem.uigunsmith.gunsmith_backpack_window',
         'GunSmithBackpackGunConfigNode', 'RefreshInfo', 'gunsmith-config',
         'held', False),
        ('gclient.gamesystem.uigunsmith.gun_armory_window',
         'GunArmoryWeaponListItemNode', 'RefreshData', 'armory-grid',
         'held', False),
        ('gclient.gamesystem.uigunsmith.gun_armory_window',
         'GunArmoryWeaponListItemNode', 'RefreshNode', 'armory-grid',
         'held', False),
        ('gclient.gameplay.logic_moba.ui.moba_hud_backpack_comp',
         'WeaponNode', 'UpdatePanel', 'backpack-weapon', 'held', False),
        ('gclient.gameplay.uicomponents.hud_backpack_select_comp',
         'BackpackSelectGunNode', 'RefreshInfo', 'backpack-select',
         'held', False),
        ('gclient.gameplay.logic_base.ui.hud_bottom_arms_base_comp',
         'WeaponNodeBase', 'SetAvatarWeapon', 'bottom-hud', 'held', True),
        # SmallWeaponNode overrides SetAvatarWeapon before calling super.
        # Cover the leaf as well as the base, plus the v2 HUD variant.
        ('gclient.gameplay.logic_base.ui.hud_bottom_arms_base_comp',
         'SmallWeaponNode', 'SetAvatarWeapon', 'bottom-hud-small',
         'held', True),
        ('gclient.gameplay.logic_base.ui.hud_bottom_arms_base_v2_comp',
         'SmallWeaponNode', 'SetAvatarWeapon', 'bottom-hud-small-v2',
         'held', True),
        ('gclient.gameplay.logic_base.ui.hud_bottom_arms_base_v2_comp',
         'WeaponReloadNode', 'SetAvatarWeapon', 'bottom-hud-reload-v2',
         'held', True),
        # r61: the vc273 dump shows the ACTUAL in-match bottom-arms drivers:
        # HudBottomArmsBaseV2Comp.OnChangeWeapon / UpdatePanelGunWeapon own
        # the whole panel refresh (SetAvatarWeapon only stores the weapon
        # object and returns - the icon loads afterwards, outside the leaf's
        # wrapper window).  Wrapping the refresh methods keeps the display
        # window open across the icon loads of every slot.
        ('gclient.gameplay.logic_moba.ui.moba_hud_bottom_arms_v2_comp',
         'HudBottomArmsBaseV2Comp', 'OnChangeWeapon', 'bottom-hud-v2',
         'held', True),
        ('gclient.gameplay.logic_moba.ui.moba_hud_bottom_arms_v2_comp',
         'HudBottomArmsBaseV2Comp', 'UpdatePanelGunWeapon', 'bottom-hud-v2',
         'held', True),
        ('gclient.gameplay.logic_base.ui.hud_bottom_arms_base_v2_comp',
         'HudBottomArmsBaseComp', 'OnChangeWeapon', 'bottom-hud-v2-base',
         'held', True),
        ('gclient.gameplay.logic_base.ui.hud_bottom_arms_base_v2_comp',
         'HudBottomArmsBaseComp', 'UpdatePanelGunWeapon',
         'bottom-hud-v2-base', 'held', True),
        ('gclient.gameplay.logic_moba.ui.moba_hud_pickup_comp',
         'PickupItem', 'LoadData', 'pickup-drop', 'drop', False),
        ('gclient.gameplay.logic_base.ui.hud_pickup_pc_comp',
         'PickupItem', 'LoadData', 'pickup-drop-pc', 'drop', False),
        ('gclient.gameplay.logic_shootingrange.ui.shooting_range_hud_pickup_comp',
         'PickupItemShootingRange', 'LoadData', 'pickup-drop-range', 'drop', False),
    )
    for module_name, class_name, method_name, surface, mode, hud in specs:
        try:
            module = sys.modules.get(module_name)
            owner = getattr(module, class_name, None) if module else None
            if owner is None:
                _v218display_log(
                    ('target-missing', module_name, class_name, method_name),
                    'target missing module=%s class=%s method=%s'
                    % (module_name, class_name, method_name), 1)
                continue
            wrapped = bool(_v839_wrap_method(
                owner, method_name,
                _v218display_method_factory(surface, mode=mode, hud=hud)))
            count += int(wrapped)
            ready = wrapped or ('_orig_v839_' + method_name) in vars(owner)
            _v218display_log(
                ('target-ready' if ready else 'target-failed',
                 module_name, class_name, method_name),
                'target %s module=%s class=%s method=%s'
                % ('ready' if ready else 'FAILED', module_name,
                   class_name, method_name), 1)
        except Exception as exc:
            _v218display_log(
                ('target-error', module_name, class_name, method_name,
                 repr(exc)), 'target error %s.%s: %r'
                % (module_name, class_name, exc), 1)
            continue

    # Backward-compatible gun-refit grid module, also fully qualified.
    gun_select_module = (
        'gclient.gameplay.uicomponents.uigunrefit.'
        'hud_gunrefit_gun_select_comp')
    try:
        module = sys.modules.get(gun_select_module)
        for class_name, owner in list(vars(module).items()) if module else ():
            if not isinstance(owner, type) or getattr(
                    owner, '__module__', '') != module.__name__:
                continue
            count += int(bool(_v839_wrap_method(
                owner, 'RefreshInfo',
                _v218display_method_factory('gun-select-grid'))))
    except Exception:
        pass

    try:
        module = sys.modules.get('gclient.framework.ui.widgets.ui_bake_texture')
        owner = getattr(module, 'UIBakeTexture', None) if module else None
        if owner is not None:
            count += int(bool(_v839_wrap_method(
                owner, 'LoadGunRealtimeIcon', _v218display_realtime_factory)))
    except Exception:
        pass
    _v218display_log(('install', count), 'installed hooks=%d' % count, 2)
    return count

# Add exact-GUID snapshots without changing the established local drop factory
# or world WeaponCase behavior.  Both wrappers preserve exceptions/results.
_v218display_previous_drop_note = _v218drop_note_local

def _v218display_drop_note_with_snapshot(wid, args):
    result = _v218display_previous_drop_note(wid, args)
    guid = _v218drop_call_guid(wid, args)
    if guid:
        _v218display_drop_snapshot(wid, guid)
    return result

_v218drop_note_local = _v218display_drop_note_with_snapshot
_v218display_previous_drop_skin = _v218drop_forced_skin

def _v218display_drop_skin_with_snapshot(wid, args, kwargs):
    forced = _v218display_previous_drop_skin(wid, args, kwargs)
    guid = _v218drop_call_guid(wid, args)
    if guid and forced:
        _v218display_drop_snapshot(wid, guid, forced=forced)
    return forced

_v218drop_forced_skin = _v218display_drop_skin_with_snapshot

_v218display_previous_install = _v218li_install

def _v218display_install_with_previous():
    count = _v218display_previous_install()
    _v218display_install()
    return count

_v218li_install = _v218display_install_with_previous
try:
    _v218li_install()
except Exception:
    pass
_plog('[DISPLAYSYNC] scoped local/drop visual synchronization ready')

# v2.18-attach1: authentic max-progression attachments for menu-selected guns.
# Compatibility comes from the game's own GetWeaponPartIdListByType and
# gun_attachments_data.  No global unlock predicate, fabricated part, donor
# row, universal optic, account write, or other-player path is involved.
_v218att_log_seen = {}
_v218att_catalog_cache = {}
_v218att_applied = {}
_v218att_inventory_seen = set()

def _v218att_log(key, message, limit=1):
    try:
        count = _v218att_log_seen.get(key, 0)
        if count >= limit:
            return
        if len(_v218att_log_seen) >= 140 and key not in _v218att_log_seen:
            return
        _plog('[ATTACH] %s' % message)
        _v218att_log_seen[key] = count + 1
    except Exception:
        pass

def _v218att_modules():
    weapon_util = _import_module('gshare.weapon_util')
    consts = _import_module('gshare.consts')
    attachments = _import_module('gclient.data.gun_attachments_data')
    return weapon_util, consts, getattr(attachments, 'data', None)

def _v218att_part_types(consts):
    excluded = ('recevier', 'receiver', 'invalid', 'unknown', 'none',
                'count', 'max', 'all', 'num')
    found = {}
    try:
        for name, value in sorted(vars(consts).items()):
            if not name.startswith('WeaponPartType_'):
                continue
            short = name[len('WeaponPartType_'):]
            if any(token in short.lower() for token in excluded):
                continue
            part_type = _safe_int(value, 0)
            if part_type > 0:
                found.setdefault(part_type, short)
    except Exception:
        pass
    return sorted(found.items())

def _v218att_row(data, part_id):
    row = _data_get(data, part_id, None)
    if row is None:
        row = _data_get(data, str(part_id), None)
    return row

def _v218att_rank(row, part_id):
    def first(keys):
        for key in keys:
            value = _safe_int(_proto_get(row, key, 0), 0)
            if value:
                return value
        return 0
    unlock = first(('unlock_weapon_level', 'weapon_unlock_level',
                    'unlock_gun_level', 'gun_unlock_level', 'unlock_level',
                    'need_weapon_level', 'need_gun_level', 'weapon_level',
                    'gun_level', 'need_level', 'level_require',
                    'level_required'))
    if not unlock:
        # Different table exports spell levels as *_level or *_lv.  Only
        # rank authentic fields that combine a progression/weapon token with
        # a level token; never invent an ID or a compatibility relationship.
        try:
            for key, raw in _data_items(row):
                name = str(key).lower()
                levelish = ('level' in name or name == 'lv' or
                            name.endswith('_lv') or name.startswith('lv_'))
                progression = any(token in name for token in (
                    'unlock', 'open', 'need', 'require', 'weapon', 'gun'))
                if levelish and progression:
                    unlock = max(unlock, _safe_int(raw, 0))
        except Exception:
            pass
    level = first(('part_level', 'attachment_level', 'level'))
    quality = first(('quality', 'rarity', 'grade'))
    return unlock, level, quality, part_id

def _v218att_compatible(row, part_type, gun_id, equip_id):
    try:
        row_type = _safe_int(_proto_get(row, 'part_type', 0), 0)
        if row_type and row_type != part_type:
            return False
        for key in ('gun_id', 'equip_id', 'weapon_id'):
            value = _safe_int(_proto_get(row, key, 0), 0)
            if value and value not in (gun_id, equip_id):
                return False
        return True
    except Exception:
        return False

def _v218att_catalog(equip_id):
    """Return {real part_type: highest-progression authentic part_id}."""
    equip_id = _safe_int(equip_id, 0)
    gun_id = _safe_int((globals().get('WEP_GUN_IDS') or {}).get(
        equip_id), 0)
    key = (equip_id, gun_id)
    now = time.time()
    cached = _v218att_catalog_cache.get(key)
    if cached:
        ttl = 30.0 if cached.get('slots') else 1.0
        if now - cached.get('at', 0.0) < ttl:
            return dict(cached.get('slots') or {})
    slots = {}
    details = {}
    if not equip_id or not gun_id:
        return slots
    try:
        weapon_util, consts, data = _v218att_modules()
        list_fn = getattr(weapon_util, 'GetWeaponPartIdListByType', None)
        if not callable(list_fn) or data is None:
            _v218att_log(('module', equip_id),
                         'catalog unavailable equip=%d gun=%d list_fn=%s data=%s' %
                         (equip_id, gun_id, callable(list_fn), data is not None))
            return slots
        for part_type, part_name in _v218att_part_types(consts):
            try:
                raw = list_fn(gun_id, part_type)
                if isinstance(raw, (int, str)):
                    candidates = [raw]
                else:
                    candidates = list(raw or ())[:96]
            except Exception as exc:
                _v218att_log(('list', gun_id, part_type, repr(exc)),
                             'list miss gun=%d type=%s(%d) error=%r' %
                             (gun_id, part_name, part_type, exc))
                continue
            best = None
            for candidate in candidates:
                part_id = _safe_int(candidate, 0)
                if not part_id:
                    continue
                row = _v218att_row(data, part_id)
                if row is None or not _v218att_compatible(
                        row, part_type, gun_id, equip_id):
                    continue
                rank = _v218att_rank(row, part_id)
                if best is None or rank > best[0]:
                    best = rank, part_id
            if best is not None:
                slots[part_type] = best[1]
                details[part_name] = (best[1],) + tuple(best[0][:3])
    except Exception as exc:
        _v218att_log(('catalog', equip_id, repr(exc)),
                     'catalog guarded error equip=%d gun=%d error=%r' %
                     (equip_id, gun_id, exc))
    if len(_v218att_catalog_cache) >= 64:
        _v218att_catalog_cache.clear()
    _v218att_catalog_cache[key] = {'at': now, 'slots': dict(slots)}
    _v218att_log(('catalog', equip_id, tuple(sorted(slots.items()))),
                 'catalog equip=%d gun=%d slots=%r ranks=%r' %
                 (equip_id, gun_id, slots, details))
    return slots

def _v74_slot_value(part_id):
    """The value shape the game actually stores in a part_slots entry.

    r75 root cause of EVERY failed optic restore (r67 -> r74):
        WeaponBody.UpdatePartSlots(self, part_type, part_id)      (dump)
          src: gclient/gameplay/logic_base/equips/weapon_case.py:1521
          names: part_slots, setdefault
          consts: None, 'part_id'
    i.e. the native code is
        self.part_slots.setdefault(part_type, {})['part_id'] = part_id

    So part_slots[part_type] is a DICT carrying 'part_id', not a bare int.  We
    were seeding and writing bare ints, so:
      * the empty-dict case raised KeyError(3)      (r70 -> r74)
      * the seeded-int case raised TypeError("'int' object is not
        subscriptable") - exactly what debug-25 shows
    Both are the same mistake: the value shape was never a scalar.
    """
    try:
        return {'part_id': _safe_int(part_id, 0)}
    except Exception:
        return {'part_id': 0}

def _v218att_value_id(value):
    if value is None or isinstance(value, bool):
        return 0
    if isinstance(value, (int, str)):
        return _safe_int(value, 0)
    try:
        for key in ('part_id', 'id'):
            raw = _proto_get(value, key, None)
            if raw is not None:
                return _safe_int(raw, 0)
    except Exception:
        pass
    try:
        for name in ('part_id', 'id'):
            raw = getattr(value, name, None)
            if raw is not None:
                return _safe_int(raw, 0)
    except Exception:
        pass
    return 0

def _v218att_slot_key(keys, part_type):
    if part_type in keys:
        return part_type
    text = str(part_type)
    if text in keys:
        return text
    if keys and all(isinstance(key, str) for key in keys):
        return text
    return part_type

def _v218att_match(case, desired):
    """True=verified match, False=verified mismatch, None=no readable shape."""
    try:
        slots = getattr(case, 'part_slots', None)
    except Exception:
        slots = None
    if isinstance(slots, (list, tuple)):
        for part_type, part_id in desired.items():
            if part_type >= len(slots) or _v218att_value_id(
                    slots[part_type]) != part_id:
                return False
        return True
    if slots is not None and _data_items(slots):
        keys = {key for key, _value in _data_items(slots)}
        for part_type, part_id in desired.items():
            key = _v218att_slot_key(keys, part_type)
            if _v218att_value_id(_proto_get(slots, key, None)) != part_id:
                return False
        return True
    if isinstance(slots, dict) and not slots:
        return False if desired else True
    try:
        getter = getattr(case, 'GetWeaponPart', None)
        if callable(getter):
            for part_type, part_id in desired.items():
                if _v218att_value_id(getter(part_type)) != part_id:
                    return False
            return True
    except Exception:
        pass
    return None

def _v218att_write_slots(case, desired):
    """Shape-safe writes to the real part_slots member; return written types."""
    written = set()
    try:
        slots = getattr(case, 'part_slots', None)
    except Exception:
        return written
    if isinstance(slots, (list, tuple)):
        mutable = list(slots)
        changed = False
        for part_type, part_id in desired.items():
            if part_type >= len(mutable):
                continue
            old = mutable[part_type]
            if old is not None and (isinstance(old, bool) or
                                    not isinstance(old, (int, str))):
                continue
            value = str(part_id) if isinstance(old, str) else part_id
            if _v218att_value_id(old) != part_id:
                mutable[part_type] = value
                written.add(part_type)
                changed = True
        if changed:
            try:
                setattr(case, 'part_slots',
                        tuple(mutable) if isinstance(slots, tuple) else mutable)
            except Exception:
                written.clear()
        return written
    if slots is None or not hasattr(slots, '__setitem__'):
        return written
    entries = _data_items(slots)
    keys = {key for key, _value in entries}
    # r75: a CORRECT slot entry is {"part_id": id}, which is neither int nor
    # str - so the old test classified the documented shape as an opaque
    # object map and then refused to write into it.  Only genuinely foreign
    # values count as opaque now.
    def _is_foreign(value):
        if value is None or isinstance(value, (int, str)):
            return False
        if isinstance(value, dict):
            return False
        try:
            if _proto_get(value, 'part_id', None) is not None:
                return False
        except Exception:
            pass
        return True

    object_map = any(_is_foreign(value) for _key, value in entries[:8])
    for part_type, part_id in desired.items():
        key = _v218att_slot_key(keys, part_type)
        old = _proto_get(slots, key, None)
        if old is None and part_type not in keys and str(part_type) not in keys:
            # An empty plain dict is the documented slot shape.  Do not add
            # scalar IDs to a map demonstrably populated by part objects.
            if object_map and not isinstance(slots, dict):
                continue
            if object_map and entries:
                continue
            # r73 (device report: "optics apply but don't stay saved"): this is
            # the switch-away-and-back case.  The live case DOES carry
            # part_slots, but the OPTIC key (part_type 3) is absent until the
            # game populates it - so the old guard skipped the write, nothing
            # registered, and the game's own AddWeaponPart then raised
            # KeyError(3).  debug-22 proves it: "optic restore queued retry ...
            # err='KeyError(3)'" repeated for every equip, and ZERO
            # "optic restored" lines in the whole match.  A plain dict is a
            # real writable map, so register the recorded optic under its key
            # (never an invented id - this is the part the user equipped).
        elif old is not None and (isinstance(old, bool) or
                                 not isinstance(old, (int, str))):
            continue
        if _v218att_value_id(old) == part_id:
            continue
        # r75: the entry is a {"part_id": id} dict (see _v74_slot_value).  A
        # bare int here is what produced TypeError('int' object is not
        # subscriptable) when the game's UpdatePartSlots did setdefault(k,
        # {})['part_id'] = part_id and got our int back.
        value = _v74_slot_value(part_id)
        try:
            slots[key] = value
            written.add(part_type)
        except Exception as exc:
            _v218att_log(('write', type(case).__name__, part_type, repr(exc)),
                         'write miss case=%s type=%d error=%r' %
                         (type(case).__name__, part_type, exc))
    return written

def _v218att_native_set(case, desired):
    """Use only explicitly named native (part_type, part_id) setters."""
    succeeded = set()
    for part_type, part_id in desired.items():
        for method_name in ('ChangeWeaponPart', 'SetWeaponPart',
                            'EquipWeaponPart'):
            try:
                fn = getattr(case, method_name, None)
                if not callable(fn):
                    continue
                params = inspect.signature(fn).parameters
                if 'part_type' not in params or 'part_id' not in params:
                    continue
                kwargs = {'part_type': part_type, 'part_id': part_id}
                unsupported = False
                for name, param in params.items():
                    if name == 'self':
                        continue
                    if (param.default is inspect.Parameter.empty and
                            param.kind in (param.POSITIONAL_ONLY,
                                           param.POSITIONAL_OR_KEYWORD,
                                           param.KEYWORD_ONLY) and
                            name not in kwargs):
                        unsupported = True
                        break
                if unsupported:
                    continue
                result = fn(**kwargs)
                if result is not False:
                    succeeded.add(part_type)
                    break
            except Exception as exc:
                _v218att_log(('native', method_name, repr(exc)),
                             'native setter miss %s type=%d error=%r' %
                             (method_name, part_type, exc))
    return succeeded

def _v218att_inventory(case):
    label = type(case).__name__
    if label in _v218att_inventory_seen:
        return
    _v218att_inventory_seen.add(label)
    try:
        methods = []
        for name in dir(type(case)):
            if 'part' not in name.lower() and 'attach' not in name.lower():
                continue
            try:
                fn = getattr(case, name, None)
                if callable(fn):
                    methods.append((name, str(inspect.signature(fn))))
            except Exception:
                continue
            if len(methods) >= 24:
                break
        _v218att_log(('inventory', label),
                     'api case=%s part_slots=%s methods=%r' %
                     (label, repr(getattr(case, 'part_slots', None))[:400],
                      methods))
    except Exception:
        pass

def _v218att_apply(case, equip_id, forced_skin, reason='apply'):
    """Apply only to a local case already gated by the menu skin selection."""
    if case is None or not sync_attrs.get('bSkinHack', False):
        return False
    equip_id = _safe_int(equip_id, 0)
    forced_skin = _safe_int(forced_skin, 0)
    if not equip_id or not forced_skin:
        return False
    try:
        if _safe_int(_get_forced_weapon_skin(equip_id), 0) != forced_skin:
            return False
    except Exception:
        return False
    desired = _v218att_catalog(equip_id)
    if not desired:
        return False
    gun_id = _safe_int((globals().get('WEP_GUN_IDS') or {}).get(
        equip_id), 0)
    signature = (equip_id, gun_id, tuple(sorted(desired.items())))
    match = _v218att_match(case, desired)
    if match is True:
        _v218att_applied[id(case)] = (signature, time.time())
        return False
    previous = _v218att_applied.get(id(case))
    if match is None and previous and previous[0] == signature:
        return False
    if previous and previous[0] == signature and time.time() - previous[1] < 2.0:
        return False
    _v218att_inventory(case)
    native = _v218att_native_set(case, desired)
    written = _v218att_write_slots(case, desired)
    changed = native | written
    if not changed:
        _v218att_log(('no-api', type(case).__name__, signature),
                     'no writable attachment surface case=%s equip=%d match=%r '
                     'part_slots=%s' %
                     (type(case).__name__, equip_id, match,
                      repr(getattr(case, 'part_slots', None))[:240]))
        return False
    for part_type in sorted(changed):
        try:
            fn = getattr(case, 'UpdateGuisePartSlots', None)
            if callable(fn):
                fn(part_type, desired[part_type])
        except Exception:
            pass
    if len(_v218att_applied) >= 64:
        _v218att_applied.clear()
    _v218att_applied[id(case)] = (signature, time.time())
    _v218att_log(('applied', id(case), signature),
                 'applied case=%s equip=%d gun=%d reason=%s native=%r '
                 'written=%r slots=%r' %
                 (type(case).__name__, equip_id, gun_id, reason,
                  sorted(native), sorted(written),
                  {key: desired[key] for key in sorted(changed)}))
    return True

_plog('[ATTACH] authentic selected-gun max-slot layer ready')

# attach2: dedicated Attachment Inject menu.  This is independent of bSkinHack
# and of the old automatic attach1 experiment.  Catalog and inject requests
# arrive through sync_attrs and run through the established game-thread pump.
_v218inj_log_seen = {}
_v218inj_detail_cache = {}
_v218inj_seen = {'catalog': -1, 'inject': None, 'max': None}

def _v218inj_log(key, message, limit=1):
    try:
        count = _v218inj_log_seen.get(key, 0)
        if count >= limit:
            return
        if len(_v218inj_log_seen) >= 140 and key not in _v218inj_log_seen:
            return
        _plog('[ATTACH2] %s' % message)
        _v218inj_log_seen[key] = count + 1
    except Exception:
        pass

def _v218inj_part_name(row, part_id):
    try:
        name = _english_display_text(_proto_get(row, 'name', None), '')
        if not name:
            for key in ('part_name', 'attachment_name', 'display_name',
                        'name_language', 'part_name_language'):
                name = _english_display_text(_proto_get(row, key, None), '')
                if name:
                    break
        return _clean_catalog_text(name)[:128] or ('Part %d' % part_id)
    except Exception:
        return 'Part %d' % part_id

def _v218inj_slot_name(part_name):
    lower = str(part_name).lower()
    if 'optic' in lower or 'sight' in lower:
        return 'Scope / Aimsight'
    labels = {
        'ammunition': 'Ammunition', 'magazine': 'Magazine',
        'underbarrel': 'Underbarrel', 'lowerrail': 'Lower Rail',
        'upperrail': 'Upper Rail', 'reargrip': 'Rear Grip',
        'foregrip': 'Foregrip', 'charger': 'Charger',
    }
    if lower in labels:
        return labels[lower]
    return _clean_catalog_text(str(part_name).replace('_', ' ').title()) or 'Attachment'

def _v218inj_catalog(equip_id, refresh=False):
    """Detailed authentic slots/parts for the menu and request validation."""
    equip_id = _safe_int(equip_id, 0)
    gun_id = _safe_int((globals().get('WEP_GUN_IDS') or {}).get(
        equip_id), 0)
    key = (equip_id, gun_id)
    now = time.time()
    cached = _v218inj_detail_cache.get(key)
    if cached and not refresh:
        ttl = 30.0 if cached.get('slots') else 1.0
        if now - cached.get('at', 0.0) < ttl:
            return cached.get('slots') or []
    slots = []
    if not equip_id or not gun_id:
        return slots
    try:
        weapon_util, consts, data = _v218att_modules()
        list_fn = getattr(weapon_util, 'GetWeaponPartIdListByType', None)
        if not callable(list_fn) or data is None:
            _v218inj_log(('modules', equip_id),
                         'detail catalog unavailable equip=%d gun=%d fn=%s data=%s' %
                         (equip_id, gun_id, callable(list_fn), data is not None))
            return slots
        row_sample_logged = False
        for part_type, part_name in _v218att_part_types(consts):
            try:
                raw = list_fn(gun_id, part_type)
                candidates = [raw] if isinstance(raw, (int, str)) else list(raw or ())[:96]
            except Exception as exc:
                _v218inj_log(('list', gun_id, part_type, repr(exc)),
                             'detail list miss gun=%d type=%d error=%r' %
                             (gun_id, part_type, exc))
                continue
            parts = []
            seen = set()
            for candidate in candidates:
                part_id = _safe_int(candidate, 0)
                if not part_id or part_id in seen:
                    continue
                row = _v218att_row(data, part_id)
                if row is None or not _v218att_compatible(
                        row, part_type, gun_id, equip_id):
                    continue
                seen.add(part_id)
                rank = _v218att_rank(row, part_id)
                parts.append({'id': part_id, 'rank': rank,
                              'name': _v218inj_part_name(row, part_id)})
                if not row_sample_logged:
                    row_sample_logged = True
                    _v218inj_log(('row', gun_id),
                                 'authentic row gun=%d part=%d keys=%r' %
                                 (gun_id, part_id, _proto_keys(row, 60)))
            if parts:
                parts.sort(key=lambda item: item['rank'])
                slots.append({'type': part_type,
                              'name': _v218inj_slot_name(part_name),
                              'parts': parts})
    except Exception as exc:
        _v218inj_log(('catalog', equip_id, repr(exc)),
                     'detail catalog guarded error equip=%d error=%r' % (equip_id, exc))
    if len(_v218inj_detail_cache) >= 64:
        _v218inj_detail_cache.clear()
    _v218inj_detail_cache[key] = {'at': now, 'slots': slots}
    _v218inj_log(('detail', equip_id, tuple(
        (slot['type'], len(slot['parts'])) for slot in slots)),
        'detail catalog equip=%d gun=%d slots=%r' %
        (equip_id, gun_id,
         {slot['name']: len(slot['parts']) for slot in slots}))
    return slots

def _v218inj_status(equip_id, nonce, level, text):
    equip_id = _safe_int(equip_id, 0)
    nonce = _safe_int(nonce, 0)
    level = max(0, min(2, _safe_int(level, 0)))
    text = _clean_catalog_text(text)[:300]
    if not equip_id or not text:
        return
    try:
        _write_udp_skin('AT|%d|%d|%d|%s\n' % (equip_id, nonce, level, text))
    except Exception:
        pass
    _v218inj_log(('status', equip_id, nonce, level, text),
                 'status equip=%d nonce=%d level=%d text=%s' %
                 (equip_id, nonce, level, text))

def _v218inj_send_catalog(equip_id, nonce=0):
    equip_id = _safe_int(equip_id, 0)
    slots = _v218inj_catalog(equip_id, refresh=True)
    lines = ['ABEGIN|%d' % equip_id]
    for slot in slots[:32]:
        lines.append('AS|%d|%d|%s' % (
            equip_id, slot['type'], _clean_catalog_text(slot['name'])[:128]))
        for part in slot['parts'][:96]:
            lines.append('AP|%d|%d|%d|%d|%s' % (
                equip_id, slot['type'], part['id'],
                _safe_int(part['rank'][0], 0),
                _clean_catalog_text(part['name'])[:128]))
    lines.append('AEND|%d' % equip_id)
    _write_udp_chunked(_write_udp_skin, '\n'.join(lines) + '\n')
    if slots:
        _v218inj_status(equip_id, nonce, 0,
                        'Authentic catalog ready: %d slot(s)' % len(slots))
    else:
        _v218inj_status(equip_id, nonce, 2,
                        'No authentic attachment catalog; check [ATTACH2] log')
    return bool(slots)

def _v218inj_desired(equip_id, mode):
    slots = _v218inj_catalog(equip_id)
    desired = {}
    for slot in slots:
        part_type = slot['type']
        parts = slot['parts']
        if not parts:
            continue
        if mode == 'max':
            desired[part_type] = max(parts, key=lambda item: item['rank'])['id']
            continue
        key = 'iAttachmentPart_%d_%d' % (equip_id, part_type)
        part_id = _safe_int(sync_attrs.get(key, 0), 0)
        if not part_id:
            continue
        if any(part['id'] == part_id for part in parts):
            desired[part_type] = part_id
        else:
            _v218inj_log(('reject', equip_id, part_type, part_id),
                         'reject non-catalog manual part equip=%d type=%d part=%d' %
                         (equip_id, part_type, part_id))
    return desired, slots

def _v218inj_target_equip(target):
    if target is None:
        return 0
    try:
        resolver = globals().get('_weapon_case_wid')
        if callable(resolver):
            equip_id = _safe_int(resolver(target), 0)
            if equip_id in (globals().get('WEP') or {}):
                return equip_id
    except Exception:
        pass
    for name in ('equip_id', 'weapon_id'):
        try:
            equip_id = _safe_int(getattr(target, name, 0), 0)
            if equip_id in (globals().get('WEP') or {}):
                return equip_id
        except Exception:
            pass
    try:
        gun_id = _safe_int(getattr(target, 'gun_id', 0), 0)
        matches = [equip for equip, gun in (globals().get('WEP_GUN_IDS') or {}).items()
                   if gun == gun_id and gun_id]
        if len(matches) == 1:
            return matches[0]
    except Exception:
        pass
    return 0

def _v218inj_targets(equip_id):
    """Only the local current/remembered cases for this exact equip ID."""
    targets = []
    def add(target):
        if target is not None and not any(target is old for old in targets):
            targets.append(target)
    ca = None
    try:
        resolver = globals().get('_local_combat_avatar')
        ca = resolver() if callable(resolver) else None
    except Exception:
        ca = None
    if ca is None:
        try:
            sp = getattr(Space, '_instance', None)
            owner = getattr(sp, 'owner', None) if sp else None
            ca = getattr(owner, 'combat_avatar', None) if owner else None
        except Exception:
            ca = None
    if ca is not None:
        try:
            weapon = ca.GetCurWeapon()
            if _v218inj_target_equip(weapon) == equip_id:
                add(weapon)
        except Exception:
            pass
        try:
            for case in _current_weapon_cases(ca):
                if _v218inj_target_equip(case) == equip_id:
                    add(case)
        except Exception:
            pass
        try:
            for _key, case in _data_items(getattr(ca, 'weapon_cases', None)):
                if _v218inj_target_equip(case) == equip_id:
                    add(case)
        except Exception:
            pass
    try:
        for item in list(_weaponfx_cases):
            try:
                ref, stored_wid = item
                case = ref()
            except Exception:
                continue
            if case is not None and (stored_wid == equip_id or
                                     _v218inj_target_equip(case) == equip_id):
                add(case)
    except Exception:
        pass
    return targets[:8]

def _v218inj_rebuild(target):
    """Call an authentic refresh with named arguments only; never guess a signature."""
    try:
        fn = getattr(target, 'WeaponBodyIllusion', None)
        if callable(fn):
            params = inspect.signature(fn).parameters
            kwargs = {'need_callback': False} if 'need_callback' in params else {}
            supported = True
            for name, param in params.items():
                if name == 'self':
                    continue
                if param.kind == param.POSITIONAL_ONLY and name in kwargs:
                    supported = False
                    break
                if (param.default is inspect.Parameter.empty and
                        param.kind in (param.POSITIONAL_ONLY,
                                       param.POSITIONAL_OR_KEYWORD,
                                       param.KEYWORD_ONLY) and name not in kwargs):
                    supported = False
                    break
            if supported:
                result = fn(**kwargs)
                return 'WeaponBodyIllusion', result
    except Exception as exc:
        _v218inj_log(('illusion', type(target).__name__, repr(exc)),
                     'WeaponBodyIllusion miss case=%s error=%r' %
                     (type(target).__name__, exc))
    objects = [target]
    try:
        nested = getattr(target, 'weapon_case', None)
        if nested is not None and nested is not target:
            objects.append(nested)
    except Exception:
        pass
    for obj in objects:
        try:
            fn = getattr(obj, 'InitWeapon', None)
            if not callable(fn):
                continue
            slots = getattr(obj, 'part_slots', None)
            if slots is None:
                slots = getattr(target, 'part_slots', None)
            if slots is None:
                continue
            params = inspect.signature(fn).parameters
            if 'part_slots' not in params:
                continue
            kwargs = {'part_slots': slots}
            for name in ('part_loaded_callback', 'all_loaded_callback'):
                if name not in params:
                    continue
                value = getattr(obj, name, None)
                if value is None and obj is not target:
                    value = getattr(target, name, None)
                if value is not None:
                    kwargs[name] = value
            if 'is_fps_weapon' in params:
                value = getattr(obj, 'is_fps_weapon', None)
                if value is None and obj is not target:
                    value = getattr(target, 'is_fps_weapon', None)
                if callable(value):
                    value = value()
                if value is not None:
                    kwargs['is_fps_weapon'] = bool(value)
            supported = True
            for name, param in params.items():
                if name == 'self':
                    continue
                if param.kind == param.POSITIONAL_ONLY:
                    supported = False
                    break
                if (param.default is inspect.Parameter.empty and
                        param.kind in (param.POSITIONAL_OR_KEYWORD,
                                       param.KEYWORD_ONLY) and name not in kwargs):
                    supported = False
                    break
            if not supported:
                _v218inj_log(('init-signature', type(obj).__name__),
                             'InitWeapon unsupported required signature case=%s signature=%s' %
                             (type(obj).__name__, inspect.signature(fn)))
                continue
            result = fn(**kwargs)
            return 'InitWeapon', result
        except Exception as exc:
            _v218inj_log(('init', type(obj).__name__, repr(exc)),
                         'InitWeapon miss case=%s error=%r' %
                         (type(obj).__name__, exc))
    return None, None

def _v218inj_apply_target(target, desired):
    before = _v218att_match(target, desired)
    if before is True:
        return {'before': before, 'changed': set(), 'native': set(),
                'written': set(), 'rebuild': 'already', 'match': True}
    native = _v218att_native_set(target, desired)
    written = _v218att_write_slots(target, desired)
    changed = native | written
    if not changed:
        _v218att_inventory(target)
        return {'before': before, 'changed': set(), 'native': native,
                'written': written, 'rebuild': None, 'match': before}
    for part_type in sorted(changed):
        try:
            fn = getattr(target, 'UpdateGuisePartSlots', None)
            if callable(fn):
                fn(part_type, desired[part_type])
        except Exception:
            pass
    rebuild, rebuild_result = _v218inj_rebuild(target)
    match = _v218att_match(target, desired)
    return {'before': before, 'changed': changed, 'native': native,
            'written': written, 'rebuild': rebuild,
            'rebuild_result': rebuild_result, 'match': match}

def _v218inj_inject(equip_id, mode='manual', nonce=0):
    equip_id = _safe_int(equip_id, 0)
    if not sync_attrs.get('bAttachmentHack', False):
        _v218inj_status(equip_id, nonce, 2, 'Attachment master is OFF')
        return False
    desired, _slots = _v218inj_desired(equip_id, mode)
    if not desired:
        _v218inj_status(equip_id, nonce, 2,
                        'Choose at least one attachment or use Max all')
        return False
    targets = _v218inj_targets(equip_id)
    if not targets:
        _v218inj_status(equip_id, nonce, 2,
                        'No live case for this gun; equip/hold it and retry')
        _v218inj_log(('no-target', equip_id),
                     'no local target equip=%d mode=%s desired=%r' %
                     (equip_id, mode, desired))
        return False
    results = []
    for target in targets:
        try:
            result = _v218inj_apply_target(target, desired)
        except Exception as exc:
            result = {'changed': set(), 'match': False, 'error': repr(exc),
                      'rebuild': None}
        results.append((target, result))
        _v218inj_log(('target', id(target), tuple(sorted(desired.items())),
                      repr(result.get('rebuild')), repr(result.get('match'))),
                     'inject case=%s equip=%d mode=%s changed=%r native=%r '
                     'written=%r rebuild=%r match=%r error=%r' %
                     (type(target).__name__, equip_id, mode,
                      sorted(result.get('changed') or ()),
                      sorted(result.get('native') or ()),
                      sorted(result.get('written') or ()),
                      result.get('rebuild'), result.get('match'),
                      result.get('error')))
    changed = [result for _target, result in results if result.get('changed')]
    already = [result for _target, result in results
               if result.get('rebuild') == 'already' and result.get('match') is True]
    verified = [result for result in changed if result.get('match') is True]
    reverted = [result for result in changed if result.get('match') is False]
    refreshed = [result for result in changed if result.get('rebuild')]
    if not changed and already:
        _v218inj_status(equip_id, nonce, 1,
                        'Selected attachments already present; no rebuild needed')
        return True
    if not changed:
        _v218inj_status(equip_id, nonce, 2,
                        'No supported attachment write path; check [ATTACH2] log')
        return False
    if reverted and not verified:
        _v218inj_status(equip_id, nonce, 2,
                        'Game restored previous parts after refresh; check log')
        return False
    if verified:
        _v218inj_status(equip_id, nonce, 1,
                        'Part slots verified on %d target(s); check in game' % len(verified))
        return True
    if refreshed:
        _v218inj_status(equip_id, nonce, 0,
                        'Refresh called on %d target(s); device check required' % len(refreshed))
        return True
    _v218inj_status(equip_id, nonce, 2,
                    'State changed but no refresh API was available; check log')
    return False

def _v218inj_process_menu(reason='tick'):
    """Removed in optimized1; retained only as a no-op compatibility symbol."""
    return False
    processed = False
    equip_id = _safe_int(sync_attrs.get('iAttachmentWeapon', 0), 0)
    catalog_nonce = _safe_int(sync_attrs.get('iAttachmentCatalogNonce', 0), 0)
    if catalog_nonce != _v218inj_seen['catalog']:
        _v218inj_seen['catalog'] = catalog_nonce
        if equip_id:
            _game_run('attachment-catalog', _v218inj_send_catalog,
                      equip_id, catalog_nonce)
            processed = True
    for mode, state_key, config_key in (
            ('manual', 'inject', 'iAttachmentInjectNonce'),
            ('max', 'max', 'iAttachmentMaxNonce')):
        nonce = _safe_int(sync_attrs.get(config_key, 0), 0)
        previous = _v218inj_seen[state_key]
        if previous is None:
            _v218inj_seen[state_key] = nonce
            continue
        if nonce == previous:
            continue
        _v218inj_seen[state_key] = nonce
        if not sync_attrs.get('bAttachmentHack', False):
            _v218inj_status(equip_id, nonce, 2, 'Attachment master is OFF')
            continue
        if not equip_id:
            _v218inj_log(('no-equip', mode, nonce),
                         'request has no equip id mode=%s nonce=%d reason=%s' %
                         (mode, nonce, reason))
            continue
        _game_run('attachment-inject', _v218inj_inject,
                  equip_id, mode, nonce)
        processed = True
    return processed

_plog('[ATTACH2] dedicated per-slot/Max-all menu injector ready')

# special-optics-1: authentic cosmetic optic models + reticles + iron sights.
# This is deliberately separate from ordinary attachments and weapon skins.
# Catalog rows come from GetGunOpticSkinItemList for the selected real gun.
# A scope/iron-sight row is applicable only with an authentic model id; a
# reticle-only write is never reported as a special optic model application.
_SPECIAL_OPTICS_BUILD = 'NEXORA-SPECIAL-OPTICS-1'
_v218so_log_seen = {}
_v218so_catalog_cache = {}
_v218so_seen = {'catalog': -1, 'apply': None, 'restore': None}
_v218so_enforce_at = [0.0]
_v218so_case_state = {}
_v218so_tiers = {5: 'Ultra', 6: 'Eternal', 7: 'EVO', 8: 'Xtreme'}

def _v218so_log(key, message, limit=2):
    try:
        count = _v218so_log_seen.get(key, 0)
        if count >= limit:
            return
        if len(_v218so_log_seen) >= 180 and key not in _v218so_log_seen:
            return
        _v218so_log_seen[key] = count + 1
        _plog('[SPOPTIC] %s' % message)
    except Exception:
        pass

def _v218so_status(equip_id, nonce, level, text):
    equip_id = _safe_int(equip_id, 0)
    nonce = _safe_int(nonce, 0)
    level = max(0, min(2, _safe_int(level, 0)))
    text = _clean_catalog_text(text)[:300]
    if not equip_id or not text:
        return
    try:
        _write_udp_skin('ST|%d|%d|%d|%s\n' % (
            equip_id, nonce, level, text))
    except Exception:
        pass
    _v218so_log(('status', equip_id, nonce, level, text),
                'status equip=%d nonce=%d level=%d text=%s' % (
                    equip_id, nonce, level, text), 1)

def _v218so_item_id(item):
    if isinstance(item, (int, str)) and not isinstance(item, bool):
        return _safe_int(item, 0)
    for key in ('item_id', 'id'):
        try:
            value = getattr(item, key, None)
            if callable(value):
                value = value()
            value = _safe_int(value, 0)
            if value:
                return value
        except Exception:
            pass
        value = _safe_int(_proto_get(item, key, None), 0)
        if value:
            return value
    return 0

def _v218so_item_proto(item):
    for name in ('item_proto', 'proto', 'guise_item_proto'):
        try:
            proto = getattr(item, name, None)
            if proto is not None and _data_items(proto):
                return proto
        except Exception:
            pass
    if isinstance(item, dict):
        return item
    item_id = _v218so_item_id(item)
    if item_id:
        for module_name in ('gclient.data.lobby_gun_skin_item_data',
                            'gclient.data.lobby_item_data'):
            try:
                module = sys.modules.get(module_name)
                if module is None:
                    module = _import_module(module_name)
                proto = _data_get(getattr(module, 'data', None), item_id, None)
                if proto is not None:
                    return proto
            except Exception:
                continue
    return None

def _v218so_field(item, proto, names, default=None):
    for name in names:
        try:
            value = getattr(item, name, None)
            if callable(value):
                value = value()
            if value is not None:
                return value
        except Exception:
            pass
        value = _proto_get(proto, name, None)
        if value is not None:
            return value
    return default

def _v218so_optic_type():
    try:
        _weapon_util, consts, _data = _v218att_modules()
        for part_type, part_name in _v218att_part_types(consts):
            if 'optic' in str(part_name).lower():
                return _safe_int(part_type, 0)
        value = getattr(consts, 'WeaponPartType_Optic', 0)
        return _safe_int(value, 0)
    except Exception:
        return 0

def _v218so_is_iron(part_id):
    try:
        weapon_util = _import_module('gshare.weapon_util')
        fn = getattr(weapon_util, 'IsDefaultOpticPart', None)
        if callable(fn):
            return bool(fn(part_id))
    except Exception as exc:
        _v218so_log(('iron-helper', repr(exc)),
                    'IsDefaultOpticPart failed part=%r error=%r' % (part_id, exc))
    return None

def _v218so_entry(item, gun_id, part_hint=0, require_tier=True):
    item_id = _v218so_item_id(item)
    if not item_id:
        return None, 'item'
    proto = _v218so_item_proto(item)
    guise_id = _safe_int(_v218so_field(item, proto, (
        'guise_id', 'skin_id', 'guise_template_id', 'skin_template_id',
        'template_id', 'skin', 'guise'), 0), 0)
    part_id = _safe_int(_v218so_field(item, proto, (
        'skin_optic_part_id', 'optic_part_id', 'part_id'), 0), 0) or part_hint
    quality = _safe_int(_v218so_field(item, proto, (
        'quality', 'rarity', 'grade'), 0), 0)
    info = (globals().get('WEP_SKIN_INFO') or {}).get(guise_id) or {}
    if not quality:
        quality = _safe_int(info.get('skin_quality'), 0)
    if require_tier and quality not in _v218so_tiers:
        return None, 'tier'
    try:
        util = _import_module('gclient.util.gun_skin_util')
        model_fn = getattr(util, 'GetGunOpticGuiseModelIdByItem', None)
        optic_fn = getattr(util, 'GetGunOpticGuiseOpticIdByItem', None)
        model_id = _safe_int(model_fn(item_id) if callable(model_fn) else 0, 0)
        optic_id = _safe_int(optic_fn(item_id) if callable(optic_fn) else 0, 0)
    except Exception as exc:
        _v218so_log(('helpers', gun_id, repr(exc)),
                    'optic helper failed gun=%d item=%d error=%r' % (
                        gun_id, item_id, exc))
        return None, 'helper'
    if not model_id and guise_id:
        try:
            model_fn = getattr(util, 'GetGunOpticGuiseModelIdByGuise', None)
            model_id = _safe_int(model_fn(guise_id) if callable(model_fn) else 0, 0)
        except Exception:
            pass
    if not optic_id:
        optic_id = _safe_int(_v218so_field(item, proto, (
            'skin_optic_id', 'optic_id', 'reticle_id',
            'reticle_template_id'), 0), 0)
    if not part_id:
        return None, 'part'
    if not model_id:
        return None, 'model'
    iron = _v218so_is_iron(part_id)
    kind = 1 if iron is True else (2 if iron is False else 0)
    # A known scope needs its reticle as well as its mesh. Unknown/default
    # optic classes remain model-required and are diagnosed on device.
    if kind == 2 and not optic_id:
        return None, 'reticle'
    name = _english_display_text(_v218so_field(item, proto, (
        'name', 'en_name', 'english_name', 'name_en', 'skin_name'), ''), '')
    if not name:
        base = _display_text(info.get('name'), '')
        name = ('%s %s' % (base, 'iron sight' if kind == 1 else 'scope')).strip()
    if not name:
        name = 'Optic item %d' % item_id
    return {
        'item_id': item_id, 'guise_id': guise_id, 'part_id': part_id,
        'model_id': model_id, 'optic_id': optic_id, 'quality': quality,
        'tier': _v218so_tiers.get(quality, 'Authentic'), 'kind': kind,
        'name': _clean_catalog_text(name)[:150],
    }, None

def _v218so_part_from_optic_data(optic_id, info, item_id):
    """Resolve compatibility from authentic optic/template data, never optic_id itself."""
    for record in (info, info.get('raw_effect_fields') or {}):
        for key in ('skin_optic_part_id', 'optic_part_id', 'part_id'):
            part_id = _safe_int(_proto_get(record, key, None), 0)
            if part_id:
                return part_id
    try:
        module = _import_module('gclient.data.gun_skin_optic_data')
        record = _data_get(getattr(module, 'data', None), optic_id, None)
        for key in ('skin_optic_part_id', 'optic_part_id', 'part_id',
                    'skin_optic_base_attachment_id'):
            part_id = _safe_int(_proto_get(record, key, None), 0)
            if part_id:
                return part_id
    except Exception:
        pass
    try:
        proto = _v218so_item_proto(item_id)
        for key in ('skin_optic_part_id', 'optic_part_id', 'part_id'):
            part_id = _safe_int(_proto_get(proto, key, None), 0)
            if part_id:
                return part_id
    except Exception:
        pass
    return 0

def _v218so_template_rows(equip_id, gun_id):
    """All authentic rows for this gun, including optics absent from warehouse.

    GetGunOpticSkinItemList is built from warehouse guise items on some
    clients. WEP/SKIN_TO_ITEM already contain the real full client catalog;
    use only exact per-gun mappings and require optic-data compatibility.
    """
    rows = []
    wep = globals().get('WEP') or {}
    infos = globals().get('WEP_SKIN_INFO') or {}
    item_map = globals().get('SKIN_TO_ITEM') or {}
    equip_map = globals().get('SKIN_TO_EQUIP') or {}
    for skin_id in list(wep.get(equip_id) or [])[1:257]:
        skin_id = _safe_int(skin_id, 0)
        if not skin_id or _safe_int(equip_map.get(skin_id, equip_id), 0) != equip_id:
            continue
        info = infos.get(skin_id) or {}
        item_id = _safe_int(item_map.get(skin_id) or info.get('lobby_item_id'), 0)
        if not item_id:
            continue
        proto = _v218so_item_proto(item_id)
        quality = _safe_int(info.get('skin_quality'), 0) or _safe_int(
            _proto_get(proto, 'quality', _proto_get(proto, 'rarity', 0)), 0)
        name = _display_text(info.get('name'), '') or _english_display_text(
            _proto_get(proto, 'name', _proto_get(proto, 'skin_name', '')), '')
        rows.append({'item_id': item_id, 'guise_id': skin_id,
                     'quality': quality, 'name': name,
                     'skin_optic_part_id': 0})
    return rows

def _v218so_catalog(equip_id, refresh=False):
    equip_id = _safe_int(equip_id, 0)
    gun_id = _safe_int((globals().get('WEP_GUN_IDS') or {}).get(equip_id), 0)
    key = (equip_id, gun_id)
    now = time.time()
    cached = _v218so_catalog_cache.get(key)
    if cached and not refresh:
        ttl = 30.0 if cached.get('entries') else 1.0
        if now - cached.get('at', 0.0) < ttl:
            return list(cached.get('entries') or [])
    entries = []
    rejected = {}
    if not equip_id or not gun_id:
        return entries
    try:
        util = _import_module('gclient.util.gun_skin_util')
        list_fn = getattr(util, 'GetGunOpticSkinItemList', None)
        parts_fn = getattr(util, 'GetGunOpticReticlePartList', None)
        if not callable(list_fn):
            _v218so_log(('no-list', equip_id),
                        'GetGunOpticSkinItemList unavailable equip=%d gun=%d; using authentic client rows' % (
                            equip_id, gun_id))
        groups = []
        if callable(list_fn):
            _v218so_log(('signature', gun_id),
                        'catalog gun=%d list%s parts%s' % (
                            gun_id, inspect.signature(list_fn),
                            inspect.signature(parts_fn) if callable(parts_fn) else '?'), 1)
            groups = [(0, list_fn(gun_id))]
            # The all-parts call is authoritative. Per-part calls are a fallback
            # for clients that omit skin_optic_part_id on returned IHallItems.
            raw_items = list(groups[0][1] or ())[:256]
            needs_parts = not raw_items
            if not needs_parts:
                for raw in raw_items[:32]:
                    proto = _v218so_item_proto(raw)
                    if not _safe_int(_v218so_field(raw, proto, (
                            'skin_optic_part_id', 'optic_part_id', 'part_id'), 0), 0):
                        needs_parts = True
                        break
            if needs_parts and callable(parts_fn):
                for part_id in list(parts_fn(gun_id) or ())[:32]:
                    part_id = _safe_int(part_id, 0)
                    if part_id:
                        groups.append((part_id, list_fn(gun_id, part_id)))
        seen = set()
        sample_logged = False
        for part_hint, raw_group in groups:
            for raw in list(raw_group or ())[:256]:
                if not sample_logged:
                    sample_logged = True
                    proto = _v218so_item_proto(raw)
                    _v218so_log(('row', gun_id),
                                'authentic row gun=%d class=%s item=%d keys=%r' % (
                                    gun_id, type(raw).__name__, _v218so_item_id(raw),
                                    _proto_keys(proto, 60)), 1)
                entry, reason = _v218so_entry(raw, gun_id, part_hint)
                if not entry:
                    rejected[reason or 'unknown'] = rejected.get(reason or 'unknown', 0) + 1
                    continue
                identity = (entry['item_id'], entry['part_id'], entry['model_id'],
                            entry['optic_id'])
                if identity in seen:
                    continue
                seen.add(identity)
                entry['source'] = 'warehouse'
                entries.append(entry)
        # Merge the full authentic client catalog as well. This is what keeps
        # unowned Ultra/Eternal/EVO/Xtreme optics visible when the warehouse
        # helper returns only the account's owned guise items.
        optic_fn = getattr(util, 'GetGunOpticGuiseOpticIdByItem', None)
        for raw in _v218so_template_rows(equip_id, gun_id):
            item_id = raw['item_id']
            optic_id = _safe_int(optic_fn(item_id) if callable(optic_fn) else 0, 0)
            raw['skin_optic_part_id'] = _v218so_part_from_optic_data(
                optic_id, (globals().get('WEP_SKIN_INFO') or {}).get(
                    raw.get('guise_id'), {}) or {}, item_id)
            entry, reason = _v218so_entry(raw, gun_id, raw['skin_optic_part_id'])
            if not entry:
                rejected[reason or 'unknown'] = rejected.get(reason or 'unknown', 0) + 1
                continue
            identity = (entry['item_id'], entry['part_id'], entry['model_id'],
                        entry['optic_id'])
            if identity in seen:
                continue
            seen.add(identity)
            entry['source'] = 'client-catalog'
            entries.append(entry)
    except Exception as exc:
        _v218so_log(('catalog', equip_id, repr(exc)),
                    'catalog guarded error equip=%d gun=%d error=%r' % (
                        equip_id, gun_id, exc), 1)
    entries.sort(key=lambda row: (-row['quality'], row['kind'],
                                  row['name'].lower(), row['item_id']))
    for index, entry in enumerate(entries, 1):
        entry['index'] = index
    if len(_v218so_catalog_cache) >= 64:
        _v218so_catalog_cache.clear()
    _v218so_catalog_cache[key] = {'at': now, 'entries': list(entries)}
    tier_counts = {tier: sum(1 for row in entries if row['tier'] == tier)
                   for tier in ('Ultra', 'Eternal', 'EVO', 'Xtreme')}
    _v218so_log(('detail', equip_id, len(entries), tuple(sorted(rejected.items()))),
                'catalog equip=%d gun=%d entries=%d tiers=%r rejected=%r sample=%r' % (
                    equip_id, gun_id, len(entries), tier_counts, rejected,
                    [(row['index'], row['name'], row['part_id'], row['model_id'])
                     for row in entries[:6]]), 1)
    return entries

def _v218so_send_catalog(equip_id, nonce=0):
    equip_id = _safe_int(equip_id, 0)
    entries = _v218so_catalog(equip_id, refresh=True)
    lines = ['SBEGIN|%d' % equip_id]
    for entry in entries[:256]:
        lines.append('SO|%d|%d|%d|%d|%d|%d|%d|%d|%s' % (
            equip_id, entry['index'], entry['item_id'], entry['part_id'],
            entry['model_id'], entry['quality'], entry['kind'],
            entry.get('optic_id', 0), _clean_catalog_text(entry['name'])[:150]))
    lines.append('SEND|%d' % equip_id)
    _write_udp_chunked(_write_udp_skin, '\n'.join(lines) + '\n')
    if entries:
        _v218so_status(equip_id, nonce, 0,
                       'Authentic model catalog ready: %d optic(s); visual check required' % len(entries))
    else:
        _v218so_status(equip_id, nonce, 2,
                       'No model-complete Ultra/Eternal/EVO/Xtreme optics for this gun; see [SPOPTIC]')
    return bool(entries)

def _v218so_selected(equip_id):
    entries = _v218so_catalog(equip_id)
    index = _safe_int(sync_attrs.get('iSpecialOptic_%d' % equip_id, 0), 0)
    item_id = _safe_int(sync_attrs.get('iSpecialOpticItem_%d' % equip_id, 0), 0)
    part_id = _safe_int(sync_attrs.get('iSpecialOpticPart_%d' % equip_id, 0), 0)
    if item_id and part_id:
        for entry in entries:
            if entry.get('item_id') == item_id and entry.get('part_id') == part_id:
                return entry
        _v218so_log(('reject-item', equip_id, item_id, part_id),
                    'reject non-catalog item equip=%d item=%d part=%d' % (
                        equip_id, item_id, part_id), 1)
        return None
    if index <= 0:
        return None
    for entry in entries:
        if entry.get('index') == index:
            return entry
    _v218so_log(('reject-index', equip_id, index),
                'reject non-catalog selection equip=%d index=%d' % (equip_id, index), 1)
    return None

def _v218so_bind(fn, values):
    """Bind only explicitly understood parameter names; never guess required args."""
    try:
        params = inspect.signature(fn).parameters
    except Exception:
        return None
    args, kwargs = [], {}
    for name, param in params.items():
        if name == 'self':
            continue
        if param.kind in (param.VAR_POSITIONAL, param.VAR_KEYWORD):
            continue
        if name in values:
            value = values[name]
        elif param.default is not inspect.Parameter.empty:
            continue
        else:
            return None
        if param.kind == param.POSITIONAL_ONLY:
            args.append(value)
        else:
            kwargs[name] = value
    return args, kwargs

def _v218so_named_call(target, method_name, values):
    try:
        fn = getattr(target, method_name, None)
        if not callable(fn):
            return False, None, 'missing'
        bound = _v218so_bind(fn, values)
        if bound is None:
            _v218so_log(('signature', type(target).__name__, method_name),
                        'unsupported signature case=%s method=%s signature=%s' % (
                            type(target).__name__, method_name, inspect.signature(fn)), 1)
            return False, None, 'signature'
        args, kwargs = bound
        result = fn(*args, **kwargs)
        return result is not False, result, None
    except Exception as exc:
        _v218so_log(('call', type(target).__name__, method_name, repr(exc)),
                    'call failed case=%s method=%s error=%r' % (
                        type(target).__name__, method_name, exc), 1)
        return False, None, repr(exc)

def _v218so_mapping_key(mapping, part_type):
    keys = [key for key, _value in _data_items(mapping)]
    if part_type in keys:
        return part_type
    if str(part_type) in keys:
        return str(part_type)
    if keys and all(isinstance(key, str) for key in keys):
        return str(part_type)
    return part_type

def _v218so_attr_snapshot(target, attr, part_type):
    try:
        mapping = getattr(target, attr, None)
    except Exception:
        mapping = None
    if isinstance(mapping, (list, tuple)):
        if 0 <= part_type < len(mapping):
            return {'target': target, 'attr': attr, 'mapping': mapping,
                    'key': part_type, 'found': True,
                    'old': mapping[part_type], 'shape': 'sequence'}
        return {'target': target, 'attr': attr, 'mapping': mapping,
                'key': part_type, 'found': False, 'old': 0, 'shape': 'sequence'}
    if mapping is None:
        return {'target': target, 'attr': attr, 'mapping': None,
                'key': part_type, 'found': False, 'old': 0, 'shape': 'missing'}
    key = _v218so_mapping_key(mapping, part_type)
    found = any(k == key for k, _v in _data_items(mapping))
    return {'target': target, 'attr': attr, 'mapping': mapping, 'key': key,
            'found': found, 'old': _proto_get(mapping, key, None),
            'shape': 'mapping'}

def _v218so_attr_write(snapshot, value):
    mapping = snapshot.get('mapping')
    key = snapshot.get('key')
    if mapping is None:
        return False
    try:
        if snapshot.get('shape') == 'sequence':
            if not (0 <= key < len(mapping)):
                return False
            old = mapping[key]
            if old is not None and not isinstance(old, (int, str)):
                return False
            new_value = str(value) if isinstance(old, str) else value
            if isinstance(mapping, tuple):
                mutable = list(mapping)
                mutable[key] = new_value
                setattr(snapshot.get('target'), snapshot.get('attr'), tuple(mutable))
            else:
                mapping[key] = new_value
            return True
        old = _proto_get(mapping, key, None)
        entries = _data_items(mapping)
        object_map = any(v is not None and not isinstance(v, (int, str))
                         for _k, v in entries[:8])
        if object_map:
            return False
        if old is not None and not isinstance(old, (int, str)):
            return False
        mapping[key] = str(value) if isinstance(old, str) else value
        return True
    except Exception:
        return False

def _v218so_attr_restore(snapshot):
    mapping = snapshot.get('mapping')
    key = snapshot.get('key')
    if mapping is None:
        return False
    if snapshot.get('found'):
        return _v218so_attr_write(snapshot, snapshot.get('old') or 0)
    try:
        if snapshot.get('shape') == 'sequence':
            if 0 <= key < len(mapping):
                mapping[key] = 0
                return True
        elif hasattr(mapping, 'pop'):
            mapping.pop(key, None)
            return True
        elif hasattr(mapping, '__delitem__'):
            del mapping[key]
            return True
    except Exception:
        pass
    return False

def _v218so_guise_match(target, part_type, entry):
    try:
        mapping = getattr(target, 'part_guise_info', None)
        if mapping is None:
            return None
        key = _v218so_mapping_key(mapping, part_type)
        if not any(k == key for k, _v in _data_items(mapping)):
            return None
        value = _proto_get(mapping, key, None)
        if isinstance(value, (int, str)):
            return _safe_int(value, 0) == entry['item_id']
        for name in ('item_id', 'guise_item_id', 'id'):
            item_id = _safe_int(getattr(value, name, 0), 0)
            if item_id:
                return item_id == entry['item_id']
    except Exception:
        pass
    return None

def _v218so_values(part_type, entry, guise_info=None):
    item_id = entry.get('item_id', 0)
    guise_id = entry.get('guise_id', 0)
    part_id = entry.get('part_id', 0)
    values = {
        'part_type': part_type, 'weapon_part_type': part_type,
        'part_id': part_id, 'optic_part_id': part_id, 'weapon_part_id': part_id,
        'item_id': item_id, 'guise_item_id': item_id,
        'optic_guise_item_id': item_id, 'optic_part_guise_item_id': item_id,
        'part_guise_item_id': item_id, 'guise_id': guise_id,
        'guise_template_id': guise_id, 'template_id': guise_id,
        'skin_optic_id': entry.get('optic_id', 0),
        'optic_id': entry.get('optic_id', 0),
        'reticle_id': entry.get('optic_id', 0),
        'data_changed': True, 'force_refresh': True, 'need_refresh': True,
        'refresh': True, 'need_callback': False, 'is_init': False,
    }
    if guise_info is not None:
        values['part_guise_info'] = guise_info
    return values

def _v218so_refresh(target, values):
    called = []
    for method in ('RefreshWeaponOpticReticle', 'RefreshLaserAndOptic',
                   'RefreshOpticMaterial', 'RefreshOpticScopeEnable'):
        ok, _result, error = _v218so_named_call(target, method, values)
        if ok:
            called.append(method)
    return called

def _v218so_apply_target(target, entry, manual=False):
    part_type = _v218so_optic_type()
    if not part_type or not entry.get('model_id'):
        return {'ok': False, 'error': 'missing optic type or authentic model'}
    signature = (entry['index'], entry['item_id'], entry['part_id'],
                 entry['model_id'], entry.get('optic_id', 0))
    state = _v218so_case_state.get(id(target))
    now = time.time()
    if not manual and state and now - state.get('at', 0.0) < 5.0:
        return {'ok': False, 'error': 'retry window', 'signature': signature}
    slot = _v218so_attr_snapshot(target, 'part_slots', part_type)
    guise = _v218so_attr_snapshot(target, 'part_guise_info', part_type)
    if state is None:
        old_reticle = 0
        for attr in ('skin_optic_id', 'optic_id', 'reticle_id'):
            old_reticle = _safe_int(getattr(target, attr, 0), 0)
            if old_reticle:
                break
        state = {'backup': {'slot': slot, 'guise': guise, 'reticle': old_reticle}}
        _v218so_case_state[id(target)] = state
    if len(_v218so_case_state) > 40:
        for key in list(_v218so_case_state)[:-40]:
            _v218so_case_state.pop(key, None)
    state['at'] = now
    state['signature'] = signature
    part_match = _v218att_match(target, {part_type: entry['part_id']})
    guise_match = _v218so_guise_match(target, part_type, entry)
    if part_match is True and guise_match is True and state.get('applied') == signature:
        return {'ok': True, 'already': True, 'signature': signature}
    slot_changed = False if part_match is True else _v218so_attr_write(slot, entry['part_id'])
    guise_changed = False if guise_match is True else _v218so_attr_write(guise, entry['item_id'])
    if slot_changed:
        try:
            fn = getattr(target, 'UpdateGuisePartSlots', None)
            if callable(fn):
                fn(part_type, entry['part_id'])
        except Exception:
            pass
    values = _v218so_values(part_type, entry, getattr(target, 'part_guise_info', None))
    native_ok, _native_result, native_error = _v218so_named_call(
        target, 'ChangeWeaponPartGuise', values)
    model_path = native_ok or guise_changed or guise_match is True
    if not model_path:
        # Do not leave a base-part change or a reticle-only result behind when
        # the cosmetic model/guise path is unavailable.
        _v218so_attr_restore(slot)
        _v218so_attr_restore(guise)
        state['applied'] = None
        return {'ok': False, 'error': 'no authentic optic model write path',
                'native_error': native_error, 'signature': signature}
    try:
        _v816_try_dlc_download(entry['item_id'], [])
    except Exception:
        pass
    reticle_ok = False
    if entry.get('optic_id'):
        for method in ('ChangeWeaponOpticReticle', 'ChangeOpticReticle',
                       'SetOpticReticle'):
            reticle_ok, _result, _error = _v218so_named_call(target, method, values)
            if reticle_ok:
                break
    refreshed = _v218so_refresh(target, values)
    rebuild, _rebuild_result = _v218inj_rebuild(target)
    part_after = _v218att_match(target, {part_type: entry['part_id']})
    guise_after = _v218so_guise_match(target, part_type, entry)
    if part_after is False or guise_after is False:
        state['applied'] = None
        return {'ok': False, 'error': 'game restored previous optic state',
                'part_match': part_after, 'guise_match': guise_after,
                'native': native_ok, 'reticle': reticle_ok,
                'refresh': refreshed, 'rebuild': rebuild, 'signature': signature}
    state['applied'] = signature
    return {'ok': True, 'verified': part_after is True and guise_after is not False,
            'native': native_ok, 'guise_write': guise_changed,
            'reticle': reticle_ok or not entry.get('optic_id'),
            'refresh': refreshed, 'rebuild': rebuild, 'signature': signature}

def _v218so_apply(equip_id, nonce=0):
    equip_id = _safe_int(equip_id, 0)
    if not sync_attrs.get('bSpecialOpticHack', False):
        _v218so_status(equip_id, nonce, 2, 'Special Optics master is OFF')
        return False
    entry = _v218so_selected(equip_id)
    if not entry:
        _v218so_status(equip_id, nonce, 2, 'Choose an authentic special optic first')
        return False
    targets = _v218inj_targets(equip_id)
    if not targets:
        _v218so_status(equip_id, nonce, 2,
                       'No live case for this gun; equip/hold it and retry')
        return False
    results = []
    for target in targets:
        result = _v218so_apply_target(target, entry, manual=True)
        results.append(result)
        _v218so_log(('apply', id(target), repr(result.get('signature')),
                     result.get('ok'), result.get('error')),
                    'apply case=%s equip=%d entry=%r result=%r' % (
                        type(target).__name__, equip_id, entry, result), 1)
    good = [result for result in results if result.get('ok')]
    if not good:
        error = next((result.get('error') for result in results if result.get('error')),
                     'unsupported optic path')
        _v218so_status(equip_id, nonce, 2, '%s; reticle-only fallback refused' % error)
        return False
    verified = sum(1 for result in good if result.get('verified'))
    _v218so_status(equip_id, nonce, 0,
                   '%s: model path on %d target(s), state verified %d; visual scope/reticle check required' % (
                       entry['name'], len(good), verified))
    return True

def _v218so_restore(equip_id, nonce=0):
    equip_id = _safe_int(equip_id, 0)
    targets = _v218inj_targets(equip_id)
    if not targets:
        _v218so_status(equip_id, nonce, 2, 'No live case for this gun; restore unavailable')
        return False
    part_type = _v218so_optic_type()
    restored = 0
    for target in targets:
        state = _v218so_case_state.get(id(target))
        backup = (state or {}).get('backup') or {}
        if not backup:
            continue
        slot_ok = _v218so_attr_restore(backup.get('slot') or {})
        guise_ok = _v218so_attr_restore(backup.get('guise') or {})
        old_part = _safe_int((backup.get('slot') or {}).get('old'), 0)
        old_item = _safe_int((backup.get('guise') or {}).get('old'), 0)
        entry = {'item_id': old_item, 'guise_id': 0, 'part_id': old_part,
                 'optic_id': _safe_int(backup.get('reticle'), 0)}
        values = _v218so_values(part_type, entry, getattr(target, 'part_guise_info', None))
        native_ok, _r, _e = _v218so_named_call(target, 'ChangeWeaponPartGuise', values)
        # Zero is the authentic default-reticle reset on the same existing
        # setter; do not leave the special reticle behind after Restore.
        _v218so_named_call(target, 'ChangeWeaponOpticReticle', values)
        _v218so_refresh(target, values)
        rebuild, _result = _v218inj_rebuild(target)
        if slot_ok or guise_ok or native_ok or rebuild:
            restored += 1
        _v218so_case_state.pop(id(target), None)
    if restored:
        _v218so_status(equip_id, nonce, 0,
                       'Pre-special optic state restored on %d target(s); visual check required' % restored)
        return True
    _v218so_status(equip_id, nonce, 2, 'No pre-special optic snapshot was available')
    return False

def _v218so_enforce_now(reason='tick'):
    if not sync_attrs.get('bSpecialOpticHack', False):
        return False
    attempted = False
    for (equip_id, _gun_id), cached in list(_v218so_catalog_cache.items())[:64]:
        index = _safe_int(sync_attrs.get('iSpecialOptic_%d' % equip_id, 0), 0)
        item_id = _safe_int(sync_attrs.get('iSpecialOpticItem_%d' % equip_id, 0), 0)
        part_id = _safe_int(sync_attrs.get('iSpecialOpticPart_%d' % equip_id, 0), 0)
        if item_id and part_id:
            entry = next((row for row in (cached.get('entries') or [])
                          if row.get('item_id') == item_id and
                          row.get('part_id') == part_id), None)
        else:
            entry = next((row for row in (cached.get('entries') or [])
                          if index > 0 and row.get('index') == index), None)
        if not entry:
            continue
        for target in _v218inj_targets(equip_id):
            state = _v218so_case_state.get(id(target)) or {}
            signature = (entry['index'], entry['item_id'], entry['part_id'],
                         entry['model_id'], entry.get('optic_id', 0))
            part_type = _v218so_optic_type()
            if (state.get('applied') == signature and
                    _v218so_guise_match(target, part_type, entry) is not False):
                continue
            result = _v218so_apply_target(target, entry, manual=False)
            attempted = attempted or result.get('ok', False)
            _v218so_log(('enforce', id(target), signature, result.get('ok'), result.get('error')),
                        'enforce reason=%s equip=%d result=%r' % (reason, equip_id, result), 1)
    return attempted

def _v218so_enforce(reason='tick'):
    # optimized1: no background special-optic enforcement, even from old config.
    return False
    if not sync_attrs.get('bSpecialOpticHack', False):
        return False
    now = time.time()
    if now - _v218so_enforce_at[0] < 2.0:
        return False
    _v218so_enforce_at[0] = now
    return _game_run('special-optic-enforce', _v218so_enforce_now, reason)

def _v218so_process_menu(reason='tick'):
    # optimized1: no catalog/apply/restore requests from stale saved nonces.
    return False
    processed = False
    equip_id = _safe_int(sync_attrs.get('iSpecialOpticWeapon', 0), 0)
    catalog_nonce = _safe_int(sync_attrs.get('iSpecialOpticCatalogNonce', 0), 0)
    if catalog_nonce != _v218so_seen['catalog']:
        _v218so_seen['catalog'] = catalog_nonce
        if equip_id:
            _game_run('special-optic-catalog', _v218so_send_catalog,
                      equip_id, catalog_nonce)
            processed = True
    for mode, config_key in (('apply', 'iSpecialOpticApplyNonce'),
                             ('restore', 'iSpecialOpticRestoreNonce')):
        nonce = _safe_int(sync_attrs.get(config_key, 0), 0)
        previous = _v218so_seen[mode]
        if previous is None:
            _v218so_seen[mode] = nonce
            continue
        if nonce == previous:
            continue
        _v218so_seen[mode] = nonce
        if not equip_id:
            continue
        if mode == 'apply':
            _game_run('special-optic-apply', _v218so_apply, equip_id, nonce)
        else:
            _game_run('special-optic-restore', _v218so_restore, equip_id, nonce)
        processed = True
    return processed

_plog('[SPOPTIC] authentic model/reticle/iron-sight layer ready (%s)' % _SPECIAL_OPTICS_BUILD)
