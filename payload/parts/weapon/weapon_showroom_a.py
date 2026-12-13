# v8.18: THE PROFILE / SHOWROOM WEAPON
# The profile page builds its display weapon from the player's REAL
# equip state (HeroSelectModelCtrl.AddWeaponByEquipId /
# CreateWeaponCaseByItemProto) - our forced pick is not in that
# state, so the profile showed the default weapon ('melee not show
# on profile'). Wrap the builders: log their real call shapes
# (bounded, so a miss shows in the next device log), then run the
# full proven WEAPONFX apply chain on the case they built.
_v818_pw_seen = set()
# v8.19: the v8.18 device log showed HeroSelectModelCtrl.AddWeaponBy-
# EquipId firing constantly in the LOBBY (hero-select scene) with a
# fresh case each time - the profile wrap re-ran the full apply chain
# per call = duplicate work on top of the equip flow + model refresh
# storms (the lobby lag). Cooldown per (ctrl, equip): one apply per
# 60 s; and a case that already carries our pick is skipped outright.
_v818_pw_cool = {}
