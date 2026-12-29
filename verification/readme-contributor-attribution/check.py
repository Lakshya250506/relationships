#!/usr/bin/env python3
"""Bounded L1 contributor README verification, no network or user data."""
import re
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
REPO='altsun/relationships'
BRANCH='main'
BASE='2cc1a3768e8209fa464227fe9b16e9a8f97e7148'
RECORDS=[('Yheo-Nr1', 126, 'e62e1024426df168fa2baf108bb855d24c2fd109', '7923aa0b056a52a3699e8e79c62d65dc3c3d8a48'), ('trydavidqix', 131, '54a3fea30ebe9d885ca4d72b57137733dec66113', '9c5a7b41eec958fb62a3b580f759ab69633b814a'), ('hdphuc201', 139, '88b19e9b363ba2ca15d2bb51fc40b14be068c29b', '0670836526a5503bbcd5500cf4b039cbc25c20d5')]
DOCS={'README.md': ('## Contributors', '- [@trydavidqix](https://github.com/trydavidqix) — screen-reader current-section navigation ([#131](https://github.com/altsun/relationships/pull/131)).', '- [@hdphuc201](https://github.com/hdphuc201) — persistent Vietnamese accessible name for contact search ([#139](https://github.com/altsun/relationships/pull/139)).')}
UNCHANGED={}
NEW='hdphuc201'

def check(ok,reason):
    if not ok:
        raise AssertionError(reason)

def git(*args):
    return subprocess.check_output(["git","-C",str(ROOT),*args])

def baseline(path):
    return git("show",BASE+":"+path).decode("utf8").replace("\r\n","\n")

def verify(current,before,heading,anchor,newline):
    # The only permitted transformation is the additive reviewed row.
    check(current.count(newline+"\n")==1,"new contributor row must appear once")
    check(current.replace(newline+"\n","",1)==before,"historical README text changed")
    check(current.count(heading+"\n")==1,"section identity")
    check(anchor+"\n"+newline+"\n" in current,"row placement")
    section=current.split(heading+"\n",1)[1].split("\n## ",1)[0]
    entries=re.findall(r"^- \[@([^]]+)\]\(https://github\.com/([^/)]+)\)(.*)$",section,re.M)
    handles=[login for login,_,_ in entries]
    expected_handles=list(dict.fromkeys(record[0] for record in RECORDS))
    check(handles==expected_handles and len(handles)==len(set(handles)),"unique contributor identities")
    observed=[]
    for login,url_login,suffix in entries:
        check(login==url_login,"account URL identity")
        for number,repo,target in re.findall(r"\[#(\d+)\]\(https://github\.com/([^/)]+/[^/)]+)/pull/(\d+)\)",suffix):
            check(repo==REPO and number==target,"PR URL scope")
            observed.append((login,int(number)))
    check(observed==[(login,number) for login,number,_,_ in RECORDS],"exact merged PR attribution")
    check(len(observed)==len(set(observed)),"no duplicate PR")
    return True

def reject(current,before,heading,anchor,line,reason):
    try:
        verify(current,before,heading,anchor,line)
    except AssertionError as exc:
        check(str(exc)==reason,"wrong negative-control reason: "+str(exc))
    else:
        raise AssertionError("negative control accepted: "+reason)

for filename,(heading,anchor,line) in DOCS.items():
    before=baseline(filename)
    current=(ROOT/filename).read_text(encoding="utf8")
    check(verify(current,before,heading,anchor,line),"positive control")
    reject(before,before,heading,anchor,line,"new contributor row must appear once")
    reject(current.replace(line,line+"\n"+line),before,heading,anchor,line,"new contributor row must appear once")
    reject(current.replace("https://github.com/"+NEW,"https://github.com/unrelated-synthetic",1),
           before,heading,anchor,line,"new contributor row must appear once")
    reject(current.replace(line,line.replace(REPO+"/pull/","unrelated/synthetic/pull/")),
           before,heading,anchor,line,"new contributor row must appear once")
    reject(current+"\nUnexpected synthetic unrelated edit\n",before,heading,anchor,line,"historical README text changed")
    # Independently constructed mutated expected entry still must not pass
    # exact account/PR table even if it is the only inserted row.
    wrong=line.replace("https://github.com/"+NEW,"https://github.com/unrelated-synthetic")
    reject(before.replace(anchor+"\n",anchor+"\n"+wrong+"\n"),before,heading,anchor,wrong,"account URL identity")
    wrong=line.replace(REPO+"/pull/","unrelated/synthetic/pull/")
    reject(before.replace(anchor+"\n",anchor+"\n"+wrong+"\n"),before,heading,anchor,wrong,"PR URL scope")
for filename,anchor in UNCHANGED.items():
    current=(ROOT/filename).read_text(encoding="utf8")
    check(current==baseline(filename) and current.count(anchor)==1,"English redirect preserved")
for login,number,head,merged in RECORDS:
    check(re.fullmatch(r"[0-9a-f]{40}",head) and re.fullmatch(r"[0-9a-f]{40}",merged),"pinned revision")
    check(subprocess.run(["git","-C",str(ROOT),"merge-base","--is-ancestor",merged,BASE],
                         check=False).returncode==0,"merge ancestry")
print(f"L1 contributor attribution PASS; {len(DOCS)} positive, {len(DOCS)*7} reason-specific negative controls; "
      f"{len(RECORDS)} exact merged-record ancestries; {len(UNCHANGED)} unchanged README redirect(s); no network")
