#!/bin/bash
# build_sdk.sh   the CPU part of the PhysX SDK next to the GPU library, same clone and settings
export CPATH=<workspace>/pjl/fixes/fasten_screws-F01/runs/gl/root/usr/include PM_PACKAGES_ROOT=<workspace>/pjl/fixes/runs/packman
cd <workspace>/pjl/fixes/runs/engine/physx/compiler/linux-gcc-pjl-release && cmake -DPX_GENERATE_GPU_PROJECTS_ONLY=False . && make help | grep -i physx | head -40 && make -s -j6 PhysX PhysXCommon PhysXFoundation PhysXCooking PhysXExtensions PhysXGpu && echo SDKDONE
