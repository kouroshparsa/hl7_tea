""" This module provides functions for mapping HL7 message fields
and segments between source and destination messages.
"""
from typing import Callable
from copy import deepcopy
from hl7_tea import Message, Segment
from hl7_tea.core.path_helper import HL7Path


def _prepare_mapping(src: Message, dst: Message):
    if not dst.segments:
        dst.encoding_chars = src.encoding_chars
    elif src.encoding_chars != dst.encoding_chars:
        raise ValueError('Cannot map between messages with different encoding characters.')


def _map_field(src, dst, path):
    hp = HL7Path(path)
    if hp.field > len(src.fields):
        return
    while hp.field > len(dst.fields):
        dst.fields.append('')
    source = src.fields[hp.field - 1]
    if not hp.is_subfield:
        dst.fields[hp.field - 1] = source
        return

    src_chars = src.encoding_chars
    repeat_separator = dst.encoding_chars.field_repeat_seperator
    repetitions = source.split(src_chars.field_repeat_seperator)
    target = dst.fields[hp.field - 1].split(repeat_separator)
    while len(target) < len(repetitions):
        target.append('')
    dst.fields[hp.field - 1] = repeat_separator.join(target)
    for index, repetition in enumerate(repetitions, 1):
        components = repetition.split(src_chars.component_separator)
        if hp.subfield > len(components):
            continue
        value = components[hp.subfield - 1]
        if hp.subcomponent is not None:
            subcomponents = value.split(src_chars.sub_component_separator)
            if hp.subcomponent > len(subcomponents):
                continue
            value = subcomponents[hp.subcomponent - 1]
        dst.set_field(path, value, index)


def direct_map(src: Message, dst: Message, paths: list):
    """ applies direct mapping from src to dst """
    _prepare_mapping(src, dst)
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

        fields = seg.fields[:1] if seg.name == 'MSH' else ['']
        new_seg = Segment(seg.name, fields, dst.encoding_chars)
        if seg.name in grouped_paths:
            for path in grouped_paths[seg.name]:
                if len(path) == 3:
                    new_seg = deepcopy(seg)
                elif path in ('MSH-1', 'MSH-2'):
                    continue
                else:
                    _map_field(seg, new_seg, path)
        dst.segments.append(new_seg)


def conditional_map(src: Message, dst: Message, path: str,
                    condition: Callable[[Message], bool]):
    """ performs a conditional mapping from src to dst with condition function """
    _prepare_mapping(src, dst)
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
            dst.set_field(path, dst.encoding_chars.field_repeat_seperator.join(to_be_mapped))
