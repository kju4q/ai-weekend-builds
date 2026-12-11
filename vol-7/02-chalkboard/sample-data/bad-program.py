# A planted bad program. The runner must refuse it before running a line.
# It has exactly three problems, on lines 3, 4 and 12.
import os
import socket
import matplotlib.patches as patches

STEPS = [{"title": "Looks harmless", "question": "Is it?", "answer": "no"}]


def draw(i, ax):
    ax.set_title(STEPS[i]["title"])
    open("/etc/hosts").read()  # harmless here, but a drawing never needs a file
