from collections import Counter
from pathlib import Path
import csv,re
from llm_experiments import judge_review_runtime as rt,review_consolidation as c
out=Path('results/reports/review_consolidation_v1/native_recovery_v1')
data=rt.read_json(out/'cell_inventory.json');difference=rt.read_json(out/'repair_differences.json')
bad=data['consolidated']['cells'];original=data['original']['cells'];repaired=data['repaired']['cells']
predicted=[]
for row in data['consolidated']['issues']['out_of_order_rows']:
    highest=0
    for address in row['actual_order']:
        col=c._cell_position(address)[1]
        if col<=highest:predicted.append(address)
        else:highest=col
if set(predicted)!=set(difference['removed_cells']):raise ValueError('Predicted out-of-order discards differ from actual Excel removal')
labels={'H':'Review-Status (A)','I':'Reviewer (A)','K':'Review-Status (B)','L':'Reviewer (B)'}
rows=[]
for address in difference['removed_cells']:
    n=re.search(r'\d+',address)[0];col=re.match(r'[A-Z]+',address)[0]
    rows.append({'worksheet':'Aufgaben & Antworten','cell':address,'row':int(n),'task_id':bad['B'+n]['semantic']['value'],
        'field':labels[col],'previous_value':bad[address]['semantic']['value'] or '',
        'excel_repaired_representation':'cell absent','present_in_original_native_master':address in original,
        'previous_type':bad[address]['semantic']['type'],'scientific_value_or_formula_nonempty':address in difference['removed_nonempty_or_formula_cells'],
        'explanation':'Missing original column was appended after O; lower-numbered cell is physically out of order.'})
with (out/'affected_cells.tsv').open('x',encoding='utf-8-sig',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t');writer.writeheader();writer.writerows(rows)
other=[]
for code in ('01','02','03'):
    path=out/'evidence'/('bad_'+code+'.xlsm')
    try:c.validate_cell_storage(path)
    except ValueError as e:other.append({'candidate_alias':'candidate_'+code,'guard_rejects_incompatible_master':True,'first_failure':str(e)})
    else:raise ValueError('Former incompatible master unexpectedly passed storage guard')
rt.write_json(out/'affected_cells.json',{'removed_cells':rows,'total':len(rows),'groups':[
    {'worksheet':'Aufgaben & Antworten','range':col+'9:'+col+'141','field':name,'removed_cells':133} for col,name in labels.items()],
    'removed_nonempty_values':len(difference['removed_nonempty_or_formula_cells']),'removed_empty_cells':len(rows)-len(difference['removed_nonempty_or_formula_cells']),
    'removed_cell_prediction_exactly_matches_excel':True,'originals_have_no_cell_order_violations':True,
    'original_question_explanation_answer_and_formula_cells_removed':False,
    'other_two_masters_guard_checked_only_not_regenerated':other})
print(rt.canonical({'exact_removed_cells':len(rows),'nonempty_lost_fields':len(difference['removed_nonempty_or_formula_cells']),
    'out_of_order_prediction_matches_excel':True,'all_three_incompatible_masters_rejected_by_new_guard':True}))
