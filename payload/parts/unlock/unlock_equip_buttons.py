# v5.9: make the Equip buttons actually do something
# _process_equip_nonces() was only ever reached from on_space_tick() - the
# in-match Space tick. In the LOBBY there is no space, so the hero nonce and
# the emote selection were never read: your config shows iHeroEquipNonce 23
# (you pressed Equip, the menu bumped it) and the payload logged nothing at
# all, because nothing was listening. This is why "Equip" did nothing even
# with every hook installed.
_hero_probe_done = [False]
_emote_probe_done = [False]
_hero_last_push = [None, 0.0]
_hero_apply_sig = [None]

def _hero_probe():
    """One-shot report of what the lobby actually exposes.

    The striker block cannot log (it is the zip's code, unmodified), so this
    says which of the paths it hooks can ever fire on this build.
    """
    if _hero_probe_done[0]:
        return
    _hero_probe_done[0] = True
    info = []
    try:
        probes = (('Doll', Doll), ('DollLike', DollLike),
                  ('CalculationDoll', CalculationDoll),
                  ('HallShowModel', HallShowModel))
    except Exception as e:
        _plog('[HERO] probe: classes missing=%r' % (e,))
        return
    for name, cls in probes:
        try:
            has_id = callable(getattr(cls, 'GetHeroId', None))
            desc = None
            for base in getattr(cls, '__mro__', (cls,)):
                if 'hero_skin_proto' in base.__dict__:
                    desc = type(base.__dict__['hero_skin_proto']).__name__
                    break
            info.append('%s:GetHeroId=%s,hero_skin_proto=%s'
                        % (name, has_id, desc or 'none'))
        except Exception as e:
            info.append('%s:%r' % (name, e))
    try:
        live = _hero_live_objects()
        info.append('live=%d' % len(live))
        for obj in live[:4]:
            hid = None
            try:
                fn = getattr(obj, 'GetHeroId', None)
                hid = fn() if callable(fn) else None
            except Exception:
                hid = None
            deep = _hero_id_deep(obj)
            proto_hid = None
            for meth in ('GetCurArmHeroSkinProto', 'GetActualArmHeroSkinProto'):
                try:
                    fn = getattr(obj, meth, None)
                    if callable(fn):
                        proto_hid = _hero_proto_get(fn(), 'hero_id')
                        if proto_hid:
                            break
                except Exception:
                    pass
            cur = None
            try:
                cur = _hero_proto_get(obj.hero_skin_proto, 'hero_id')
            except Exception:
                cur = None
            forced = None
            try:
                forced = _get_forced_skin(deep) if deep else None
            except Exception:
                forced = None
            info.append('%s:GetHeroId=%r deep=%r arm_proto_hero=%r '
                        'cached_proto_hero=%r forced=%r'
                        % (type(obj).__name__, hid, deep, proto_hid, cur, forced))
    except Exception as e:
        info.append('live error=%r' % (e,))
    _plog('[HERO] probe %s' % (' | '.join(info),))
