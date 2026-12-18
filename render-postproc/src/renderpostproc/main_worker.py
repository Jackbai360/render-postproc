import pathlib, sys
root = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(root / 'lib'))
from _q import a15
a15.r1(*sys.argv[1:])
