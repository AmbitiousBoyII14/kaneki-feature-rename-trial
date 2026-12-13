
def _v109_panpan_ui_factory(previous):
    """Keep native confirm authoritative; verify and complete injected equip."""
    def wrapper(*args, **kwargs):
        window = args[0] if args else None
        avatar = None
        record = None
        item_id = 0
        guid = None
        getter = None
        current = None
        before_guid = _V109_MISSING
        ready = False
        try:
            item_id = _v109_int(getattr(window, 'select_item_id', 0), 0)
            if (window is not None and item_id
                    and _v109_category_enabled('playpal')):
                avatar, warehouse = _v109_native_avatar()
                if warehouse is not None:
                    # Official confirm calls avatar.GetItemIncludeUpgradeItem,
                    # which immediately reads warehouse.GetItemByItemId.  A
                    # first/late selection must therefore be a real native item
                    # BEFORE that resolver runs; deferring it sends the native
                    # UI down its acquisition path and no ApplyPanpan occurs.
                    _v109_ensure_item(warehouse, item_id, mode='equip')
                record = _v109_injected_record(item_id)
            if (window is not None and record
                    and record[1] == 'playpal'
                    and _v109_category_enabled('playpal')):
                guid = getattr(record[2], 'guid', None)
                if avatar is None:
                    avatar, _warehouse = _v109_native_avatar()
                before_guid = getattr(avatar, 'arm_panpan', _V109_MISSING)
                getter = getattr(avatar, 'get_arm_panpan_item_id', None)
                current = getter() if callable(getter) else None
                # Same-item confirm is the official unequip flow, not a
                # download request or a candidate for post-native re-equip.
                if current != item_id:
                    check = getattr(window, 'CheckPanPanCaseDlcExist', None)
                    ready = bool(check(item_id)) if callable(check) else False
                    if not ready:
                        download = globals().get('_v816_try_dlc_download')
                        if callable(download):
                            download(item_id, [])
                        _v109_log(('playpal-dlc', item_id),
                                  'native PlayPal item=%d waiting for authentic DLC'
                                  % item_id, 2)
                _v109_log(('playpal-confirm-preflight', item_id, current,
                           ready, repr(guid)),
                          'native PlayPal confirm preflight item=%d current=%r ready=%s native_guid=%r'
                          % (item_id, current, ready, guid), 3)
        except Exception as exc:
            _v109_log(('playpal-ui-error', repr(exc)),
                      'native PlayPal confirm preflight guarded error=%r'
                      % (exc,), 1)
        result = previous(*args, **kwargs)
        try:
            if (avatar is not None and record and guid
                    and current != item_id and ready
                    and _v109_category_enabled('playpal')):
                after_guid = getattr(avatar, 'arm_panpan', _V109_MISSING)
                fallback = False
                if after_guid != guid and after_guid == before_guid:
                    # A post-init instance binding can bypass a class RPC hook.
                    # Complete only an unchanged injected selection.  If native
                    # code moved to any other GUID, that genuine/native result
                    # takes precedence and is never overwritten here.
                    fallback = _v109_local_equip(
                        avatar, 'ApplyPanpan', (guid,))
                    after_guid = getattr(avatar, 'arm_panpan', _V109_MISSING)
                try:
                    resolved = getter() if callable(getter) else None
                except Exception:
                    resolved = None
                _v109_log(('playpal-confirm-readback', item_id,
                           repr(before_guid), repr(after_guid), resolved,
                           fallback),
                          'native PlayPal confirm item=%d before_guid=%r after_guid=%r resolved=%r fallback=%s'
                          % (item_id, before_guid, after_guid, resolved,
                             fallback), 3)
        except Exception as exc:
            _v109_log(('playpal-ui-after-error', repr(exc)),
                      'native PlayPal confirm readback guarded error=%r'
                      % (exc,), 1)
        return result
    return wrapper

def _v109_panpan_selection_factory(previous):
    """Make the selected PlayPal native before row/button ownership reads."""
    def wrapper(*args, **kwargs):
        try:
            window = args[0] if args else None
            raw_item = (args[1] if len(args) > 1 else
                        getattr(window, 'select_item_id', 0))
            item_id = _v109_int(raw_item, 0)
            if (window is not None and item_id
                    and _v109_category_enabled('playpal')):
                _avatar, warehouse = _v109_native_avatar()
                if warehouse is not None:
                    # refresh_right_btn_state calls HasItemByItemId and can
                    # disable Equip before on_confirm_btn_click is reachable.
                    # set_select_item_id also refreshes rows first, so ensure
                    # the same real native item before either original method.
                    _v109_ensure_item(warehouse, item_id, mode='equip')
                record = _v109_injected_record(item_id)
                _v109_log(('playpal-selection-preflight',
                           previous.__name__, item_id, bool(record)),
                          'native PlayPal %s item=%d tracked_native=%s'
                          % (previous.__name__, item_id, bool(record)), 3)
        except Exception as exc:
            _v109_log(('playpal-selection-error', repr(exc)),
                      'native PlayPal selection preflight guarded error=%r'
                      % (exc,), 1)
        return previous(*args, **kwargs)
    return wrapper

def _v109_wheel_panpan_dlc_factory(previous):
    """Preserve the wheel's real DLC answer and request only authentic content."""
    def wrapper(*args, **kwargs):
        result = previous(*args, **kwargs)
        try:
            item_id = _v109_int(args[1] if len(args) > 1 else 0, 0)
            record = _v109_injected_record(item_id) if item_id else None
            if (not result and record and record[1] == 'playpal'
                    and _v109_category_enabled('playpal')):
                download = globals().get('_v816_try_dlc_download')
                if callable(download):
                    download(item_id, [])
                _v109_log(('playpal-wheel-check-dlc', item_id),
                          'native PlayPal wheel check item=%d requested authentic DLC'
                          % item_id, 2)
        except Exception as exc:
            _v109_log(('playpal-wheel-check-error', repr(exc)),
                      'native PlayPal wheel DLC observer error=%r' % (exc,), 1)
        return result
    return wrapper

def _v109_wheel_emote_factory(previous):
    """Preflight the real lobby-emote DLC; never replace native playback."""
    def wrapper(*args, **kwargs):
        try:
            manager = args[0] if args else None
            item_id = _v109_int(args[1] if len(args) > 1 else 0, 0)
            record = _v109_injected_record(item_id) if item_id else None
            if (record and record[1] == 'emote'
                    and _v109_category_enabled('emote')):
                actual_id = item_id
                cdata = sys.modules.get('gclient.util.cdata_util')
                twin = getattr(cdata, 'GetTwinSkinEmoteItemId', None)
                if callable(twin):
                    npc = getattr(manager, 'main_npc', None)
                    case = getattr(npc, 'attached_weapon_case', None)
                    guise = getattr(case, 'guise_id', None) if case else None
                    actual_id = _v109_int(twin(item_id, guise), item_id)
                root = globals().get('genv')
                dlc_manager = getattr(root, 'dlc_manager', None)
                init = getattr(dlc_manager, 'InitLobbyItemDlcId', None)
                check = getattr(dlc_manager, 'CheckDlcExists', None)
                if actual_id and callable(init) and callable(check):
                    value = init(actual_id)
                    dlc_id = value[0] if isinstance(value, (tuple, list)) else value
                    dlc_id = _v109_int(dlc_id, 0)
                    if dlc_id and not check(dlc_id):
                        download = globals().get('_v816_try_dlc_download')
                        if callable(download):
                            download(actual_id, [dlc_id])
                        _v109_log(('emote-wheel-dlc', item_id, actual_id, dlc_id),
                                  'native emote wheel item=%d actual=%d waiting for authentic DLC'
                                  % (item_id, actual_id), 2)
        except Exception as exc:
            _v109_log(('emote-wheel-preflight-error', repr(exc)),
                      'native emote wheel preflight guarded error=%r' % (exc,), 1)
        return previous(*args, **kwargs)
    return wrapper

def _v109_wheel_panpan_click_factory(previous):
    """Verify native wheel start/stop and complete only an injected armed GUID."""
    def wrapper(*args, **kwargs):
        node = args[0] if args else None
        avatar = None
        record = None
        guid = None
        before_playing = False
        try:
            if _v109_category_enabled('playpal'):
                avatar, _warehouse = _v109_native_avatar()
                guid = getattr(avatar, 'arm_panpan', None)
                record = _v109_injected_record(guid) if guid else None
                before_playing = bool(getattr(
                    avatar, 'panpan_playing', False))
        except Exception:
            avatar = None
            record = None
        result = previous(*args, **kwargs)
        try:
            if (avatar is not None and record
                    and record[1] == 'playpal'
                    and _v109_category_enabled('playpal')
                    and getattr(avatar, 'arm_panpan', None) == guid):
                after_guid = getattr(avatar, 'arm_panpan', None)
                after_playing = bool(getattr(
                    avatar, 'panpan_playing', False))
                fallback = False
                if after_playing == before_playing:
                    desired = 0 if before_playing else 1
                    # This helper repeats the authentic PanPan + lobby DLC
                    # checks and uses the official panpan_playing setter now;
                    # only the official model event waits for missing assets.
                    fallback = _v109_panpan_hall_playing(
                        avatar, (desired, guid))
                    after_playing = bool(getattr(
                        avatar, 'panpan_playing', False))
                getter = getattr(node, 'get_arm_panpan_resolved_item_id', None)
                try:
                    resolved = getter() if callable(getter) else record[0]
                except Exception:
                    resolved = None
                _v109_log(('playpal-wheel-click-readback', record[0],
                           before_playing, after_playing, repr(after_guid),
                           resolved, fallback),
                          'native PlayPal wheel click item=%d before=%s after=%s guid=%r resolved=%r fallback=%s'
                          % (record[0], before_playing, after_playing,
                             after_guid, resolved, fallback), 3)
        except Exception as exc:
            _v109_log(('playpal-wheel-click-error', repr(exc)),
                      'native PlayPal wheel click readback guarded error=%r'
                      % (exc,), 1)
        return result
    return wrapper

def _v109_panpan_model_trace_factory(previous, label):
    """Read-only evidence for the official event -> lobby-model playback chain."""
    def snapshot(owner):
        avatar, _warehouse = _v109_native_avatar()
        npc = getattr(owner, 'main_npc', None)
        emote_active = None
        try:
            getter = getattr(npc, 'IsEmotePlaying', None)
            if callable(getter):
                emote_active = bool(getter())
        except Exception:
            emote_active = None
        return (bool(getattr(avatar, 'panpan_playing', False)),
                getattr(avatar, 'arm_panpan', None), npc is not None,
                emote_active)
    def wrapper(*args, **kwargs):
        owner = args[0] if args else None
        try:
            before = snapshot(owner)
            _v109_log(('playpal-model-enter', label, repr(before)),
                      'PLAYPAL MODEL enter=%s playing=%s guid=%r main_npc=%s emote_active=%s'
                      % ((label,) + before), 2)
        except Exception:
            before = None
        result = previous(*args, **kwargs)
        try:
            after = snapshot(owner)
            _v109_log(('playpal-model-exit', label, repr(after)),
                      'PLAYPAL MODEL exit=%s playing=%s guid=%r main_npc=%s emote_active=%s'
                      % ((label,) + after), 2)
        except Exception:
            pass
        return result
    return wrapper

def _v109_install_wheel_observers():
    """Install on the recovered regular/VIP hall-wheel playback surfaces."""
    added = 0
    module = sys.modules.get('gclient.gamesystem.uihall.hall_emote_window')
    for class_name in ('WheelPanpanNode', 'EmoteWheelCompInHall'):
        cls = getattr(module, class_name, None) if module else None
        if not isinstance(cls, type):
            continue
        key = (id(cls), 'native-wheel:CheckPanPanCaseDlcExist')
        if key not in _v109_install_seen:
            if _v109_wrap_method(cls, 'CheckPanPanCaseDlcExist',
                                 _v109_wheel_panpan_dlc_factory):
                _v109_install_seen.add(key)
                added += 1
        if class_name == 'WheelPanpanNode':
            key = (id(cls), 'native-wheel:on_click_panapn')
            if key not in _v109_install_seen:
                if _v109_wrap_method(cls, 'on_click_panapn',
                                     _v109_wheel_panpan_click_factory):
                    _v109_install_seen.add(key)
                    added += 1
    module = sys.modules.get(
        'gclient.gamesystem.models.hall_teammate_model_manager')
    cls = getattr(module, 'HallModelManager', None) if module else None
    if isinstance(cls, type):
        for method, factory in (
                ('PlayMainNpcEmote', _v109_wheel_emote_factory),
                ('EnterPanpanPlayingStatus',
                 lambda prev: _v109_panpan_model_trace_factory(
                     prev, 'HallModelManager.EnterPanpanPlayingStatus')),
                ('PlayMainNpcPanpan',
                 lambda prev: _v109_panpan_model_trace_factory(
                     prev, 'HallModelManager.PlayMainNpcPanpan'))):
            key = (id(cls), 'native-wheel:' + method)
            if key not in _v109_install_seen:
                if _v109_wrap_method(cls, method, factory):
                    _v109_install_seen.add(key)
                    added += 1
    module = sys.modules.get('gclient.gamesystem.uihall.hall_main_window')
    cls = getattr(module, 'HallMainWindow', None) if module else None
    if isinstance(cls, type):
        method = 'OnPanpanPlayingUpdateHall'
        key = (id(cls), 'native-wheel:' + method)
        if key not in _v109_install_seen:
            if _v109_wrap_method(
                    cls, method,
                    lambda prev: _v109_panpan_model_trace_factory(
                        prev, 'HallMainWindow.OnPanpanPlayingUpdateHall')):
                _v109_install_seen.add(key)
                added += 1
    return added

def _v109_install_panpan_observers():
    """Cover native PlayPal selection, button state and confirm; no scans."""
    added = 0
    module = sys.modules.get(
        'gclient.gamesystem.uiwarehouse.panpan.warehouse_panpan_window')
    cls = getattr(module, 'WarehousePanpanWindow', None) if module else None
    if isinstance(cls, type):
        for method, factory in (
                ('set_select_item_id', _v109_panpan_selection_factory),
                ('refresh_right_btn_state', _v109_panpan_selection_factory),
                ('on_confirm_btn_click', _v109_panpan_ui_factory)):
            key = (id(cls), 'native-playpal:' + method)
            if key not in _v109_install_seen:
                if _v109_wrap_method(cls, method, factory):
                    _v109_install_seen.add(key)
                    added += 1
    return added

def _v109_install_striker_observers():
    """Attach only the recovered local Striker consumer boundaries."""
    added = 0
    specs = []
    for module_name, class_name in (
            ('gclient.gameplay.logic_base.entities.combat_avatar', 'CombatAvatar'),
            ('gclient.gameplay.logic_base.entities.combat_avatar', 'PlayerCombatAvatar'),
            ('gclient.gameplay.logic_shootingrange.combat_avatar_shootingrange',
             'PlayerCombatAvatarShootingRange')):
        specs.append((module_name, class_name, 'GetDisplayHeroSkinItemId',
                      _v109_striker_dsid_factory))
        specs.append((module_name, class_name, 'GetHeroSkinProto',
                      _v109_striker_proto_factory))
    specs.extend((
        ('gclient.gameplay.logic_base.entities.combatavatarmembers.cimp_model',
         'CombatAvatarMember', 'GetModelData', _v109_striker_model_factory),
        ('gclient.gameplay.logic_base.entities.combat_avatar', 'CombatAvatar',
         'GetModelData', _v109_striker_model_factory),
        ('gclient.gameplay.logic_base.entities.combat_avatar', 'PlayerCombatAvatar',
         'CanRequestNovaTwinSkinTransform', _v109_striker_transform_gate_factory),
        ('gclient.gameplay.logic_base.entities.combat_avatar', 'PlayerCombatAvatar',
         'RequestNovaTwinSkinTransform', _v109_striker_transform_request_factory),
        # v2.101: the HERO-FX device probe found CanRequestNovaTwinSkinTransform
        # on the BASE CombatAvatar and the shooting-range avatar too.  The
        # HUD custom-button check can land on any of these classes.
        ('gclient.gameplay.logic_base.entities.combat_avatar', 'CombatAvatar',
         'CanRequestNovaTwinSkinTransform', _v109_striker_transform_gate_factory),
        ('gclient.gameplay.logic_base.entities.combat_avatar', 'CombatAvatar',
         'RequestNovaTwinSkinTransform', _v109_striker_transform_request_factory),
        ('gclient.gameplay.logic_shootingrange.combat_avatar_shootingrange',
         'PlayerCombatAvatarShootingRange', 'CanRequestNovaTwinSkinTransform',
         _v109_striker_transform_gate_factory),
        ('gclient.gameplay.logic_shootingrange.combat_avatar_shootingrange',
         'PlayerCombatAvatarShootingRange', 'RequestNovaTwinSkinTransform',
         _v109_striker_transform_request_factory),
        ('gclient.gameplay.logic_moba_zombie.combat_avatar_moba_zombie',
         'PlayerCombatAvatarMobaZombie', 'CanRequestNovaTwinSkinTransform',
         _v109_striker_transform_gate_factory),
        ('gclient.gameplay.logic_moba_zombie.combat_avatar_moba_zombie',
         'PlayerCombatAvatarMobaZombie', 'RequestNovaTwinSkinTransform',
         _v109_striker_transform_request_factory),
        ('gclient.gameplay.logic_moba_nightmare.combat_avatar_moba_nightmare',
         'PlayerCombatAvatarMobaNightmare', 'CanRequestNovaTwinSkinTransform',
         _v109_striker_transform_gate_factory),
        ('gclient.gameplay.logic_moba_nightmare.combat_avatar_moba_nightmare',
         'PlayerCombatAvatarMobaNightmare', 'RequestNovaTwinSkinTransform',
         _v109_striker_transform_request_factory),
        ('gclient.gameplay.game_logic_base', 'CGameLogicBase',
         'GetDisplayHeroSkinItemId', _v109_striker_game_logic_dsid_factory),
        ('gclient.gameplay.logic_base.models.hand_model', 'HandModel',
         'Refresh', _v109_striker_owner_consumer_factory),
        ('gclient.gamesystem.uihall.uihero.hero_skin_window',
         'HeroSkinWindow', 'UseSkinImp', _v109_striker_skin_ui_factory),
        ('gclient.gamesystem.uihall.uihero.hero_execution_window',
         'HeroExecutionWindow', 'BuildListviewData',
         lambda prev: _v109_striker_list_factory(prev, 'execution')),
        ('gclient.gamesystem.uihall.uihero.hero_appearance_ani_window',
         'HeroAppearanceAniWindow', 'BuildListviewData',
         lambda prev: _v109_striker_list_factory(prev, 'display')),
        ('gclient.gamesystem.uihall.uihero.skin_animation_pop_window',
         'SkinAnimationPopWindow', '_CollectSkins',
         lambda prev: _v109_striker_list_factory(prev, 'popup')),
        ('gclient.gamesystem.uihall.uihero.skin_animation_pop_window',
         'SkinAnimationPopWindow', 'Show',
         lambda prev: _v109_striker_list_factory(prev, 'popup-show')),
        ('gclient.gamesystem.uihall.uihero.skin_execute_pop_window',
         'SkinExecutePopWindow', '_CollectSkins',
         lambda prev: _v109_striker_list_factory(prev, 'execution-show')),
        ('gclient.gamesystem.uihall.uihero.skin_execute_pop_window',
         'SkinExecutePopWindow', 'Show',
         lambda prev: _v109_striker_list_factory(prev, 'execution-show')),
        ('gclient.gameplay.logic_base.entities.combatavatarmembers.cimp_execute',
         'CombatAvatarMember', 'GetCurArmExecutionItemId',
         _v109_striker_execution_factory),
        ('gclient.gameplay.logic_moba_zombie.combat_avatar_moba_zombie',
         'CombatAvatarMobaZombie', 'GetCurArmExecutionItemId',
         _v109_striker_execution_factory),
        ('gclient.gameplay.logic_moba_zombie.combat_avatar_moba_zombie',
         'PlayerCombatAvatarMobaZombie', 'GetCurArmExecutionItemId',
         _v109_striker_execution_factory),
        ('gclient.gameplay.logic_moba_nightmare.combat_avatar_moba_nightmare',
         'PlayerCombatAvatarMobaNightmare', 'GetCurArmExecutionItemId',
         _v109_striker_execution_factory),
        ('gclient.gamesystem.models.hall_teammate_model_manager',
         'HallModelManager', 'OnTeamMemberChanged', _v109_striker_team_factory),
        ('gclient.gameplay.logic_base.models.calculation_model_manager',
         'CalculationModelManager', 'PlayDisplayAnim', _v109_striker_postmatch_factory),
    ))
    for module_name, class_name, method, factory in specs:
        module = sys.modules.get(module_name)
        cls = getattr(module, class_name, None) if module is not None else None
        if not isinstance(cls, type):
            continue
        key = (id(cls), 'striker-consumer:' + method)
        if key in _v109_install_seen:
            continue
        if _v109_wrap_method(cls, method, factory):
            _v109_install_seen.add(key)
            added += 1
        elif getattr(getattr(cls, method, None), '_v109_wrap', False):
            _v109_install_seen.add(key)
        if (key in _v109_install_seen
                and module_name == 'gclient.gamesystem.models.hall_teammate_model_manager'
                and method == 'OnTeamMemberChanged'):
            refresh_key = (id(cls), 'striker-team-listeners-refreshed')
            if refresh_key not in _v109_install_seen:
                events = sys.modules.get('gclient.framework.util.events')
                refresh = getattr(events, 'RefreshListeners', None)
                if callable(refresh):
                    try:
                        refresh(cls)       # official hotfix listener rebind API
                        _v109_install_seen.add(refresh_key)
                        _v109_log(('striker-team-listener-refresh',
                                   cls.__module__, cls.__name__),
                                  'Striker Join Team listeners refreshed cls=%s.%s'
                                  % (cls.__module__, cls.__name__), 2)
                    except Exception as exc:
                        _v109_log(('striker-team-listener-error', repr(exc)),
                                  'Striker Join Team listener refresh error=%r'
                                  % (exc,), 1)
                else:
                    _v109_install_seen.add(refresh_key)
                    _v109_log(('striker-team-listener-unavailable',),
                              'Striker Join Team official RefreshListeners unavailable', 1)
    return added

def _v109_install_member_observers():
    """Complete injected flat-item member calls at their official boundaries."""
    added = 0
    modules = (
        'gclient.gamesystem.entities.avatarmembers',
        'gclient.gamesystem.entities.avatarmembers.cimp_backpack',
        'gclient.gamesystem.entities.avatarmembers.cimp_hall_item',
        'gclient.gamesystem.entities.avatarmembers.cimp_zone',
    )
    for module_name in modules:
        module = sys.modules.get(module_name)
        cls = getattr(module, 'PlayerAvatarMember', None) if module else None
        if not isinstance(cls, type):
            continue
        for method in _V109_MEMBER_METHODS:
            if not callable(getattr(cls, method, None)):
                continue
            key = (id(cls), 'native-member:' + method)
            if key in _v109_install_seen:
                continue
            factory = (lambda prev, method=method:
                       _v109_member_factory(prev, method))
            if _v109_wrap_method(cls, method, factory):
                _v109_install_seen.add(key)
                added += 1
            elif getattr(getattr(cls, method, None), '_v109_wrap', False):
                _v109_install_seen.add(key)
    return added
