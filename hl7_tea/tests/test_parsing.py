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
ZFH|KP||F||test2@gmail.com|hi^there"""

class TestParse(unittest.TestCase):
    """ validates that a proper message can be parsed and values can be retrieved """

    def test_content(self):
        """ test getting a message content """
        msg = Message(TEST_MSG)
        self.assertEqual(TEST_MSG.replace('\n', '\r'), msg.content)


    def test_msh(self):
        """ test MSH segment since it is a special segment """
        msg = Message(TEST_MSG)
        self.assertEqual("ADT", msg.get_field_one('MSH-9.1'))


    def test_get_field(self):
        """ test getting a field value """
        msg = Message(TEST_MSG)
        self.assertEqual("ER-ERIN1^ERERINZ1-1^IRM", msg.get_field_one('PV1-6'))

    def test_get_field2(self):
        """ test getting a sub-field value """
        msg = Message(TEST_MSG)
        self.assertEqual("ER-ERIN1", msg.get_field_one('PV1-6.1'))

    def test_get_field3(self):
        """ test getting a repeating field """
        msg = Message(TEST_MSG)
        exp = ["RC123", "9872360649", "123", "E456", "66292A7E8541"]
        act = msg.get_field_all('PID-3.1')
        self.assertEqual(exp, act)

    def test_set_field(self):
        """ test setting a field """
        msg = Message(TEST_MSG)
        exp = "ZZZ"
        msg.set_field('PID-2.2', exp)
        self.assertEqual(exp, msg.get_field_one('PID-2.2'))

    def test_set_subfield(self):
        """ test setting a sub-field """
        msg = Message(TEST_MSG)
        exp = "RC123"
        msg.set_field('PID-2.2', exp)
        self.assertEqual(exp, msg.get_field_one('PID-2.2'))

    def test_get_repeated_fields(self):
        """ test getting repeated fields """
        msg = Message(TEST_MSG)
        pid31 = msg.get_field_all('PID-3.1')
        self.assertEqual(5, len(pid31))
        self.assertEqual('RC123', pid31[0])

    def test_set_repeated_fields(self):
        """ test setting repeated fields """
        msg = Message(TEST_MSG)
        exp = "ABC"
        msg.set_field('PID-3.1', exp)
        pid31 = msg.get_field_all('PID-3.1')
        for i in range(0, 5):
            self.assertEqual(exp, pid31[i])

    def test_set_repeated_field2(self):
        """ test setting a repeated field with index """
        msg = Message(TEST_MSG)
        msg.set_field('PID-3.1', "ABC", 2)
        pid31 = msg.get_field_all('PID-3.1')
        exp = ["RC123", "ABC", "123", "E456", "66292A7E8541"]
        self.assertEqual(exp, pid31)

    def test_set_repeated_field_exception1(self):
        """ test setting a repeated field with index """
        msg = Message(TEST_MSG)
        with self.assertRaises(ValueError):
            msg.set_field('PID-3.1', "A", 0)

    def test_set_repeated_field_exception2(self):
        """ test setting a repeated field with index """
        msg = Message(TEST_MSG)
        with self.assertRaises(ValueError):
            msg.set_field('PID-3.1', "A^B^C", 2)

    def test_repeated_segments(self):
        msg = Message(TEST_MSG)
        fields = msg.get_field_all("ZFH-5")
        self.assertEqual(['test1@gmail.com', 'test2@gmail.com'], fields)

    def test_repeated_segments2(self):
        msg = Message(TEST_MSG)
        for zfh in msg.get_segments('ZFH'):
            if zfh.get_field_one('1') == 'KP':
                self.assertEqual('test2@gmail.com', zfh.get_field_one('5'))

if __name__ == "__main__":
    unittest.main()
