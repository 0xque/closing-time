"""Render ten evaluated frames per clip and assemble independent timed GIFs."""
from pathlib import Path
import os
import subprocess
import tempfile
from PIL import Image
from rig import REVIEW

with tempfile.TemporaryDirectory(dir=REVIEW) as tmp:
    env=dict(os.environ,CAST_MOTION_FRAMES=tmp,ALSOFT_DRIVERS='null',SDL_AUDIODRIVER='dummy',OMP_NUM_THREADS='2')
    with (REVIEW/'motion.log').open('w') as log:
        subprocess.run(['blender','-b','-noaudio','-t','2','--factory-startup','--python-exit-code','1',
                        '-P',str(Path(__file__).with_name('review.py')),'--','mara','ben'],
                       env=env,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=240)
    for name in ('mara','ben'):
        for clip,seconds in [('Idle',4),('Walk',1),('Pay',1.8)]:
            imgs=[Image.open(Path(tmp)/f'{name}-{clip}-{i}.png').convert('RGB') for i in range(10)]
            imgs[0].save(REVIEW/f'{name}-{clip.lower()}.gif',save_all=True,append_images=imgs[1:],
                         duration=int(seconds*100),loop=0,disposal=2)
