#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Batch 19 of readable articles."""
import json, os, re

ROOT = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(ROOT, "data", "articles.json")

H = lambda *n: "".join(open(os.path.join(ROOT, "b19", x), encoding="utf-8").read() for x in n)

BATCH = [
    {"id": "97d__ro2Jkg", "title": "في رحلة البحث عن سعر عادل: ليه الإيجار أغلى بند؟",
     "subtitle": "آليات تسعير الخدمة الطبية: العقار من قانون 1920 للملكية المشتركة",
     "excerpt": "ليه أهالينا كانوا بيقولوا إن الكشف زمان أرخص؟ قوانين الإيجار، وقيمة الأرض، وسعر الصرف.",
     "minutes": 6, "html": H("rent.html")},
]

d = json.load(open(P, encoding="utf-8"))
have = {a["id"] for a in d["articles"]}
added = [a["id"] for a in BATCH if a["id"] not in have]
d["articles"].extend([a for a in BATCH if a["id"] not in have])

descs = json.load(open(os.path.join(ROOT, "data", "descs.json"), encoding="utf-8"))
dates = {}
for it in descs:
    m = re.search(r"-\s*Published:\s*(\S+)", it.get("text") or "")
    dates[it["url"].split("v=")[-1]] = m.group(1) if m else ""
d["articles"].sort(key=lambda a: dates.get(a["id"], ""), reverse=True)
json.dump(d, open(P, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("added", len(added), added, "total", len(d["articles"]))
