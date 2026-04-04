"""
This module applies transofrmations on HL7 data
"""
import random
from datetime import datetime
import re
import names
from hl7_tea import Message


def transform(msg: Message, specs: dict):
    """ transforms the passed in Message based on the dictionary which
    has the field path and values as the key and values"""
    for path, new_val in specs.items():
        new_val = new_val.replace('{random_num}', get_random_six_digits())
        new_val = new_val.replace('{now.14}', get_current_date()) # 14 characters long
        new_val = new_val.replace('{now.12}', get_current_date()[:12]) # 12 characters long
        new_val = new_val.replace('{now}', get_current_date()[:12]) # 12 characters long
        new_val = new_val.replace('{random_first_name}', names.get_first_name())
        new_val = new_val.replace('{random_last_name}', names.get_first_name())
        new_val = substitute_fields(msg, new_val)
        msg.set_field(path, new_val)


def get_random_six_digits() -> str:
    """ returns a 6 digit random number padded with zeros as string """
    return f"{random.randint(0, 999999):06d}"


def get_current_date() -> str:
    """ returns the current date as a 14 digit string formatted as YYYYMMDDHHMMSS """
    return datetime.now().strftime('%Y%m%d%H%M%S')

def substitute_fields(msg: Message, val: str):
    """ substitutes field values """
    regex = re.compile(r'{[A-Z][A-Z][A-Z,1-9]\-\d+(\.\d+)?}')
    matches = [m.group(0) for m in regex.finditer(val)]
    substitutions = []
    for match in matches:
        path = match[1:-1]
        field = msg.get_field_one(path)
        if field is None:
            substitutions.append([match, ""])
        else:
            substitutions.append([match, field])

    for sub in substitutions:
        val = val.replace(sub[0], sub[1])
    return val
