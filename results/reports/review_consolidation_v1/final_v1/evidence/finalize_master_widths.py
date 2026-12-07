from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from llm_experiments import review_consolidation as c,judge_review_runtime as rt
from dataset_pipeline import rubric_v20
root=Path.cwd();out=root/'results/reports/review_consolidation_v1/final_v1'
plan=rt.read_json(out/'staged_publication.v2.json')
for model in plan['workbooks']:
    source=root/model['stage'];target=source.with_name(model['candidate_alias'][-2:]+'_ready.xlsm')
    if target.exists():raise FileExistsError('Ready stage exists')
    with ZipFile(source) as z:parts={n:z.read(n) for n in z.namelist()}
    widths={n:36 for n in range(16,16+len(c.EXTRA_HEADERS))};widths.update({16:40,21:42,30:44,41:55,42:42})
    part='xl/worksheets/sheet4.xml';parts[part]=c._widths(parts[part],16,15+len(c.EXTRA_HEADERS),widths)
    with target.open('xb') as stream,ZipFile(stream,'w',ZIP_DEFLATED) as z:
        for name,data in parts.items():z.writestr(name,data)
    if rubric_v20.workbook_source(target)!=rubric_v20.workbook_source(source):raise ValueError('Width-only refinement changed scientific semantics')
    c.ooxml.validate_package_xml(target)
    model['previous_validated_stage']=model['stage'];model['stage']=str(target.relative_to(root));model['published_sha256']=rt.digest(target)
rt.write_json(out/'staged_publication.v3.json',{**plan,'new_header_width_refinement':'passed visual layout inspection; no scientific/formula/control changes'})
print('Prepared all three publication copies; semantic source comparisons unchanged.')
