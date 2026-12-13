# v96: STRIKER SKIN UNLOCK — clean rewrite
# Forces the game's own ownership checks to answer "owned" so every
# striker skin can be selected. Two hooks only:
#   * gshare.ihero.is_lock(hero_item_id) -> False   (skin not locked)
#   * moba_hero_choose_comp.HasHeroUnLocked(hero_id) -> True  (hero unlocked)
# Gated by bHeroSkinHack. Nothing else is touched.

_IHERO_LOCKED = False
_HERO_UNLOCKED = True


def _wrap_is_lock():
    """Wrap gshare.ihero.is_lock to always return False (not locked)."""
    try:
        mod = sys.modules.get('gshare.ihero')
        if mod is None:
            return 0
        cls = getattr(mod, 'ihero', None)
        if not isinstance(cls, type):
            return 0
        try:
            static = inspect.getattr_static(cls, 'is_lock')
        except Exception:
            static = None
        if static is None or getattr(static, '_striker_unlock', False):
            return 0
        prev = static.__func__ if isinstance(
            static, (staticmethod, classmethod)) else static
        if not callable(prev):
            return 0

        def _mk(_prev):
            def w(self, hero_item_id, *a, **k):
                try:
                    if sync_attrs.get('bHeroSkinHack', False):
                        return False
                except Exception:
                    pass
                return _prev(self, hero_item_id, *a, **k)
            w._striker_unlock = True
            return w

        try:
            w = _mk(prev)
            if isinstance(static, staticmethod):
                setattr(cls, 'is_lock', staticmethod(w))
            elif isinstance(static, classmethod):
                setattr(cls, 'is_lock', classmethod(w))
            else:
                setattr(cls, 'is_lock', w)
            return 1
        except Exception:
            return 0
    except Exception:
        return 0


def _wrap_has_hero_unlocked():
    """Wrap moba_hero_choose_comp.HasHeroUnLocked to always return True."""
    try:
        mod = sys.modules.get(
            'gclient.gameplay.logic_moba.ui.moba_hero_choose_comp')
        if mod is None:
            return 0
        cls = getattr(mod, 'MobaHeroChooseComp', None)
        if not isinstance(cls, type):
            return 0
        try:
            static = inspect.getattr_static(cls, 'HasHeroUnLocked')
        except Exception:
            static = None
        if static is None or getattr(static, '_striker_unlock', False):
            return 0
        prev = static.__func__ if isinstance(
            static, (staticmethod, classmethod)) else static
        if not callable(prev):
            return 0

        def _mk(_prev):
            def w(cls, hero_id, *a, **k):
                try:
                    if sync_attrs.get('bHeroSkinHack', False):
                        return True
                except Exception:
                    pass
                return _prev(cls, hero_id, *a, **k)
            w._striker_unlock = True
            return w

        try:
            w = _mk(prev)
            if isinstance(static, staticmethod):
                setattr(cls, 'HasHeroUnLocked', staticmethod(w))
            elif isinstance(static, classmethod):
                setattr(cls, 'HasHeroUnLocked', classmethod(w))
            else:
                setattr(cls, 'HasHeroUnLocked', w)
            return 1
        except Exception:
            return 0
    except Exception:
        return 0


def _install_striker_unlock():
    """Wrap the two ownership checks. Idempotent."""
    installed = 0
    installed += _wrap_is_lock()
    installed += _wrap_has_hero_unlocked()
    if installed:
        _plog('[STRIKER-UNLOCK] installed=%d' % installed)
    return installed


# run at import
try:
    _install_striker_unlock()
except Exception as _e:
    try:
        _plog('[STRIKER-UNLOCK] install failed: %r' % (_e,))
    except Exception:
        pass


# --- emote gate stubs (referenced by other parts) --------------------------
def _emote_gate():
    """Emote unlock gate - bUnlockEmotes (or the native emote category)."""
    try:
        gate = globals().get('_v109_category_enabled')
        if callable(gate) and gate('emote'):
            return True
        return bool(sync_attrs.get('bUnlockEmotes', False))
    except Exception:
        return False


def _ea_gate():
    """Alias for _emote_gate, kept for cross-part references."""
    return _emote_gate()


def _get_forced_emote():
    """Return the forced emote item id, or 0 if none."""
    try:
        fn = globals().get('_get_forced_emote_name')
        if callable(fn):
            name = fn()
            if name:
                return int(name)
    except Exception:
        pass
    return 0


_emote_forced = _get_forced_emote
