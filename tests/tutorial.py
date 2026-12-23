"""Apply the final exercise to a disposable copy of the checked-out application."""

import re
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

from browser import server

SOURCE = Path(__file__).resolve().parents[1]


def add_line(file, marker, text):
    source = file.read_text()
    assert source.count(marker) == 1
    line = next(line for line in source.splitlines() if marker in line)
    indent = line[: len(line) - len(line.lstrip())]
    file.write_text(source.replace(line, f'{line}\n{indent}{text.strip()}'))


def exercise(project):
    for name in ('app', 'public'):
        shutil.copytree(SOURCE / name, project / name)
    for name in ('workspace.blood', 'package.lock', 'plasma.json'):
        shutil.copyfile(SOURCE / name, project / name)
    guide = (SOURCE / 'TUTORIAL.md').read_text()
    route, action, test = re.findall(r'```blood\n(.*?)```', guide, re.DOTALL)
    add_line(project / 'app/main.blood', 'item.add("GET", "/data"', route)
    add_line(project / 'app/actions.blood', '"albums.item.data" =>', action)
    (project / 'app/label_tests.blood').write_text(test)
    for cmd in ('test', 'build'):
        subprocess.run(['plasma', cmd], cwd=project, check=True, timeout=600)
    with (
        server(project / 'check.sqlite', project) as base,
        urlopen(base + '/albums/8/label', timeout=5) as response,
    ):
        assert response.status == 200
        assert response.headers.get_content_type() == 'text/plain'
        assert response.read() == b'The Low Suns / Afterglow (1979)'


if __name__ == '__main__':
    with TemporaryDirectory(prefix='sleeve-lesson-') as folder:
        exercise(Path(folder))
        print('All tutorial snippets passed on the native server.')
