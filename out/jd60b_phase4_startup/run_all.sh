#!/usr/bin/env bash
# Phase 4: run all scripts, record logs and timings, verify baselines, write manifest.
set -u
OUT="out/jd60b_phase4_startup"
LOGS="$OUT/raw/logs"
mkdir -p "$LOGS"
python --version > "$OUT/raw/environment.txt" 2>&1
python -c "import capstone; print('capstone', capstone.__version__)" >> "$OUT/raw/environment.txt" 2>&1
git rev-parse HEAD >> "$OUT/raw/environment.txt" 2>&1
ROM=$(python -c "import sys; sys.path.insert(0, '$OUT'); import p4_lib as P; print(P.ROM_PATH)")
echo "input_path=$ROM" >> "$OUT/raw/environment.txt"
sha256sum "$ROM" >> "$OUT/raw/environment.txt" 2>&1
: > "$OUT/raw/timings.tsv"
printf "script\tstatus\tseconds\n" >> "$OUT/raw/timings.tsv"
fail=0
for s in p4_startup p4_chipselect p4_segments p4_package p4_validate p4_summarize; do
  t0=$(date +%s.%N)
  python "$OUT/$s.py" > "$LOGS/$s.log" 2>&1
  st=$?
  t1=$(date +%s.%N)
  dt=$(python -c "print('%.2f' % ($t1 - $t0))")
  printf "%s\t%s\t%s\n" "$s" "$st" "$dt" >> "$OUT/raw/timings.tsv"
  echo "$s exit=$st time=${dt}s"
  [ $st -ne 0 ] && fail=1
done
echo "--- baseline checks ---"
(cd out/jd60b_phase2_revised && sha256sum -c MANIFEST.sha256 > /tmp/p4_p2_check.log 2>&1)
p2=$?
tail -1 /tmp/p4_p2_check.log
(cd out/jd60b_phase3_memmap && sha256sum -c MANIFEST.sha256 > /tmp/p4_p3_check.log 2>&1)
p3=$?
tail -1 /tmp/p4_p3_check.log
echo "phase2 manifest exit=$p2 phase3 manifest exit=$p3" | tee -a "$OUT/raw/environment.txt"
[ $p2 -ne 0 ] && fail=1
[ $p3 -ne 0 ] && fail=1
if [ $fail -eq 0 ]; then
  (cd "$OUT" && find . -type f ! -name MANIFEST.sha256 ! -path './__pycache__/*' | LC_ALL=C sort | xargs sha256sum > MANIFEST.sha256)
  echo "manifest entries: $(wc -l < "$OUT/MANIFEST.sha256")"
  (cd "$OUT" && sha256sum -c MANIFEST.sha256 > /tmp/p4_manifest_check.log 2>&1)
  echo "phase4 manifest exit=$? ok=$(grep -c ': OK$' /tmp/p4_manifest_check.log)"
else
  echo "FAILED: no manifest written"
fi
exit $fail
