"""Great cobra guardian: the same animal and the same clips as cobra.py, at 2.2 times the size, black and gold."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..'))
from cobra import make

make('cobra_king', 'Great cobra guardian', 2.2, king=True)
