"""
This module test HL7v2 mapping features
"""
import unittest
from hl7_tea import Message
from hl7_tea.core import get_subfield
from hl7_tea.core.mapper import direct_map, conditional_map

TEST_MSG = """MSH|^~\\&|ADM|RCH|||202403270202||ADT^A03|4425797|P|2.4||||NE
EVN|A03|202403270202|||UNKNOWN^RUN^MIDNT^^^^^^^^^^U|20240326
PID|1||RC123^^^^MR^A~9872360649^^^^HCN^B~123^^^^PI^A~E456^^^^EMR^A~66292A7E8541^^^^PT^B||MICROTEST^CRIT^ONE^^^^L~OPENHOUSE^CRIT^ONE^^^^A||19690414|F|||123 MAIN ST^^Seattle^WA^12345^CAN||(896)321-4545^PRN^CELL||ENG|||RC1234/24|3452353232
PV1|1|O|RC.ERZ1|||ER-ERIN1^ERERINZ1-1^IRM|LABTESTG1^Labtest^Generic Doc1^Doc2^^^MD^^^^^^XX|||||||||||RCR||CL|||||||||||||||||||RCH||DIS|||202309081450|202403260001|
GT1|ABC||Doe^Jane
ZFH|CVC||F||test1@gmail.com
ZFH|ABC||F||test2@gmail.com|hi"""

class TestMapping(unittest.TestCase):
    """ validates that a fields can be mapped properly """

    def test_direct_map(self):
        """ test direct mapping """
        src = Message(TEST_MSG)
        dst = Message()
        direct_map(src, dst,['ZFH-1', 'ZFH-2', 'ZFH-4', 'ZFH-5', 'MSH', 'PID', 'PV1-1'])
        exp = """MSH|^~\\&|ADM|RCH|||202403270202||ADT^A03|4425797|P|2.4||||NE
PID|1||RC123^^^^MR^A~9872360649^^^^HCN^B~123^^^^PI^A~E456^^^^EMR^A~66292A7E8541^^^^PT^B||MICROTEST^CRIT^ONE^^^^L~OPENHOUSE^CRIT^ONE^^^^A||19690414|F|||123 MAIN ST^^Seattle^WA^12345^CAN||(896)321-4545^PRN^CELL||ENG|||RC1234/24|3452353232
PV1|1
ZFH|CVC||||test1@gmail.com
ZFH|ABC||||test2@gmail.com"""
        act = dst.content.replace('\r', '\n')
        self.assertEqual(exp, act)

    def test_conditional_map_by_field(self):
        """ test conditional mapping by field """
        src = Message(TEST_MSG)
        dst = Message()
        direct_map(src, dst,['MSH'])
        dst.set_field('PID-3', '')
        def pid3_mapping_condition(pid3)->bool:
            return get_subfield(pid3, 6) == 'A'
        conditional_map(src, dst,'PID-3', pid3_mapping_condition)
        exp = """MSH|^~\\&|ADM|RCH|||202403270202||ADT^A03|4425797|P|2.4||||NE
PID|||RC123^^^^MR^A~123^^^^PI^A~E456^^^^EMR^A"""
        act = dst.content.replace('\r', '\n')
        self.assertEqual(exp, act)

    def test_conditional_map_by_segment(self):
        """ test conditional mapping by segment """
        src = Message(TEST_MSG)
        dst = Message()
        direct_map(src, dst,['MSH'])
        def zfh_mapping_condition(zfh)->bool:
            return zfh.get_field_one('ZFH-1') == 'ABC'
        conditional_map(src, dst,'ZFH', zfh_mapping_condition)
        exp = """MSH|^~\\&|ADM|RCH|||202403270202||ADT^A03|4425797|P|2.4||||NE
ZFH|ABC||F||test2@gmail.com|hi"""
        act = dst.content.replace('\r', '\n')
        self.assertEqual(exp, act)

    def test_mapping_custom_encoding(self):
        src = Message('MSH#%!?@#APP\rPID#1##a%b!c%d')
        dst = Message()
        direct_map(src, dst, ['MSH', 'PID-1'])
        conditional_map(src, dst, 'PID-3', lambda value: True)
        self.assertEqual('MSH#%!?@#APP\rPID#1##a%b!c%d', dst.content)
        self.assertEqual(['b', 'd'], dst.get_field_all('PID-3.2'))

    def test_mapping_rejects_different_encoding(self):
        src = Message('MSH#%!?@#APP\rPID#1')
        dst = Message('MSH|^~\\&|APP')
        with self.assertRaises(ValueError):
            direct_map(src, dst, ['PID'])

    def test_mapping_msh_fields_keeps_encoding(self):
        src = Message('MSH#%!?@#APP')
        dst = Message()
        direct_map(src, dst, ['MSH-2', 'MSH-3'])
        self.assertEqual('MSH#%!?@#APP', dst.content)

    def test_map_repeated_subcomponents(self):
        src = Message('MSH|^~\\&|APP\rPID|1||a&b^c&d~e&f^g&h')
        dst = Message()
        direct_map(src, dst, ['MSH', 'PID-3.1.2', 'PID-3.2.2'])
        self.assertEqual(['b', 'f'], dst.get_field_all('PID-3.1.2'))
        self.assertEqual(['d', 'h'], dst.get_field_all('PID-3.2.2'))


if __name__ == "__main__":
    unittest.main()
