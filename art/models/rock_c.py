"""Rock C: a weathered block of layered sandstone, about 3.0 m wide, with two pieces broken off."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from rocks import rock

rock('rock_c', 'Rock C', 3.0, 2.5, 13)
