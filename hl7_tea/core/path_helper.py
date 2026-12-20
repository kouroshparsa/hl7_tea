"""
This module has the HL7Path class
"""
import re

class HL7Path:
    """ This class represents a path to retrieve an HL7v2 field or subfield """
    def __init__(self, path: str):
        """
        path format is MSH-9.2 or MSH-9 
        """
        self.path = path
        self.validate(path)

        self.seg_name, field_subfield = path.split('-')
        field = field_subfield
        self.subfield = None
        self.subcomponent = None
        if '.' in field_subfield:
            parts = field_subfield.split('.')
            field, subfield = parts[:2]
            try:
                self.subfield = int(subfield)
                if self.subfield < 1:
                    raise ValueError(f'Invalid subfield_val value {self.subfield}. '\
                                     'It should be >= 1.')
            except ValueError as e:
                raise ValueError(f'Invalid non-integer subfield {subfield}') from e
            if len(parts) == 3:
                self.subcomponent = int(parts[2])
                if self.subcomponent < 1:
                    raise ValueError(f'Invalid subcomponent {parts[2]}')

        try:
            self.field = int(field)
        except ValueError as e:
            raise ValueError(f'Invalid non-integer field {field}') from e

        if self.field < 1:
            raise ValueError(f'Invalid field value {self.field}. It should be >= 1.')

        if self.seg_name == 'MSH': # special case:
            self.field -= 1

    def validate(self, path: str):
        """ throws an exception when the given path is not a valid HL7v2 path """
        regex = re.compile(r'^[A-Z][A-Z0-9]{2}\-\d+(\.\d+){0,2}$')
        if regex.fullmatch(path) is None:
            raise ValueError(f'Invalid HL7 path {path}. It must be like AAA-1.3.2')


    @property
    def is_field(self) -> bool:
        """ indicates whether the path is a field path """
        return self.field is not None and self.subfield is None

    @property
    def is_subfield(self) -> bool:
        """ indicates whether the path is a subfield path """
        return self.subfield is not None

    def __repr__(self):
        return self.path
