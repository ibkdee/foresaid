import csv, json, re, tempfile, hashlib
from pathlib import Path
from openpyxl import load_workbook
from foresaid.adapters import xlsform
BASE=Path(__file__).resolve().parent
def main():
    rows=[]; inventory=[]
    for entry in json.loads((BASE/'source_manifest.json').read_text()):
        p=BASE/'forms'/Path(entry['path']).name
        b=p.read_bytes(); assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==entry['sha']
        w=load_workbook(p); s=w['survey']; h=[str(c.value or '').strip() for c in s[1]]
        ix={k:h.index(k) for k in ['type','name','hint::English (en)','constraint','relevance']}
        requirements=[]; excluded=[]; prior_matches=0
        for r in s.iter_rows(min_row=2,values_only=True):
            kind=str(r[ix['type']] or '')
            hint=str(r[ix['hint::English (en)']] or '')
            if kind=='integer':
                prior_matches+=bool(re.search(r"Enter (\d+)\s*-\s*(\d+)|[Ll]ess than [^.;]*?=\s*[\"“]?0",hint))
            elif kind.startswith('select_multiple'): prior_matches+=bool(re.search(r"Select top (\d+)",hint))
            if kind!='integer': continue
            answers=sorted(set(int(x) for x in re.findall(r"(?:Enter|and)\s*['‘’](\d+)['‘’]",hint,re.I)))
            if not answers:continue
            name=r[ix['name']]
            if '${' in str(r[ix['constraint']] or ''):excluded.append(name);continue
            requirements.append(dict(id=name,source=hint,cases=[dict(question=name,answer=a,expect='accepted') for a in answers]))
        with tempfile.TemporaryDirectory() as d:
            d=Path(d)
            valid,log=xlsform.compile_form(p,d/'original.xml')
            (BASE/(p.stem+'_validator.log')).write_text(log)
            if requirements:
                for i in range(2,s.max_row+1):s.cell(i,ix['relevance']+1).value=None
                out=d/'open.xlsx';w.save(out)
                results,_=xlsform.run(out,requirements)
                for r in results:rows.append(dict(form=p.name,**r))
            inventory.append(dict(form=p.name,original_valid=valid,prior_pattern_matches=prior_matches,sentinel_questions=len(requirements),sentinel_cases=sum(len(r['cases']) for r in requirements),excluded=excluded))
    (BASE/'inventory.json').write_text(json.dumps(inventory,indent=2));(BASE/'results.json').write_text(json.dumps(rows,indent=2));print(json.dumps(inventory,indent=2));print(json.dumps(rows,indent=2))
if __name__=='__main__':main()
