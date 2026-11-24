"""Copy recording folders from the laptop to the same path on training-server over SSH, then verify every file by SHA-256.

배경: W11 부터 녹화는 git(LFS)에 올리지 않고 training-server 로 직접 보낸다 — 저장소 LFS 가 이미 GitHub 한도(10 GiB)를 넘었다
(Mirobot_data/README.md 7번, docs/W11/AUTO_COLLECT.md, 11/10 사용자 결정). 로봇·카메라는 쓰지 않는다.

    docs/W9/.venv/Scripts/python.exe tools/send_to_oasys.py Mirobot_data/W11/L31_red Mirobot_data/W11/L31_green Mirobot_data/W11/L31_blue

이미 서버에 있는 폴더는 건너뛴다. 녹화 뒤 `layout.json` 을 고쳐 다시 보낼 때만 `--overwrite`.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import shlex
import subprocess
import sys
import tarfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
HOST = 'training-server'          # Host alias in ~/.ssh/config; address, port and user stay out of Git (PUBLIC_RELEASE D14)
REMOTE_REPO = '~/UROP'  # the training-server checkout (docs/SETUP_LINUX.md); home-relative so no account name in Git


def ssh(host, command, data=None):
    return subprocess.run(['ssh', '-o', 'BatchMode=yes', host, command], input=data, capture_output=True)


def manifest(folder):
    lines = []
    for path in sorted(p for p in folder.rglob('*') if p.is_file()):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        lines.append(f'{digest}  {path.relative_to(folder.parent).as_posix()}')
    return lines


def send(folder, host, remote_repo, overwrite):
    if not re.fullmatch(r'~?[A-Za-z0-9_./-]+', remote_repo):
        raise ValueError(f'unsafe --remote-repo {remote_repo!r}')
    rel = folder.resolve().relative_to(REPO).as_posix()
    parent = shlex.quote(Path(rel).parent.as_posix())
    target = shlex.quote(rel)
    into = f'cd {remote_repo} &&'  # left unquoted so ~ expands on the server
    if not overwrite and ssh(host, f'{into} test -e {target}').returncode == 0:
        return f'{rel}: already on {host}, skipped (use --overwrite to resend)'
    process = subprocess.Popen(['ssh', '-o', 'BatchMode=yes', host,
                                f'{into} mkdir -p {parent} && tar -xf - -C {parent}'],
                               stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    with tarfile.open(fileobj=process.stdin, mode='w|') as archive:
        archive.add(folder, arcname=folder.name)
    process.stdin.close()
    if process.wait() != 0:
        raise RuntimeError(f'{rel}: copy failed: {process.stderr.read().decode(errors="replace").strip()}')
    lines = manifest(folder)
    check = ssh(host, f'{into} cd {parent} && sha256sum --quiet -c -', ('\n'.join(lines) + '\n').encode())
    if check.returncode != 0:
        raise RuntimeError(f'{rel}: verification failed on {host}:\n{check.stdout.decode(errors="replace")}'
                           f'{check.stderr.decode(errors="replace")}')
    size = sum(p.stat().st_size for p in folder.rglob('*') if p.is_file())
    return f'{rel}: sent and verified, {len(lines)} files, {size / 1e6:.0f} MB'


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('folders', nargs='+', type=Path, help='recording folders inside this repository')
    parser.add_argument('--host', default=HOST)
    parser.add_argument('--remote-repo', default=REMOTE_REPO)
    parser.add_argument('--overwrite', action='store_true', help='resend folders that already exist on the server')
    args = parser.parse_args()
    failed = False
    for folder in args.folders:
        if not folder.is_dir():
            print(f'{folder}: not a folder', file=sys.stderr)
            failed = True
            continue
        try:
            print(send(folder, args.host, args.remote_repo, args.overwrite), flush=True)
        except (RuntimeError, ValueError) as error:
            print(error, file=sys.stderr)
            failed = True
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
