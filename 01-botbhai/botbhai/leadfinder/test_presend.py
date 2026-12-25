import sys, os, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import presend

class TestPresend(unittest.TestCase):
    def test_clean_intro_passes(self):
        self.assertEqual(presend.check_intro(
            "Hi, I liked your work. Reply STOP to opt out.", {}), [])

    def test_placeholder_braces(self):
        self.assertIn("(placeholder)", presend.check_intro("Hello {name},", {}))

    def test_placeholder_brackets(self):
        self.assertIn("(placeholder)", presend.check_intro("Hello [NAME],", {}))

    def test_multiple_links(self):
        reasons = presend.check_intro("See https://a.com and https://b.com. STOP", {})
        self.assertIn("(links)", reasons)

    def test_single_link_ok(self):
        self.assertEqual(presend.check_intro("See https://a.com. STOP", {}), [])

    def test_no_optout(self):
        self.assertIn("(optout)", presend.check_intro("Hello there.", {}))

    def test_optout_hindi(self):
        self.assertEqual(presend.check_intro("नहीं चाहिए reply", {}), [])

    def test_optout_telugu(self):
        self.assertEqual(presend.check_intro("వద్దు say", {}), [])

    def test_long_intro(self):
        text = "word " * 61 + "STOP"
        self.assertIn("(long)", presend.check_intro(text, {}))

    def test_exactly_sixty_words_ok(self):
        text = "word " * 59 + "STOP"
        self.assertEqual(presend.check_intro(text, {}), [])

    def test_phone_not_on_website(self):
        reasons = presend.check_intro("Call 9876543210. STOP",
                                      {"website_text": "contact us"})
        self.assertIn("(phone)", reasons)

    def test_phone_on_website_ok(self):
        self.assertEqual(presend.check_intro("Call 9876543210. STOP",
                          {"website_text": "9876-543-210"}), [])

    def test_spaced_phone(self):
        reasons = presend.check_intro("Call 9876 5432 10. STOP", {})
        self.assertIn("(phone)", reasons)

    def test_opted_out_lead(self):
        self.assertIn("(opted-out)", presend.check_intro("Hi. STOP",
                          {"opted_out": True}))

    def test_twice_lead(self):
        self.assertIn("(twice)", presend.check_intro("Hi. STOP",
                          {"intros_sent": 1}))

    def test_all_reasons_together(self):
        text = "Hi {name} https://a.com https://b.com " + "word " * 61 + "9876543210"
        reasons = presend.check_intro(text, {"opted_out": True, "intros_sent": 2})
        codes = [r.split(" ")[0] for r in reasons]
        self.assertEqual(codes, ["(placeholder)", "(links)", "(optout)", "(long)", "(phone)", "(opted-out)", "(twice)"])

    def test_non_string_text_raises(self):
        with self.assertRaises(TypeError):
            presend.check_intro(None, {})
        with self.assertRaises(TypeError):
            presend.check_intro(123, {})

if __name__ == "__main__":
    unittest.main()
