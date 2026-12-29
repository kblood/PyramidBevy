"""Rock B: a weathered block of layered sandstone, about 2.0 m wide, with two pieces broken off."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from rocks import rock

rock('rock_b', 'Rock B', 2.0, 1.6, 8)
