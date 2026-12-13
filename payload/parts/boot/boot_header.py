# //  STAGE TELEMETRY (rev 20) - payload loading feed for the menu's Info
# //  tab. UDP 50004 (50002/50003 are Eclipse's skin/hero catalog ports).
# //  rev 20: COMPACT json - the menu parser matches "key":"value" and the
# //  default json.dumps spacing ("key": "value") made every packet
# //  unreadable. Rows are recorded so the EOF heartbeat can re-broadcast
# //  them every 2s (the menu opens long after boot; UDP has no memory).
import socket as _st_sock_mod, json as _st_json_mod
_st_sock_obj = None
_st_rows = {}
def _stage(name, state, detail=''):
    global _st_sock_obj
    try:
        name = str(name)[:24]
        state = str(state)[:8]
        detail = str(detail)[:60]
        _st_rows[name] = (state, detail)
        if _st_sock_obj is None:
            _st_sock_obj = _st_sock_mod.socket(_st_sock_mod.AF_INET, _st_sock_mod.SOCK_DGRAM)
        _st_sock_obj.sendto(_st_json_mod.dumps(
            {'stage': name, 'state': state, 'detail': detail},
            separators=(',', ':')).encode(),
            ('127.0.0.1', 50004))
    except Exception as _st_e:
        try:
            _st_pl = globals().get('_plog')
            if _st_pl and not globals().get('_st_err_logged'):
                globals()['_st_err_logged'] = True
                _st_pl('[STAGE] telemetry send failed: %r' % (_st_e,))
        except Exception:
            pass

_stage('boot', 'start')
