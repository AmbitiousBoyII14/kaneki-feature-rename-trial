# Debug dump functionality removed; retain inert symbols for callers.
DEBUG_PATH = None
_debug_dump_seen = [0]

def _debug_dump_emote(tag='manual'):
    return None

def _debug_dump_weapon(tag='manual'):
    return None

def _debug_dump_striker(tag='manual'):
    return None

def _debug_dump_all(tag):
    return None
