# v2.18-precision: real per-skin FX; FXFIX kill contract retained
# The device-confirmed FXFIX kill record/config implementation above is
# intentionally active.  Later content ranking and template_path injection
# altered the working record; do not re-layer them here.

# Cross-skin donor values are not valid per-skin data.  Disable the complete
# 29k-row game-thread scan and all donor creation/fills; retain real rows and
# bounded one-shot diagnostics so missing data stays visible and honest.
def _v218p_no_donor_pools(force=False):
    _fx_scanned[0] = True
    return False

def _v218p_real_row_only(skin_id):
    if not skin_id:
        return []
    row = None
    for module_name in FX_SOURCE_MODULES:
        row = _fx_row(module_name, skin_id)
        if row is not None:
            break
    if row is None:
        _weaponfx_log_once(
            ('real-row-missing', skin_id),
            '[FXROW-REAL] skin=%s missing; no donor row created' % skin_id)
        return []
    if skin_id not in _fx_row_keys_done:
        _fx_row_keys_done.add(skin_id)
        try:
            names = ('fps_tracer_bullet_id', 'fps_adstracer_bullet_id',
                     'fps_simple_tracer_bullet_id',
                     'fps_simple_adstracer_bullet_id',
                     'extra_ballistic_tracer_bullet_id',
                      'skin_hit_object_effect_id', 'kill_fx',
                      'kill_fx_id', 'kill_mat', 'kill_tip_icon_replace',
                     'kill_hud_id', 'kill_hud_csb_path', 'dlc_id',
                     'dlc_pack_ids')
            values = {name: _proto_get(row, name, None) for name in names}
            keys = [str(key) for key, _value in _data_items(row)[:64]]
            _plog('[FXROW-REAL] skin=%s values=%r keys=%r' %
                  (skin_id, values, keys))
        except Exception as exc:
            _plog('[FXROW-REAL] skin=%s diagnostic error=%r' %
                  (skin_id, exc))
    return []

_fx_pools = {}
_fx_scanned[0] = True
_fx_stats_pushed[0] = True
_fx_build_pools = _v218p_no_donor_pools
_fx_seed_row = _v218p_real_row_only
_plog('[V218P] real per-skin FX only; donor scan/fills disabled')
