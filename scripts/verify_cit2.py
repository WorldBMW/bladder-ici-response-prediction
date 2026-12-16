import re
text = open("manuscript_zh.md", encoding="utf-8").read()
# 提取所有 [..] 里的数字，支持 [2,3,16] / [5-7] / [5,7]
cites = set()
for m in re.findall(r"\[([\d,\-\s]+)\]", text):
    for part in m.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-")
            cites.update(range(int(a), int(b)+1))
        elif part.isdigit():
            cites.add(int(part))
cites = sorted(cites)
ref_section = text.split("## 参考文献")[1]
ref_nums = sorted(set(int(x) for x in re.findall(r"^(\d+)\.\s", ref_section, re.M)))
print("正文引用编号:", cites)
print("参考文献列表编号:", ref_nums)
print("引用了但列表没有:", sorted(set(cites)-set(ref_nums)))
print("列表有但正文没引用:", sorted(set(ref_nums)-set(cites)))
