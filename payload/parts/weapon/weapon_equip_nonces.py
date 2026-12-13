# EQUIP NONCES (weapon only) - v3.1
# The Striker / hero skin feature was removed in v3.1 and this handler
# went with it, minus the weapon half, which keeps its exact behaviour:
# the menu bumps iSkinEquipNonce and the skin is applied immediately
# instead of waiting for the next throttled pass.
_weapon_equip_nonce_seen = [0]

_hero_equip_nonce_seen = [0]
_emote_sel_seen = [-1]
