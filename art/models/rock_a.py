"""Rock A: a weathered block of layered sandstone, about 1.1 m wide, with two pieces broken off."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from rocks import rock

rock('rock_a', 'Rock A', 1.1, 0.9, 3)
