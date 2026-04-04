from hl7_tea import Message, Segment
from typing import Callable
from copy import deepcopy


def direct_map(src: Message, dst: Message, paths: list):
    """ applies direct mapping from src to dst """
    grouped_paths = {}
    for path in set(paths):
        s = path[:3]
        if s in grouped_paths:
            grouped_paths[s].append(path)
        else:
            grouped_paths[s] = [path]

    for seg in src.segments:
        if seg.name not in grouped_paths:
            continue

        new_seg = Segment(seg.name, [''])
        if seg.name in grouped_paths:
            for path in grouped_paths[seg.name]:
                if len(path) == 3:
                    new_seg = deepcopy(seg)
                else:
                    new_seg.set_field(path, seg.get_field_all(path))
        dst.segments.append(new_seg)


def conditional_map(src: Message, dst: Message, path: str,
                    condition: Callable[[Message], bool]):
    """ performs a conditional mapping from src to dst with condition function """
    if len(path) == 3: # segment mapping:
        for seg in src.segments:
            if (seg.name == path) and condition(seg):
                dst.segments.append(deepcopy(seg))
    else: # field mapping
        to_be_mapped = []
        for field in src.get_field_all(path):
            if condition(field):
                to_be_mapped.append(field)
        if len(to_be_mapped) > 0:
            dst.set_field(path, '~'.join(to_be_mapped))
