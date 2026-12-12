"""The private folder: `--context DIR`, else the folder FAMILY_PRIVATE_DIR names (the argument wins). Only its `eval/` subfolder is read,
and only one thing in it:

    eval/inputs/    files and folders the operator supplies, handed to `phase` as inputs after those on the command line
                    (an earlier ledger, a scorer's notes, outcomes and issues): the same hostile-input reading as any input

A link is never followed, a name that starts with a dot is left out, at most 100 entries are read, and what cannot be read is a note
that names the folder inside `eval/` and never a path of the machine. Nothing here is fetched from anywhere, nothing is written, and
a missing or unreadable folder is a note, never a crash.
"""

import os

INPUTS_CAP = 100


class Overlay:
    def __init__(self):
        self.used = False          # a private folder was named: what was read from it is private
        self.notes = []
        self.inputs = []           # the paths of eval/inputs/, in the order of their names

    def note(self, said):
        self.notes.append(said)


def resolve(argument, environ):
    """The private folder to read: the argument, else FAMILY_PRIVATE_DIR, else None."""
    chosen = argument if argument is not None else environ.get("FAMILY_PRIVATE_DIR")
    return chosen if isinstance(chosen, str) and chosen else None


def _folder(path):
    """True when path is a real folder (a link is not followed)."""
    return os.path.isdir(path) and not os.path.islink(path)


def load(folder):
    """The Overlay of a private folder (None: none was named). Nothing is refused; what cannot be read is a note."""
    overlay = Overlay()
    if folder is None:
        return overlay
    overlay.used = True
    if not os.path.isdir(folder):
        overlay.note("context: the private folder cannot be read, so nothing from it is used")
        return overlay
    base = os.path.join(folder, "eval")
    if not _folder(base):
        overlay.note("context: the private folder has no eval/ folder, so nothing from it is used")
        return overlay
    path = os.path.join(base, "inputs")
    if not os.path.lexists(path):
        return overlay
    if not _folder(path):
        overlay.note("context: eval/inputs is not a folder, so no private input is read")
        return overlay
    try:
        names = sorted(n for n in os.listdir(path) if not n.startswith("."))
    except OSError:
        overlay.note("context: eval/inputs cannot be read")
        return overlay
    for name in names:
        one = os.path.join(path, name)
        if os.path.islink(one) or not (os.path.isfile(one) or os.path.isdir(one)):
            overlay.note("context: an entry of eval/inputs is not a plain file or folder and is left out")
        elif len(overlay.inputs) >= INPUTS_CAP:
            overlay.note(f"context: eval/inputs holds more than {INPUTS_CAP} entries; the rest are not read")
            break
        else:
            overlay.inputs.append(one)
    return overlay
