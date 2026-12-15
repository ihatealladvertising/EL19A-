#!/usr/bin/env bash
# JD60B Phase 3 (memory-map identification). Read-only on the input, on Phase 0,
# on Phase 1 and on Phase 2.
# Run from the repository root:  bash out/jd60b_phase3_memmap/run_all.sh
set -u
OUT="out/jd60b_phase3_memmap"
mkdir -p "$OUT/raw/logs"

{
  echo "date: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "python: $(python --version 2>&1)"
  python -c "import capstone, platform; print('capstone:', capstone.__version__); print('platform:', platform.platform())"
  echo "cwd: $(pwd)"
  echo "head: $(git rev-parse HEAD 2>/dev/null)"
  sha256sum "E:/Nissan Consult/ReproProgramming/23701JD60B.bin" 2>/dev/null || echo "input hash: see p3_lib (hash checked in Python)"
} > "$OUT/raw/environment.txt" 2>&1

: > "$OUT/raw/timings.txt"
for s in p3_blocks p3_refs p3_branches p3_summarize; do
  start=$SECONDS
  python "$OUT/$s.py" > "$OUT/raw/logs/$s.log" 2>&1
  rc=$?
  printf "%s\texit=%d\tseconds=%d\n" "$s" "$rc" "$((SECONDS - start))" >> "$OUT/raw/timings.txt"
  echo "$s exit=$rc $((SECONDS - start))s"
done

# baseline check: Phase 2 manifest must still verify after the run
( cd "$OUT/../jd60b_phase2_revised" && sha256sum -c MANIFEST.sha256 > /dev/null 2>&1 && echo "phase2 manifest check: all OK" || echo "phase2 manifest check: FAILED" )
sha256sum "E:/Nissan Consult/ReproProgramming/23701JD60B.bin" 2>/dev/null || true

# manifest of the Phase 3 deliverables (excluding itself and caches)
(
  cd "$OUT" || exit 1
  find . -type f ! -name MANIFEST.sha256 ! -path './__pycache__/*' -print0 \
    | sort -z | xargs -0 sha256sum > MANIFEST.sha256
  echo "manifest entries: $(wc -l < MANIFEST.sha256)"
  sha256sum -c MANIFEST.sha256 > /dev/null 2>&1 && echo "manifest check: all OK" || echo "manifest check: FAILED"
)
