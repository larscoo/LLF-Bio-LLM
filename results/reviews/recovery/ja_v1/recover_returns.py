"""One-shot reconstruction of separately archived Judge A returns; no inference."""
from pathlib import Path
from copy import deepcopy
from collections import Counter
import hashlib
import json
import shutil
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from llm_experiments import judge_review_runtime as rt, judge_import as ji, judge_handoff as handoff


def save_json(path, value):
    if path.exists():
        assert rt.read_json(path)==value, 'Existing recovery report differs; preserve and investigate'
    else:
        path.parent.mkdir(parents=True,exist_ok=True);rt.write_json(path,value)


def preserve_copy(source, destination):
    if destination.exists(): assert source.read_bytes()==destination.read_bytes()
    else:
        destination.parent.mkdir(parents=True,exist_ok=True)
        with destination.open('xb') as f:f.write(source.read_bytes())


def main():
    experiment = ROOT/'results/reviews/rubric_v2_standalone_v1_1'
    recovery = Path(__file__).resolve().parent
    source = experiment/'judge_review_packages/judge_a_sol_6_2'
    preservation = rt.read_json(recovery/'preservation.json')
    assert rt.digest(recovery/'original_returns.zip') == preservation['archive_sha256']
    assert handoff.inventory(source) == {k:v['sha256'] for k,v in preservation['files'].items()}
    _, manifest = ji.experiment_data(experiment)
    results = {}; discrepancies = recovery/'discrepancies'
    discrepancies.mkdir(exist_ok=True)
    config = rt.read_json(ROOT/'results/reviews/current_judge_configuration.v1_1.json')
    for n, expected_reviews, expected_criteria in (('01',140,920),('02',133,870),('03',79,500)):
        alias = 'candidate_'+n; pid = 'judge_a_'+alias
        assigned = next(p for p in manifest['packages'] if p['package_id']==pid)
        issued = experiment/assigned['path']; original_out = source/alias/'review_outputs'
        view = recovery/'r'/('c'+n)
        if view.exists():
            ji.trusted_package(experiment,pid,view)
            projection={'package_id':pid,'frozen_content_files':len(rt.read_json(issued/'package_manifest.json')['files_sha256']),
                        'excluded_transport_artifacts_sha256':{r:h for r,h in handoff.inventory(original_out).items() if not handoff.operational_output(r)},
                        'scientific_assessments_rewritten':False}
        else:
            projection = handoff.project_return(issued, original_out, view, expected_manifest_sha256=assigned['manifest_sha256'])
        out = view/'review_outputs'; transformations = []
        if n == '01':
            for raw in sorted((out/'raw').glob('*.txt')):
                before = (original_out/'raw'/raw.name).read_bytes(); after = handoff.restore_hash_named_bytes(before, raw.stem)
                assert before != after
                if raw.read_bytes()!=after:
                    assert raw.read_bytes()==before;raw.write_bytes(after)
                transformations.append({'path':str(raw.relative_to(view)), 'source_sha256':hashlib.sha256(before).hexdigest(),
                                        'recovered_sha256':rt.digest(raw), 'known_protocol_sha256':raw.stem,
                                        'action':'LF to exact SHA256-matching CRLF; parsed JSONL unchanged'})
            for submission in sorted(out.glob('submission_*.jsonl')):
                before = (original_out/submission.name).read_bytes()
                matches = [p for p in (out/'raw').glob('*.txt') if p.read_bytes().replace(b'\r\n',b'\n') == before.replace(b'\r\n',b'\n')]
                assert len(matches)==1
                after = handoff.restore_hash_named_bytes(before,matches[0].stem)
                assert after == matches[0].read_bytes()
                if submission.read_bytes()!=after:
                    assert submission.read_bytes()==before;submission.write_bytes(after)
                transformations.append({'path':str(submission.relative_to(view)), 'source_sha256':hashlib.sha256(before).hexdigest(),
                                        'recovered_sha256':rt.digest(submission), 'known_protocol_sha256':matches[0].stem,
                                        'action':'Restore exact bytes of hash-named raw archive; parsed JSONL unchanged'})
            current = {rt.read_json(p)['task_id']:rt.read_json(p) for p in (out/'accepted').glob('*.json')}
            consolidated = {r['task_id']:r for r in rt.jsonl(original_out/'reviews.jsonl')}
            differences = []
            for ident, value in current.items():
                other = consolidated[ident]
                if value == other: continue
                a = {c['criterion_id']:c for c in value['criterion_evaluations']};b = {c['criterion_id']:c for c in other['criterion_evaluations']}
                for cid in a:
                    for field in a[cid]:
                        if a[cid][field] != b[cid][field]: differences.append({'task_id':ident,'criterion_id':cid,'field':field,'canonical_accepted':a[cid][field],'conflicting_consolidated':b[cid][field]})
                assert {k:v for k,v in value.items() if k!='criterion_evaluations'}=={k:v for k,v in other.items() if k!='criterion_evaluations'}
            assert len(differences)==1 and (differences[0]['task_id'],differences[0]['criterion_id'],differences[0]['field'])==('hamming-c6de69a3bf1e0834','VC-H2','justification')
            preserve_copy(original_out/'reviews.jsonl',discrepancies/'c01_reviews.jsonl')
            canonical_file=out/'accepted'/(rt.value_hash('hamming-c6de69a3bf1e0834')+'.json')
            preserve_copy(canonical_file,discrepancies/'c01_accepted.json')
            save_json(discrepancies/'c01_justification.json',{'differences':differences,
                'canonical_source':'accepted record corroborated by original submission, parsed raw archive and successful persistence receipt',
                'accepted_bytes_sha256':rt.digest(canonical_file),'consolidated_bytes_sha256':rt.digest(original_out/'reviews.jsonl'),
                'rating_changes':0,'scientific_truth_adjudicated':False,'both_original_versions_preserved':True})
        zip_comparisons = []
        if n in ('02','03'):
            archive=original_out/(alias+'_reviewed.zip')
            with ZipFile(archive) as z:
                issued_bytes=(issued/'package_manifest.json').read_bytes();returned_bytes=z.read('package_manifest.json')
                assert json.loads(returned_bytes)==json.loads(issued_bytes)
                assert returned_bytes.replace(b'\r\n',b'\n')==issued_bytes
                frozen=[]
                for rel,sha in rt.read_json(issued/'package_manifest.json')['files_sha256'].items():
                    assert hashlib.sha256(z.read(rel)).hexdigest()==sha;frozen.append(rel)
                semantic_outputs=0;line_ending_differences=0
                for name in z.namelist():
                    if not name.startswith('review_outputs/') or name.endswith('/'):continue
                    on_disk=original_out/name[len('review_outputs/'):]
                    if on_disk.is_file():
                        zb=z.read(name);db=on_disk.read_bytes()
                        assert zb.replace(b'\r\n',b'\n')==db.replace(b'\r\n',b'\n')
                        line_ending_differences+=zb!=db;semantic_outputs+=1
                zip_comparisons.append({'archive_sha256':rt.digest(archive),'manifest_original_sha256':hashlib.sha256(returned_bytes).hexdigest(),
                    'manifest_issued_sha256':rt.digest(issued/'package_manifest.json'),'manifest_same_parsed_content':True,
                    'manifest_only_line_endings_differ':returned_bytes!=issued_bytes,'frozen_content_files_verified':len(frozen),
                    'output_files_compared':semantic_outputs,'output_files_differing_only_in_line_endings':line_ending_differences,
                    'working_view_uses_exact_authenticated_issued_manifest':True})
        if n == '03':
            nested=original_out/'candidate_03_reviewed'
            assert rt.digest(nested/'package_manifest.json')==assigned['manifest_sha256']
            rt.package_data(nested)
            compared=0
            for path in (nested/'review_outputs').rglob('*'):
                if not path.is_file():continue
                rel=path.relative_to(nested/'review_outputs');top=original_out/rel
                assert top.is_file() and path.read_bytes().replace(b'\r\n',b'\n')==top.read_bytes().replace(b'\r\n',b'\n');compared+=1
            errata=rt.read_json(original_out/'errata.json');assert len(errata)==1
            e=errata[0];accepted=rt.read_json(out/'accepted'/(rt.value_hash(e['task_id'])+'.json'))
            criterion=next(c for c in accepted['criterion_evaluations'] if c['criterion_id']==e['criterion_id'])
            save_json(discrepancies/'c03_errata_relationship.json',{'task_id':e['task_id'],'criterion_id':e['criterion_id'],
                'errata_sha256':rt.digest(original_out/'errata.json'),'errata':e,'canonical_criterion':criterion,
                'classification':'Proposed scientific/computational correction of reviewer verification prose, with unchanged criterion status; not a transport-only correction.',
                'researcher_review_required':True,'applied_to_accepted_review':False,'nested_output_files_equivalent':compared,
                'independent_review_sets_counted':1})
        # Original accepted-record bytes, including every flag/error, are copied unchanged.
        assert handoff.inventory(original_out/'accepted')==handoff.inventory(out/'accepted')
        report=handoff.preflight(view,experiment=experiment,package_id=pid)
        assert report['ready_for_technical_import'] and report['structurally_valid_reviews']==expected_reviews and report['criterion_assessments']==expected_criteria,report
        save_json(recovery/('c'+n+'_preflight.json'),report)
        metadata={'judge_slot':'judge_a','package_id':pid,'model':None,'model_version':None,'reasoning_configuration':None,
                  'codex_environment':None,'review_session_id':None,'started_at':None,'completed_at':None,
                  'intended_assignment':deepcopy(config['judge_a']),
                  'independently_verified_execution_evidence':{'actual_model_verified':False,'actual_reasoning_verified':False,
                    'stored_local_config_sha256':rt.digest(source/alias/'.codex/config.toml'),
                    'local_config_contains_model_or_reasoning_settings':False,'persisted_package_and_review_consistency_verified':True},
                  'researcher_reported_actual_execution':None,
                  'execution_confirmation':{'status':'pending','researcher':None,'confirmed_at':None,'evidence':None},
                  'final_experimental_acceptance':False}
        save_json(recovery/'metadata'/('c'+n+'.json'),metadata)
        results[alias]={'view':str(view.relative_to(ROOT)),'projection':projection,'byte_reconstructions':transformations,
                        'zip_reconciliation':zip_comparisons,'preflight':report,
                        'execution_metadata':str((recovery/'metadata'/('c'+n+'.json')).relative_to(ROOT)),
                        'final_experimental_acceptance':False}
    save_json(recovery/'recovery.json',results)
    assert handoff.inventory(source)=={k:v['sha256'] for k,v in preservation['files'].items()}
    print(rt.canonical({alias:{'reviews':v['preflight']['structurally_valid_reviews'],'criteria':v['preflight']['criterion_assessments'],
                               'ready_for_technical_import':True,'execution_confirmation':'pending'} for alias,v in results.items()}))


if __name__=='__main__':main()
