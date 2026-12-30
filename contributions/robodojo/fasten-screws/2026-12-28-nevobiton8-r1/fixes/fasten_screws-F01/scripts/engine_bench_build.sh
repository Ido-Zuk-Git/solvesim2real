#!/bin/bash
# engine_bench_build.sh   compile engine_bench.cpp against the engine clone (after build_sdk.sh)
cd "$(dirname "$0")/.."; E=../runs/engine/physx; B=$E/bin/linux.x86_64/release
g++ -O2 -std=c++17 -DNDEBUG -DPX_PHYSX_STATIC_LIB -DPX_SUPPORT_OMNI_PVD=1 -I$E/include -x c++ scripts/engine_bench.cpp.txt -x none -o runs/eng/engine_bench -Wl,--start-group $B/libPhysX_static_64.a $B/libPhysXExtensions_static_64.a $B/libPhysXCooking_static_64.a $B/libPhysXCommon_static_64.a $B/libPhysXFoundation_static_64.a $B/libPhysXPvdSDK_static_64.a -Wl,--end-group -ldl -lpthread
