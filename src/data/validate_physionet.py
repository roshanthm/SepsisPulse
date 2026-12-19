#!/usr/bin/env python3
"""Read-only deeper validation for PhysioNet 2019 PSV cohorts."""
import argparse,csv,json,math
from collections import Counter
from pathlib import Path

RANGES={
 'HR':(0,300),'O2Sat':(0,100),'Temp':(25,45),'SBP':(0,300),'MAP':(0,250),'DBP':(0,200),'Resp':(0,100),'EtCO2':(0,150),
 'BaseExcess':(-50,50),'HCO3':(0,100),'FiO2':(0,100),'pH':(6.5,8.0),'PaCO2':(0,200),'SaO2':(0,100),'AST':(0,100000),
 'BUN':(0,300),'Alkalinephos':(0,10000),'Calcium':(0,30),'Chloride':(0,200),'Creatinine':(0,50),'Bilirubin_direct':(0,100),
 'Glucose':(0,2000),'Lactate':(0,300),'Magnesium':(0,20),'Phosphate':(0,30),'Potassium':(0,20),'Bilirubin_total':(0,100),
 'TroponinI':(0,10000),'Hct':(0,100),'Hgb':(0,40),'PTT':(0,300),'WBC':(0,500),'Fibrinogen':(0,3000),'Platelets':(0,3000),
 'Age':(0,100),'Gender':(0,1),'Unit1':(0,1),'Unit2':(0,1),'ICULOS':(1,10000)
}
def run(root):
 out={'root':str(root),'cohorts':{}}
 for cohort in ('training_setA','training_setB'):
  files=sorted((root/cohort).rglob('*.psv')); trans=Counter(); label_bad=[]; rowdup=Counter(); value_flags=Counter(); examples={}; lengths=[]; pats=posp=rows=posrows=0
  for f in files:
   try:
    with f.open(newline='') as h:
     rd=csv.DictReader(h,delimiter='|'); header=rd.fieldnames
     seen=set(); labels=[]; n=0; dup=0; prev_iculos=None
     for row in rd:
      n+=1; rows+=1
      tup=tuple(row.get(k,'') for k in header)
      if tup in seen: dup+=1
      seen.add(tup)
      for k,(lo,hi) in RANGES.items():
       s=row.get(k,'')
       if s and s.lower()!='nan':
        try:
         v=float(s)
         if not math.isfinite(v) or v<lo or v>hi:
          value_flags[k]+=1; examples.setdefault(k,[])
          if len(examples[k])<5: examples[k].append({'patient':f.stem,'row':n,'value':v})
        except: value_flags[k]+=1
      try: y=int(float(row['SepsisLabel']))
      except: y=-1
      labels.append(y)
      if y==1: posrows+=1
      try:
       ic=float(row['ICULOS'])
       if prev_iculos is not None and ic!=prev_iculos+1: trans['ICULOS_nonunit_step']+=1
       prev_iculos=ic
      except: trans['ICULOS_invalid']+=1
     if n:
      pats+=1; lengths.append(n)
      if any(y==1 for y in labels): posp+=1
      vals=set(labels)
      if not vals<=set((0,1)): label_bad.append({'patient':f.stem,'issue':'nonbinary or malformed label'})
      if 1 in labels:
       first=labels.index(1)
       if any(y==0 for y in labels[first:]): label_bad.append({'patient':f.stem,'issue':'positive label followed by zero'})
       if first==0: label_bad.append({'patient':f.stem,'issue':'positive from first observed hour'})
       trans['positive_label_patients']+=1
      if dup: rowdup['files_with_duplicate_rows']+=1; rowdup['duplicate_rows']+=dup
   except Exception as e: label_bad.append({'patient':f.stem,'issue':'read error '+str(e)})
  out['cohorts'][cohort]={'files':len(files),'patients_read':pats,'rows':rows,'positive_patients':posp,'positive_rows':posrows,'record_length_hours':{'min':min(lengths) if lengths else None,'median':sorted(lengths)[len(lengths)//2] if lengths else None,'mean':sum(lengths)/len(lengths) if lengths else None,'max':max(lengths) if lengths else None},'label_issues':label_bad,'duplicate_observations':dict(rowdup),'out_of_review_range_counts':dict(value_flags),'range_flag_examples':examples,'sequence_summary':dict(trans)}
 return out
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('--json',type=Path);a=p.parse_args();r=run(a.root);s=json.dumps(r,indent=2);print(s);a.json and a.json.write_text(s+'\n')
