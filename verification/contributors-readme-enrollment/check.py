"""L3 exact public historical enrollment; actual pinned planner, synthetic reads."""
import base64
import copy
import hashlib
import importlib.util
import json
from itertools import product
from pathlib import Path
import subprocess
import sys
from urllib.parse import urlencode

ROOT=Path(__file__).resolve().parents[2]
BASE="026160cbd23f465c934344e2358f5afc04f6cb3f"
CENTRAL="445ba5f6391b2b68cd7139c2cbb2a332efea9c02"
REPO="altsun/relationships"
RID=1234370048
HIST=((83865270,"hdphuc201",139),(193255351,"trydavidqix",131),(193415854,"Yheo-Nr1",126))
NEW_ID=9000000008
START=b"<!-- agent-ops:contributors:start -->"
END=b"<!-- agent-ops:contributors:end -->"
ACK=b"<!-- agent-ops:contributors:acknowledged-ids=83865270,193255351,193415854 -->"
APPEND=b"\n"+ACK+b"\n"+START+b"\n"+END+b"\n"
NEW_LINE=b"- [@FixtureNew](https://github.com/FixtureNew) ([#999](https://github.com/altsun/relationships/pull/999)) <!-- contributor-id:9000000008 -->"
MANUAL=(
    "- [@Yheo-Nr1](https://github.com/Yheo-Nr1) — accessible selected category filter state ([#126](https://github.com/altsun/relationships/pull/126)).",
    "- [@trydavidqix](https://github.com/trydavidqix) — screen-reader current-section navigation ([#131](https://github.com/altsun/relationships/pull/131)).",
    "- [@hdphuc201](https://github.com/hdphuc201) — persistent Vietnamese accessible name for contact search ([#139](https://github.com/altsun/relationships/pull/139)).")
SOURCE_BLOBS={"scripts/plan-contributors-readme.py":"31dcc9bdd2a4127e7c9d271187b67e00fc88ef28",
              "scripts/read-contributors-transport.py":"6b04d103fddfc9755c1633ae9e4b6ba8eb032d72",
              "scripts/preview-contributors-reader-p2.py":"56c0293c7968a3ebfb4bae2864b3f8ed00571015",
              ".github/workflows/contributors-readme.yml":"86653ca430f0d792d247169bb8cb61863900aadd"}


def need(ok,msg):
    if not ok:raise RuntimeError(msg)


def blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()


def git(root,*args):
    return subprocess.check_output(["git","-C",str(root),*args])


def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    obj=importlib.util.module_from_spec(spec);spec.loader.exec_module(obj);return obj


def row(n,uid,login,typ="User",merged=True):
    return {"id":8000000000+n,"number":n,"state":"closed",
            "base":{"ref":"main","repo":{"id":RID}},
            "merged_at":"2026-12-28T05:37:29Z" if merged else None,
            "user":{"id":uid,"login":login,"type":typ}}


def fixture(raw,*,history=(True,True,True),new=False,duplicate=False,drift=False,competing=False,branch=False):
    # Fictional transcript; only three verified public historical identities
    # and earliest merged PR numbers are real. No actual endpoint is called.
    sha="a"*40;tree="b"*40;root="/repos/"+REPO
    meta={"full_name":REPO,"id":RID,"owner":{"id":23631165},"private":False,
          "archived":False,"disabled":False,"fork":False,"default_branch":"main"}
    ref={"ref":"refs/heads/main","object":{"type":"commit","sha":sha}}
    def match(name,node):
        return {"ref":"refs/heads/"+name,"node_id":node,
                "url":"https://api.github.com/repos/"+REPO+"/git/refs/heads/"+name,
                "object":{"type":"commit","sha":sha,"url":"https://api.github.com/repos/"+REPO+"/git/commits/"+sha}}
    target="automation/contributors-readme"
    rows=[row(1,23631165,"FixtureOwner")]
    for present,(uid,login,pr) in zip(history,HIST):
        if present:rows.append(row(pr,uid,login))
    if new:rows.append(row(999,NEW_ID,"FixtureNew"))
    if duplicate:rows.append(copy.deepcopy(rows[-1]))
    entries=[]
    def add(route,value):entries.append((root+route,copy.deepcopy(value)))
    def pulls(state):return "/pulls?"+urlencode({"state":state,"base":"main","sort":"created","direction":"asc","per_page":"100","page":"1"})
    add("",meta);add("/git/ref/heads/main",ref)
    add(pulls("closed"),rows)
    add(pulls("closed"),rows+[row(998,9000000009,"FixtureDrift")] if drift else rows)
    add("/git/commits/"+sha,{"sha":sha,"tree":{"sha":tree}})
    add("/git/trees/"+tree,{"sha":tree,"truncated":False,"tree":[{"path":"README.md","type":"blob","mode":"100644","sha":blob(raw)}]})
    add("/contents/README.md?ref="+sha,{"type":"file","path":"README.md","encoding":"base64","sha":blob(raw),"size":len(raw),"content":base64.b64encode(raw).decode()})
    add("/git/ref/heads/main",ref)
    if new:
        open_row={"id":901,"number":1000,"state":"open","head":{"ref":target,"sha":"c"*40,"repo":{"id":RID}},"base":{"ref":"main","sha":sha,"repo":{"id":RID}}}
        add(pulls("open"),[open_row] if competing else [])
        add("/git/matching-refs/heads/main",[match("main","fixture_main")])
        add("/git/matching-refs/heads/"+target,[match(target,"fixture_target")] if branch else [])
        add("/git/matching-refs/heads/"+target,[match(target,"fixture_target")] if branch else [])
        add("/git/matching-refs/heads/main",[match("main","fixture_main")])
        add("/git/ref/heads/main",ref)
    add("",meta);add("/git/ref/heads/main",ref)
    return sha,entries


class Exchange:
    def __init__(self,entries):self.entries=entries;self.calls=[]
    def __call__(self,route,timeout,cap):
        n=len(self.calls);self.calls.append(route)
        need(n<len(self.entries) and self.entries[n][0]==route,"fixture route mismatch")
        data=json.dumps(self.entries[n][1]).encode()
        return 200,[("Content-Type","application/json"),("Content-Length",str(len(data)))],data


def run(mods,raw,**opts):
    planner,transport,p2,ns=mods
    sha,entries=fixture(raw,**opts)
    scope={"repository":REPO,"repository_id":RID,"owner_id":23631165,"ref":"refs/heads/main","sha":sha,"event":"workflow_dispatch"}
    ex=Exchange(entries)
    api=transport.BoundedReads(ns,scope,ex,synthetic=True)
    result=planner.plan_from_reader(ns,REPO,RID,"main",False,("README.md",),sha,api,
               evidence="SYNTHETIC_ENROLLMENT_ONLY",provider_calls=False,check_branch=p2.branch_absent)
    need(len(ex.calls)==len(entries) and result[0]["read_count"]==len(entries)
         and result[0]["writer_authority"] is False and result[0]["actual_provider_calls"] is False,
         "complete synthetic transcript/no authority")
    return result


def hold(mods,raw,**opts):
    planner,transport,p2,ns=mods
    try:run(mods,raw,**opts)
    except (planner.Hold,transport.Hold,p2.Hold) as error:return str(error)
    return None


def literal_enrollment(original,generated=b""):
    # Independent literal section oracle: insert at the unique boundary
    # after the last credited line and before the next heading, never EOF.
    next_heading=b"\n## Contributing and license\n"
    contributors=b"\n## Contributors\n"
    need(original.count(next_heading)==original.count(contributors)==1,"exact section identities")
    cut=original.index(next_heading)
    need(original.index(contributors)<cut and original[:cut].endswith(MANUAL[-1].encode()+b"\n"),
         "historical list boundary")
    block=b"\n"+ACK+b"\n"+START+b"\n"+(generated+b"\n" if generated else b"")+END+b"\n"
    return original[:cut]+block+original[cut:]


def validate_enrollment(original,candidate):
    need(candidate==literal_enrollment(original) and all(original.count(s.encode())==candidate.count(s.encode())==1 for s in MANUAL),
         "exact manual credit bytes and section placement")


def main():
    central=Path(sys.argv[1]).resolve()
    need(git(central,"rev-parse","HEAD").decode().strip()==CENTRAL,"exact signed central checkout")
    for path,want in SOURCE_BLOBS.items():
        need(blob((central/path).read_bytes())==want,"pinned source bytes "+path)
    planner=module("planner",central/"scripts/plan-contributors-readme.py")
    transport=module("transport",central/"scripts/read-contributors-transport.py")
    p2=module("refs",central/"scripts/preview-contributors-reader-p2.py")
    ns=planner.load_pure(planner.SOURCE.read_bytes());mods=(planner,transport,p2,ns)
    original=git(ROOT,"show",BASE+":README.md");candidate=git(ROOT,"show",":README.md")
    need(blob(original)=="5bd7266f49f386e52ffa516dcdca09ef704bb086","exact original")
    validate_enrollment(original,candidate)
    need(hold(mods,original)=="missing_or_duplicate_ack_marker","original deterministic missing marker")
    r,orig,changes=run(mods,candidate)
    need(r["status"]=="NO_CHANGE" and r["eligible_contributors"]==3 and orig=={"README.md":candidate} and changes=={},"historical NO_CHANGE")
    r,orig,changes=run(mods,candidate,new=True)
    literal=literal_enrollment(original,NEW_LINE)
    need(r["status"]=="PROPOSAL_ONLY" and r["eligible_contributors"]==4 and orig=={"README.md":candidate}
         and changes=={"README.md":literal} and literal.count(NEW_LINE)==1
         and all(literal.count(s.encode())==1 for s in MANUAL)
         and all(("contributor-id:"+str(uid)).encode() not in literal for uid,_,_ in HIST),
         "actual planner exact literal generated bytes")
    worlds=fp=fn=0
    for h1,h2,h3,new,dupe,drift,competing,branch in product((False,True),repeat=8):
        want=h1 and h2 and h3 and not dupe and not drift and (not new or not competing and not branch)
        got=hold(mods,candidate,history=(h1,h2,h3),new=new,duplicate=dupe,drift=drift,competing=competing,branch=branch) is None
        fp+=int(got and not want);fn+=int(want and not got);worlds+=1
    need(worlds==256 and fp==fn==0,"bounded independent truth table")
    for bad in (candidate.replace(ACK,b""),candidate.replace(ACK,ACK+b"\n"+ACK),candidate.replace(START,b""),candidate.replace(END,b""),
                candidate.replace(b"83865270",b"9000000008"),candidate.replace(START+b"\n"+END,END+b"\n"+START),
                candidate.replace(b"83865270,193255351",b"193255351,83865270"),
                candidate.replace(b"83865270,193255351",b"83865270,83865270,193255351")):
        need(hold(mods,bad) is not None,"malformed marker admitted")
    # Actual V1 EOF placement demonstrates why mere marker validity does
    # not guarantee correct section placement. Pinned planner still accepts
    # it and generates after the license heading; independent oracle refuses.
    misplaced=original+APPEND
    _,_,wrong_changes=run(mods,misplaced,new=True)
    wrong=wrong_changes["README.md"]
    heading=b"\n## Contributing and license\n"
    need(wrong.index(heading)<wrong.index(NEW_LINE) and literal.index(NEW_LINE)<literal.index(heading)
         and wrong!=literal,"heading placement mutant not witnessed")
    mutants=(candidate.replace(MANUAL[0].encode(),b"changed historical credit"),candidate.replace(ACK,b""),
             candidate.replace(END,END+b"\n"+END),candidate.replace(START+b"\n"+END,START+b"\n"+b"- duplicated old credit"+b"\n"+END),
             misplaced)
    for changed in mutants:
        try:validate_enrollment(original,changed)
        except RuntimeError as error:need(str(error)=="exact manual credit bytes and section placement","wrong byte mutation failure")
        else:raise RuntimeError("candidate mutation survived")
    print(json.dumps({"worlds":worlds,"FP":fp,"FN":fn,"original_marker_refusal":1,
          "historical_NO_CHANGE":1,"new_PROPOSAL_ONLY":1,"literal_byte_controls":1,
          "marker_negative_controls":8,"heading_placement_negative":1,"candidate_mutants_detected":len(mutants),
          "actual_provider_calls":0,"candidate_blob":blob(candidate)},sort_keys=True))


if __name__=="__main__":main()
