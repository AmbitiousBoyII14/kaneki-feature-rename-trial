# UDP: 50000 C++ -> Python (config) / 50002 weapon catalog /
#      50003 hero catalog.  (rev 39: the ESP feed port is REMOVED.)
UDP_CONFIG_PORT = 50000
# rev 39: the ESP entity port is REMOVED - the C++ reader is gone.
UDP_SKIN_PORT   = 50002
UDP_IDS_PORT    = 50006   # v7.30R6: live ID-scan status -> menu line

_recv_sock = None
_skin_sock = None
_udp_initialized = False

def _init_udp():
    global _recv_sock, _skin_sock, _udp_initialized
    if _udp_initialized:
        return
    try:
        _recv_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        _recv_sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 2 * 1024 * 1024)
        _recv_sock.bind(("127.0.0.1", UDP_CONFIG_PORT))
        _recv_sock.settimeout(0.25)
        _skin_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        _skin_sock.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 2 * 1024 * 1024)
        _skin_sock.settimeout(0.25)
        _udp_initialized = True
    except Exception as e:
        _plog("[UDP] init error: %r" % (e,))

# rev 39 (vc269): the ESP-only UDP sender is REMOVED - dead since the
# C++ receiver was dropped (debug-23: esp_rx=-1/-1/-1/-1/-1).

# v2.101 post-install state.  Defined here in the CORE part so that all
# tail-defined helpers can rely on it being present before any hook fires.
_V2101_UDP_DROPS = [0]
_V2101_MELEE_ITEM_BLOCK = {}
_V2101_MELEE_LAST_ITEM = [0]
_V2101_NOTES = {}
_V2101_MODEL_BUSY = [False]
_V2101_MODEL_LAST = [0.0]
_V2101_SCENE = ['', 0.0]
_V2101_INSTALLED = set()
_V2101_NOVA_STATE = {'switch': 0, 'look': 0, 'look_on': False,
                     'install_at': 0.0}

# rev 39: the ESP entity sender is removed with the dead chain.

def _write_udp_skin(data):
    if not _udp_initialized:
        _init_udp()
    try:
        if isinstance(data, str):
            data = data.encode('utf-8')
        _skin_sock.sendto(data, ("127.0.0.1", UDP_SKIN_PORT))
    except Exception:
        pass

def _write_udp_chunked(write_fn, text, max_bytes=8192):
    # v2.3: the whole catalog can exceed one safe UDP datagram. The C++
    # receiver is a line accumulator, so send complete-line chunks only.
    # A 1ms gap avoids bursting past the receiver's socket buffer.
    try:
        raw = text.encode('utf-8', 'replace') if isinstance(text, str) else bytes(text)
        if len(raw) <= max_bytes:
            write_fn(raw)
            return
        start = 0
        while start < len(raw):
            end = min(len(raw), start + max_bytes)
            if end < len(raw):
                nl = raw.rfind(b'\n', start, end)
                if nl > start:
                    end = nl + 1
            write_fn(raw[start:end])
            start = end
            if start < len(raw):
                try:
                    time.sleep(0.001)
                except Exception:
                    pass
    except Exception:
        pass
