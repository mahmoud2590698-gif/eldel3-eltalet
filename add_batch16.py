#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Batch 16 of readable articles."""
import json, os, re

ROOT = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(ROOT, "data", "articles.json")

H = lambda *n: "".join(open(os.path.join(ROOT, "b16", x), encoding="utf-8").read() for x in n)

BATCH = [
    {"id": "3NNHNMSg6s8", "title": "الـAI معركة سلوكية: مين فينا هيربي التاني؟",
     "subtitle": "من حكاية الراديوم لسؤال: أنا بستخدمه ولا هو بيستخدمني؟",
     "excerpt": "لو الذكاء الاصطناعي له سلوك، اتعلمه منين؟ وإيه اللي بيعمله في سلوكنا إحنا؟",
     "minutes": 4, "html": H("beh.html")},
    {"id": "mjnm9baHARc", "title": "يا ترى بندرب الذكاء الاصطناعي بطريقة سليمة؟ وإيه سبب الهلوسة",
     "subtitle": "طالب بليد ولا من الأوائل، وسلسلة المصادر",
     "excerpt": "ليه بيدي إجابة غلط بثقة؟ وإزاي نحمي معرفتنا من خطأ بيتراكم.",
     "minutes": 3, "html": H("hal.html")},
    {"id": "XbAOP1-V44w", "title": "هل وظيفتك منهم؟ الوظائف اللي الذكاء الاصطناعي هيلغيها",
     "subtitle": "المهارة اللي بتتغير، مش الوظيفة",
     "excerpt": "قراءة في تقرير مستقبل الوظائف 2025: إيه اللي يقدر يستبدله، وإيه اللي صعب.",
     "minutes": 4, "html": H("jobs.html")},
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
