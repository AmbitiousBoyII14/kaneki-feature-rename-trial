# TREACKY BS PAYLOAD v2.7  (@TreackyModz / Blood Strike / Messiah)
# Test build: weapon skins + Striker skins + kill effects only (ESP/Aimbot removed).
# Forced skins are CLIENT-VISUAL: they change what renders on
# this device. They do not grant server-side ownership and
# other players keep seeing the real (owned) skins.
import os, json, re, threading, functools, sys, inspect, time, socket, math, random
_V841PERF_AUTO_DIAGNOSTICS = False
import weakref  # ESP tick registration keeps weakrefs to Spaces

# ---- re-exec sentinel: sockets/threads start once; HOOK v2 is idempotent
_ALREADY_LOADED = getattr(sys, '_skins_only_v2_loaded', False)
sys._skins_only_v2_loaded = True

# v7.1: ONE file for everything. skin_diag.txt and levi_debug.txt were two
# halves of the same story and had to be read side by side; the hero-catalog
# file was a third. All of it now lands here.
DIAG_PATH = "/storage/emulated/0/Levi/levi_debug.txt"
LOG_MAX_BYTES = 3 * 1024 * 1024
_log_state = {'size': -1, 'rotated': 0}
