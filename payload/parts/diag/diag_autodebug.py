# Automatic diagnostics, runtime dumps, ID scans, and performance
# monitoring were removed. These inert hooks preserve shared call sites.
_debug_dump_seen = [0]

def _auto_debug_tick():
    return False

def _auto_debug_force(reason):
    return None

def _process_ids_dump_requests():
    return False

def _process_debug_requests():
    return False

def _debug_dump_all(tag):
    return None
