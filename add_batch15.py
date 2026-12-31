#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Batch 15 of readable articles."""
import json, os, re

ROOT = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(ROOT, "data", "articles.json")

H = lambda *n: "".join(open(os.path.join(ROOT, "b15", x), encoding="utf-8").read() for x in n)

BATCH = [
    {"id": "MjbRboBdeLE", "title": "ماتش شطرنج بين كانفا وأدوبي.. مين اللي هيكسب؟",
     "subtitle": "قهوة مع صلاح ويوسف: من «فيوجن بوك» لاستحواذ أدوبي على سيم راش",
     "excerpt": "كانفا كسبت غير المحترفين، وأدوبي اشترت محرك تحليل. اللعبة بقت على مين يظهر في إجابات الـAI.",
     "minutes": 6, "html": H("canva.html")},
    {"id": "GLR8YV_l_Hc", "title": "العناصر الأساسية للذكاء الاصطناعي، ليست الرقائق الإلكترونية",
     "subtitle": "اقتصاد القيمة: الأرض والطاقة والأصالة",
     "excerpt": "ليه الـAI ممكن يكون نشاط عقاري؟ وإيه قيمة شغلك لما المنتج يبقى ممكن من غير بشر؟",
     "minutes": 8, "html": H("value.html")},
    {"id": "-3_i4rWRLUI", "title": "اقتصاديات جديدة في عصر الذكاء الاصطناعي: مقدمة",
     "subtitle": "95% من غير عائد، وديلويت، والشراء من جوه الشات",
     "excerpt": "التكنولوجيا بتجري، بس السوق بيهضمها؟ وأصحاب الأنشطة الصغيرة مستعدين للمنافسة الجديدة؟",
     "minutes": 4, "html": H("econ.html")},
    {"id": "NK0pAK29otA", "title": "الدكتور خالد عمارة: مستقبل الطب في ظل الذكاء الاصطناعي",
     "subtitle": "سكرتير مش طبيب: التشخيص والخصوصية وعدالة التوزيع",
     "excerpt": "فرق بين الذكاء والوعي والحكمة. نصيحة للأطباء الشباب وللمرضى اللي بيسألوا شات جي بي تي.",
     "minutes": 8, "html": H("med.html")},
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
