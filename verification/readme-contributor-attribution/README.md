# L1 README contributor attribution

Reviewed default branch: `main`, exact base `2cc1a3768e8209fa464227fe9b16e9a8f97e7148`. Add only the missing contributor `@hdphuc201` for confirmed merged pull request(s). Preserve historical contributor rows, graph link if already present, and all other README text. No code, configuration, workflow, dependency/version, or publication changes.

## Independent source record

On 29 December 2026, authenticated read-only GitHub CLI returned public PR author login, state MERGED, full PR head/merge SHA and exact base ref `main` using:

```sh
gh pr view <number> --repo altsun/relationships --json number,state,headRefOid,mergeCommit,baseRefName,author
```

| GitHub login | PR | Full HEAD | Merge commit | State |
| --- | --- | --- | --- | --- |
| @Yheo-Nr1 | [#126](https://github.com/altsun/relationships/pull/126) | `e62e1024426df168fa2baf108bb855d24c2fd109` | `7923aa0b056a52a3699e8e79c62d65dc3c3d8a48` | MERGED |
| @trydavidqix | [#131](https://github.com/altsun/relationships/pull/131) | `54a3fea30ebe9d885ca4d72b57137733dec66113` | `9c5a7b41eec958fb62a3b580f759ab69633b814a` | MERGED |
| @hdphuc201 | [#139](https://github.com/altsun/relationships/pull/139) | `88b19e9b363ba2ca15d2bb51fc40b14be068c29b` | `0670836526a5503bbcd5500cf4b039cbc25c20d5` | MERGED |

All recorded merge commits are ancestors of the exact reviewed base (local Git ancestry, not inferred from commit authors or contribution graphs). The literal attribution table derives from this independently retrieved PR metadata; the checker does not derive expected accounts/PR numbers from the README. The offline receipt verifies exact URLs and merge ancestry, not live future author/state changes.

## Reproducible bounded checks

```sh
python verification/readme-contributor-attribution/check.py
python -O verification/readme-contributor-attribution/check.py
```

Positive controls accept the exact added row(s); negative controls reject missing/duplicate additions, wrong account/PR URLs and changed historical text, including a wrong literal row passed to the checker to exercise independent account/repository validation. All prior text is preserved by exact base comparison (working tree CRLF normalized to LF for Windows checkout). Existing link-only README redirects, when present, remain unchanged. The exact source pin for shared verification as of review was Agent Ops `3ed815ae3d55aa405935b203e47987bc19ad6eda`, blob `046dd48a645793299cc22b12fe3aa70aaf0835be`, matching local pin. L1 docs-only; no runtime behavior changed. No production/CD, live external link fetch, paid or scanner action. The oracle relies on the frozen GitHub PR response and repository history, not comprehensive contributor enumeration or proof of future availability.

Native Windows Python normal and optimized (-O) exit 0: 1 positive, 7 reason-specific negative controls, three exact merged-record ancestries, 0 unchanged README redirect(s). No unexpected acceptance or rejection in the bounded controls; no network from the verifier. No runtime/CI/CD actions performed.
