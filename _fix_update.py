from pathlib import Path
p=Path(r"C:\Users\Don Renato\Desktop\Supercopa Pixel Jogo\_badges_update.py")
s=p.read_text(encoding="utf-8-sig")
a=s.index("old='''    won=self.score[0]>self.score[1]")
b=s.index("# Profile page becomes",a)
s=s[:a]+'''# Award wins on match finish (source indentation is three spaces).
old='''    won=self.score[0]>self.score[1]
    self.add_progress(100 if won else 30,180 if won else 90)
'''
new='''   won=self.score[0]>self.score[1]
   if won:self.default_profile()["wins"]=self.default_profile().get("wins",0)+1
   self.add_progress(100 if won else 30,180 if won else 90)
'''
assert old in s
s=s.replace(old,new)
''' + s[b:]
p.write_text(s,encoding="utf-8")
