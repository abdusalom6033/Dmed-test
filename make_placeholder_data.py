"""Namuna questions.json yaratadi (17 punkt x 25 savol). Keyin o'z savollaringiz bilan almashtiring."""
import json

punkts = []
for p in range(1, 18):
    qs = []
    for i in range(1, 26):
        qs.append({
            "q": f"[{p}-punkt, {i}-savol matni]",
            "options": ["[to'g'ri variant]", "[variant]", "[variant]", "[variant]"],
            "answer": 0,  # options ichidagi to'g'ri javob indeksi (0 dan boshlanadi)
        })
    punkts.append({"id": p, "title": f"{p}-punkt", "questions": qs})

with open("data/questions.json", "w", encoding="utf-8") as f:
    json.dump({"punkts": punkts}, f, ensure_ascii=False, indent=2)
print("data/questions.json tayyor")
