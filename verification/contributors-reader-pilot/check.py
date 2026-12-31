"""Local fixed caller proof: no real token, checkout action or provider."""
import contextlib
import importlib.util
import io
import hashlib
import itertools
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import yaml

ROOT=Path(__file__).resolve().parents[2]
CALLER=ROOT/".github/workflows/contributors-reader-pilot.yml"
CENTRAL="5d3b510f425984ea3b2a0ddb8da2cec1b59a1c93"
REL_BASE="bc4240dfe76ca7b3c1c6204f54e36738346ae8a4"
REPO="altsun/relationships"
FLAG="RELATIONSHIPS_CONTRIBUTOR_READER_PILOT_SHA"
SHA="a"*40
OTHER="b"*40
TOKEN="synthetic-only-no-provider"
HASHES={
"scripts/check-relationships-contributors-open-prs.py":"05d5bb4dc8b53c28615302bb9f4355c802197988fab33f8789876b5abf85cbfd",
"scripts/plan-contributors-readme.py":"c88308b54abb3e7c5215f3b8d43e2e8f9f907c949e801799fd837907b2dea9e2",
"scripts/read-contributors-transport.py":"798d418693b7d563a73c0ae6f9adabb7f7e0f41a8e5a736d26f6ae09c14ac813",
"scripts/read-relationships-contributors-transport.py":"8e69fe57d8747d8d49536d0fde9eec2b57e0de12000133e0e2366cde7dccee14",
"scripts/run-relationships-contributors-reader-pilot.py":"fc800bc03a66b620364b2d490b5d02012cffcc96aa97475ea6469d7476d23374",
"scripts/preview-contributors-reader-p2.py":"021160d908d3c92635bbd3c2cd0c716f319c4c59654c4989777ae51dd0ced3bd",
".github/workflows/contributors-readme.yml":"a36d264a58cfb8f33610bed376a641c63ffcecb1789e3692036e12f7f6b16799",
}
EXPECTED={
"github.repository":REPO,"github.repository_id":"1234370048","github.repository_owner_id":"23631165",
"github.repository_owner":"altsun","github.event_name":"workflow_dispatch","github.actor":"altsun",
"github.actor_id":"23631165","github.triggering_actor":"altsun","github.ref":"refs/heads/main",
"github.ref_type":"branch","github.workflow_ref":REPO+"/.github/workflows/contributors-reader-pilot.yml@refs/heads/main",
"github.workflow_sha":SHA,"vars."+FLAG:SHA,"github.run_attempt":"1","inputs.confirm":"approved-one-read-only-observation",
"github.sha":SHA,
}
BAD={
"github.repository":"altsun/dependency-updater","github.repository_id":"1385635242","github.repository_owner_id":"1",
"github.repository_owner":"other","github.event_name":"push","github.actor":"other","github.actor_id":"1",
"github.triggering_actor":"other","github.ref":"refs/heads/fork-main","github.ref_type":"tag",
"github.workflow_ref":"other","github.workflow_sha":OTHER,"vars."+FLAG:"","github.run_attempt":"2","inputs.confirm":"no",
}
ENV={
"GITHUB_ACTIONS":"true","RUNNER_ENVIRONMENT":"github-hosted","GITHUB_EVENT_NAME":"workflow_dispatch",
"GITHUB_REPOSITORY":REPO,"GITHUB_REPOSITORY_ID":"1234370048","GITHUB_REPOSITORY_OWNER":"altsun",
"GITHUB_REPOSITORY_OWNER_ID":"23631165","GITHUB_ACTOR":"altsun","GITHUB_ACTOR_ID":"23631165",
"GITHUB_TRIGGERING_ACTOR":"altsun","GITHUB_REF":"refs/heads/main","GITHUB_REF_TYPE":"branch",
"GITHUB_WORKFLOW_REF":EXPECTED["github.workflow_ref"],"GITHUB_RUN_ATTEMPT":"1","GITHUB_SERVER_URL":"https://github.com",
"GITHUB_API_URL":"https://api.github.com","GITHUB_SHA":SHA,"GITHUB_WORKFLOW_SHA":SHA,"GITHUB_RUN_ID":"123",
"PILOT_CONFIRM":EXPECTED["inputs.confirm"],"PILOT_APPROVED_SHA":SHA,"PILOT_READ_TOKEN":TOKEN,
}
PIN_LINE="/usr/bin/python3 -I -B pilot-source/scripts/run-relationships-contributors-reader-pilot.py --manual"
# The only substituted command in an actual shell witness. It never imports
# the runtime, opens a socket or prints the synthetic private-token fixture.
SENTINEL=("/usr/bin/bash -ec " + chr(39)
          + 'test -z "${PILOT_READ_TOKEN+x}${PILOT_APPROVED_SHA+x}"; '
          + 'test "$PILOT_CENTRAL_SHA" = ' + CENTRAL + "; "
          + 'v=$(cat); test "$v" = ' + TOKEN + '; printf "MOCK_HANDOFF\\n"'
          + chr(39))
GIT_STUB="""git() {
  test "$1" = -C && test "$2" = pilot-source || return 91
  case "$3:$4" in
    rev-parse:HEAD) printf '%s\\n' "$MOCK_HEAD";;
    status:--porcelain) printf '%s' "$MOCK_STATUS";;
    *) return 92;;
  esac
}
"""


def need(ok,reason):
    if not ok:raise RuntimeError(reason)


def sha(raw):return hashlib.sha256(raw).hexdigest()


def git(path,*args):
    return subprocess.check_output(["git","-C",str(path),*args],stderr=subprocess.PIPE).decode().strip()


def clauses(expr):
    out=[]
    for part in expr.split("&&"):
        m=re.fullmatch(r"\s*([a-zA-Z0-9_.]+)\s*==\s*(?:'([^']*)'|([0-9]+)|([a-zA-Z0-9_.]+))\s*",part)
        need(m is not None,"unsupported guard")
        key,quoted,num,ref=m.groups()
        out.append((key,quoted if quoted is not None else num if num is not None else ref,ref is not None))
    return out


def evaluate(parsed,facts):
    # A bounded abstract evaluator of the exact equality/conjunction grammar.
    # GitHub equality is loosely typed/case-insensitive; the synthetic domain
    # uses canonical string identities, with runtime exact checks separately.
    return all(facts.get(k,"").casefold()==(facts.get(v,"") if ref else v).casefold() for k,v,ref in parsed)


class StrictLoader(yaml.BaseLoader):
    pass


def unique_mapping(loader,node):
    out={}
    for key,value in node.value:
        key=loader.construct_object(key)
        need(type(key) is str and key not in out,"duplicate YAML key")
        out[key]=loader.construct_object(value)
    return out


StrictLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,unique_mapping)


def structure(raw):
    doc=yaml.load(raw,Loader=StrictLoader)
    need(set(doc)=={"name","on","permissions","concurrency","jobs"} and doc["name"]=="contributors-reader-pilot","workflow shape")
    need(doc["on"]=={"workflow_dispatch":{"inputs":{"confirm":{
        "description":"Owner-approved one read-only observation; no writer.","required":"true","type":"string"}}}},"manual only")
    need(doc["permissions"]=={"contents":"read","pull-requests":"read"},"read only")
    need(doc["concurrency"]=={"group":"contributors-reader-pilot-single-repo","cancel-in-progress":"false"},"bounded concurrency")
    need(set(doc["jobs"])=={"observe"},"single job")
    job=doc["jobs"]["observe"]
    need(set(job)=={"if","runs-on","timeout-minutes","steps"} and job["runs-on"]=="ubuntu-latest"
         and job["timeout-minutes"]=="3","fixed runtime")
    parsed=clauses(job["if"])
    expected=[(k,("github.sha" if k in ("github.workflow_sha","vars."+FLAG) else v),
               k in ("github.workflow_sha","vars."+FLAG)) for k,v in EXPECTED.items() if k!="github.sha"]
    need(len(parsed)==len(expected) and set(parsed)==set(expected),"exact guard clauses")
    steps=job["steps"]
    need(len(steps)==3 and set(steps[0])=={"name","uses","with"} and steps[0]["uses"]=="actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1"
         and steps[0]["with"]=={"repository":"altsun/agent-ops","ref":CENTRAL,"path":"pilot-source",
                              "persist-credentials":"false","fetch-depth":"1"},"immutable checkout")
    flag="${{ vars."+FLAG+" }}"
    need(set(steps[1])==set(steps[2])=={"name","shell","env","run"}
         and steps[1]["shell"]==steps[2]["shell"]=="bash"
         and steps[1]["env"]=={"PILOT_APPROVED_SHA":flag}
         and steps[2]["env"]=={"PILOT_APPROVED_SHA":flag,"PILOT_READ_TOKEN":"${{ github.token }}",
                               "PILOT_CONFIRM":"${{ inputs.confirm }}"},"token/flag scope")
    for step in steps[1:]:
        shell=step["run"]
        marker="(cd pilot-source; sha256sum --check --status <<'PILOT_SOURCE_SHA256'\n"
        need(shell.count(marker)==1,"source manifest check")
        manifest=shell.split(marker,1)[1].split("\nPILOT_SOURCE_SHA256\n)",1)[0]
        entries=manifest.splitlines()
        expected_entries=[v+"  "+k for k,v in HASHES.items()]
        need(entries==expected_entries,"exact source hash allowlist")
        for line in ('test -z "${RUNNER_DEBUG:-}${ACTIONS_STEP_DEBUG:-}${ACTIONS_RUNNER_DEBUG:-}"',
                     'test "$(git -C pilot-source rev-parse HEAD)" = "'+CENTRAL+'"',
                     'test "$(git -C pilot-source status --porcelain)" = ""',
                     'test -n "${PILOT_APPROVED_SHA:-}"','[[ "$GITHUB_SHA" =~ ^[0-9a-f]{40}$ ]]','test "$PILOT_APPROVED_SHA" = "$GITHUB_SHA"',
                     'test "$GITHUB_WORKFLOW_SHA" = "$GITHUB_SHA"'):
            need(shell.count(line)==1,"required shell gate")
    handoff=steps[2]["run"]
    need(steps[1]["run"].count("PILOT_READ_TOKEN")==0
         and handoff.count('printf \'%s\' "$PILOT_READ_TOKEN" | env -i')==1
         and handoff.count(PIN_LINE)==1 and handoff.index("sha256sum")<handoff.index("PILOT_READ_TOKEN")
         and handoff.index("set +x")<handoff.index("PILOT_READ_TOKEN"),"fixed handoff")
    env_block=handoff.split(" | env -i \\",1)[1].split(PIN_LINE,1)[0]
    names=re.findall(r'\b([A-Z][A-Z0-9_]+)=',env_block)
    need(set(names)==set(ENV)-{"PILOT_APPROVED_SHA","PILOT_READ_TOKEN"}|{"PILOT_CENTRAL_SHA"}
         and len(names)==len(set(names)),"explicit child environment")
    need(raw.count(b"\r")==0 and raw.count(CENTRAL.encode())==4,"literal central pin occurrences")
    return parsed,steps


def central_source(central):
    need(git(central,"rev-parse","HEAD")==CENTRAL and git(central,"rev-parse","HEAD^{tree}")=="6b1af7c7c5f0807731a2ebca897b9de30490669f","exact central source")
    need(git(central,"status","--porcelain")=="","central clean")
    for path,want in HASHES.items():
        need(sha((central/path).read_bytes())==want,"central digest")


def shell_controls(bash,steps,central):
    env={k:v for k,v in os.environ.items() if k in ("PATH","SystemRoot","WINDIR","ComSpec","PATHEXT","TEMP","TMP")}
    env.update(ENV,MOCK_HEAD=CENTRAL,MOCK_STATUS="")
    env["LC_ALL"]="C"
    checks=0
    with tempfile.TemporaryDirectory(prefix="relationships-caller-") as path:
        root=Path(path)
        for file in HASHES:
            p=root/"pilot-source"/file;p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes((central/file).read_bytes())
        def run(shell,changes=None,expect=True):
            actual=GIT_STUB+shell
            # Positive or negative sentinel only; no runtime or real provider.
            if PIN_LINE in actual:
                need(actual.count(PIN_LINE)==1,"sentinel anchor")
                actual=actual.replace(PIN_LINE,SENTINEL)
            settings=dict(env)
            if changes:settings.update(changes)
            proc=subprocess.run([bash,"--noprofile","--norc","-c",actual],cwd=root,env=settings,
                                capture_output=True,timeout=15,check=False)
            need(TOKEN.encode() not in proc.stdout+proc.stderr,"token leak")
            if expect:
                need(proc.returncode==0 and proc.stdout==(b"MOCK_HANDOFF\n" if PIN_LINE in shell else b""),"known valid shell")
            else:
                need(proc.returncode!=0 and b"MOCK_HANDOFF" not in proc.stdout,"wrong shell denial")
            return proc
        for step in steps[1:]:
            shell=step["run"];run(shell);checks+=1
            for change in ({"PILOT_APPROVED_SHA":""},{"PILOT_APPROVED_SHA":OTHER},{"PILOT_APPROVED_SHA":SHA.upper()},
                           {"PILOT_APPROVED_SHA":"true","GITHUB_SHA":"true","GITHUB_WORKFLOW_SHA":"true"},
                           {"GITHUB_SHA":OTHER},{"GITHUB_WORKFLOW_SHA":OTHER},{"MOCK_HEAD":OTHER},
                           {"MOCK_STATUS":" M synthetic"},{"RUNNER_DEBUG":"1"},{"ACTIONS_STEP_DEBUG":"1"},
                           {"ACTIONS_RUNNER_DEBUG":"1"}):
                run(shell,change,expect=False);checks+=1
            for file in HASHES:
                p=root/"pilot-source"/file;raw=p.read_bytes()
                p.write_bytes(raw+b"\n")
                try:run(shell,expect=False);checks+=1
                finally:p.write_bytes(raw)
            # Actual source-check omission mutant: clean reported Git identity
            # but corrupted bytes must reach the inert handoff if guard is removed.
            begin=shell.index("(cd pilot-source; sha256sum")
            end=shell.index("\nPILOT_SOURCE_SHA256\n)",begin)+len("\nPILOT_SOURCE_SHA256\n)")
            mutant=shell[:begin]+":"+shell[end:]
            p=root/"pilot-source"/next(iter(HASHES));raw=p.read_bytes();p.write_bytes(raw+b"\n")
            try:run(mutant);checks+=1
            finally:p.write_bytes(raw)
    return checks


PROOF_HASHES={
"verification/contributors-relationships-reader-combined/check.py":"f66904ac6127fd7f709ed84d16013080849cf054b3985f9a8b9f440b036c8b8f",
"verification/contributors-relationships-reader-combined/ci-fixture.py":"6fb7a775bfe769ca487e7c5f6a67835a35d085f73574b5627138ef33c020860e",
"verification/contributors-relationships-reader/check.py":"2297d0e7bff657baa475d2819d4b85cf804bc59c06af352d89a3f940aeb05561",
"verification/contributors-intent-bridge/bridge.py":"5dec5eb6287fff7a8906fe6feee423560254ca1a08d914449e7d6bfdd5b308fd",
"verification/contributors-relationships-reader/manual-workflow.yml.example":"8ec74739216e191993daea9e7d3a460c8fe1f1076666e1fa743306f8aecb3e82",
"verification/contributors-relationships-reader/run-relationships-contributors-reader-pilot.py.example":"c31ab360eb969578bfe49bbe6c700e2104df9dd92ba463f560f203c8b47d502f",
"scripts/run-contributors-reader-pilot.py":"abf62dc49f95231886f89e781d5b1008c14408be356d5a4631be8ca572b7568a",
"verification/contributors-reader-pilot/manual-workflow.yml.example":"785e2a66f49ff03614abfeab18a2642862be27efff9b7fb5d4bca249cb7033d2",
}


def actual_mock_runtime(central):
    # Exact reviewed central proof, not real caller/workflow. Set only the
    # synthetic observed central commit to the exact new caller pin; actual
    # parent receipt validation requires same binding in its mock worker.
    for path,want in PROOF_HASHES.items():
        need(sha((central/path).read_bytes())==want,"central synthetic proof pin")
    path=central/"verification/contributors-relationships-reader-combined/check.py"
    spec=importlib.util.spec_from_file_location("pinned_combined_fixture",path)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    mod.ENV["PILOT_CENTRAL_SHA"]=CENTRAL
    with contextlib.redirect_stdout(io.StringIO()) as out:mod.main(Path("--ci"))
    result=json.loads(out.getvalue())
    want={"FN":0,"FP":0,"actual_mock_parent_child_NO_CHANGE":2,"actual_mock_parent_child_PROPOSAL_ONLY":10,
          "actual_mock_parent_child_scope_HOLD":16,"actual_provider_calls":0,"admitted":1,"candidate_intent_match":1,
          "candidate_intent_negatives":10,"candidate_source_digest":"803a57386e7767de5de25677b3c4f03a29545e0658716fecce9b2bfda2c12c60",
          "direct_cli_negatives":3,"extra_context_negatives":6,"historical_intent_pin_HOLD":1,"historical_scope_HOLD":1,
          "hypothetical_pr_150_only":False,"mutants_killed":3,"portable_fictional_ci":True,"pre_token_context_denials":255,
          "route_negatives":19,"survivors":0,"token_negatives":4,"worlds":256,"writer_authority":False}
    need(result==want,"independent exact central runtime result")
    return result


def capacity_runtime(central):
    path=central/"verification/contributors-relationships-closed-width/check.py"
    need(sha(path.read_bytes())=="2bf827e4fb49f77eb5eda06d33bc90cda1b72aafc2dc4922e4d4110bb295bbef","capacity proof pin")
    opts=["-O"] if sys.flags.optimize else []
    proc=subprocess.run([sys.executable,"-I","-B",*opts,str(path)],cwd=central,
                        capture_output=True,timeout=30,check=False)
    need(proc.returncode==0 and not proc.stderr,"capacity proof exit")
    result=json.loads(proc.stdout)
    need(result.pop("elapsed_seconds")>=0,"capacity elapsed")
    want={"worlds":9,"admitted":6,"FP":0,"FN":0,"positive_controls":3,"negative_controls":15,
          "prior_100_cap_refusal":1,"route_positives":9,"route_negatives":31,"mutants_killed":4,"survivors":0,
          "closed_bytes_two_passes":6387072,"synthetic_bytes":{"no-change":{"bytes":6708218,"headroom":1680390,"reads":19},
          "stale-base":{"bytes":7539159,"headroom":849449,"reads":32}},"actual_provider_calls":0,"writer_authority":False,
          "source_sha256":"8e69fe57d8747d8d49536d0fde9eec2b57e0de12000133e0e2366cde7dccee14"}
    need(result==want,"independent exact capacity result")
    return result


def main(central,bash):
    raw=CALLER.read_bytes()
    parsed,steps=structure(raw)
    central_source(central)
    readme=(ROOT/"README.md").read_bytes()
    if b"\r" in readme:
        need(b"\r" not in readme.replace(b"\r\n",b"") and b"\n" not in readme.replace(b"\r\n",b""),"README checkout line endings")
        readme=readme.replace(b"\r\n",b"\n")
    need(sha(readme)=="fd55ed9f97ddcccec537e17f08c5b3c06cc162ab5421a12c967cdacc23628fb1","README exact preserved")
    worlds=admitted=fp=fn=0
    keys=tuple(BAD)
    for bits in itertools.product((False,True),repeat=len(keys)):
        facts=dict(EXPECTED)
        for bit,key in zip(bits,keys):
            if bit:facts[key]=BAD[key]
        want=not any(bits)
        got=evaluate(parsed,facts)
        worlds+=1;admitted+=got;fp+=got and not want;fn+=want and not got
    need((worlds,admitted,fp,fn)==(32768,1,0,0),"independent admission oracle")
    # Omission mutant each exact guard is witnessed with its own independent
    # literal contradictory fact.
    for key in keys:
        facts=dict(EXPECTED);facts[key]=BAD[key]
        mutant=[item for item in parsed if item[0]!=key]
        need(not evaluate(parsed,facts) and evaluate(mutant,facts),"nonvacuous guard omission")
    extra=0
    for flag in ("",OTHER,"true","0"):
        need(not evaluate(parsed,{**EXPECTED,"vars."+FLAG:flag}),"default off/moved SHA");extra+=1
    need(not evaluate(parsed,{**EXPECTED,"github.sha":OTHER,"github.workflow_sha":OTHER}),"stale grant");extra+=1
    for old,new in ((b"workflow_dispatch:",b"schedule:"),(b"contents: read",b"contents: write"),
                    (b"cancel-in-progress: false",b"cancel-in-progress: true"),
                    (b"persist-credentials: false",b"persist-credentials: true"),
                    (CENTRAL.encode(),OTHER.encode()),(b"sha256sum --check --status",b"true"),(b"permissions:\n",b"permissions:\n  contents: write\n")):
        mutant=raw.replace(old,new,1)
        try:structure(mutant)
        except RuntimeError:extra+=1
        else:raise RuntimeError("structural mutation survived")
    shell=shell_controls(bash,steps,central)
    runtime=actual_mock_runtime(central)
    capacity=capacity_runtime(central)
    print(json.dumps({"capacity":capacity,"runtime":runtime,"worlds":worlds,"admitted":admitted,"FP":fp,"FN":fn,"guard_omissions":len(keys),
                      "extra_controls":extra,"shell_controls":shell,"actual_provider_calls":0,
                      "writer_authority":False,"caller_sha256":sha(raw)},sort_keys=True))


if __name__=="__main__":
    if len(sys.argv)!=3:raise SystemExit("usage: check.py EXACT_CENTRAL_CHECKOUT BASH")
    main(Path(sys.argv[1]).resolve(),sys.argv[2])
