from django.test import SimpleTestCase

from utils.security import mask_email


class MaskEmailTest(SimpleTestCase):
    def test_mask_email_standard_address(self):
        self.assertEqual(mask_email("student@example.com"), "st***t@ex***.com")

    def test_mask_email_short_local_and_domain(self):
        self.assertEqual(mask_email("ab@io.dev"), "a***@i***.dev")

    def test_mask_email_handles_null_and_non_string(self):
        self.assertEqual(mask_email(None), "***")
        self.assertEqual(mask_email(""), "***")
        self.assertEqual(mask_email(12345), "***")

    def test_mask_email_handles_malformed_inputs(self):
        self.assertEqual(mask_email("@example.com"), "***")
        self.assertEqual(mask_email("user@"), "***")
        self.assertEqual(mask_email("a@.com"), "a***@***")
        self.assertEqual(mask_email("invalid-email"), "***")
        self.assertEqual(mask_email("a@b@c.com"), "***")
