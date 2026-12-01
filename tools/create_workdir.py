"""Create a fresh, separate replay directory without changing archived inputs."""
from pathlib import Path
import argparse, shutil

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--destination',required=True,help='New directory outside this repository; must not exist.')
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[1]
    dest=Path(args.destination).expanduser().resolve()
    if dest==root or root in dest.parents:
        parser.error('Choose a directory outside the repository.')
    if dest.exists():
        parser.error('Destination already exists; nothing was overwritten.')
    dest.mkdir(parents=True)
    for name in ['scripts','sources']:
        shutil.copytree(root/name,dest/name)
    shutil.copy2(root/'requirements.txt',dest/'requirements.txt')
    for part in (root/'snapshot').iterdir():
        if part.is_dir():shutil.copytree(part,dest/part.name,dirs_exist_ok=True)
    for part in (root/'reference').iterdir():
        if part.is_dir():shutil.copytree(part,dest/part.name,dirs_exist_ok=True)
    shutil.copy2(root/'author_validation.json',dest/'author_validation.json')
    print(f'Created replay workspace: {dest}')
    print('Source code and fixed data/results copied; fitted model weights are not included.')

if __name__=='__main__':main()
