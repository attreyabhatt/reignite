import json
from pathlib import Path

from django.contrib.auth.models import Permission, User
from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from .models import AssistantReaderConfig
from .reader_config import CONTRACT, validate_reader_config


class ReaderSchemaTests(SimpleTestCase):
    def test_shared_schema_cases(self):
        cases = json.loads(Path(__file__).with_name("reader_config_cases.json").read_text())
        for case in cases:
            with self.subTest(case=case["name"]):
                if case["valid"]:
                    validate_reader_config(case["config"])
                else:
                    with self.assertRaises(ValidationError):
                        validate_reader_config(case["config"])

    def test_large_and_deep_payloads_are_rejected(self):
        for config in ({"apps": {"co.hinge.app": {"profiles": [{}] * 5}}},
                       {"apps": {"co.hinge.app": {"profiles": [{"aliases": {"header": ["a" * 81]}}]}}},
                       {"apps": {"co.hinge.app": {"profiles": [{"aliases": {"header": ["n" + str(n) for n in range(9)]}}]}}}):
            with self.assertRaises(ValidationError):
                validate_reader_config(config)
        self.assertEqual(len(CONTRACT["apps"]), 5)


class ReaderConfigTests(TestCase):
    def setUp(self):
        self.url = reverse("assistant_reader_config")
        self.admin_url = reverse("admin:mobileapi_assistantreaderconfig_changelist")
        self.admin = User.objects.create_superuser("reader-admin", "admin@example.invalid", "test-password")

    def get(self, version=92, **headers):
        return self.client.get(self.url, {"client_version": version}, **headers)

    def draft(self, **values):
        return AssistantReaderConfig.objects.create(label="Test configuration", **values)

    def action(self, name, release):
        self.client.force_login(self.admin)
        return self.client.post(self.admin_url, {"action": name, "_selected_action": [release.pk]})

    def test_public_default_and_etag_do_not_create_records_or_need_authentication(self):
        response = self.get()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["apps"], {})
        self.assertEqual(response.json()["revision"], 0)
        self.assertEqual(AssistantReaderConfig.objects.count(), 0)
        self.assertIn("max-age=300", response["Cache-Control"])
        self.assertEqual(self.get(HTTP_IF_NONE_MATCH=response["ETag"]).status_code, 304)

    def test_invalid_client_versions_are_rejected(self):
        for value in ("", "91", "-1", "true", "92.0", "2147483648", "9" * 100):
            self.assertEqual(self.get(value).status_code, 400)

    def test_drafts_are_hidden_and_published_versions_are_targeted(self):
        old = self.draft(min_client_version=92, max_client_version=93)
        new = self.draft(min_client_version=94)
        self.assertEqual(self.get().json()["revision"], 0)
        self.action("publish_revision", old)
        self.action("publish_revision", new)
        self.assertEqual(self.get(92).json()["revision"], old.pk)
        self.assertEqual(self.get(94).json()["revision"], new.pk)

    def test_publishing_an_earlier_created_draft_still_makes_it_the_latest_release(self):
        first, second = self.draft(), self.draft()
        self.action("publish_revision", second)
        self.action("publish_revision", first)
        self.assertEqual(self.get().json()["revision"], first.pk)

    def test_copy_publish_and_rollback_keep_old_revisions_immutable(self):
        original = self.draft(config={"apps": {"co.hinge.app": {"enabled": False}}})
        self.action("publish_revision", original)
        original.refresh_from_db()
        original.config = {}
        with self.assertRaises(ValidationError):
            original.save()
        original.refresh_from_db()
        response = self.action("duplicate_as_draft", original)
        self.assertEqual(response.status_code, 302)
        copy = AssistantReaderConfig.objects.latest("pk")
        self.assertIsNone(copy.published_at)
        self.assertEqual(copy.config, original.config)
        copy.config = {}
        copy.save()
        self.action("publish_revision", copy)
        etag = self.get()["ETag"]
        self.action("duplicate_as_draft", original)
        rollback = AssistantReaderConfig.objects.latest("pk")
        self.action("publish_revision", rollback)
        response = self.get(HTTP_IF_NONE_MATCH=etag)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["revision"], rollback.pk)
        self.assertFalse(response.json()["apps"]["co.hinge.app"]["enabled"])

    def test_corrupt_active_data_returns_503_so_clients_retain_their_good_cache(self):
        release = self.draft()
        self.action("publish_revision", release)
        AssistantReaderConfig.objects.filter(pk=release.pk).update(config={"execute": "bad"})
        self.assertEqual(self.get().status_code, 503)

    def test_model_rejects_unsupported_versions_and_schema(self):
        for values in ({"min_client_version": 91}, {"max_client_version": 90},
                       {"config": {"apps": {"unknown.app": {}}}}):
            with self.assertRaises(ValidationError):
                self.draft(**values)

    def test_change_permission_alone_cannot_publish(self):
        staff = User.objects.create_user("reader-editor", is_staff=True)
        staff.user_permissions.add(Permission.objects.get(codename="change_assistantreaderconfig"))
        release = self.draft()
        self.client.force_login(staff)
        self.client.post(self.admin_url, {"action": "publish_revision", "_selected_action": [release.pk]})
        release.refresh_from_db()
        self.assertIsNone(release.published_at)

    def test_published_change_page_is_readonly_and_has_schema_help(self):
        release = self.draft()
        self.action("publish_revision", release)
        response = self.client.get(reverse("admin:mobileapi_assistantreaderconfig_change", args=[release.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'name="config"')
        self.assertContains(response, "Schema and allowed settings")
