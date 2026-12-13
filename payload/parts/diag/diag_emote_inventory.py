# Diagnostic emote API inventory and exploratory invocation removed. Keep
# inert compatibility helpers because failure handling still references them.
def _emote_expand_targets(targets):
    return list(targets)

def _emote_explore(targets, item_id, proto, errors):
    return []

def _emote_probe():
    return None

def _loop_gen(key):
    """Start/replace a long-running loop, even across a re-exec.

    The old guard was `if not _ALREADY_LOADED`, so a hot reload skipped every
    loop this payload owns - including the emote feed and the apply loop -
    while the striker block's own thread kept running. That is why the Emotes
    tab sat on "scanning..." after a reload and equipping did nothing.
    """
    reg = getattr(sys, '_treacky_loops', None)
    if reg is None:
        reg = {}
        sys._treacky_loops = reg
    gen = reg.get(key, 0) + 1
    reg[key] = gen
    return gen

def _loop_alive(key, gen):
    return getattr(sys, '_treacky_loops', {}).get(key) == gen

def _ea_loop(gen=0):
    """Rebuild the catalog, resend it, and keep trying the hooks."""
    installed = []
    tries = 0
    reported = -1
    while _loop_alive('emotes', gen):
        try:
            # v8.11: the racer shield retries here until it sticks
            # (sys.modules-only, no import - the game loads the
            # weapon-case modules long after payload boot).
            try:
                _v8_install_racer_shield()
            except Exception:
                pass
            if not EMOTE:
                _ea_build_catalog()
            # v7.23: the emote item ids, once - the user asked for them
            # ("still have 2 free emotes find them IDs").
            if EMOTE_INFO and not globals().get('_emote_ids_logged', [False])[0]:
                try:
                    _eids = list(EMOTE_INFO.items())[:30]
                    _plog('[EMOTE-IDS] catalog=%d sample=%r'
                          % (len(EMOTE_INFO), _eids))
                except Exception:
                    pass
                globals().setdefault('_emote_ids_logged', [False])[0] = True
            if EMOTE:
                if len(installed) < len(_EA_SPECS) and tries < 20:
                    tries += 1
                    installed = _install_emote_hooks(verbose=(tries == 1))
                    # v8.10: the property/camera/anim hooks rescan with
                    # the emote hooks (late-loading classes).
                    try:
                        _install_v810_hooks()
                    except Exception:
                        pass
                _ea_send()
                sent = _emote_stats['sent']
                # v7.20: this fired every 5 s (232 lines in one session).
                # First sends, errors, then once every 60th send.
                if sent and sent != reported and (sent <= 3 or sent % 60 == 0
                                                  or _emote_stats['errors']):
                    reported = sent
                    _plog("[EMOTE] feed sent=%d bytes=%d errors=%d"
                          % (sent, _emote_stats['bytes'], _emote_stats['errors']))
        except Exception as e:
            _plog("[EMOTE] loop error=%r" % (e,))
        time.sleep(5.0)
