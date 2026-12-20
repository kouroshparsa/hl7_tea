""" This is the core package for HL7 parsing """
def get_subfield(field: str, ind: int, component_separator: str = '^')-> str:
    """ gets a subfield from a field value """
    parts = field.split(component_separator)
    if ind < 1 or ind > len(parts):
        raise ValueError(f'Invalid index. It must be ≥1 and ≤{len(parts)}')
    return parts[ind-1]
