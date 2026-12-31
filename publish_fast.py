#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Publish the built site to GitHub through the REST API (no git remotes)."""
import base64, hashlib, json, os, sys, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor

OWNER = "mahmoud2590698-gif"
REPO = "eldel3-eltalet"
ROOT = os.path.dirname(os.path.abspath(__file__))
TOKEN = open("/home/sandbox/.vault/github-token-maktabk-hasad-455bda/password").read().strip()
API = "https://api.github.com"


def call(method, path, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(API + path, data=data, method=method)
    req.add_header("Authorization", "Bearer " + TOKEN)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    if data:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def collect():
    skip_dirs = {".git", "__pycache__"}
    files = []
    for base, dirs, names in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in skip_dirs]
        for n in names:
            if n.endswith(".pyc"):
                continue
            full = os.path.join(base, n)
            rel = os.path.relpath(full, ROOT).replace(os.sep, "/")
            files.append((rel, full))
    return sorted(files)


def main():
    files = collect()
    print("files:", len(files))
    # GitHub rejects blobs in a repo with no commits: seed the first commit first
    seed = [f for f in files if f[0] == "README.md"]
    st_ref, _ = call("GET", f"/repos/{OWNER}/{REPO}/git/refs/heads/main")
    if st_ref == 200:
        seed = []
    if seed:
        rel, full = seed[0]
        st, res = call("PUT", f"/repos/{OWNER}/{REPO}/contents/{rel}",
                       {"message": "أرشيف قناة الضلع الثالث",
                        "content": base64.b64encode(open(full, "rb").read()).decode()})
        print("seed:", st, (res.get("commit") or {}).get("sha", res.get("message"))[:10])
        files = [f for f in files if f[0] != rel]
    st, base = call("GET", f"/repos/{OWNER}/{REPO}/git/refs/heads/main")
    base_sha = (base.get("object") or {}).get("sha")
    existing = {}
    if base_sha:
        st, c = call("GET", f"/repos/{OWNER}/{REPO}/git/commits/{base_sha}")
        if c.get("tree"):
            st, t = call("GET", f"/repos/{OWNER}/{REPO}/git/trees/{c['tree']['sha']}?recursive=1")
            for e in (t.get("tree") or []):
                if e.get("type") == "blob":
                    existing[e["path"]] = e["sha"]

    def blob_sha(data):
        return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()

    tree = []
    todo = []
    for rel, full in files:
        data = open(full, "rb").read()
        sha = blob_sha(data)
        if existing.get(rel) == sha:
            tree.append({"path": rel, "mode": "100644", "type": "blob", "sha": sha})
        else:
            todo.append((rel, data, sha))
    print("changed:", len(todo), "of", len(files))

    def upload(item):
        rel, data, sha = item
        blob = base64.b64encode(data).decode()
        st, res = call("POST", f"/repos/{OWNER}/{REPO}/git/blobs",
                       {"content": blob, "encoding": "base64"})
        if st not in (200, 201):
            return (rel, None, st, res.get("message"))
        return (rel, res["sha"], st, None)

    failed = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        for rel, sha, st, msg in ex.map(upload, todo):
            if sha is None:
                failed.append((rel, st, msg))
            else:
                tree.append({"path": rel, "mode": "100644", "type": "blob", "sha": sha})
    if failed:
        print("blob fail", failed[:3])
        return 1
    tree.sort(key=lambda e: e["path"])
    payload = {"tree": tree}
    st, res = call("POST", f"/repos/{OWNER}/{REPO}/git/trees", payload)
    if st not in (200, 201):
        print("tree fail", st, res.get("message"))
        return 1
    tree_sha = res["sha"]
    st, res = call("POST", f"/repos/{OWNER}/{REPO}/git/commits",
                   {"message": "موقع أرشيف قناة الضلع الثالث: 77 حلقة و19 قائمة و152 شورت",
                    "tree": tree_sha, "parents": [base_sha] if base_sha else []})
    if st not in (200, 201):
        print("commit fail", st, res.get("message"))
        return 1
    commit_sha = res["sha"]
    print("commit", commit_sha[:10])
    st, res = call("POST", f"/repos/{OWNER}/{REPO}/git/refs",
                   {"ref": "refs/heads/main", "sha": commit_sha})
    if st not in (200, 201):
        st2, res2 = call("PATCH", f"/repos/{OWNER}/{REPO}/git/refs/heads/main",
                         {"sha": commit_sha, "force": True})
        print("ref update", st2, res2.get("message", ""))
    else:
        print("ref created main")
    st, res = call("POST", f"/repos/{OWNER}/{REPO}/pages",
                   {"source": {"branch": "main", "path": "/docs"}})
    print("pages:", st, res.get("html_url") or res.get("message"))
    st, res = call("GET", f"/repos/{OWNER}/{REPO}/pages")
    print("pages status:", st, res.get("status"), res.get("html_url"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
