#pragma once

#include "../../imgui/imgui.h"
// rev 18: the three imstb includes are gone - the 1.88 imgui_internal.h
// wraps them in namespace ImStb itself; a global-scope pre-include breaks it.
#include "../../imgui/backends/imgui_impl_android.h"
#include "../../imgui/backends/imgui_impl_opengl3.h"
