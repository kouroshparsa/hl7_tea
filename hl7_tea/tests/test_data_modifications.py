"""
This module test HL7v2 parsing features
"""
import unittest
from hl7_tea import Message

TEST_MSG = """MSH|^~\\&|ADM|RCH|||202403270202||ADT^A03|4425797|P|2.4||||NE
EVN|A03|202403270202|||UNKNOWN^RUN^MIDNT^^^^^^^^^^U|20240326
PID|1||RC123^^^^MR^RCH~9872360649^^^^HCN^RCH~123^^^^PI^RCH~E456^^^^EMR^RCH~66292A7E8541^^^^PT^RCH||MICROTEST^CRIT^ONE^^^^L~OPENHOUSE^CRIT^ONE^^^^A||19690414|F|||123 MAIN ST^^Seattle^WA^12345^CAN||(896)321-4545^PRN^CELL||ENG|||RC1234/24|3452353232
PV1|1|O|RC.ERZ1|||ER-ERIN1^ERERINZ1-1^IRM|LABTESTG1^Labtest^Generic Doc1^Doc2^^^MD^^^^^^XX|||||||||||RCR||CL|||||||||||||||||||RCH||DIS|||202309081450|202403260001|
GT1|ABC||Doe^Jane
ZFH|CVC||F||test1@gmail.com
ZFH|CVC||F||test2@gmail.com|hi^there"""

class TestModifications(unittest.TestCase):
    """ validates that fields can be modified """

    def test_field_deletion(self):
        """ test deleting a field """
        msg = Message(TEST_MSG)
        msg.remove_field('ZFH-1')
        res = msg.get_field_all('ZFH-1')
        self.assertEqual(len(res), 2)
        self.assertEqual(res[0], '')
        self.assertEqual(res[1], '')
        self.assertTrue(msg.content.split()[-1].startswith('ZFH||'))

    def test_remove_segment(self):
        """ test deleting a segment """
        msg = Message(TEST_MSG)
        msg.remove_segment('ZFH')
        self.assertEqual(len(msg.segments), 5)
        self.assertFalse('ZFH' in msg.content)

    def test_remove_segment2(self):
        """ test deleting a segment with an index """
        msg = Message(TEST_MSG)
        msg.remove_segment('ZFH', 0)
        self.assertEqual(6, len(msg.segments))
        self.assertEqual('ZFH', msg.segments[5].name)

if __name__ == "__main__":
    unittest.main()
