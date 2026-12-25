"""design-1-batch-c (owner 43): what the Documents vault promises today,
pinned so it cannot silently regress. (The owner's full ask — files only on
the phone unless backup is on — is NOT what the vault does today; see
owner_actions/mockups/README_BN.md section 43.)"""
from django.contrib import admin
from django.test import SimpleTestCase

from core.models import Document


class VaultAdminPrivacyTests(SimpleTestCase):
    def test_documents_are_not_in_the_django_admin(self):
        # no admin page lists or opens anyone's papers
        self.assertNotIn(Document, admin.site._registry)
