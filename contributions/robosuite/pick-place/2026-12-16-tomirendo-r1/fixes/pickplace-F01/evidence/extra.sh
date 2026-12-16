set -eu
source pjl/fixes/pickplace-F01/evidence/env.sh
UV_CACHE_DIR=$PWD/$r/cache pjl/capped.sh uv pip install --python $py --target $r/ik --no-deps mink==0.0.5 qpsolvers==4.13.0 quadprog==0.1.14
for folder in $r/b-1-552 $r/f-1-552; do
  tree=$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["export"])' "$folder/run.json")
  PYTHONPATH=$PWD/$r/ik:$PWD/$r/style:$tree PYTEST_ADDOPTS="$tree/tests/test_controllers/test_composite_controllers.py -k None-GR1FixedLowerBody -q" pjl/capped.sh $py -m pytest || true
done
