#!/bin/bash
# build_engine.sh OUT.so   build libPhysXGpu (release) from pjl/fixes/runs/engine as it stands
W=$(cd "$(dirname "$0")/../../../.." && pwd); R=$W/pjl/fixes/fasten_screws-F01/runs; D=$W/pjl/fixes/runs/engine/physx/compiler/linux-gcc-pjl-release
export CPATH=$R/gl/root/usr/include PM_PACKAGES_ROOT=$W/pjl/fixes/runs/packman
cd $D && cmake . > $R/engine_cmake.log 2>&1; make -s -j7 PhysXGpu && cp "$(find $W/pjl/fixes/runs/engine/physx/bin -path '*release*' -name libPhysXGpu_64.so | head -1)" $1 && echo BUILT $1
