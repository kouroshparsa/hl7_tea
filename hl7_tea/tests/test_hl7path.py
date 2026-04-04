"""
This module test HL7v2 parsing features
"""
import unittest
from hl7_tea.core.path_helper import HL7Path

class TestHL7PAth(unittest.TestCase):
    """ validates HL7Path """

    def test_validation1(self):
        """ check path validation """
        with self.assertRaises(ValueError):
            HL7Path("1.2")

    def test_validation2(self):
        """ check path validation """
        with self.assertRaises(ValueError):
            HL7Path("P1.2")

    def test_validation3(self):
        """ check path validation """
        with self.assertRaises(ValueError):
            HL7Path("PID1.2")

    def test_is_field(self):
        """ check is_field property """
        hp = HL7Path("PID-1")
        self.assertEqual(True, hp.is_field)
        self.assertEqual(False, hp.is_subfield)

        hp = HL7Path("PID-1.2")
        self.assertEqual(False, hp.is_field)
        self.assertEqual(True, hp.is_subfield)

    def test_field_retrival(self):
        """ validate field and sub-field retrival """
        hp = HL7Path("PID-1")
        self.assertEqual(1, hp.field)

        hp = HL7Path("PID-2.3")
        self.assertEqual(2, hp.field)
        self.assertEqual(3, hp.subfield)

if __name__ == "__main__":
    unittest.main()
