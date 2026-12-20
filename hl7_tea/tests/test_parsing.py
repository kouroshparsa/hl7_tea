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

    def test_custom_field_separator(self):
        text = "MSH#^~\\&#APP#FAC\rPID#1##abc|def\rOBX#1#value"
        msg = Message(text)
        self.assertEqual("abc|def", msg.get_field_one('PID-3'))
        self.assertEqual(text, msg.content)
        msg.set_field('PID-3', 'updated|value')
        msg.add_segment('NTE#1#note|text')
        self.assertEqual('note|text', msg.get_field_one('NTE-2'))
        self.assertEqual(
            "MSH#^~\\&#APP#FAC\rPID#1##updated|value\rOBX#1#value\rNTE#1#note|text",
            msg.content,
        )

    def test_add_msh_to_empty_message(self):
        msg = Message()
        msg.add_segment('MSH#^~\\&#APP')
        msg.add_segment('PID#1##123')
        self.assertEqual('123', msg.get_field_one('PID-3'))
        self.assertEqual('MSH#^~\\&#APP\rPID#1##123', msg.content)

    def test_message_without_msh_uses_default_separator(self):
        msg = Message('PID|1||123')
        msg.add_segment('NTE|1|note')
        self.assertEqual('123', msg.get_field_one('PID-3'))
        self.assertEqual('PID|1||123\rNTE|1|note', msg.content)

    def test_custom_encoding_characters(self):
        text = 'MSH#%!?@#APP\rPID#1##a%b@c!d%e^~&'
        msg = Message(text)
        self.assertEqual(('%', '!', '@'), (
            msg.encoding_chars.component_separator, msg.encoding_chars.field_repeat_seperator,
            msg.encoding_chars.sub_component_separator,
        ))
        self.assertEqual('%!?@', msg.get_field_one('MSH-2'))
        self.assertEqual('#', msg.get_field_one('MSH-1'))
        self.assertEqual('PID#1##a%b@c!d%e^~&', repr(msg.get_segments('PID')[0]))
        self.assertEqual(['a', 'd'], msg.get_field_all('PID-3.1'))
        self.assertEqual(['b@c', 'e^~&'], msg.get_field_all('PID-3.2'))
        msg.set_field('PID-3.2', 'new^~&', 2)
        msg.add_segment('OBX#1#x%y!z%w')
        msg.set_field('NTE-2', ['first', 'second'])
        self.assertEqual(['y', 'w'], msg.get_field_all('OBX-2.2'))
        self.assertEqual(['first', 'second'], msg.get_field_all('NTE-2'))
        self.assertEqual(
            'MSH#%!?@#APP\rPID#1##a%b@c!d%new^~&\r'
            'OBX#1#x%y!z%w\rNTE##first!second',
            msg.content,
        )
        with self.assertRaises(ValueError):
            msg.set_field('PID-3.1', 'invalid%component')

    def test_custom_encoding_added_msh_and_removed_component(self):
        msg = Message()
        msg.add_segment('MSH#%!?@#APP')
        msg.add_segment('PID#1##a%b!c%d')
        msg.remove_field('PID-3.2')
        self.assertEqual(['a', 'c'], msg.get_field_all('PID-3'))
        self.assertEqual('MSH#%!?@#APP\rPID#1##a!c', msg.content)

    def test_incomplete_encoding_characters(self):
        with self.assertRaises(ValueError):
            Message('MSH#%!?')
        msg = Message()
        with self.assertRaises(ValueError):
            msg.add_segment('MSH#%!?')
        self.assertEqual([], msg.segments)

    def test_encoding_fields_cannot_be_modified(self):
        msg = Message('MSH#%!?@#APP\rPID#1##a%b')
        with self.assertRaises(ValueError):
            msg.set_field('MSH-2', '^~\\&')
        with self.assertRaises(ValueError):
            msg.remove_field('MSH-2')
        with self.assertRaises(ValueError):
            msg.get_segments('MSH')[0].set_field('MSH-1', '|')
        with self.assertRaises(ValueError):
            msg.get_field_one('MSH-1.1')
        self.assertEqual(['b'], msg.get_field_all('PID-3.2'))

    def test_subcomponent_paths_and_repetitions(self):
        msg = Message('MSH#%!?@#APP\rPID#1##a%b@c!d%e@f')
        self.assertEqual(['c', 'f'], msg.get_field_all('PID-3.2.2'))
        msg.set_field('PID-3.2.2', 'new', 2)
        self.assertEqual(['c', 'new'], msg.get_field_all('PID-3.2.2'))
        msg.remove_field('PID-3.2.1', field_repetition_index=1)
        self.assertEqual(['c', 'e@new'], msg.get_field_all('PID-3.2'))
        msg.remove_field('PID-3', field_repetition_index=2)
        self.assertEqual(['a%c'], msg.get_field_all('PID-3'))
        with self.assertRaises(ValueError):
            msg.remove_field('PID-3.2', field_repetition_index=2)
        with self.assertRaises(ValueError):
            msg.set_field('PID-3.2.1', 'no', 2)
        self.assertEqual(['a%c'], msg.get_field_all('PID-3'))

    def test_remove_single_component_repetition(self):
        msg = Message('MSH|^~\\&|APP\rPID|1||a^b~c^d~e^f')
        msg.remove_field('PID-3.2', field_repetition_index=2)
        self.assertEqual(['a^b', 'c', 'e^f'], msg.get_field_all('PID-3'))
        msg.remove_field('PID-3', field_repetition_index=3)
        self.assertEqual(['a^b', 'c'], msg.get_field_all('PID-3'))
        with self.assertRaises(ValueError):
            msg.remove_field('PID-3.1', field_repetition_index=0)

    def test_escape_helpers_use_message_encoding(self):
        msg = Message('MSH#%!?@#APP')
        value = '#%!@? and ^~&\\'
        encoded = msg.escape_value(value)
        self.assertEqual('?F??S??R??T??E? and ^~&\\', encoded)
        self.assertEqual(value, msg.unescape_value(encoded))
        with self.assertRaises(ValueError):
            msg.unescape_value('?X123?')
        with self.assertRaises(ValueError):
            msg.unescape_value('?F')

    def test_structural_validation(self):
        msg = Message('MSH|^~\\&|APP\rPID|1')
        self.assertEqual([], msg.validate())
        self.assertTrue(Message('PID|1').validate())
        self.assertTrue(Message('MSH|^^\\&|APP\rBAD!').validate())
        with self.assertRaisesRegex(ValueError, 'segment 2'):
            Message('MSH|^~\\&|APP\rBAD!', must_validate=True)
        custom = Message('MSH#%!?@#APP\rZ01#value', must_validate=True)
        self.assertEqual('value', custom.get_field_one('Z01-1'))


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
