"""
This module encapsulates segment data
"""

from hl7_tea.core.path_helper import HL7Path

class Segment:
    """ Represents an HL7 segment """
    def __init__(self, name: str, fields: list):
        self.name = name
        self.fields = fields  # each row can have "~" and "^" because it is the whole segment except for the segment name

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
        if not hp.is_subfield:
            if hp.field <= len(self.fields):
                val = self.fields[hp.field - 1]
                for repetition in val.split('~'):
                    res.append(repetition)
        else:
            if hp.field <= len(self.fields):
                field_val = self.fields[hp.field - 1]
                for fv in field_val.split('~'):
                    subs = fv.split('^')
                    if hp.subfield <= len(subs):
                        val = subs[hp.subfield - 1]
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
            new_value = '~'.join(new_value)

        if not isinstance(new_value, str):
            raise TypeError("Invalid type for new_value. "
                    f"It is supposed to be a str or a list but it is a {type(new_value)}")
        hp = HL7Path(path)
        if hp.is_subfield and '^' in new_value:
            raise ValueError('Since your path is a subfield path, your value must not contain "^".')

        while hp.field > len(self.fields):
            self.fields.append('')

        field = self.fields[hp.field - 1]
        repetitions = []
        rep_ind = 1
        for rep in field.split('~'):
            if repetition_index is not None and rep_ind != repetition_index:
                rep_ind += 1
                repetitions.append(rep)  # keep the old value
                continue

            if hp.is_subfield:
                subfields = rep.split('^')
                while hp.subfield > len(subfields):
                    subfields.append('')
                subfields[hp.subfield - 1] = new_value
                repetitions.append('^'.join(subfields))

            else:
                repetitions.append(new_value)

            rep_ind += 1

        self.fields[hp.field - 1] = '~'.join(repetitions)

    def remove_field(self, path: str, repetition_index=None):
        """ removes a field or sub-field given the field path
        """
        hp = HL7Path(path)
        if hp.is_subfield:
            if hp.field < 1 or hp.field > len(self.fields):
                raise ValueError(f'Invalid path: {path}')

            new_fields = []
            repeated = self.fields[hp.field-1].split('~')
            if repetition_index is not None:
                if repetition_index<1 or repetition_index>=len(repeated):
                    raise ValueError(f'Invalid repetition_index={repetition_index}')
                repeated = [repeated[repetition_index]]

            for field in repeated:
                subfields = field.split('^')
                if 0 < hp.subfield <= len(subfields):
                    del subfields[hp.subfield - 1]
                new_fields.append('^'.join(subfields))
            self.fields[hp.field-1] = '~'.join(new_fields)
        else:
            if hp.field < 1 or hp.field > len(self.fields):
                raise ValueError(f'Invalid path: {path}')

            del self.fields[hp.field-1]

    def __repr__(self):
        body = '|'.join(self.fields)
        return f'{self.name}|{body}'
