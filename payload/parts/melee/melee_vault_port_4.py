"""Weapon-catalog cache wrappers retained from the slim runtime.

The former V2195 latency mirror, V2196 generic pump meter, and GC freeze
were unrelated background gameplay/runtime paths and are intentionally absent.
"""

_V2196_PLOG = globals().get('_plog')
_V2196_BSI_PREV = globals().get('_build_skin_info_lines')
_V2196_BSI = {'at': 0.0, 'val': None}

if callable(_V2196_BSI_PREV):
    def _build_skin_info_lines():
        """Cache the large weapon-skin listing briefly in-match only."""
        try:
            if _hero_in_match():
                now = time.time()
                if (_V2196_BSI['val'] is not None
                        and now - _V2196_BSI['at'] < 60.0):
                    return _V2196_BSI['val']
                val = _V2196_BSI_PREV()
                _V2196_BSI['at'] = now
                _V2196_BSI['val'] = val
                return val
        except Exception:
            pass
        return _V2196_BSI_PREV()

_V2196_CJK_PREV = globals().get('_count_cjk_weapon_names')
_V2196_CJK = {'zeros': 0, 'at': 0.0, 'n': None, 'said': False}

if callable(_V2196_CJK_PREV):
    def _count_cjk_weapon_names():
        """Back off repeated weapon-name count probes after an empty result."""
        now = time.time()
        backoff = 300.0 if _V2196_CJK['zeros'] >= 2 else 30.0
        if (_V2196_CJK['n'] is not None
                and now - _V2196_CJK['at'] < backoff):
            return _V2196_CJK['n']
        try:
            n = _V2196_CJK_PREV()
        except Exception:
            n = None
        _V2196_CJK['at'] = now
        _V2196_CJK['n'] = n
        if not n:
            _V2196_CJK['zeros'] += 1
        else:
            _V2196_CJK['zeros'] = 0
        if _V2196_CJK['zeros'] == 3 and not _V2196_CJK['said']:
            _V2196_CJK['said'] = True
            try:
                _V2196_PLOG('[V2196] cjk weapon-name counter reads 0; '
                            'recompute backed off to every 300s')
            except Exception:
                pass
        return n

# <<< V2194_SRCFIX_BLOCK_END
