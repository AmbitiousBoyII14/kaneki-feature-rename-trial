#ifndef LEVI_LIBCXX_COMPAT_H
#define LEVI_LIBCXX_COMPAT_H
#if __has_include(<__configuration/availability.h>)
#include <__configuration/availability.h>
#elif __has_include(<__availability>)
#include <__availability>
#endif
#ifdef _LIBCPP_AVAILABILITY_HAS_HASH_MEMORY
#undef _LIBCPP_AVAILABILITY_HAS_HASH_MEMORY
#endif
#define _LIBCPP_AVAILABILITY_HAS_HASH_MEMORY 0
#endif
