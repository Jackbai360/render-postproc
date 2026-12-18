import pathlib, sys
root = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'lib'))
from _e import b13
b13.s1(*sys.argv[1:])
