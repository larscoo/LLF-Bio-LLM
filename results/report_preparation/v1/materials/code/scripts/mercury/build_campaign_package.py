"""Build a minimal isolated upload from a validated fresh campaign; no server access."""
import argparse,hashlib,json,shutil,sys,tarfile,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(Path(__file__).parent))
from engine import validate,safe_id,digest


def build(campaign,output,guide=None,root=ROOT):
    root=Path(root);safe_id(campaign);folder=root/'results/provenance/campaigns'/campaign
    plan=json.loads((folder/'plan.json').read_text());validate(plan,folder,root)
    if any((folder/name).exists() for name in ('status','submissions','logs')):raise ValueError('Package only fresh unsubmitted campaigns.')
    output=Path(output).resolve();side=output.with_name(output.name+'.sha256')
    if output.exists() or side.exists():raise FileExistsError('Choose a fresh archive/checksum name.')
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='llf-campaign-package-') as temporary:
        package=Path(temporary)/('LLF-Bio-LLM-'+campaign);project=package/'project';project.mkdir(parents=True)
        names=set(plan['source_sha256'])|{str((folder/'plan.json').relative_to(root))}
        names.update(str(p.relative_to(root)) for p in (folder/'source_snapshot').rglob('*') if p.is_file())
        names.update(str(p.relative_to(root)) for p in (root/'scripts/mercury').glob('*.json'))
        if guide:names.add(str(Path(guide).resolve().relative_to(root)))
        for name in sorted(names):
            src=root/name
            if src.is_symlink() or not src.is_file():raise ValueError('Missing or unsafe package input: '+name)
            dest=project/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dest)
            if digest(src)!=digest(dest):raise ValueError('Input changed while packaging.')
        if guide:shutil.copy2(guide,package/'README.md')
        (package/'PACKAGE_INFO.json').write_text(json.dumps({'campaign':campaign,'plan_sha256':digest(folder/'plan.json'),'model_weights_included':False,'server_access_performed':False,'project_file_count':len(names)},indent=2)+'\n')
        files=sorted(p for p in package.rglob('*') if p.is_file())
        (package/'SHA256SUMS').write_text(''.join(digest(p)+'  '+str(p.relative_to(package))+'\n' for p in files))
        # Validate the actual isolated copy before producing the upload artifact.
        validate(plan,project/folder.relative_to(root),project)
        with tarfile.open(output,'x:gz') as archive:archive.add(package,arcname=package.name)
    side.write_text(digest(output)+'  '+output.name+'\n')
    print(output);print('Bytes:',output.stat().st_size);print('SHA256:',digest(output));return output

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--campaign',required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--guide',type=Path)
    a=p.parse_args();build(a.campaign,a.output,a.guide)
