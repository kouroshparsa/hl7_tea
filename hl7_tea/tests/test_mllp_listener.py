"""
This module test HL7v2 parsing features
"""
import unittest
from hl7_tea import Message
from hl7_tea.mllp.listener import MllpListener

TEST_MSG = """MSH|^~\\&|ADM|RCH|||202403270202||ADT^A03|4425797|P|2.4||||NE
EVN|A03|202403270202|||UNKNOWN^RUN^MIDNT^^^^^^^^^^U|20240326
PID|1||RC123^^^^MR^RCH~9872360649^^^^HCN^RCH~123^^^^PI^RCH~E456^^^^EMR^RCH~66292A7E8541^^^^PT^RCH||MICROTEST^CRIT^ONE^^^^L~OPENHOUSE^CRIT^ONE^^^^A||19690414|F|||123 MAIN ST^^Seattle^WA^12345^CAN||(896)321-4545^PRN^CELL||ENG|||RC1234/24|3452353232
PV1|1|O|RC.ERZ1|||ER-ERIN1^ERERINZ1-1^IRM|LABTESTG1^Labtest^Generic Doc1^Doc2^^^MD^^^^^^XX|||||||||||RCR||CL|||||||||||||||||||RCH||DIS|||202309081450|202403260001|
GT1|ABC||Doe^Jane
ZFH|CVC||F||test1@gmail.com
ZFH|CVC||F||test2@gmail.com|hi^there"""

class TestMllpListener(unittest.TestCase):
    """ validates mllp listener functions """

    def test_create_acknowledgement(self):
        """ validate create_acknowledgement """
        listener = MllpListener()
        ack = listener.create_acknowledgement(TEST_MSG)
        exp = "\x0bMSH|^~\\&|ADM|RCH|||202403270202||ACK|4425797|P|2.4\rMSA|AA|4425797\x1c\r"
        self.assertEqual(exp, ack)


if __name__ == "__main__":
    unittest.main()
