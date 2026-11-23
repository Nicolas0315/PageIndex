"""Mechanical extraction of per-revision article texts from houritsu git history."""
import re, subprocess, json, sys, os
H = os.path.expanduser("~/Developer/src/github.com/Nicolas0315/houritsu")
LAWS = {
    "個人情報保護法": "laws/act/415/415AC0000000057.md",
    "不正競争防止法": "laws/act/405/405AC0000000047.md",
    "公益通報者保護法": "laws/act/416/416AC0000000122.md",
}
def git(*a):
    return subprocess.run(["git", "-C", H, *a], capture_output=True, text=True, check=True).stdout

def revisions(path):
    """oldest -> newest list of dicts. Uses commit hash only transiently (SHAs are unstable)."""
    out = git("log", "--reverse", "--format=%H%x00%B%x01", "--", path)
    revs = []
    for rec in out.split("\x01"):
        rec = rec.strip("\n")
        if not rec: continue
        h, body = rec.split("\x00", 1)
        g = lambda k: (re.search(rf"^{k}: (.*)$", body, re.M) or [None, None])[1]
        revs.append(dict(sha=h, title=body.split("\n")[0].strip(), enforced=g("Enforced"),
                         amend_id=g("Amendment-Law-Id"),
                         amend_num=(re.search(r"^改正法令: (.*)$", body, re.M) or [None,None])[1],
                         promulgated=(re.search(r"^公布日: (.*)$", body, re.M) or [None,None])[1],
                         skipped=g("Skipped-Revision")))
    return revs

HEAD = re.compile(r"^(#{1,6}) (.*)$")
ART = re.compile(r"^(第[〇一二三四五六七八九十百千]+条(?:の[〇一二三四五六七八九十百千]+)*)(?:（(.*?)）)?")
def parse_articles(text):
    """Return ordered dict key->(heading_line, body) for main-provision articles only (before 附則)."""
    body = text.split("\n---\n", 2)[-1] if text.startswith("---") else text
    arts, cur, order = {}, None, []
    for line in body.split("\n"):
        m = HEAD.match(line)
        if m:
            t = m.group(2)
            if re.sub(r"\s", "", t).startswith("附則"):
                break
            am = ART.match(t)
            if am:
                cur = am.group(1); arts[cur] = [line, []]; order.append(cur); continue
            cur = None  # chapter/section heading
            continue
        if cur is not None:
            arts[cur][1].append(line)
    return {k: (v[0], "\n".join(v[1]).strip()) for k, v in arts.items()}, order

def snapshots(law):
    path = LAWS[law]; revs = revisions(path)
    for r in revs:
        txt = git("show", f"{r['sha']}:{path}")
        r["text"] = txt
        r["articles"], r["order"] = parse_articles(txt)
    return revs

if __name__ == "__main__":
    for law in LAWS:
        revs = snapshots(law)
        print(law, len(revs), [ (r['enforced'], len(r['articles'])) for r in revs][:40])
