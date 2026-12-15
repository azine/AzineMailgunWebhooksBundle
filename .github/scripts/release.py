"""Plan a manual release or an automatic Composer advisory exclusion patch."""
import json
import os
import re
import subprocess
from pathlib import Path


def git(*args):
    return subprocess.check_output(['git', *args], text=True)


def exclusions_only(before, after):
    old, new = before.pop('conflict', {}), after.pop('conflict', {})
    return (before == after and old != new
            and all(new.get(name) == value or new.get(name, '').startswith(value + ' || ')
                    for name, value in old.items()))


def next_version(bump):
    tags = [tag for tag in git('tag').splitlines() if re.fullmatch(r'\d+\.\d+\.\d+', tag)]
    latest = max(tags, key=lambda tag: tuple(map(int, tag.split('.'))))
    git('merge-base', '--is-ancestor', latest, 'HEAD')
    if git('rev-list', '-1', latest) == git('rev-parse', 'HEAD'):
        return None
    if bump == 'security':
        # Never sweep pending application changes into an automatic patch.
        if git('diff', '--name-only', latest, 'HEAD', '--', '.', ':(exclude).github/**').splitlines() != ['composer.json']:
            return None
        if not exclusions_only(json.loads(git('show', latest + ':composer.json')),
                               json.loads(Path('composer.json').read_text())):
            return None
        bump = 'patch'
    index = ['major', 'minor', 'patch'].index(bump)
    version = list(map(int, latest.split('.')))
    version[index] += 1
    version[index + 1:] = [0] * (2 - index)
    return '.'.join(map(str, version))


if __name__ == '__main__':
    version = next_version(os.environ['BUMP'])
    if version:
        print(f'version={version}')
