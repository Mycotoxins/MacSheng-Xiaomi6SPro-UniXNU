// SPDX-License-Identifier: MIT
#include "WifiAwdlRequestRoute.h"
#include <cassert>
#include <cstdio>

int main() {
    assert(sheng_awdl_route_shared_options(false, true, true, 389));
    assert(!sheng_awdl_route_shared_options(false, false, true, 389));
    assert(!sheng_awdl_route_shared_options(false, true, false, 389));
    assert(!sheng_awdl_route_shared_options(true, true, true, 389));
    for (int type=0;type<512;type++) {
        if (type==389) continue;
        assert(!sheng_awdl_route_shared_options(false, true, true, type));
    }
    puts("PASS: only infrastructure P2P options reach the existing AWDL handler");
}
