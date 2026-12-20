"""
This module encapsulates segment data
"""

from hl7_tea.core.encoding_chars import EncodingChars
from hl7_tea.core.path_helper import HL7Path

class Segment:
    """ Represents an HL7 segment """
    def __init__(self, name: str, fields: list, encoding_chars: EncodingChars = None):
        self.name = name
        self.fields = fields
        self.encoding_chars = EncodingChars() if encoding_chars is None else encoding_chars

    def __getitem__(self, index: int):
        """ This allows us index segments with a 1-based index
        """
        if index < 1:
            raise ValueError("You must specify an index greater than or equal to 1.")
        return self.fields[index-1]

    def get_field_all(self, path: str) -> list:
        """ retrieves a list of values given a field path """
        hp = HL7Path(path)
        res = []
        if self.name == 'MSH' and hp.field <= 1 and hp.is_subfield:
            raise ValueError('MSH-1 and MSH-2 do not have component paths.')
        if self.name == 'MSH' and not hp.is_subfield:
            if hp.field == 0:
                return [self.encoding_chars.field_separator]
            if hp.field == 1:
                return self.fields[:1]
        if not hp.is_subfield:
            if hp.field <= len(self.fields):
                val = self.fields[hp.field - 1]
                for repetition in val.split(self.encoding_chars.field_repeat_seperator):
                    res.append(repetition)
        else:
            if hp.field <= len(self.fields):
                field_val = self.fields[hp.field - 1]
                for fv in field_val.split(self.encoding_chars.field_repeat_seperator):
                    subs = fv.split(self.encoding_chars.component_separator)
                    if hp.subfield <= len(subs):
                        val = subs[hp.subfield - 1]
                        if hp.subcomponent is not None:
                            subcomponents = val.split(self.encoding_chars.sub_component_separator)
                            if hp.subcomponent > len(subcomponents):
                                continue
                            val = subcomponents[hp.subcomponent - 1]
                        res.append(val)
        return res

    def get_field_one(self, path: str) -> str:
        """ this path does not contain the segment name so it should be like 1.2
        """
        if not isinstance(path, str):
            raise ValueError('The path parameter must be a string.')

        if '-' not in path:
            path = f'{self.name}-{path}'
        res = self.get_field_all(path)
        if res is not None and len(res) > 0:
            return res[0]
        return None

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
        if self.name == 'MSH' and hp.field <= 1:
            raise ValueError('MSH-1 and MSH-2 cannot be changed after parsing.')
        if hp.is_subfield and self.encoding_chars.component_separator in new_value:
            raise ValueError('Since your path is a subfield path, your value must not contain '
                             f'{self.encoding_chars.component_separator!r}.')
        if hp.subcomponent is not None and self.encoding_chars.sub_component_separator in new_value:
            raise ValueError('A subcomponent value must not contain '
                             f'{self.encoding_chars.sub_component_separator!r}.')

        field = self.fields[hp.field - 1] if hp.field <= len(self.fields) else ''
        if repetition_index is not None and repetition_index > len(
                field.split(self.encoding_chars.field_repeat_seperator)):
            raise ValueError(f'Invalid repetition_index={repetition_index}')
        while hp.field > len(self.fields):
            self.fields.append('')
        repetitions = []
        rep_ind = 1
        for rep in field.split(self.encoding_chars.field_repeat_seperator):
            if repetition_index is not None and rep_ind != repetition_index:
                rep_ind += 1
                repetitions.append(rep)  # keep the old value
                continue

            if hp.is_subfield:
                subfields = rep.split(self.encoding_chars.component_separator)
                while hp.subfield > len(subfields):
                    subfields.append('')
                if hp.subcomponent is not None:
                    subcomponents = subfields[hp.subfield - 1].split(self.encoding_chars.sub_component_separator)
                    while hp.subcomponent > len(subcomponents):
                        subcomponents.append('')
                    subcomponents[hp.subcomponent - 1] = new_value
                    subfields[hp.subfield - 1] = self.encoding_chars.sub_component_separator.join(subcomponents)
                else:
                    subfields[hp.subfield - 1] = new_value
                repetitions.append(self.encoding_chars.component_separator.join(subfields))

            else:
                repetitions.append(new_value)

            rep_ind += 1

        self.fields[hp.field - 1] = self.encoding_chars.field_repeat_seperator.join(repetitions)

    def remove_field(self, path: str, repetition_index=None):
        """ removes a field or sub-field given the field path
        """
        hp = HL7Path(path)
        if self.name == 'MSH' and hp.field <= 1:
            raise ValueError('MSH-1 and MSH-2 cannot be removed.')
        if hp.field < 1 or hp.field > len(self.fields):
            raise ValueError(f'Invalid path: {path}')
        if not hp.is_subfield and repetition_index is None:
            del self.fields[hp.field-1]
            return

        repeated = self.fields[hp.field-1].split(self.encoding_chars.field_repeat_seperator)
        if repetition_index is not None and not 1 <= repetition_index <= len(repeated):
            raise ValueError(f'Invalid repetition_index={repetition_index}')
        if not hp.is_subfield:
            del repeated[repetition_index - 1]
        else:
            for index, field in enumerate(repeated):
                if repetition_index is not None and index != repetition_index - 1:
                    continue
                subfields = field.split(self.encoding_chars.component_separator)
                if hp.subfield <= len(subfields):
                    if hp.subcomponent is None:
                        del subfields[hp.subfield - 1]
                    else:
                        subcomponents = subfields[hp.subfield - 1].split(
                            self.encoding_chars.sub_component_separator)
                        if hp.subcomponent <= len(subcomponents):
                            del subcomponents[hp.subcomponent - 1]
                        subfields[hp.subfield - 1] = self.encoding_chars.sub_component_separator.join(
                            subcomponents)
                repeated[index] = self.encoding_chars.component_separator.join(subfields)
        self.fields[hp.field-1] = self.encoding_chars.field_repeat_seperator.join(repeated)

    def __repr__(self):
        separator = self.encoding_chars.field_separator
        return f'{self.name}{separator}{separator.join(self.fields)}'
