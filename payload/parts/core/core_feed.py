# v7.5: FEED SUPERVISOR
# The menu showed "50003 bound, 0 packets" and every list sat on
# "scanning..." - the payload's sender threads were dead. This loop keeps
# the two catalogs flowing no matter what happened to them, and writes one
# status line per pass so the log always shows the state of every feed.
def _treacky_feed_supervisor():
    last = {'hero_h': None, 'weapon_h': None, 'sent_at': 0.0}
    while True:
        time.sleep(15.0)
        try:
            # hero catalog: send it ourselves - a complete refresh each time
            # v10.12.2-perfr1: STOP RE-BROADCASTING A STATIC CATALOG.
            #
            # Rebuild only for content comparison; transmit on change or a
            # five-minute resync so selected weapon and striker catalogs stay
            # available without repeated full-catalog broadcasts.
            #
            # The supervisor's documented job is "the log always shows the
            # state of every feed" - that is the log line below, not the
            # re-push. So: push only when the built content actually changed
            # (or after a long resync), and keep the line byte-identical.
            try:
                build_h = globals().get('_build_hero_info_lines')
                hero_payload = ('\n'.join(build_h()) + '\n'
                                if callable(build_h) else None)
            except Exception as e:
                hero_payload = None
                _plog('[FEED] hero build failed: %r' % (e,))
            hero_hash = hash(hero_payload) if hero_payload is not None else None

            try:
                # _build_skin_info_lines() returns an already-joined STRING
                # (it ends with "'\\n'.join(lines) + '\\n'"), so it can be
                # hashed directly - do not wrap it. This is checked, not
                # assumed: hash() on a list raised TypeError in testing.
                weapon_payload = None
                if _weapon_catalog_ready[0] and WEP:
                    build = globals().get('_build_skin_info_lines')
                    if callable(build):
                        weapon_payload = build()
                        if not isinstance(weapon_payload, str):
                            weapon_payload = str(weapon_payload)
                weapon_hash = (hash(weapon_payload)
                               if isinstance(weapon_payload, str) else None)
            except Exception as e:
                weapon_payload = None
                weapon_hash = None
                _plog('[FEED] weapon build failed: %r' % (e,))

            now_feed = time.time()
            changed = (hero_hash != last.get('hero_h')
                       or weapon_hash != last.get('weapon_h'))
            resync = (now_feed - last.get('sent_at', 0.0)) >= 300.0
            sent_any = False
            if hero_payload is not None and (changed or resync):
                try:
                    fn = globals().get('_send_hero_info')
                    if callable(fn):
                        fn()
                        sent_any = True
                except Exception as e:
                    _plog('[FEED] hero send failed: %r' % (e,))
            if weapon_payload is not None and (changed or resync):
                try:
                    # reuse the payload we just built - building the 2399-skin
                    # catalog twice per tick was pure waste
                    _write_udp_chunked(_write_udp_skin, weapon_payload)
                    sent_any = True
                except Exception as e:
                    _plog('[FEED] weapon send failed: %r' % (e,))

            if sent_any:
                last['sent_at'] = now_feed
            last['hero_h'] = hero_hash
            last['weapon_h'] = weapon_hash
            try:
                hs = _hero_stats.get('sent', 0)
                _plog('[FEED] weapon_ready=%s WEP=%d hero_sent=%d'
                      % (_weapon_catalog_ready[0], len(WEP), hs))
            except Exception as e:
                _plog('[FEED] status failed: %r' % (e,))
        except Exception:
            pass

try:
    threading.Thread(target=_treacky_feed_supervisor, daemon=True,
                     name='feed-supervisor').start()
    _plog('[BOOT] feed supervisor started')
except Exception as _fs_err:
    _plog('[BOOT] feed supervisor failed: %r' % (_fs_err,))

_plog('[BOOT] module exec complete')
