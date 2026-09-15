"""
This module encapsulates message data
"""

from datetime import datetime
from hl7_tea.core.path_helper import HL7Path
from hl7_tea.core.segment import Segment
class Message:
    """ Represents an HL7v2 message """
    def __init__(self, msg: str = None):
        self.segments = []  # list of Segments
        if msg is not None:
            msg = msg.replace('\n', '\r').replace('\r\r', '\r').strip()
            for line in msg.split('\r'):
                parts = line.split('|')
                seg = parts[0]
                self.segments.append(Segment(seg, parts[1:]))

        self.promotions = {}  # Example: {'message_type': 'MSH-9.1'}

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
        parts = line.strip().split('|')
        segment_name = parts.pop(0)
        self.segments.append(Segment(segment_name, parts))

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
            new_value = '~'.join(new_value)

        if not isinstance(new_value, str):
            raise TypeError("Invalid type for new_value. "
                    f"It is supposed to be a str or a list but it is a {type(new_value)}")
        hp = HL7Path(path)
        if hp.is_subfield and '^' in new_value:
            raise ValueError('Since your path is a subfield path, your value must not contain "^".')

        if not self.has_segment(hp.seg_name):
            self.segments.append(Segment(hp.seg_name, ['']))

        for seg in self.segments:
            if seg.name != hp.seg_name:
                continue
            seg.set_field(path, new_value, repetition_index)


    @property
    def content(self):
        """ returns string content of the message """
        lines = []
        for seg in self.segments:
            joined_parts = '|'.join(seg.fields)
            lines.append(f'{seg.name}|{joined_parts}')
        return '\r'.join(lines)

    def __repr__(self):
        return self.content.replace('\r', '\r\n')


    def promote(self, values: dict):
        """ Introduces a custom attribute given in a dict
        """
        self.promotions.update(values)

    def get_promotion(self, key):
        """ returns the value of the promoted key """
        return self.get_field_one(self.promotions[key])

    def get_patient_age(self, today: datetime=datetime.today()):
        """ Retrieves patient's age from PID segment """
        pid7 = self.get_field_one('PID-7')
        if not pid7.isnumeric():
            return None

        dob = datetime.strptime(pid7, '%Y%m%d')
        age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
        return age
