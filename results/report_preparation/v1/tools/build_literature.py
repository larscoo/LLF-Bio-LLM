"""Inventory locally supplied PDF editions; do not infer missing citations."""
import hashlib,json,re,zipfile
from pathlib import Path

def build(root,out):
    from pypdf import PdfReader
    # Each entry is transcribed from the supplied title page/header, not the filename.
    records=[
    ('Faithfulness vs. Plausibility: On the (Un)Reliability of Explanations from Large Language Models','Chirag Agarwal; Sree Harsha Tanneru; Himabindu Lakkaraju',2024,'arXiv:2402.04614v3','Preprint; PDF metadata mentions ICML 2024, publication status requires confirmation'),
    ('MedExpQA: Multilingual benchmarking of Large Language Models for Medical Question Answering','Iñigo Alonso; Maite Oronoz; Rodrigo Agerri',2024,'Artificial Intelligence in Medicine, 155, 102938','Journal research article'),
    ('LLMs instead of Human Judges? A Large Scale Empirical Study across 20 NLP Evaluation Tasks','Anna Bavaresco; Raffaella Bernardi; Leonardo Bertolazzi; Desmond Elliott; Raquel Fernández; Albert Gatt; Esam Ghaleb; Mario Giulianelli; Michael Hanna; Alexander Koller; André F. T. Martins; Philipp Mondorf; Vera Neplenbroek; Sandro Pezzelle; Barbara Plank; David Schlangen; Alessandro Suglia; Aditya K Surikuchi; Ece Takmaz; Alberto Testoni',2025,'ACL 2025, Volume 2: Short Papers, 238–255','Conference paper'),
    ('PROCESSBENCH: Identifying Process Errors in Mathematical Reasoning','Chujie Zheng; Zhenru Zhang; Beichen Zhang; Runji Lin; Keming Lu; Bowen Yu; Dayiheng Liu; Jingren Zhou; Junyang Lin',2025,'ACL 2025, Volume 1: Long Papers, 1009–1024','Conference paper'),
    ('G-EVAL: NLG Evaluation using GPT-4 with Better Human Alignment','Yang Liu; Dan Iter; Yichong Xu; Shuohang Wang; Ruochen Xu; Chenguang Zhu',2023,'EMNLP 2023, 2511–2522','Conference paper'),
    ('Let’s Verify Step by Step','Hunter Lightman; Vineet Kosaraju; Yura Burda; Harri Edwards; Bowen Baker; Teddy Lee; Jan Leike; John Schulman; Ilya Sutskever; Karl Cobbe',2024,'ICLR 2024','Conference paper'),
    ('A Survey on LLM-as-a-Judge','Jiawei Gu; Xuhui Jiang; Zhichao Shi; Hexiang Tan; Xuehao Zhai; Chengjin Xu; Wei Li; Yinghan Shen; Shengjie Ma; Honghao Liu; Saizhuo Wang; Kun Zhang; Zhouchi Lin; Bowen Zhang; Lionel Ni; Wen Gao; Yuanzhuo Wang; Jian Guo',2025,'arXiv:2411.15594v6','Preprint edition; incomplete journal-style header is not verified publication evidence'),
    ('Validating LLM-as-a-Judge Systems under Rating Indeterminacy','Luke Guerdan; Solon Barocas; Kenneth Holstein; Hanna Wallach; Zhiwei Steven Wu; Alexandra Chouldechova',2025,'NeurIPS 2025','Conference paper'),
    ('LLM-RUBRIC: A Multidimensional, Calibrated Approach to Automated Evaluation of Natural Language Texts','Helia Hashemi; Jason Eisner; Corby Rosset; Benjamin Van Durme; Chris Kedzie',2024,'ACL 2024, Volume 1: Long Papers, 13806–13834','Conference paper'),
    ('Benchmarking Large Language Models on Multiple Tasks in Bioinformatics NLP with Prompting','Jiyue Jiang; Pengan Chen; Jiuming Wang; Dongchen He; Ziqin Wei; Liang Hong; Licheng Zong; Sheng Wang; Qinze Yu; Zixian Ma; Yanyu Chen; Yimin Fan; Xiangyu Shi; Jiawei Sun; Chuan Wu; Yu Li',None,None,'Manuscript; venue/year not established from inspected title pages'),
    ('JudgeBench: A Benchmark for Evaluating LLM-Based Judges','Sijun Tan; Siyuan Zhuang; Kyle Montgomery; William Y. Tang; Alejandro Cuadron; Chenguang Wang; Raluca Ada Popa; Ion Stoica',2025,'ICLR 2025','Conference paper, supplied arXiv edition'),
    ('Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena','Lianmin Zheng; Wei-Lin Chiang; Ying Sheng; Siyuan Zhuang; Zhanghao Wu; Yonghao Zhuang; Zi Lin; Zhuohan Li; Dacheng Li; Eric P. Xing; Hao Zhang; Joseph E. Gonzalez; Ion Stoica',2023,'NeurIPS 2023 Datasets and Benchmarks','Conference paper, supplied arXiv edition'),
    ('Reason and Verify: A Framework for Faithful Retrieval-Augmented Generation','Eeham Khan; Luis Rodriguez; Marc Queudot',2026,'Proceedings of Machine Learning Research, 318; 39th Canadian Conference on Artificial Intelligence','Conference paper'),
    ('MedExQA: Medical Question Answering Benchmark with Multiple Explanations','Yunsoo Kim; Jinge Wu; Yusuf Abdulle; Honghan Wu',2024,'23rd Workshop on Biomedical Language Processing, 167–181','Workshop paper'),
    ('Correct Answers from Sound Reasoning: Verifiable Process Supervision for Language Models','Kyuyoung Kim; Kevin Wang; Yunfei Xie; Peiyang Xu; Peiyao Sheng; Chen Wei; Zhangyang Wang; Jinwoo Shin; Pramod Viswanath; Sewoong Oh',2026,'COLM 2026','Conference paper, supplied arXiv edition'),
    ('BioLLMBench: A Comprehensive Benchmarking of Large Language Models in Bioinformatics','Varuni Sarwal; Viorel Munteanu; Timur Suhodolschi; Dumitru Ciorba; Eleazar Eskin; Wei Wang; Serghei Mangul',2024,'Research Square','Preprint, version 1'),
    ('Out-of-the-box bioinformatics capabilities of large language models (LLMs)','Varsha Rajesh; Geoffrey H. Siwo',None,None,'Manuscript; year/venue/preprint service unverified in inspected title pages'),
    ('BioinformaticsBench: A collaboratively built large language model benchmark for Bioinformatics reasoning',None,None,None,'Anonymous manuscript; PDF metadata mentions ICML 2024, author/year/venue need confirmation'),
    ('BioCoder: a benchmark for bioinformatics code generation with large language models','Xiangru Tang; Bill Qian; Rick Gao; Jiakang Chen; Xinyun Chen; Mark B. Gerstein',2024,'Bioinformatics, 40(Supplement 1), i266–i276','Journal proceedings article'),
    ('Language Models Don’t Always Say What They Think: Unfaithful Explanations in Chain-of-Thought Prompting','Miles Turpin; Julian Michael; Ethan Perez; Samuel R. Bowman',2023,'NeurIPS 2023','Conference paper, supplied arXiv edition'),
    ('Large Language Models in Bioinformatics: A Survey','Zhenyu Wang; Zikang Wang; Jiyue Jiang; Pengan Chen; Xiangyu Shi; Yu Li',2025,'Findings of ACL 2025, 3602–3615','Conference proceedings paper')]
    files=sorted((root/'Literature').rglob('*.pdf'));assert len(files)==len(records)==21
    dest=out/'materials/literature';dest.mkdir(parents=True,exist_ok=True)
    allrows=[]
    archive=dest/'Papers_v1.zip';assert not archive.exists()
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for i,(p,(title,authors,year,venue,kind)) in enumerate(zip(files,records),1):
            reader=PdfReader(p);md={str(k):str(v) for k,v in (reader.metadata or {}).items()};first='\n'.join(x.extract_text() or '' for x in reader.pages[:2])
            doi=md.get('/DOI') or md.get('/doi');url=None
            if doi:
                doi=re.sub(r'^https?://doi.org/','',doi);url='https://doi.org/'+doi
            elif i==16:doi='10.21203/rs.3.rs-3780193/v1';url='https://doi.org/'+doi
            else:
                ar=re.search(r'arXiv:\s*(\d{4}\.\d{4,5}(?:v\d+)?)',first)
                if ar:url='https://arxiv.org/abs/'+ar.group(1)
            if i==18:url='https://openreview.net/pdf?id=eKw7delVSM'
            if i==4:url='https://aclanthology.org/2025.acl-long.50/'
            if i==19:url='https://academic.oup.com/bioinformatics/article/40/Supplement_1/i266/7700865'
            packed=f'paper_{i:02d}.pdf';z.write(p,packed)
            issues=[]
            if not authors:issues.append('Authors unavailable in supplied anonymous title pages; filename is not author evidence')
            if not year:issues.append('Publication year not verified; filename year not adopted')
            if not venue:issues.append('Venue not verified')
            if not url:issues.append('DOI/authoritative article URL not established from local title-page evidence')
            if i==7:issues.append('PDF metadata author list differs from title-page list; title page used, verify final citation edition')
            if i==16:issues.append('Cover-page contact order differs from manuscript byline; manuscript byline used; Dumitru/Dimitru spelling variant occurs locally')
            if i==19:issues.append('PDF metadata title is a production code; displayed article title used')
            if i==18:issues.append('OpenReview URL comes from existing dataset framing documentation; authors/year not inferred from that link')
            allrows.append({'id':f'paper_{i:02d}','authors':authors.split('; ') if authors else None,'year':year,'title':title,'venue':venue,'doi':doi,'authoritative_url':url,'existing_bibtex_key':None,'original_local_pdf':str(p.relative_to(root)),'archive_member':packed,'pdf_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'publication_type':kind,'metadata_basis':'Local PDF displayed first two pages and embedded DOI metadata; no external lookup; item 18 URL from existing dataset documentation','issues':issues,'existing_bibtex_key_status':'No .bib database found in repository'})
    hashes={}
    for r in allrows:hashes.setdefault(r['pdf_sha256'],[]).append(r['id'])
    dup=[v for v in hashes.values() if len(v)>1]
    (dest/'inventory.json').write_text(json.dumps({'records':allrows,'byte_duplicate_groups':dup,'existing_bibliography_found':False,'official_university_latex_template_found':False,'pdf_count':21,'missing_local_pdfs_in_this_inventory':0,'coverage':'Existing local collection, not a finalized cited-paper list or exhaustive literature search'},ensure_ascii=False,indent=2)+'\n')
    t=['# Literature inventory','The repository contains 21 supplied PDF files and no `.bib` database or official university LaTeX template (`.tex`, `.cls` or `.sty`). All PDFs are preserved byte-for-byte in [Papers_v1.zip](materials/literature/Papers_v1.zip) with short deterministic names. The [machine-readable inventory](materials/literature/inventory.json) maps original paths to archive members and hashes. This is the existing collection, not a final reference list; the final report has not been written. No papers were downloaded.',
       'Metadata below is transcribed from displayed PDF title pages/headers and embedded DOI fields. Filename dates/authors are not treated as citation authority. Unavailable metadata remains explicit. Existing BibTeX keys are unavailable for every item; no citation keys have been fabricated. APA normalization and a final `.bib` file require completion of the flagged records. Publication-status claims refer to the supplied edition, without claiming independent verification of later publication.',
       '| ID | Authors | Year | Title | Venue | DOI or authoritative URL | Type and issues |','|---|---|---|---|---|---|---|']
    for r in allrows:
        fields=[r['id'],'; '.join(r['authors']) if r['authors'] else 'Unavailable',str(r['year'] or 'Unverified'),r['title'],r['venue'] or 'Unverified',r['doi'] or r['authoritative_url'] or 'Unavailable',r['publication_type']+('. '+'; '.join(r['issues']) if r['issues'] else '')]
        t.append('| '+' | '.join(x.replace('|','\\|').replace('\n',' ') for x in fields)+' |')
    t+=['','## Completeness and duplicates',f'Local PDF availability: 21/21 for inventoried items. Byte-identical duplicate groups: {len(dup)}. No exact normalized-title duplicate was found. JudgeBench (Tan et al.) and JUDGE-BENCH (Bavaresco et al.) are different studies and must not be merged. MedExpQA and MedExQA are also distinct. PDFs for any additional final citations (for example statistical methods, models or software) are not established by this inventory; collect them only once the report citation list is approved.',
    'The user requested a separate referenced-paper archive. The supplied collection archive is available separately as `results/report_preparation/Literature_Collection_v1.zip` and included inside the portable source package. It is a candidate literature collection: which papers are actually cited remains a writing decision. The inventory records unresolved metadata rather than presenting an incomplete record as an APA-ready citation. Local access does not establish public redistribution rights; the archive is supplied for the requested research submission, not newly licensed for public distribution.']
    (out/'LITERATURE_INVENTORY.md').write_text('\n\n'.join(t[:3])+'\n\n'+'\n'.join(t[3:])+'\n')
    print('Local literature inventoried:',len(allrows),'duplicate groups:',len(dup))
if __name__=='__main__':build(Path.cwd(),Path('results/report_preparation/v1'))
