"""
This module test HL7v2 parsing features
"""
import unittest
from datetime import datetime
from unittest.mock import patch
from hl7_tea import Message
from hl7_tea.core import get_subfield

TEST_MSG = """MSH|^~\\&|ADM|RCH|||202403270202||ADT^A03|4425797|P|2.4||||NE
EVN|A03|202403270202|||UNKNOWN^RUN^MIDNT^^^^^^^^^^U|20240326
PID|1||RC123^^^^MR^RCH~9872360649^^^^HCN^RCH~123^^^^PI^RCH~E456^^^^EMR^RCH~66292A7E8541^^^^PT^RCH||MICROTEST^CRIT^ONE^^^^L~OPENHOUSE^CRIT^ONE^^^^A||19690414|F|||123 MAIN ST^^Seattle^WA^12345^CAN||(896)321-4545^PRN^CELL||ENG|||RC1234/24|3452353232
PV1|1|O|RC.ERZ1|||ER-ERIN1^ERERINZ1-1^IRM|LABTESTG1^Labtest^Generic Doc1^Doc2^^^MD^^^^^^XX|||||||||||RCR||CL|||||||||||||||||||RCH||DIS|||202309081450|202403260001|
GT1|ABC||Doe^Jane
ZFH|CVC||F||test1@gmail.com
ZFH|CVC||F||test2@gmail.com|hi^there"""

class TestHelpers(unittest.TestCase):
    """ validates helper functions """

    def test_get_patient_age(self):
        """ validate get_patient_age """
        msg = Message(TEST_MSG)
        today = datetime(2025, 5, 12, 11, 59)
        self.assertEqual(56, msg.get_patient_age(today))

    def test_get_subfield_with_custom_separator(self):
        msg = Message('MSH#%!?@#APP\rPID#1##a%b')
        self.assertEqual('b', get_subfield(msg.get_field_one('PID-3'), 2,
                                           msg.encoding_chars.component_separator))

    def test_age_uses_current_date_each_call_and_handles_missing(self):
        msg = Message(TEST_MSG)
        with patch('hl7_tea.core.message.datetime') as clock:
            clock.today.return_value = datetime(2026, 5, 1)
            clock.strptime.return_value = datetime(1969, 4, 14)
            self.assertEqual(57, msg.get_patient_age())
        self.assertIsNone(Message('PID|1').get_patient_age())


if __name__ == "__main__":
    unittest.main()
