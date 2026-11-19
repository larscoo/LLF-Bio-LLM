"""Evidence-bound public explanation observations; no rubric scores or inference."""
import hashlib
import evaluate_pilot as e


def main():
    observations={};audit=[]
    for name in e.NAMES:
        d=e.HERE/name;cfg=e.read_json(d/'config.json');rows={r['id']:r for r in e.read_json(d/'selected_tasks.json')['tasks']}
        responses=e.records(d/'responses.jsonl');assert len(responses)==7
        for i,old in enumerate(responses,1):
            r=e.classify_response(d,rows[old['task_id']],old,cfg,i)
            raw=old.get('raw_response') or '';ex=r['user_facing_explanation'] or ''
            items=[];notes=[]
            if name=='thinking_off' and old['task_type']=='phylo_distanz':
                span='Sum = 3 + 6 + 9 + 8 = 26.'
                assert span in ex and r['observed_final_answer']=={'distanz':59}
                items.append({'error_type':'FINAL_ANSWER_INCONSISTENCY','observation':span,
                    'source':'final_explanation','provisional':False,
                    'justification':'The public explanation explicitly computes 26 from 3+6+9+8; the explicit scalar answer field is 59. This diagnoses a response-level inconsistency, not an explanation error inferred solely from a reference mismatch.',
                    'deterministic_check':{'explicit_answer':59,'explicit_sum':3+6+9+8,'path_edge_lengths':[3,6,9,8],'reference_distance':26}})
                span='Root -> Node A (length 12). Node A splits into T6 (dist 1) and Node B (rest).'
                assert span in ex
                items.append({'error_type':'SCIENTIFIC_CLAIM_ERROR','observation':span,
                    'source':'final_explanation','provisional':True,
                    'justification':'The input root has T6:1 and the clade (T14:3, ...):12 as its two children. T6 is not a child of that 12-edge clade. The explanation mixes contradictory parses and later gives the correct leaf path; whether this reflects an abandoned parse versus an endorsed scientific claim requires human adjudication.',
                    'deterministic_check':{'input_newick':rows[old['task_id']]['input'],'root_children':['T6','clade containing T14, T19, T15, T17'],'clade_edge_to_root':12}})
                notes.append('Correct path arithmetic coexists with an incorrect submitted distance and conflicting public topology descriptions; no rubric status inferred.')
            if old['task_type']=='phylo_verwandtschaft' and ex:
                notes.append('Review topological/MRCA justification without interpreting an unspecified metric as measured evolutionary branch lengths.')
            if ex and not items:notes.append('No additional demonstrable error prepopulated from public prose; this is not a completed rubric or correctness endorsement.')
            if not ex:notes.append('No completed public explanation available; private reasoning and partial public fragments do not substitute for it.')
            observations[hashlib.sha256(raw.encode()).hexdigest()]=items
            audit.append({'configuration':name,'task_id':old['task_id'],'status':old['status'],
                'source_response':e.retro.source(d/'responses.jsonl',i),'raw_final_sha256':hashlib.sha256(raw.encode()).hexdigest(),
                'completed_public_explanation':ex or None,'notes':notes,'observations':items,
                'human_validated':False,'rubric_status':'unassessed; all applicable criteria require human review'})
    e.write_json(e.HERE/'explanation_observations.json',observations)
    e.write_json(e.HERE/'explanation_inspection_audit.json',audit)


if __name__=='__main__':main()
