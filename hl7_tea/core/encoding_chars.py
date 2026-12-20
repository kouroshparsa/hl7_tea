""" This module holds the HL7 delimiter characters of a message """
from dataclasses import dataclass


@dataclass
class EncodingChars:
    """ HL7 delimiters: the field separator followed by the four MSH-2 encoding characters """
    field_separator: str = '|'
    component_separator: str = '^'
    field_repeat_seperator: str = '~'
    escape_character: str = '\\'
    sub_component_separator: str = '&'

    def __init__(self, encoding: str = '|^~\\&'):
        if encoding is None or len(encoding) < 5:
            raise ValueError('Encoding must contain at least five characters.')
        self.field_separator = encoding[0]
        self.component_separator = encoding[1]
        self.field_repeat_seperator = encoding[2]
        self.escape_character = encoding[3]
        self.sub_component_separator = encoding[4]