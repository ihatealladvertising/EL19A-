#!/usr/bin/env bash
# JD60B Phase 2 (revised). Read-only on the input, on Phase 0 and on Phase 1.
# Run from the repository root:  bash out/jd60b_phase2_revised/run_all.sh
set -u
OUT="out/jd60b_phase2_revised"
mkdir -p "$OUT/raw/logs"

{
  echo "date: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "python: $(python --version 2>&1)"
  python -c "import capstone, platform; print('capstone:', capstone.__version__); print('platform:', platform.platform())"
  echo "cwd: $(pwd)"
} > "$OUT/raw/environment.txt" 2>&1

: > "$OUT/raw/timings.txt"
for s in p2_strings p2_ascending p2_reconstruct p2_payload_tail p2_arch p2_disasm \
         p2_crossfile p2_bb45d_overlap p2_summarize p2_addr_model p2_codemap \
         p2_absolute_refs p2_addr24 p2_image24; do
  start=$SECONDS
  python "$OUT/$s.py" > "$OUT/raw/logs/$s.log" 2>&1
  rc=$?
  printf "%s\texit=%d\tseconds=%d\n" "$s" "$rc" "$((SECONDS - start))" >> "$OUT/raw/timings.txt"
  echo "$s exit=$rc $((SECONDS - start))s"
done
