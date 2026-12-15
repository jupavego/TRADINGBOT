"""T125: el *bundle* de las ramas sin subir se crea aunque la carpeta de la copia sea relativa.

`copia_externa.ps1` corre desde `v2/` con la carpeta de copias por defecto (`backups`, relativa),
pero `git` corre en la raíz del clon (`git -C`): con la ruta relativa el *bundle* fallaba cada
noche («Unable to create …/backups/…/ramas_solo_locales.bundle.lock») y la copia externa salía
OK sin las ramas que solo existen en el equipo.
"""

from pathlib import Path

import pytest

from eim.continuity import extras
from eim.data.share_git import available
from tests.continuity.helpers import repo, run

pytestmark = pytest.mark.skipif(not available(), reason="git no disponible")


def test_bundle_of_local_only_branches_with_a_relative_destination(tmp_path, monkeypatch):
    clone, _ = repo(tmp_path)
    run("checkout", "-q", "-b", "trabajo", cwd=clone)
    (clone / "v2" / "x.py").write_text("x = 2\n", encoding="utf-8")
    run("commit", "-qam", "solo aquí", cwd=clone)
    head = run("rev-parse", "HEAD", cwd=clone).strip()
    monkeypatch.chdir(clone / "v2")                  # como el guion: Push-Location v2
    dest = Path("backups") / ".continuity" / "extras-eim_prueba"
    notes = extras.collect(dest, clone / "v2", clone / "v2" / "data", tmp_path / "home")
    assert "bundle de 1 rama(s) sin subir" in notes, notes
    assert not any(n.startswith("bundle fallido") for n in notes)
    bundle = clone / "v2" / dest / "git" / "ramas_solo_locales.bundle"
    assert bundle.is_file()
    heads = run("bundle", "list-heads", str(bundle), cwd=clone)
    assert f"{head} refs/heads/trabajo" in heads
    assert "bundle de 1 rama(s)" in (bundle.parent / "estado.txt").read_text(encoding="utf-8")
    assert not (clone / "backups").exists()          # nada fuera de `v2/`
