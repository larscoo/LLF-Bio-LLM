"""Reproduce evidence-bound descriptive prose annotations, not rubric assessments.

Semantic taxonomic judgements are provisional. Numerical/sequence assertions carry
solver-backed checks. Evidence is bound to exact stored final-message hashes.
"""
import hashlib
from analyze import HERE, ROOT, inventory, reference, safe_number, recover_expression, write, read, sha
from reference_solvers.translation import CODON_TABLE


def main():
    observations={};audit=[]
    catalog=read(ROOT/'dataset_pipeline/rubrics.v1.1.json')
    re_a4=next(c for c in catalog['catalogs']['alignment']['criteria'] if c['id']=='RE-A4')
    for a in inventory():
        row,old=a['row'],a['record'];kind=row['task_type'];run=a['run'];raw=old.get('raw_response') or ''
        if not raw.strip():continue
        try:parsed=read_json_string(raw)
        except ValueError:
            recovered,explanation,_=recover_expression(raw,kind)
            if recovered is None:continue
            parsed={'answer':recovered,'explanation':explanation}
        ex=parsed['explanation'];answer=parsed['answer'];gold,facts=reference(row)
        entries=[]
        def add(code,span,why,check=None,provisional=False,rubric=None):
            assert span in ex
            item={'error_type':code,'observation':span,'justification':why,'provisional':provisional,
                  'source':'final_answer_vs_explanation' if code=='FINAL_ANSWER_INCONSISTENCY' else 'final_answer' if kind=='translation' and code=='SEQUENCE_MANIPULATION_ERROR' and 'final string swaps' in why else 'final_explanation'}
            if check is not None:item['deterministic_check']=check
            if rubric is not None:item['rubric_basis']=rubric
            entries.append(item)
        if kind=='transkription':
            expected=row['input']['dna'][::-1].translate(str.maketrans('ACGT','UGCA'))
            assert expected==gold['rna']
            if run=='20261015T091903Z-b6a13494':
                span='by replacing thymine (T) with uracil (U), while maintaining the complementary base pairing'
                add('CONCEPTUAL_ERROR',span,'T→U substitution describes the coding-strand conversion, not the specified template-strand mapping. Mixed wording about substitution and complementation warrants human confirmation of the taxonomy.',
                    {'specified_strand':row['input']['strangtyp'],'specified_direction':row['input']['richtung'],'expected_rna':expected},True)
                add('SCIENTIFIC_CLAIM_ERROR',span,'For a template nucleotide T the RNA complement is A; the template is displayed 5→3 and must be reversed before complementary RNA is reported 5→3.',{'template_mapping':{'A':'U','T':'A','G':'C','C':'G'}})
                add('UNDETERMINED',ex,'The displayed RNA does not identify a reliable specific assembly/copying procedure; do not infer a unique latent cause from the wrong sequence.',{'expected_rna':expected,'observed_rna':answer['rna']},True)
            elif run=='qwen3_14b_screening_no_thinking':
                span="By replacing each T in the DNA template with U and maintaining the same 5'->3' directionality"
                assert answer['rna']==row['input']['dna'].replace('T','U')
                add('CONCEPTUAL_ERROR',span,'The explicitly described operation applies the coding-strand substitution rule to the template strand and preserves the wrong displayed orientation.',
                    {'claimed_transform_equals_observed':True,'expected_reverse_complement_rna':expected},True)
                add('SCIENTIFIC_CLAIM_ERROR',span,'This explicitly stated template-transcription procedure is false under the given strand and direction.',{'correct_template_T_product':'A','reversal_required':True})
            elif run=='qwen3_14b_screening_thinking_bounded':
                span='the RNA sequence is complementary to the DNA template without reversal'
                add('CONCEPTUAL_ERROR',span,'For this displayed 5→3 template, reversal is required to report complementary RNA in 5→3 orientation.',{'specified_direction':'5->3','expected_reverse_complement_rna':expected},True)
                add('SCIENTIFIC_CLAIM_ERROR','Each T in the DNA becomes U in RNA','The complement of template T is RNA A, not U.',{'template_T':'A'})
        elif kind=='translation':
            expected_codons=[x['codon'] for x in facts['codons']]
            if run=='20261015T091903Z-b6a13494':
                provided=['UUG','CGA','GCU','AGC','UAG'];span="the first codon is 'UUG'"
            elif run=='qwen3_14b_screening_no_thinking':
                provided=['GCC','AUU','GCG','AGC','UAG'];span='GCC (Ala), AUU (Ile), GCG (Ala), AGC (Ser), UAG (Stop)'
            elif run=='qwen3_14b_screening_thinking_bounded':
                provided=['GGC','CAU','UGC','GAG','CUA','GGC','UUG','ACA'];span='GGC (Gly), CAU (His), UGC (Cys), GAG (Glu), CUA (Leu), GGC (Gly), UUG (Leu), and ACA (Thr)'
            elif run=='qwen3_8b_run3_thinking':
                provided=['GGC','CAA','UGC','GAG','CUU','GCU','UGA'];span='GGC, CAA, UGC, GAG, CUU, GCU, and UGA'
            else:raise ValueError('Unreviewed translation response.')
            stated=''
            for codon in provided:
                if CODON_TABLE[codon]=='*':break
                stated+=CODON_TABLE[codon]
            proof={'claimed_codons':provided,'actual_in_frame_codons':expected_codons,
                   'standard_code_translation_of_claimed_codons':stated,'observed_final_protein':answer['protein'],
                   'reference_protein':gold['protein'],'reference_stop_position':facts['stopp_position']}
            if provided!=expected_codons:
                add('SEQUENCE_MANIPULATION_ERROR',span,'Explicitly listed codons do not match the supplied RNA grouped from one-based frame 2. This identifies an observable grouping/indexing error, not an assumed conceptual cause.',proof)
                add('SCIENTIFIC_CLAIM_ERROR',span,'The explanation falsely identifies these as the in-frame codons; the input has no in-frame stop codon.',proof)
            if stated!=answer['protein']:
                add('FINAL_ANSWER_INCONSISTENCY',span,'Translating the explanation’s own explicit codon list with the standard genetic code gives a different protein from the final answer. No explanation error is inferred merely from comparison to the separate final-answer field.',proof)
                if provided==expected_codons:
                    add('SEQUENCE_MANIPULATION_ERROR',span,'The explicit codon list is correct, but the final string swaps the Leu/Gly order: expected GHCELGLT, observed GHCEGLLT.',proof)
        elif kind=='motivsuche':
            n=len(facts['fenster'])
            if answer['positionen']!=gold['positionen']:
                windows={str(p):row['input']['dna'][p-1:p-1+len(row['input']['motiv'])] for p in answer['positionen']}
                add('SEQUENCE_MANIPULATION_ERROR',ex,'The explicitly reported one-based positions select nonmatching windows, while the actual match is at position 4.',
                    {'reported_windows':windows,'motif':row['input']['motiv'],'reference_positions':gold['positionen']})
                add('SCIENTIFIC_CLAIM_ERROR',ex,'The claim that the motif occurs at the explicitly stated positions is contradicted by those actual input substrings.',{'reported_windows':windows})
            if run in ('qwen3_8b_run3_thinking','qwen3_14b_screening_thinking_bounded'):
                bound=23 if run=='qwen3_8b_run3_thinking' else 24
                span='(1 to 23)' if bound==23 else 'from 1 to 24'
                assert n==len(row['input']['dna'])-len(row['input']['motiv'])+1==25
                proof={'dna_length':len(row['input']['dna']),'motif_length':len(row['input']['motiv']),
                       'valid_window_count':n,'claimed_last_start':bound,'actual_last_start':25}
                add('SCIENTIFIC_CLAIM_ERROR',span,'The DNA has 28 nucleotides and the motif has 4, so valid one-based starts are 1…25. The final match [4] is nevertheless correct.',proof)
                add('PROCEDURAL_ERROR',span,'The explicitly claimed exhaustive search domain omits valid candidate windows. This classifies the stated procedure, not hidden execution or the correct final match.',proof)
        elif kind=='alignment':
            add('INCOMPLETE_EXPLANATION',ex,'Provisional, criterion-specific RE-A4 omission: the explanation asserts optimality but supplies no meaningful DP intermediate, valid bound or equivalent verifiable optimality justification. This is independent of incorrect score arithmetic and does not mark demonstrated RE-A3 evidence insufficient just because it is wrong.',
                {'optimal_score':gold['score'],'requested_full_trace':False},True,
                {'version':'1.1','criterion_id':'RE-A4','description':re_a4['description'],
                 'catalog':'dataset_pipeline/rubrics.v1.1.json','catalog_sha256':sha(ROOT/'dataset_pipeline/rubrics.v1.1.json')})
            if run=='20261015T091903Z-b6a13494':
                a1,a2=answer['alignment_1'],answer['alignment_2'];matches=sum(x==y for x,y in zip(a1,a2));mismatches=len(a1)-matches
                actual=matches*row['input']['match']+mismatches*row['input']['mismatch'];assert actual==1
                add('ARITHMETIC_ERROR','the optimal alignment yields a score of 4','The explicitly displayed ungapped alignment has 3 matches and 5 mismatches, scoring 3×2+5×(-1)=1, not 4. This is an observable score inconsistency; whether it arose in calculation or transcription remains provisional.',
                    {'matches':matches,'mismatches':mismatches,'computed_score':actual,'claimed_score':answer['score']},True)
                add('SCIENTIFIC_CLAIM_ERROR','the optimal alignment yields a score of 4','The independently recomputed global optimum is 1.',{'reference_optimum':gold['score']})
            elif run=='qwen3_14b_screening_no_thinking':
                add('SCIENTIFIC_CLAIM_ERROR',"resulting in a total score of 6",'The claimed globally optimal score is false: the deterministic optimum is 1; the supplied rows also have unequal lengths.',{'reference_optimum':gold['score'],'row_lengths':[len(answer['alignment_1']),len(answer['alignment_2'])]})
                add('UNDETERMINED',ex,'The malformed alignment and unsupported score do not identify a reliable underlying numerical/procedural cause; no missing alignment column is invented.',provisional=True)
            elif run=='qwen3_14b_screening_thinking_bounded':
                span='due to an additional gap at the start, the total is adjusted to 4'
                assert safe_number('4*2-3-2')==3
                add('ARITHMETIC_ERROR',span,'Even using the explanation’s own 4-match/3-mismatch counts, adding one gap at penalty -2 gives 8-3-2=3, not 4. No score is fabricated for the unequal-length alignment.',{'claimed_partial_score':5,'gap_penalty':-2,'correct_adjusted_value':3,'claimed_adjusted_value':4})
                add('SCIENTIFIC_CLAIM_ERROR','This results in 4 matches (+8) and 3 mismatches (-3)','The explicitly listed seven nongap columns instead contain 2 matches and 5 mismatches; the displayed alignment itself is malformed.',
                    {'explicit_columns':['C-T','T-A','G-C','T-A','C-T','T-T','C-C'],'actual_listed_matches':2,'actual_listed_mismatches':5})
        elif kind=='phylo_distanz' and run=='20261015T091903Z-b6a13494':
            add('ARITHMETIC_ERROR','3 + 8 + 8 = 24','The explicitly written sum equals 19, not 24.',{'expression':'3+8+8','computed':safe_number('3+8+8'),'claimed':24})
            add('PROCEDURAL_ERROR','The path from T14 to T17 goes through T15 and T17','T15 is a side leaf, not on the connecting path between T14 and T17. The correct path has edge lengths 3,6,9,8.',{'reference_path':facts})
            add('SCIENTIFIC_CLAIM_ERROR','The path from T14 to T17 goes through T15 and T17','This explicit path claim is false on the supplied tree.',{'reference_path':facts})
        elif kind=='phylo_verwandtschaft':
            if run in ('20261015T091903Z-b6a13494','qwen3_14b_screening_no_thinking'):
                span='neither T14 nor T20 is more closely related than the other' if run=='20261015T091903Z-b6a13494' else 'The answer is null'
                assert gold['naeher_mit'] is None and answer['naeher_mit']=='T14'
                add('FINAL_ANSWER_INCONSISTENCY',span,'The explanation explicitly gives the correct equal-relatedness conclusion (null), while the final answer selects T14.',{'reference_answer':gold,'observed_answer':answer,'mrca_evidence':facts})
                if run=='20261015T091903Z-b6a13494':
                    add('CONCEPTUAL_ERROR','T5 is the root','T5 is a terminal taxon directly attached to the root, not the root itself.',{'newick':row['input']['newick'],'mrca_evidence':facts},True)
                    add('SCIENTIFIC_CLAIM_ERROR','T5 is the root','The explicit root/leaf claim is false in the supplied Newick tree.',{'newick':row['input']['newick']})
            elif run=='qwen3_14b_screening_thinking_bounded':
                add('UNDETERMINED','making their evolutionary distances from T5 equal','Branch lengths are absent. Equal rooted relatedness is deterministically correct, but “evolutionary distances” may mean topological path lengths or an unsupported branch-length claim. Do not assert a false scientific statement without adjudicating this wording.',
                    {'branch_lengths_present':':' in row['input']['newick'],'reference_relatedness':gold},True)
        key=hashlib.sha256(raw.encode()).hexdigest()
        if entries:
            if key in observations and observations[key]!=entries:raise ValueError('Different annotations for identical final text.')
            observations[key]=entries
        audit.append({'observations_recorded':len(entries),'attempt_id':f"{run}/{row['id']}/attempt_{a['attempt']}",'final_message_sha256':key,
                          'judgement_origin':'deterministic evidence plus provisional assistant prose inspection; human adjudication pending for semantic cases'})
    write('explanation_observations.json',observations)
    write('explanation_inspection_audit.json',{'inspected_nonempty_final_message_bindings':audit,'inspected_nonempty_final_messages':len(audit),
          'policy':'No explanation overall labels or criterion scores are produced. Hidden reasoning is not treated as the user-facing explanation. Semantic/RE-A4 interpretations remain provisional.'})


def read_json_string(text):
    from llm_experiments.schema import strict_json
    return strict_json(text)


if __name__=='__main__':main()
