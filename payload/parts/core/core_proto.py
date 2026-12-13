# Messiah taggeddict-safe proto helpers (v2.4)
# Game config entries are taggeddict/CustomMapType objects, not
# plain dict. Never use isinstance(x, dict) or str(proto) for a
# display name: str(proto) is the whole JSON-like record.
def _proto_get(proto, key, default=None):
    try:
        getter = getattr(proto, 'get', None)
        if callable(getter):
            return getter(key, default)
    except Exception:
        pass
    try:
        return proto[key]
    except Exception:
        return default

def _data_items(data):
    if data is None:
        return []
    for method_name in ('items', 'iteritems', 'normal_iteritems'):
        try:
            fn = getattr(data, method_name, None)
            if callable(fn):
                return list(fn())
        except Exception:
            pass
    try:
        return [(k, _proto_get(data, k)) for k in list(data.keys())]
    except Exception:
        pass
    try:
        return list(dict(data).items())
    except Exception:
        return []

def _data_get(data, key, default=None):
    return _proto_get(data, key, default)

def _proto_keys(proto, limit=50):
    try:
        return [str(k) for k in list(proto.keys())[:limit]]
    except Exception:
        pass
    try:
        return [str(k) for k, _v in _data_items(proto)[:limit]]
    except Exception:
        return []

def _safe_int(value, default=0):
    try:
        if value is None:
            return default
        return int(value)
    except Exception:
        return default

def _clean_catalog_text(value):
    try:
        return ' '.join(str(value).replace('|', ' ').split())
    except Exception:
        return ''

def _contains_cjk(text):
    try:
        for ch in str(text):
            o = ord(ch)
            if ((0x3400 <= o <= 0x4DBF) or (0x4E00 <= o <= 0x9FFF) or
                (0xF900 <= o <= 0xFAFF) or (0x3040 <= o <= 0x30FF) or
                (0xAC00 <= o <= 0xD7AF)):
                return True
    except Exception:
        pass
    return False

def _is_english_text(text):
    try:
        text = _clean_catalog_text(text)
        return bool(text) and not _contains_cjk(text) and any(
            ('A' <= ch <= 'Z') or ('a' <= ch <= 'z') for ch in text)
    except Exception:
        return False
