"""Slurm-only entry point for one task in a freshly prepared Mercury plan."""
import argparse
from pathlib import Path
from engine import run_case
p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan',type=Path);p.add_argument('phase',choices=('smoke','full'));p.add_argument('condition');p.add_argument('index',type=int)
if __name__=='__main__':
    a=p.parse_args();run_case(a.plan,a.phase,a.condition,a.index)
