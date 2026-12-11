"""ARGOS PDF dan savollarni ajratib data/questions.json yaratadi.
Ishlatish: python build_questions.py kitob.pdf
PDF da faqat to'g'ri javob bor, shuning uchun noto'g'ri variantlar boshqa savollarning javoblaridan tanlanadi."""
import json, random, re, sys
import pymupdf

PER = 25
doc = pymupdf.open(sys.argv[1])
lines = []
for page in doc:
    for b in page.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            if l["dir"] != (1.0, 0.0) or l["spans"][0]["size"] < 10:
                continue  # suv belgisi (burilgan) va mayda matnlarni tashlaymiz
            s = "".join(x["text"] for x in l["spans"]).strip()
            if s and not s.startswith(("Imtihon", "Agar sizga")) and not re.fullmatch(r"\d{1,2}", s):
                lines.append(s)

items, cur, field = [], None, None
for s in lines:
    m = re.match(r"^(\d+)\.\s+(.*)", s)
    if m and (cur is None and m.group(1) == "1" or cur and int(m.group(1)) == cur["n"] + 1):
        cur = {"n": int(m.group(1)), "q": m.group(2), "a": "", "e": ""}
        items.append(cur); field = "q"
    elif cur is None:
        continue
    elif s.startswith("Javob:"):
        cur["a"] = s[6:].strip(); field = "a"
    elif s.startswith("Izoh:"):
        cur["e"] = s[5:].strip(); field = "e"
    else:
        cur[field] = (cur[field] + " " + s).strip()

assert len(items) == 457 and all(i["a"] for i in items), len(items)
random.seed(1)
answers = [i["a"] for i in items]
for it in items:
    # mavzusi (savol so'zlari) va uzunligi o'xshash boshqa savollarning javoblari — ishonarliroq variantlar
    w = lambda t: set(re.findall(r"\w{4,}", t.lower()))
    mine = w(it["q"] + " " + it["a"])
    def score(o):
        if o["a"].lower() == it["a"].lower():
            return -1e9
        return len(mine & w(o["q"] + " " + o["a"])) * 10 - abs(len(o["a"]) - len(it["a"])) / 5 + random.random() * 6
    seen, wrong = set(), []
    for o in sorted(items, key=score, reverse=True):
        a, b = w(o["a"]), w(it["a"])
        close = a and b and (len(a & b) / len(a | b) > 0.4 or o["a"].lower() in it["a"].lower() or it["a"].lower() in o["a"].lower())
        if o["a"] != it["a"] and o["a"] not in seen and not close:
            seen.add(o["a"]); wrong.append(o["a"])
        if len(wrong) == 3: break
    it["wrong"] = wrong

punkts = []
for k in range(0, len(items), PER):
    chunk = items[k:k + PER]
    pid = k // PER + 1
    punkts.append({"id": pid, "title": f"{pid}-punkt", "questions": [
        {"n": i["n"], "q": i["q"], "options": [i["a"]] + i["wrong"], "answer": 0, "explain": i["e"].split(" ota-onamizni")[0]}
        for i in chunk]})
json.dump({"punkts": punkts}, open("data/questions.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(items), "savol,", len(punkts), "punkt")
