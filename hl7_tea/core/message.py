"""
This module encapsulates message data
"""

from datetime import datetime
import re
from hl7_tea.core.encoding_chars import EncodingChars
from hl7_tea.core.path_helper import HL7Path
from hl7_tea.core.segment import Segment
class Message:
    """ Represents an HL7v2 message """
    def __init__(self, msg: str = None, must_validate: bool = False):
        self.segments = []  # list of Segments
        self.encoding_chars = EncodingChars()
        self.must_validate = must_validate
        self.parse(msg)

    def parse(self, msg):
        """ Parse the HL7 message string into segments and fields. """
        if msg is not None:
            msg = msg.replace('\n', '\r').replace('\r\r', '\r').strip()
            if msg.startswith('MSH') and len(msg) > 3 and msg[3] != '\r':
                self._set_msh_encoding(msg.split('\r', 1)[0])
            for line in msg.split('\r'):
                parts = line.split(self.encoding_chars.field_separator)
                seg = parts[0]
                self.segments.append(Segment(seg, parts[1:], self.encoding_chars))

        self.promotions = {}  # Example: {'message_type': 'MSH-9.1'}
        if self.must_validate:
            errors = self.validate()
            if errors:
                raise ValueError('; '.join(errors))

    def _set_msh_encoding(self, line: str):
        separator = line[3]
        encoding = line[4:].split(separator, 1)[0]
        if len(encoding) < 4:
            raise ValueError('MSH-2 must contain at least four encoding characters.')
        self.encoding_chars = EncodingChars(separator + encoding[:4])


    def validate(self) -> list[str]:
        """ Return structural errors; this does not validate an HL7 message profile. """
        errors = []
        if not self.segments or self.segments[0].name != 'MSH':
            errors.append('segment 1: expected MSH')
        for index, segment in enumerate(self.segments, 1):
            if re.fullmatch(r'[A-Z][A-Z0-9]{2}', segment.name) is None:
                errors.append(f'segment {index}: invalid segment name')
            if index > 1 and segment.name == 'MSH':
                errors.append(f'segment {index}: unexpected MSH')
        if self.segments and self.segments[0].name == 'MSH':
            fields = self.segments[0].fields
            encoding = fields[0] if fields else ''
            if len(encoding) not in (4, 5):
                errors.append('segment 1: MSH-2 must contain four or five encoding characters')
            separators = self.encoding_chars.field_separator + encoding
            if (len(set(separators)) != len(separators)
                    or any(char.isspace() or not char.isprintable() for char in separators)):
                errors.append('segment 1: separators must be distinct printable non-whitespace characters')
            if len(encoding) >= 4 and (
                    encoding[:4] != self.encoding_chars.component_separator + self.encoding_chars.field_repeat_seperator
                    + self.encoding_chars.escape_character + self.encoding_chars.sub_component_separator):
                errors.append('segment 1: MSH-2 does not match message encoding')
        return errors

    def _escape_codes(self):
        codes = {
            self.encoding_chars.field_separator: 'F', self.encoding_chars.component_separator: 'S',
            self.encoding_chars.field_repeat_seperator: 'R', self.encoding_chars.escape_character: 'E',
            self.encoding_chars.sub_component_separator: 'T',
        }
        if len(codes) != 5:
            raise ValueError('Message separators must be distinct for escape handling.')
        return codes

    def escape_value(self, value: str) -> str:
        """ Encode delimiter characters in a single primitive value. """
        codes = self._escape_codes()
        return ''.join(f'{self.encoding_chars.escape_character}{codes[char]}{self.encoding_chars.escape_character}'
                       if char in codes else char for char in value)

    def unescape_value(self, value: str) -> str:
        """ Decode F, S, R, E and T escape sequences in a primitive value. """
        codes = {code: char for char, code in self._escape_codes().items()}
        result = []
        index = 0
        while index < len(value):
            if value[index] != self.encoding_chars.escape_character:
                result.append(value[index])
                index += 1
                continue
            end = value.find(self.encoding_chars.escape_character, index + 1)
            if end < 0:
                raise ValueError('Unterminated HL7 escape sequence.')
            code = value[index + 1:end]
            if code not in codes:
                raise ValueError(f'Unsupported HL7 escape sequence: {code!r}')
            result.append(codes[code])
            index = end + 1
        return ''.join(result)

    def get_message_id(self):
        """ Retrieves the message control ID from MSH-10 """
        return self.get_field_one('MSH-10')
    
    def transform(self, specs: dict):
        """ transforms the passed in Message based on the dictionary which
        has the field path and values as the key and values"""
        from . import transformer
        transformer.transform(self, specs)

    def has_segment(self, name: str) -> bool:
        """ Determines whether the given segment name exists in the message """
        for seg in self.segments:
            if seg.name == name:
                return True
        return False

    def get_segments(self, name: str) -> list[Segment]:
        """ Gets a list of Segments with a given segment name """
        return [seg for seg in self.segments if seg.name == name]

    def remove_segment(self, segment_name: str, del_ind: int = None):
        """ removes all segments matching the segment name
        del_ind is an optional zero-based index parameter. It that can be used to delete a specific
        repetition of the segment
        """
        seg_ind = 0
        for ind in range(len(self.segments) - 1, -1, -1):
            seg = self.segments[ind]
            if seg.name == segment_name:
                if del_ind is not None:
                    if del_ind == seg_ind:
                        del self.segments[ind]
                        return
                    seg_ind += 1
                else:
                    del self.segments[ind]

    def add_segment(self, line: str):
        """ Given a segment line as string, it adds it to the Message object
        """
        line = line.strip()
        if not self.segments and line.startswith('MSH') and len(line) > 3:
            self._set_msh_encoding(line)
        parts = line.split(self.encoding_chars.field_separator)
        segment_name = parts.pop(0)
        self.segments.append(Segment(segment_name, parts, self.encoding_chars))

    def get_field_all(self, path: str) -> list:
        """ retrieves a list of values given a field path """
        hp = HL7Path(path)
        res = []
        for seg in self.segments:
            if seg.name == hp.seg_name:
                for val in seg.get_field_all(path):
                    res.append(val)
        return res

    def get_field_one(self, path: str) -> str:
        """ retrieves a field value given its path """
        hp = HL7Path(path)
        for seg in self.segments:
            if seg.name == hp.seg_name:
                return seg.get_field_one(path)
        return None

    def remove_field(self, path: str,
                     segment_repetition_index: int=None,
                     field_repetition_index: int=None):
        """ removes a field """
        hp = HL7Path(path)
        seg_ind = 0
        for seg in self.segments:
            if seg.name == hp.seg_name:
                if segment_repetition_index is not None:
                    if segment_repetition_index == seg_ind:
                        seg.remove_field(path, field_repetition_index)
                else:
                    seg.remove_field(path, field_repetition_index)
                seg_ind += 1

    def set_field(self, path: str, new_value: str, repetition_index=None):
        """ sets a field value given its path
        for repeating fields you can specify repetition_index """
        if repetition_index is not None and repetition_index < 1:
            raise ValueError(f"Invalid repetition_index={repetition_index}. "
                             "It must be greater than zero.")

        if isinstance(new_value, list):
            new_value = self.encoding_chars.field_repeat_seperator.join(new_value)

        if not isinstance(new_value, str):
            raise TypeError("Invalid type for new_value. "
                    f"It is supposed to be a str or a list but it is a {type(new_value)}")
        hp = HL7Path(path)
        if hp.seg_name == 'MSH' and hp.field <= 1:
            raise ValueError('MSH-1 and MSH-2 cannot be changed after parsing.')
        if hp.is_subfield and self.encoding_chars.component_separator in new_value:
            raise ValueError('Since your path is a subfield path, your value must not contain '
                             f'{self.encoding_chars.component_separator!r}.')

        if not self.has_segment(hp.seg_name):
            if repetition_index is not None and repetition_index > 1:
                raise ValueError(f'Invalid repetition_index={repetition_index}')
            self.segments.append(Segment(hp.seg_name, [''], self.encoding_chars))

        for seg in self.segments:
            if seg.name != hp.seg_name:
                continue
            seg.set_field(path, new_value, repetition_index)


    @property
    def content(self):
        """ returns string content of the message """
        separator = self.encoding_chars.field_separator
        return '\r'.join(f'{seg.name}{separator}{separator.join(seg.fields)}'
                         for seg in self.segments)

    def __repr__(self):
        return self.content.replace('\r', '\r\n')


    def promote(self, values: dict):
        """ Introduces a custom attribute given in a dict
        """
        self.promotions.update(values)

    def get_promotion(self, key):
        """ returns the value of the promoted key """
        return self.get_field_one(self.promotions[key])

    def get_patient_age(self, today: datetime=None):
        """ Retrieves patient's age from PID segment """
        pid7 = self.get_field_one('PID-7')
        if pid7 is None or not pid7.isnumeric():
            return None

        if today is None:
            today = datetime.today()
        dob = datetime.strptime(pid7, '%Y%m%d')
        age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
        return age
