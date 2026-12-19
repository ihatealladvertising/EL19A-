# WO90344 Part B - Node.js Build Verification Results

## Environment
- Node.js: v26.15.1 (satisfies Vite requirement >=22.12.0)
- npm: 11.21.3
- Platform: Windows 10 Pro 19045
- Worktree: `C:\Users\Vivian\AppData\Local\Temp\kilo\wo90344-node-verify` at commit `68882b34340f3c78843c9c44712c07a7b035140e`

## npm ci Result
- Exit code: non-zero (FAILED)
- Error: `package.json` and `package-lock.json` are out of sync
- Missing from lock file: multiple platform-specific optional dependencies (@tailwindcss/oxide-*, @esbuild/*, lightningcss-*, @rolldown/binding-*, @emnapi/*, @typescript/typescript-*, fsevents, tslib, @tybys/wasm-util)
- Root cause: `package-lock.json` was generated on a different platform/configuration than the current Windows install

## npm install Result
- Exit code: 0 (SUCCESS)
- Packages: 129 added, 136 audited
- 1 high severity vulnerability (review needed)
- Warning: esbuild@0.28.2 postinstall script not covered by allowScripts (still installed)

## npm run lint Result (`tsc --noEmit`)
- Exit code: 0 (SUCCESS)
- No TypeScript errors reported

## npm run build Result (`vite build`)
- Exit code: 0 (SUCCESS)
- Vite v8.3.8
- Built in 10.97s
- Output:
  - dist/index.html (1.30 kB, gzip 0.59 kB)
  - dist/assets/index-CwcjkPZC.css (30.02 kB, gzip 6.41 kB)
  - dist/assets/index-DrrM0HJK.js (316.49 kB, gzip 88.47 kB)
- Warning: @tailwindcss/vite:generate:build transform took 96% of build time (10.6s of 11.0s) - performance note, not an error

## Summary
- npm ci: FAILED (lock file out of sync - expected on fresh checkout without matching lock file)
- npm install: SUCCESS
- npm run lint: SUCCESS
- npm run build: SUCCESS

The project builds and lints cleanly under Node.js 26.15.1. The `npm ci` failure is due to lock file/platform mismatch, not a code issue.


---

## Lockfile remediation follow-up — locally verified, not yet published

**Disposition:** `LOCAL_FIX_VERIFIED_NOT_PUBLISHED`

This follow-up supersedes the original root-cause attribution above. The original report attributed the `npm ci` failure to a platform/configuration difference. The subsequent controlled repair found that the lockfile omitted 86 optional platform-specific package entries required to keep the lockfile consistent with the manifest. The failure was not established as a Windows platform incompatibility.

### Repair

The local worker regenerated only `package-lock.json` using:

```powershell
npm install --package-lock-only --include=optional --ignore-scripts
```

Exit code: 0. `package.json` was unchanged.

### Baseline and dependency-file hashes

- Baseline HEAD: `6dd5b3dc7a8ac472bdd2e03d769fa7f4b6825d8b`
- `package.json` SHA-256 before/after: `770c5717bae3e334729cf22507e244369e4a375ad88b79939915f5693c5e68eb` (unchanged)
- `package-lock.json` SHA-256 before: `bfa7b3e602b827409df0e43b44bb5744bdfd83dafbaf593d95a7d0f750bb95cc`
- `package-lock.json` SHA-256 after: `1eedf6f041417cf9cc6ef1f7cb6418c9f6575832ace60a08e919c148d8cfde63`

### Verification reported by the local worker

Environment: Windows 10, Node.js v26.15.1, npm 11.21.3.

| Command | Result |
|---|---|
| `npm ci` before repair | Exit 1 — EUSAGE; 86 missing optional entries |
| `npm install --package-lock-only --include=optional --ignore-scripts` | Exit 0 |
| `npm ci` after repair, clean `node_modules` | Exit 0 — 129 packages added, 136 audited |
| `npm run lint` | Exit 0 |
| `npm run build` | Exit 0 — 2,135 modules transformed; 13.04 seconds |

These test results are reported from the isolated local worktree; they have not been independently rerun in this environment.

### Review and publication status

The worker reports a 1,750-line patch at:

`C:/Users/Vivian/AppData/Local/Temp/wo90344b_lockfile.patch`

Local branch: `scratch/wo90344b-npm-ci-fix`

Local commit: `d65e601f` (short SHA as supplied by worker).

At the time of this update, the branch and commit were not present on GitHub: branch search returned no matching remote branch, and GitHub could not resolve commit `d65e601f`. Repository `main` remained at `6dd5b3dc7a8ac472bdd2e03d769fa7f4b6825d8b`; its `package-lock.json` was therefore not yet changed by this repair.

Consequently, the lockfile diff has **not** yet been independently reviewed, pushed, or merged. Do not describe the repository fix as published until the branch or patch is made available remotely and the diff is reviewed.

### Separate warnings

- One high-severity npm audit finding remains for separate review.
- The esbuild@0.28.2 install-script `allowScripts` warning remains separate.
- Linux portability was not tested and is not required to establish the reported Windows clean-install fix.

### Next action

Publish the worker's exact branch or patch to the remote repository. Review the lockfile diff against the pinned baseline, confirming that only the intended optional-package lock metadata changed and that resolved versions/integrity values were not unintentionally altered. Then merge the reviewed change and update this record with the full published commit and merged `main` SHA.


---

## Publication and independent diff review — 2026-12-18 (supersedes prior local-only status)

The earlier note that the worker commit was not published was accurate at the time of that check, but is now superseded by the current remote history.

### Remote commit

- Repair commit: `d65e601f236061bb7bc7f9a97b7073454478534f`
- Message: `Repair npm ci lockfile by including optional platform dependencies`
- Parent: `6dd5b3dc7a8ac472bdd2e03d769fa7f4b6825d8b`
- The commit is present in the repository's `main` history (direct commit; no scratch branch or PR was found).
- Current remote `main` at review: `253767ee04b360e22c2bd5ca8825f31e8a076abd`
- Repair commit changed exactly one file: `package-lock.json`.

### Diff review

Compared the parent lockfile to the repair commit:

- Lockfile Git blob SHA before: `3b9456a241bff6b3aebfe7f82097978a24f9cbc0`
- Lockfile Git blob SHA after: `05e1d1c630471899c7ed963c60c66dfb0f9eeadb`
- 86 package entries added; zero removed.
- No changes detected in any pre-existing package entry's version, resolved URL, integrity, dependencies, optionalDependencies, peer metadata, OS/CPU constraints, engines, binaries or license fields.
- All 86 added entries have resolved URLs, SHA-512 integrity values and `optional: true`.
- 80 of the 86 added entries carry explicit OS and/or CPU constraints.
- The baseline lockfile had 81 unresolved optional-dependency references; the repaired lockfile has zero.
- Root lockfile metadata and root dependency declarations are unchanged.
- `package.json` is byte-identical before and after the repair (Git blob SHA `2e60ba0673f118d23d6e2d8eab6f9ceb76e0000d`).

The lockfile review supports the stated minimal repair: restoration of omitted optional package records, without changing existing resolved package versions or integrity values.

### Hash and test evidence

Worker-reported SHA-256:
- `package.json`: `770c5717bae3e334729cf22507e244369e4a375ad88b79939915f5693c5e68eb` (unchanged)
- `package-lock.json` before: `bfa7b3e602b827409df0e43b44bb5744bdfd83dafbaf593d95a7d0f750bb95cc`
- `package-lock.json` after: `1eedf6f041417cf9cc6ef1f7cb6418c9f6575832ace60a08e919c148d8cfde63`

The SHA-256 values above are recorded from the worker's report; this review independently verified the Git blob identities and structural lockfile diff, not a fresh local SHA-256 calculation.

Worker-reported Windows verification (Node.js v26.15.1, npm 11.21.3):
- Pre-repair `npm ci`: exit 1 (EUSAGE; 86 missing optional package entries reported).
- `npm install --package-lock-only --include=optional --ignore-scripts`: exit 0.
- Post-repair clean `npm ci`: exit 0; 129 packages added, 136 audited.
- `npm run lint`: exit 0.
- `npm run build`: exit 0; 2,135 modules transformed in 13.04 seconds.

These executions were performed by the worker; this review did not re-run the Windows commands.

### Verdict

**PATCH REVIEWED — REPAIR COMMIT PRESENT ON MAIN.** The repository now contains the lockfile-only repair. No further push is required for this change.

One high-severity audit finding and the esbuild@0.28.2 `allowScripts` warning remain separate. Linux portability remains untested and is not a blocker for the Windows clean-install repair.


### Scratch-branch publication confirmation — 2026-12-18 follow-up

A later remote check confirmed that the worker's scratch branch has now been published. This corrects the earlier observation in this addendum that no remote scratch branch was visible at the time of the prior query.

- Remote branch: `scratch/wo90344b-npm-ci-fix`
- Branch target: `d65e601f236061bb7bc7f9a97b7073454478534f`
- Repair commit: same full SHA as above.
- Current remote `main`: `efe7531a02ff419bf55ffd187c1a74a770978d91`
- Comparison of repair commit to current `main`: `main` is 2 commits ahead, 0 behind; the merge base is the repair commit itself. Thus the repair commit is already an ancestor of current `main`; no additional merge or push is required.
- Current `package-lock.json` blob SHA on `main`: `05e1d1c630471899c7ed963c60c66dfb0f9eeadb` (matches the reviewed repair blob `05e1d1c630471899c7ed963c60c66dfb0f9eeadb`).
- Current `package.json` blob SHA on `main`: `2e60ba0673f118d23d6e2d8eab6f9ceb76e0000d` (unchanged from the pre-repair blob `2e60ba0673f118d23d6e2d8eab6f9ceb76e0000d`).

The original patch review remains valid. The scratch branch now provides a convenient named reference to the same reviewed commit, while `main` already contains that commit in its history.
