#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Batch 14 of readable articles."""
import json, os, re

ROOT = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(ROOT, "data", "articles.json")

H = lambda *n: "".join(open(os.path.join(ROOT, "b14", x), encoding="utf-8").read() for x in n)

BATCH = [
    {"id": "WfuG2nBdn2w", "title": "إلى أين يقود الذكاء الاصطناعي أخلاق المجتمعات؟",
     "subtitle": "مع الأستاذ ممدوح الشيخ: من بيئة وادي السيليكون لسؤال المرجعية والمعيار والنطاق",
     "excerpt": "الذكاء الاصطناعي طلع من بيئة ليها مصالحها وثقافتها. حوار عن المال والمسؤولية، والشاشات والعزلة، ومين يقرر الصواب والخطأ.",
     "minutes": 18, "html": H("long1.html", "long2.html", "long3.html")},
    {"id": "8fEcC7O4sXg", "title": "هل نثق في التشخيص الطبي بالذكاء الاصطناعي؟",
     "subtitle": "الأداة تساعد على القرار، مش تتخذه",
     "excerpt": "تقنية ممكن تشخّص في ثواني اللي محتاج طبيب اتدرب 20 سنة. بس مين المسؤول عن القرار في الآخر؟",
     "minutes": 3, "html": H("med.html")},
    {"id": "sMBlX9i12VE", "title": "Open AI في قفص الاتهام",
     "subtitle": "لما النماذج اللغوية تتحول من مصدر معلومة لصاحب قرار",
     "excerpt": "قضية على أوبن إيه آي بعد وفاة مراهق، وسؤال: بنشارك إيه مع الشات بوت، وبنستنى منه إيه؟",
     "minutes": 3, "html": H("oai.html")},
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
