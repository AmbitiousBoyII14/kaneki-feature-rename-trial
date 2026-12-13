# Diagnostic evidence dumps removed. The ESP tick hooks below are gameplay
# functionality and remain intact.

# ESP NEEDS A RUNNING TICK.
# In this SRC on_space_tick() is DEFINED but never registered - the only
# occurrence of "AddSpacePostTick" in the file is inside a comment, and
# on_enter_space appears only in the diagnostics probe list. So this block
# registers the tick for ESP/Aimbot. It deliberately does NOT change what
# on_space_tick does for skins - the skin passes in it behave exactly as
# they did before (which, in this SRC, means they only ever ran from the
# Doll hooks).
_space_tick_spaces = []
_space_tick_last_attempt = [0.0]

def _v814_wrap_space_post_tick():
    """v8.14: the registration-time heal (v8.13) still lost the race -
    the v8.13 device log crashed 3x, each right AFTER '[ESP-TICK]
    registered', because the post-tick that reads space_tick_pending
    can run on a Space instance we never saw. Wrapping
    Space.OnSpacePostTick itself heals EVERY instance at the top of
    EVERY post-tick, before line 1832 can read the attribute."""
    try:
        _spc = _import_module('gclient.framework.entities.space')
        _Space = getattr(_spc, 'Space', None)
        if _Space is None:
            return False
        _prev = _Space.__dict__.get('OnSpacePostTick')
        if not callable(_prev) or getattr(_prev, '_treacky_v814',
                                          False):
            return False

        def _OnSpacePostTick(self, *a, **k):
            try:
                if not hasattr(self, 'space_tick_pending'):
                    self.space_tick_pending = []
                    _plog('[V814] healed missing '
                          'Space.space_tick_pending (post-tick wrap)')
                # v8.15: the v8.14 device healed space_tick_pending
                # and then crashed 3x on the NEXT attr the game reads
                # at space.py:1840 - space_tickers. Heal every attr
                # the post-tick path touches, not just the first.
                if not hasattr(self, 'space_tickers'):
                    self.space_tickers = []
                    _plog('[V815] healed missing '
                          'Space.space_tickers (post-tick wrap)')
            except Exception:
                pass
            return _prev(self, *a, **k)
        _OnSpacePostTick._treacky_v814 = True
        _OnSpacePostTick.__name__ = 'OnSpacePostTick'
        _Space.OnSpacePostTick = _OnSpacePostTick
        _plog('[V814] Space.OnSpacePostTick wrap installed')
        return True
    except Exception as _e:
        try:
            _plog('[V814] space post-tick wrap failed: %r' % (_e,))
        except Exception:
            pass
        return False

try:
    _v814_wrap_space_post_tick()
except Exception:
    pass

def _game_space():
    try:
        sp = getattr(Space, '_instance', None)
        if sp is not None:
            return sp
    except Exception:
        pass
    try:
        g = _game_genv()
        sp = getattr(g, 'space', None)
        if sp is not None:
            return sp
    except Exception:
        pass
    return None
