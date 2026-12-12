"""Build all four Redline Legion walk scenes with Blender in background mode."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from feral_walks import build


if __name__ == '__main__':
    for gait in [
        ('Enforcer', -18, 30, .62, .21),
        ('Bastion', -20, 48, .58, .14),
        ('Reaper', -30, 26, .88, .26),
        ('Cyclops', 12, 40, .62, .20),
    ]:
        build(*gait, redline=True)
