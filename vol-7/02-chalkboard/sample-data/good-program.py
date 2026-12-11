# A hand-written example of what the model should produce for "How does a hash map find a key so fast?"
# The contract: STEPS is a list of dicts, draw(i, ax) draws the picture after step i (counting from 0).
import matplotlib.patches as patches

BUCKETS = 8
KEYS = {"tea": 21, "mug": 6, "pot": 13}   # invented hash values, so the arithmetic is easy to follow

STEPS = [
    {"title": "The key becomes a number",
     "question": "Does the same key always give the same number?", "answer": "yes"},
    {"title": "The number picks a bucket: 21 mod 8 = 5",
     "question": "With 8 buckets, which bucket does a hash of 13 go in?", "answer": "5"},
    {"title": "Two keys, one bucket: a collision",
     "question": "Which two keys collided?", "answer": "tea and pot"},
    {"title": "Inside the bucket, compare keys",
     "question": "How many keys did we compare to find pot?", "answer": "2"},
]


def draw(i, ax):
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6)
    ax.axis("off")
    ax.set_title(STEPS[i]["title"])
    ax.text(0.2, 5.2, '"tea"  ->  hash()  ->  21', fontsize=13)
    if i >= 1:
        for b in range(BUCKETS):
            ax.add_patch(patches.Rectangle((0.5 + b * 1.1, 1.5), 1, 1, fill=False))
            ax.text(0.9 + b * 1.1, 1.1, str(b), fontsize=10)
        ax.text(6.2, 2.8, "tea", fontsize=12, color="tab:blue")
    if i >= 2:
        ax.text(0.2, 4.5, '"pot"  ->  hash()  ->  13,  13 mod 8 = 5', fontsize=13)
        ax.text(6.2, 3.3, "pot", fontsize=12, color="tab:red")
    if i >= 3:
        ax.text(0.2, 0.3, 'looking for "pot": bucket 5 holds [tea, pot], tea? no. pot? yes.', fontsize=12)
