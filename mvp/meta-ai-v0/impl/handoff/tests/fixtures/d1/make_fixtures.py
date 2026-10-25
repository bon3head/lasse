"""Regenerates the synthetic D1 fixtures (needs reportlab). Output is committed."""

import hashlib
import json
from pathlib import Path

from reportlab.pdfgen import canvas

HERE = Path(__file__).resolve().parent

PAGES = [
    [
        "Fixture Net: A Tiny Classifier",
        "Abstract",
        "We propose Fixture Net, a small image classifier that is easy to train and evaluate.",
        "Our method achieves 76.1% top-1 accuracy on the ToyNet dataset with a single CPU in",
        "two hours. We show that training is stable across seeds.",
        "1 Introduction",
        "Image classification is a core task. We introduce a simple baseline and release code",
        "at github.com/org/fixture so that results can be checked.",
    ],
    [
        "4.1 Main results",
        "Table 2 reports top-1 accuracy of 76.1% for Fixture Net on the ToyNet dataset.",
        "Our model improves accuracy by 2.3% over the baseline.",
        "Table 2: Classification results on ToyNet.",
        "Model Top-1 Top-5",
        "ResNet-50 75.3 92.8",
        "Fixture Net 76.1 93.4",
    ],
    [
        "5 Limitations",
        "We only test on one dataset. A prior report of 76.4 was later withdrawn.",
        "References",
        "[1] A. Author. A prior paper. 2020.",
    ],
]

PAPER = {
    "id": "2401.00001",
    "version": 1,
    "title": "Fixture Net: A Tiny Classifier",
    "authors": ["Ada Lovelace"],
    "abstract": "We propose Fixture Net.",
    "categories": ["cs.LG"],
    "listed_at": "2026-01-15T12:00:00+00:00",
    "sources": {"arxiv": {"url": "https://arxiv.org/abs/2401.00001", "fetched_at": "2026-01-15T12:00:00+00:00"},
                "hf": None, "openalex": None, "s2": None},
    "repo_ids": ["org/allow-repo", "org/block-repo", "org/flag-repo"],
    "embedding_ref": None,
}


def _repo(rid, spdx, state):
    return {"id": rid, "url": "https://github.com/" + rid, "spdx": spdx, "license_state": state,
            "stars": 5, "default_branch": "main", "languages": ["Python"],
            "fetched_at": "2026-01-15T12:00:00+00:00"}


REPOS = {
    "allow": _repo("org/allow-repo", "MIT", "allow"),
    "block": _repo("org/block-repo", None, "block"),
    "flag": _repo("org/flag-repo", "GPL-3.0", "flag"),
}

COPIED_SENTENCE = "We propose Fixture Net, a small image classifier that is easy to train and evaluate."

REPO_FILES = {
    "org/allow-repo": {
        "README.md": "# allow\n\n| model | top1 |\n|---|---|\n| fixture | 76.1 |\n\n```\npython eval.py\n```\n\nPre-trained checkpoint: see releases.\n",
        "requirements.txt": "numpy==1.26.0\n",
        "train.py": "def train():\n    return 0\n",
        "eval.py": "def evaluate():\n    return 0\n",
    },
    "org/block-repo": {
        "README.md": "# block\n\n" + COPIED_SENTENCE.replace(" a small", "\na small") + "\n\n```\nsecret_function_call(argument_one, argument_two, argument_three)\n```\n",
        "main.py": "def secret_function_call(argument_one, argument_two, argument_three):\n    return argument_one + argument_two + argument_three\n",
    },
    "org/flag-repo": {
        "README.md": "# flag\n\nA GPL implementation of the method with a very long descriptive sentence about training.\n",
        "train.py": "def gpl_training_loop_with_a_long_distinctive_name(model, data, optimizer):\n    pass\n",
    },
}


def write_pdf(path):
    c = canvas.Canvas(str(path), pagesize=(612, 792), invariant=1, pageCompression=0)
    for lines in PAGES:
        y = 740
        for line in lines:
            c.drawString(50, y, line)
            y -= 18
        c.showPage()
    c.save()


def write_words_only(path):
    c = canvas.Canvas(str(path), pagesize=(612, 792), invariant=1, pageCompression=0)
    c.drawString(50, 700, "Abstract")
    c.drawString(50, 680, "We study a thing in words only.")
    c.save()


def main():
    write_pdf(HERE / "fixture_paper.pdf")
    write_words_only(HERE / "words_only.pdf")
    (HERE / "paper.json").write_text(json.dumps(PAPER, indent=2, sort_keys=True) + "\n")
    (HERE / "repos.json").write_text(json.dumps(REPOS, indent=2, sort_keys=True) + "\n")
    (HERE / "repo_files.json").write_text(json.dumps(REPO_FILES, indent=2, sort_keys=True) + "\n")
    print(hashlib.sha256((HERE / "fixture_paper.pdf").read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
