"""Numbered episode folders and Unicode-safe OpenCV image paths on Windows."""
from pathlib import Path
import re


def resolve_blue_episode(root, number):
    """Resolve the ten renamed historical blue recordings on local/server copies."""
    if not isinstance(number, int) or isinstance(number, bool) or not 1 <= number <= 10:
        raise ValueError('Historical blue episode number must be 1..10.')
    root = Path(root)
    renamed = root/f'layoutblue{number}'
    return renamed if renamed.is_dir() else root/f'영상{number}'


# Two-camera recordings (capture.py --external-serial) keep each camera in its own folder;
# one-camera recordings keep rgb/ + frames.jsonl at the top as before. Mirobot_data/W11/multicamera_dataset.md
WRIST_FOLDER, EXTERNAL_FOLDER = 'wrist_camera', 'external_camera'


def wrist_dir(episode):
    """Folder holding the wrist camera's rgb/, frames.jsonl and color_profile.json."""
    episode = Path(episode)
    return episode/WRIST_FOLDER if (episode/WRIST_FOLDER).is_dir() else episode


def external_dir(episode):
    """Folder of the fixed external camera, or None for a one-camera recording."""
    folder = Path(episode)/EXTERNAL_FOLDER
    return folder if folder.is_dir() else None


def clear_take(episode):
    """RESET: delete the discarded take's PNGs and frames.jsonl so recording restarts at frame 0.

    robot.jsonl keeps its capture_reset marks; prepare uses only the take after the last one.
    """
    episode = Path(episode)
    for png in (episode/'rgb').glob('*.png'):
        png.unlink()
    (episode/'frames.jsonl').unlink(missing_ok=True)


TRIAL_NAME = re.compile(r'T([0-9]+)_(red|green|blue)')  # two-camera trials: T1_red, T1_green, T1_blue


def trial_numbers(root):
    """{trial number: set of colours} for the T<n>_<colour> folders directly under root."""
    found = {}
    root = Path(root)
    for child in (root.iterdir() if root.is_dir() else ()):
        m = TRIAL_NAME.fullmatch(child.name)
        if m and child.is_dir():
            found.setdefault(int(m.group(1)), set()).add(m.group(2))
    return found


def compact_trials(root, say=print, start=1):
    """Close gaps left by deleted trials: when no T<n>_* folder is left, later trials move down by one.

    Only whole trials move, in increasing order, so a target name is always free. layout.json's layout_id
    follows the folder, and each rename is appended to <root>/renumber_history.jsonl. A trial with only
    some colours deleted keeps its number; next_trial_name() fills that colour again.
    start: numbering begins at T<start>; trials below it are left alone (11/17: T31– in a new week folder).
    """
    import json
    from datetime import datetime
    root = Path(root)
    moves = []
    found = {n: c for n, c in trial_numbers(root).items() if n >= start}
    for new, old in enumerate(sorted(found), start=start):
        if new == old:
            continue
        for colour in sorted(found[old]):
            source, target = root/f'T{old}_{colour}', root/f'T{new}_{colour}'
            try:
                source.rename(target)
            except OSError as error:
                raise OSError(f'Cannot rename {source.name} -> {target.name} ({error}). Close Explorer windows, '
                              'video players or terminals using that folder and run again.') from error
            layout = target/'layout.json'
            if layout.is_file():
                doc = json.loads(layout.read_text(encoding='utf-8'))
                doc['layout_id'] = f'T{new}'
                layout.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding='utf-8')
            moves.append(dict(old=source.name, new=target.name))
            say(f'renumber: {source.name} -> {target.name}')
    if moves:
        with (root/'renumber_history.jsonl').open('a', encoding='utf-8') as log:
            log.write(json.dumps(dict(at=datetime.now().astimezone().isoformat(timespec='seconds'),
                                      moves=moves)) + '\n')
    return moves


def next_trial_name(root, colour, start=1):
    """Smallest T<n>_<colour> (n >= start) that does not exist: refills a deleted colour, else the next new trial."""
    numbers = trial_numbers(root)
    n = start
    while colour in numbers.get(n, ()):
        n += 1
    return f'T{n}_{colour}'


def reserve_trial(root, colour, say=print, start=1):
    """Compact deleted trials, then create (atomically) the next T<n>_<colour> folder (n >= start) under root."""
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    compact_trials(root, say, start)
    while True:
        name = next_trial_name(root, colour, start)
        n = int(TRIAL_NAME.fullmatch(name).group(1))
        others = sorted(trial_numbers(root).get(n, ()))
        try:
            (root/name).mkdir()
        except FileExistsError:
            continue
        if others:
            say(f'trial: {name} - T{n} already has {", ".join(others)}; the blocks must be placed as in T{n}')
        else:
            say(f'trial: {name} (new trial T{n})')
        return root/name


def renumber_main():
    import argparse
    p = argparse.ArgumentParser(description='Close the gaps in T<n>_<colour> trial numbers under a folder.')
    p.add_argument('root', type=Path, help='e.g. Mirobot_data/W11')
    a = p.parse_args()
    if not compact_trials(a.root):
        print('nothing to renumber:',
              ', '.join(f'T{n} {sorted(c)}' for n, c in sorted(trial_numbers(a.root).items())) or 'no trials')


def reserve_episode(root):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    numbers = [int(m.group(1)) for child in root.iterdir()
               if (m := re.fullmatch(r'(?:영상|layoutblue)([0-9]+)', child.name))]
    number = max(numbers, default=0) + 1
    while True:
        episode = root / f'영상{number}'
        try:
            episode.mkdir()  # Atomic reservation; another recorder cannot overwrite it.
            return episode
        except FileExistsError:
            number += 1


def read_image(path):
    import cv2
    import numpy as np
    return cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_COLOR)


def write_image(path, image):
    import cv2
    ok, encoded = cv2.imencode(Path(path).suffix, image)
    if not ok:
        raise OSError(f'Image encoding failed: {path}')
    encoded.tofile(path)


if __name__ == '__main__':
    renumber_main()
