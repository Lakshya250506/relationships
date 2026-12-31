"""Bounded offline Git blob distribution integrity. No provider action."""
import argparse
import hashlib
import itertools
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
POLICY = ".agents/rules/shared/pr-attribution.md"
GUIDE = "AGENTS.md"
BASE = 'f253f2bb3a4b5d772423ef035b5070703dbd2c8d'
OLD_POLICY_SIZE = 4918
OLD_POLICY_SHA = "7f468576409530cfed37c5d07aea8b650c3c647cc3bcb93381e4db61fe7586a4"
OLD_GUIDE_SIZE = 7498
OLD_GUIDE_SHA = 'e911f806490d93752d2af5a581804149edbe175ce9c003e88bfedd9474565981'
CENTRAL = "2415ba5ff57e52eb5e72416fa6374fae5c8cb8e7"
SECTION_SIZE = 3119
# Independently recorded central V2 evidence, exact body between headings.
SECTION_SHA = "fa96b3fc55b1f34aef33ba983e737814de30dfc1c1241634a23a4ff473f80418"
HEADER = b"## Agent-created issue attribution\n"
WRAPPER = b'\nCanonical issue source: [Agent Ops Git rule, issue attribution section](https://github.com/altsun/agent-ops/blob/2415ba5ff57e52eb5e72416fa6374fae5c8cb8e7/catalog/rules/core/git.md#agent-created-issue-attribution).\n\nThe following issue section is copied byte-for-byte from that revision; its final\nrelative checker link refers to the Agent Ops tree. Use the [pinned offline issue\nattribution checks](https://github.com/altsun/agent-ops/blob/2415ba5ff57e52eb5e72416fa6374fae5c8cb8e7/verification/issue-attribution/README.md) in the upstream repository.\n\n'
GUIDE_SUFFIX = b'\n## Shared agent-created issue attribution\n\nRead and follow [the shared issue attribution rule](.agents/rules/shared/pr-attribution.md#agent-created-issue-attribution) when creating an issue, including the preceding PR attribution section in that file. It uses the same GitHub attribution labels as for PRs, preserves existing task labels, and requires exact issue readback. Missing or uncertain attribution is HOLD, not success.\n\nSource: [Agent Ops canonical issue attribution section](https://github.com/altsun/agent-ops/blob/2415ba5ff57e52eb5e72416fa6374fae5c8cb8e7/catalog/rules/core/git.md#agent-created-issue-attribution).\n'

def sha(value):
    return hashlib.sha256(value).hexdigest()

def git_blob(spec, path):
    return subprocess.check_output(["git", "-C", str(ROOT), "show", spec + ":" + path])

def need(ok, description):
    if not ok:
        raise RuntimeError(description)

def inspect(policy, guide):
    if sha(policy[:OLD_POLICY_SIZE]) != OLD_POLICY_SHA:
        return "old-policy-changed"
    if sha(guide[:OLD_GUIDE_SIZE]) != OLD_GUIDE_SHA:
        return "old-guide-changed"
    tail = policy[OLD_POLICY_SIZE:]
    prefix = WRAPPER + HEADER
    if not tail.startswith(prefix):
        return "issue-pin-or-heading"
    body = tail[len(prefix):]
    if len(body) != SECTION_SIZE or sha(body + b'\n') != SECTION_SHA:
        return "issue-section-changed"
    if guide[OLD_GUIDE_SIZE:] != GUIDE_SUFFIX:
        return "guide-route-or-pin"
    return "PASS"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--index", action="store_true")
    parser.add_argument("--revision", default="HEAD")
    opts = parser.parse_args()
    spec = "" if opts.index else opts.revision
    p, g = git_blob(spec, POLICY), git_blob(spec, GUIDE)
    need(inspect(p, g) == "PASS", "actual distribution identity failed")
    # Independent known-answer oracle: each disjoint corruption changes a
    # required region, so every nonempty subset is invalid.
    controls = ((0, 0), (1, 0), (0, OLD_POLICY_SIZE + 1),
                (0, OLD_POLICY_SIZE + len(WRAPPER + HEADER) + 1),
                (1, OLD_GUIDE_SIZE + 1))
    worlds = fp = fn = accepted = 0
    for flags in itertools.product((False, True), repeat=len(controls)):
        changed = [bytearray(p), bytearray(g)]
        for flag, (file_id, offset) in zip(flags, controls):
            if flag:
                changed[file_id][offset] ^= 1
        want = not any(flags)
        actual = inspect(bytes(changed[0]), bytes(changed[1])) == "PASS"
        fp += int(actual and not want)
        fn += int(want and not actual)
        worlds += 1
        accepted += int(actual)
        need(actual == want, "literal disjoint-region oracle")
    start = OLD_POLICY_SIZE + len(WRAPPER + HEADER)
    section = p[start:]
    cases = (
      (p[:OLD_POLICY_SIZE] + p[OLD_POLICY_SIZE:].replace(CENTRAL.encode(), b"0"*40, 1), g, "issue-pin-or-heading"),
      (p[:start] + section.replace(b"model:unknown", b"model:invented", 1), g, "issue-section-changed"),
      (p[:start] + section.replace(b"every unrelated label", b"some unrelated label", 1), g, "issue-section-changed"),
      (p[:start] + section.replace(b"exact issue", b"exact PR", 1), g, "issue-section-changed"),
      (p[:-1], g, "issue-section-changed"),
      (p + HEADER + section, g, "issue-section-changed"),
      (p, g[:OLD_GUIDE_SIZE], "guide-route-or-pin"),
      (p, g + b"\nUnexpected extra rule.\n", "guide-route-or-pin"),
    )
    for badp, badg, want in cases:
        need((badp, badg) != (p, g), "mutation did not change input")
        need(inspect(badp, badg) == want, "wrong negative-control reason")
    need((worlds, accepted, fp, fn) == (32, 1, 0, 0), "non-vacuity")
    print(json.dumps({"base": BASE, "central": CENTRAL, "policy_sha256": sha(p),
        "guide_sha256": sha(g), "worlds": worlds, "accepted": accepted,
        "FP": fp, "FN": fn, "targeted_input_mutants": len(cases),
        "surviving_input_mutants": 0, "live_issue_writes": 0}, sort_keys=True))

if __name__ == "__main__":
    main()
