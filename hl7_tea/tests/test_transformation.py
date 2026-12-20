"""
This module test HL7v2 parsing features
"""
import unittest
import re
from unittest.mock import patch
from hl7_tea import Message

TEST_MSG = """MSH|^~\\&|ADM|RCH|||202403270202||ADT^A03|4425797|P|2.4||||NE
EVN|A03|202403270202|||UNKNOWN^RUN^MIDNT^^^^^^^^^^U|20240326
PID|1||RC123^^^^MR^RCH~9872360649^^^^HCN^RCH~123^^^^PI^RCH~E456^^^^EMR^RCH~66292A7E8541^^^^PT^RCH||MICROTEST^CRIT^ONE^^^^L~OPENHOUSE^CRIT^ONE^^^^A||19690414|F|||123 MAIN ST^^Seattle^WA^12345^CAN||(896)321-4545^PRN^CELL||ENG|||RC1234/24|3452353232
PV1|1|O|RC.ERZ1|||ER-ERIN1^ERERINZ1-1^IRM|LABTESTG1^Labtest^Generic Doc1^Doc2^^^MD^^^^^^XX|||||||||||RCR||CL|||||||||||||||||||RCH||DIS|||202309081450|202403260001|
GT1|ABC||Doe^Jane
ZFH|CVC||F||test1@gmail.com
ZFH|CVC||F||test2@gmail.com,hi^ther"""

class TestTransformation(unittest.TestCase):
    """ validates message transformation """

    def test_random_num(self):
        """ test using {random_num} transform """
        msg = Message(TEST_MSG)
        specs = {"PID-1": "{random_num}"}
        msg.transform(specs)
        pid1 = msg.get_field_one('PID-1')
        self.assertEqual(len(pid1), 6)
        self.assertTrue(pid1.isnumeric())

    def test_now(self):
        """ test using {now} transform """
        msg = Message(TEST_MSG)
        msg.add_segment('OBR')
        specs = {"OBR-14": "{now}"}
        msg.transform(specs)
        obr14 = msg.get_field_one('OBR-14')
        self.assertTrue(re.match(r'^\d{12}$', obr14))

    def test_random_first_name(self):
        """ test using {random_first_name} transform """
        msg = Message(TEST_MSG)
        specs = {"PID-5.2": "{random_first_name}"}
        msg.transform(specs)
        first_name = msg.get_field_one('PID-5.2')
        self.assertNotEqual('CRIT', first_name)


    def test_random_last_name(self):
        """ test using {random_last_name} transform """
        msg = Message(TEST_MSG)
        specs = {"PID-5.1": "{random_last_name}"}
        msg.transform(specs)
        last_name = msg.get_field_one('PID-5.1')
        self.assertNotEqual('MICROTEST', last_name)

    def test_last_name_uses_last_name_generator(self):
        msg = Message(TEST_MSG)
        with patch('hl7_tea.core.transformer.names.get_last_name', return_value='Surname'):
            msg.transform({'PID-5.1': '{random_last_name}'})
        self.assertEqual('Surname', msg.get_field_one('PID-5.1'))

    def test_subcomponent_substitution(self):
        msg = Message('MSH|^~\\&|APP\rPID|1||a^b&c')
        msg.transform({'NTE-1': '{PID-3.2.2}'})
        self.assertEqual('c', msg.get_field_one('NTE-1'))


    def test_field_substitutions(self):
        """ test field substitutions like PID-1 => prefix-{PID-1} """
        msg = Message(TEST_MSG)
        specs = {"PID-1": "prefix-{PID-1}"}
        msg.transform(specs)
        pid1 = msg.get_field_one('PID-1')
        self.assertEqual(pid1, "prefix-1")

    def test_field_substitutions2(self):
        """ test field substitutions for the case where the field does not exist """
        msg = Message(TEST_MSG)
        specs = {"GT1-4": "prefix-{GT1-4}"}
        msg.transform(specs)
        pid1 = msg.get_field_one('GT1-4')
        self.assertEqual(pid1, "prefix-")

if __name__ == "__main__":
    unittest.main()
