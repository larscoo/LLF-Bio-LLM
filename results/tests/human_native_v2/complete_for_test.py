"""Create a new, fully filled synthetic-only native Excel working copy.

Never edits another workbook or fills real human/scientific assessments.
"""
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from llm_experiments import judge_review_runtime as rt, human_review as human
from tests.test_human_review import complete_submission

base=Path(__file__).resolve().parent
private=base/'synthetic_private'
_,_,mapping,snapshots=human._private(private)
if any(not m['original_task_id'].startswith('synthetic-') for m in mapping.values()):
    raise ValueError('Only artificial fixture tasks are permitted')
if any(m['candidate_model'] not in ('SYNTHETIC_MODEL_01','SYNTHETIC_MODEL_02','SYNTHETIC_MODEL_03') for m in mapping.values()):
    raise ValueError('Real candidate identities are prohibited')
output=base/'manual/Completed_Synthetic.xlsm'
if output.exists(): raise FileExistsError('Preserve existing manual work; use a fresh destination')
output.parent.mkdir(parents=True,exist_ok=True)
complete_submission(private,output)
print('Synthetic working copy created:',output)
