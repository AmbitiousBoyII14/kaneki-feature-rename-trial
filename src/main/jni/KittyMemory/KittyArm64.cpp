//
//  KittyArm64.cpp
//
//  Created for ARM64 inline hooking
//

#include "KittyMemory.h"
#include <cstring>

namespace KittyMemory
{

    uintptr_t absoluteAddress(const char *libName)
    {
        auto map = getLibraryBaseMap(libName);
        if (map.isValid())
            return map.startAddress;
        return 0;
    }

    uintptr_t absoluteAddress(const char *libName, uintptr_t offset)
    {
        auto map = getLibraryBaseMap(libName);
        if (map.isValid())
            return map.startAddress + offset;
        return 0;
    }

    bool isLibraryLoaded(const char *libName)
    {
        auto map = getLibraryBaseMap(libName);
        return map.isValid();
    }

}