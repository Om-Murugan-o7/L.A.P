#!/bin/bash
set -e
cd "$(dirname "$0")"
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
for f in route display tamil gestures keyhelp devices laptop expanded simple sequence smart power context routines window_control clear retry followup dialog continuous mic_handoff; do
 echo "Testing $f"
 timeout 22 env/bin/python -c 'import tempfile,pathlib,assistant,sys,runpy,smart; t=tempfile.TemporaryDirectory(); assistant.runtime=pathlib.Path(t.name); smart.DB=assistant.runtime/"test.sqlite";runpy.run_path(sys.argv[1])' "test_$f.py" || { echo "FAILED $f"; exit 1; }
done
