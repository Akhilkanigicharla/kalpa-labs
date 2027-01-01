import os
import sys
import unittest

# Ensure the module can be imported when tests are run directly
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import opt_out


class TestOptOut(unittest.TestCase):
    def test_english_stop_short(self):
        self.assertTrue(opt_out.is_opt_out("Stop"))
        self.assertTrue(opt_out.is_opt_out("Please stop"))
        self.assertTrue(opt_out.is_opt_out("stop now"))

    def test_english_stop_long_or_bus(self):
        self.assertFalse(opt_out.is_opt_out("Can you stop the bus?"))
        self.assertFalse(opt_out.is_opt_out("I would like to stop receiving messages from you"))
        self.assertFalse(opt_out.is_opt_out("Please stop sending me updates daily"))

    def test_english_other_phrases(self):
        self.assertTrue(opt_out.is_opt_out("I want to unsubscribe"))
        self.assertTrue(opt_out.is_opt_out("Not interested, thanks"))
        self.assertTrue(opt_out.is_opt_out("Please remove me from the list"))
        self.assertTrue(opt_out.is_opt_out("Don't message me anymore"))

    def test_telugu(self):
        self.assertTrue(opt_out.is_opt_out("వద్దు"))
        self.assertTrue(opt_out.is_opt_out("దయచేసి మెసేజ్ చేయకండి"))
        self.assertFalse(opt_out.is_opt_out("ఇది ఒక ప్రశ్న"))

    def test_hindi(self):
        self.assertTrue(opt_out.is_opt_out("नहीं चाहिए"))
        self.assertTrue(opt_out.is_opt_out("मत भेजो"))
        self.assertTrue(opt_out.is_opt_out("बंद करो"))
        self.assertFalse(opt_out.is_opt_out("क्या आप मदद कर सकते हैं?"))

    def test_tenglish(self):
        self.assertTrue(opt_out.is_opt_out("vaddu"))
        self.assertTrue(opt_out.is_opt_out("please message cheyyakandi"))
        self.assertFalse(opt_out.is_opt_out("how does this work?"))

    def test_hinglish(self):
        self.assertTrue(opt_out.is_opt_out("nahi chahiye"))
        self.assertTrue(opt_out.is_opt_out("mat bhejo"))
        self.assertTrue(opt_out.is_opt_out("band karo"))
        self.assertFalse(opt_out.is_opt_out("can you explain?"))

    def test_false_alarms(self):
        self.assertFalse(opt_out.is_opt_out("bus stop near you?"))
        self.assertFalse(opt_out.is_opt_out("I love nonstop service"))

    def test_type_error(self):
        with self.assertRaises(TypeError):
            opt_out.is_opt_out(123)


if __name__ == "__main__":
    unittest.main()
