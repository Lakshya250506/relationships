# Agent-created issue attribution distribution (L1)

This docs-only sync extends the existing attribution snapshot and routes issue creation from AGENTS.md. It preserves all prior PR instructions and pins. Application, runtime, locks, UI, workflows and deployment settings are unchanged. The authoritative [L3 issue-model evidence](https://github.com/altsun/agent-ops/blob/2415ba5ff57e52eb5e72416fa6374fae5c8cb8e7/verification/issue-attribution/README.md) remains in Agent Ops #225; no live GitHub behavior is claimed here.

## Contract and rerun

Prior exact consumer base: f253f2bb3a4b5d772423ef035b5070703dbd2c8d. Canonical Agent Ops pin: 2415ba5ff57e52eb5e72416fa6374fae5c8cb8e7. Independent expected old Git blob lengths/hashes and issue-section SHA-256 from the V2 central evidence are fixed in check.py. The wrapper and AGENTS suffix pin the exact canonical rule and evidence; the central section is byte-identical, including the heading, excluding the final inter-section blank line (reconstructed when hashing the upstream receipt). This is a Git byte-integrity and routing proof, not a natural-language equivalence or runtime authority proof.

Run from the repository root:

    python -B verification/issue-attribution-sync/check.py --revision HEAD
    python -B -O verification/issue-attribution-sync/check.py --revision HEAD

Before committing, --index checks the exact staged Git blobs. The independent literal oracle enumerates every subset of five disjoint corruptions: unchanged is the sole valid state; every nonempty subset is invalid. The positive actual-source control verifies the staged/committed blobs against their pinned identities. Eight targeted input mutations exercise wrong pin, invented model, lost unrelated-label preservation, wrong target, truncated/repeated section, missing AGENTS routing, and unrelated guide edit; each must fail for its intended reason. These are input/source-byte mutants, not mutations of the verifier itself. SHA-256 collision resistance and Git object integrity are assumed.

FP/FN apply only to this bounded byte-integrity oracle. UI screenshot and runtime acceptance are not applicable: no runtime or UI code changes. Ordinary applicable CI remains a separate hosted gate. The earlier central PR's independently reviewed 5,120 worlds and 12 implementation mutants are distinct, linked evidence, not executed anew here. No real issue, label, credential or API write is part of the verification.

Actual isolated staged proof: Windows Python normal and optimized, WSL Python normal and optimized all exited 0 with identical JSON results per repository: 32 worlds (1 accepted), FP/FN 0/0, 8/8 targeted input mutants rejected. Staged diff check passed; four paths only. Full ordinary app CI is not run locally: this policy-only change uses the existing hosted checks without installing dependencies; posted CI result is a separate gate. Initial EOF blank-line diff-check failure was corrected by following the existing snapshot convention, with the omitted separator reconstructed only for canonical hash comparison.
