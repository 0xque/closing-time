"""Import and exercise the GLBs in a temporary isolated Godot project."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from rig import ASSETS, OUT, REVIEW, ROOT

with tempfile.TemporaryDirectory(dir=REVIEW,prefix='isolated-') as tmp:
    sandbox=Path(tmp)
    project=sandbox/'project'
    project.mkdir()
    (project/'project.godot').write_text('config_version=5\n[application]\nconfig/name="Cast Proof"\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n')
    inputs=project/'assets/models/characters/original'
    inputs.mkdir(parents=True)
    for source in (ASSETS/'original').glob('*.glb'): shutil.copyfile(source,inputs/source.name)
    for source in OUT.glob('*.glb'): shutil.copyfile(source,project/source.name)
    shutil.copyfile(ROOT/'tests/original_characters_tests.gd',project/'original_tests.gd')
    shutil.copyfile(Path(__file__).with_name('proof.gd'),project/'proof.gd')
    env={**os.environ,**{'XDG_'+key+'_HOME':str(sandbox/key) for key in ['DATA','CACHE','CONFIG','STATE']}}
    args=['godot','--headless','--single-threaded-scene','--max-fps','30','--path',str(project)]
    with (REVIEW/'godot.log').open('w') as log:
        for extra in [['--import'],['--script','res://original_tests.gd'],['--script','res://proof.gd']]:
            subprocess.run(args+extra,env=env,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=120)
