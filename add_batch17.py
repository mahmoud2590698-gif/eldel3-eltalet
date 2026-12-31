#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Batch 17 of readable articles."""
import json, os, re

ROOT = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(ROOT, "data", "articles.json")

H = lambda *n: "".join(open(os.path.join(ROOT, "b17", x), encoding="utf-8").read() for x in n)

BATCH = [
    {"id": "VWKuwMfLQfk", "title": "من الفكرة إلى المنتج: إدارة الذكاء مع المهندس محمد حاتم",
     "subtitle": "الهايب والقيمة، البناء والشراء، التكلفة، البيانات، ومنتجات جت قبل ميعادها",
     "excerpt": "استشاري ذكاء اصطناعي بيحكي من تجربته: إزاي تفرق الفرقعة عن القيمة، وإمتى تقتل المنتج، وإزاي تتعامل مع الموظف الرافض والمتحمس.",
     "minutes": 18, "html": H("p1.html", "p2.html", "p3.html")},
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
