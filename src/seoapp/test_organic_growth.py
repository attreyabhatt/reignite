import json
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from xml.etree import ElementTree

from django.core.management import call_command, CommandError
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils.html import escape

from seoapp import text_rewrites
from seoapp.dating_guides import CALL_SLUG, DATE_OR_HANGOUT_SLUG, STAY_ON_APP_SLUG, DATING_GUIDES
from seoapp.models import PickupTopic
from seoapp.organic_guides import NEW_GUIDES, editorial_metadata
from seoapp.organic_refresh import NOVEMBER_REVIEWED_ON
from seoapp.checks import publication_settings
from seoapp.situation_pages import list_situation_pages
from seoapp.test_search_expansion import PageElements


@override_settings(SEO_GUIDES_PUBLISHED_ON="")
class OrganicGrowthTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_pickup_data", stdout=StringIO())

    def test_all_new_guides_render_examples_links_metadata_and_web_first(self):
        self.assertEqual(len(NEW_GUIDES), 12)
        for slug, page in NEW_GUIDES.items():
            with self.subTest(slug=slug):
                response = self.client.get(reverse("situation_landing", args=[slug]),
                    HTTP_USER_AGENT="Mozilla/5.0 (Linux; Android 14)")
                self.assertEqual(response.status_code, 200)
                html = response.content.decode()
                parser = PageElements(html)
                self.assertEqual(parser.canonicals, ["https://www.tryagaintext.com" + response.wsgi_request.path])
                self.assertEqual(len(parser.ids), len(set(parser.ids)))
                examples = [item for group in page["guide_content"]["sections"][:3] for item in group["examples"]]
                self.assertGreaterEqual(len(examples), 10)
                self.assertEqual(len({item["text"] for item in examples}), len(examples))
                self.assertEqual(len(page["guide_content"]["sections"][3]["examples"]), 2)
                for item in examples:
                    self.assertIn(escape(item["text"]), html)
                    self.assertIn(escape(item["why"]), html)
                self.assertLess(html.index(escape(page["guide_content"]["answer"])), html.index('id="web-tool"'))
                self.assertLess(html.index('id="chatForm"'), html.index('data-app-promo-placement="inline_card"'))
                self.assertIn('How these examples are prepared', html)
                self.assertGreaterEqual(html.count('class="guide-context-link"'), 3)
                self.assertIn('"@type": "Article"', html)
                self.assertIn(f'<option value="{page["situation"]}" selected>', html)

    def test_all_guides_are_available_together_and_old_schedule_cannot_hide_them(self):
        with override_settings(SEO_GUIDE_ROLLOUT_START="2099-01-01"):
            directory = self.client.get(reverse("situation_index"))
            sitemap = self.client.get(reverse("sitemap_xml"))
            for slug in NEW_GUIDES:
                self.assertEqual(self.client.get(reverse("situation_landing", args=[slug])).status_code, 200)
                self.assertContains(directory, f'/situations/{slug}/')
                self.assertContains(sitemap, f'/situations/{slug}/')

    def test_publication_metadata_is_optional_and_shared_by_all_new_guides(self):
        for page in NEW_GUIDES.values():
            self.assertIsNone(editorial_metadata(page)['date_published'])
        self.assertEqual(publication_settings(None), [])
        with override_settings(SEO_GUIDES_PUBLISHED_ON="2026-10-27"):
            for page in NEW_GUIDES.values():
                self.assertEqual(editorial_metadata(page)['date_published'], '2026-10-27')
            self.assertEqual(publication_settings(None), [])
        with override_settings(SEO_GUIDES_PUBLISHED_ON="invalid"):
            self.assertEqual(publication_settings(None)[0].id, 'seoapp.E001')

    def test_release_manifest_has_no_schedule(self):
        output = StringIO()
        call_command('seo_rollout', json=True, stdout=output)
        manifest = json.loads(output.getvalue())
        self.assertEqual(manifest['publication_mode'], 'all_at_once')
        self.assertEqual(len(manifest['guides']), 12)
        self.assertEqual({row['status'] for row in manifest['guides']}, {'available'})
        self.assertTrue(all(row['date_published'] is None for row in manifest['guides']))

    def test_directory_and_two_established_guides_link_to_every_new_page(self):
        directory = self.client.get('/situations/').content.decode()
        for title in ('Everyday replies', 'Warm and flirty replies', 'Dating plans and intentions'):
            self.assertIn(title, directory)
        old_pages = [p for p in list_situation_pages() if p['slug'] not in NEW_GUIDES]
        for slug in NEW_GUIDES:
            self.assertIn(f'/situations/{slug}/', directory)
            incoming = sum(slug in p['related_slugs'] for p in old_pages)
            self.assertGreaterEqual(incoming, 2)

    def test_consolidation_and_sitemap_dates_are_stable(self):
        response = self.client.get('/situations/what-to-text-after-a-date/')
        self.assertRedirects(response, 'https://www.tryagaintext.com/situations/what-to-text-after-first-date/', status_code=301, fetch_redirect_response=False)
        xml = self.client.get('/sitemap.xml').content
        root = ElementTree.fromstring(xml)
        entries = {row.find('{*}loc').text: row.find('{*}lastmod') for row in root}
        self.assertNotIn('https://www.tryagaintext.com/situations/what-to-text-after-a-date/', entries)
        self.assertIn('https://www.tryagaintext.com/about/', entries)
        self.assertEqual(entries['https://www.tryagaintext.com/situations/what-to-say-next-over-text/'].text, NOVEMBER_REVIEWED_ON)
        self.assertEqual(xml, self.client.get('/sitemap.xml').content)

    def test_targeted_guide_links_select_the_matching_web_scenario(self):
        for slug, scenario, label in (
            ('how-to-confirm-a-date-over-text', 'confirm_date', 'Write my confirmation text'),
            ('how-to-end-a-text-conversation', 'end_conversation', 'Help me end this chat politely'),
        ):
            with self.subTest(slug=slug):
                response = self.client.get(reverse('situation_landing', args=[slug]))
                self.assertContains(response, 'id="web-tool"')
                self.assertContains(response, f'data-tool-situation="{scenario}">{label}')
                self.assertContains(response, f'<option value="{scenario}" selected>', count=2)

        response = self.client.get(reverse('situation_landing', args=['how-to-confirm-a-date-over-text']))
        sections = response.context['editorial_guide']['sections']
        cancellations = next(section for section in sections if section['heading'] == 'Respond to changes or a cancellation')
        self.assertEqual(cancellations['related_guide']['slug'], 'what-to-text-when-she-cancels')

    @override_settings(SEO_GUIDES_PUBLISHED_ON="2026-10-27")
    def test_dating_guides_render_and_are_linked_and_indexable(self):
        directory = self.client.get(reverse('situation_index'))
        sitemap = ElementTree.fromstring(self.client.get(reverse('sitemap_xml')).content)
        entries = {entry.find('{*}loc').text: entry.findtext('{*}lastmod') for entry in sitemap}
        before_date = self.client.get(reverse('situation_landing', args=['what-to-text-before-first-date']))
        after_number = self.client.get(reverse('situation_landing', args=['what-to-text-after-getting-her-number']))
        for slug, scenario, source in (
            (CALL_SLUG, 'ask_for_call', before_date),
            (DATE_OR_HANGOUT_SLUG, 'clarify_date', before_date),
            (STAY_ON_APP_SLUG, 'stay_on_app', after_number),
        ):
            with self.subTest(slug=slug):
                path = reverse('situation_landing', args=[slug])
                page = DATING_GUIDES[slug]
                canonical = 'https://www.tryagaintext.com' + path
                response = self.client.get(path)
                self.assertContains(response, page['h1'])
                self.assertEqual(PageElements(response.content.decode()).canonicals, [canonical])
                self.assertContains(response, 'Two example conversations')
                self.assertContains(response, f'data-tool-situation="{scenario}"')
                self.assertContains(response, f'<option value="{scenario}" selected>', count=2)
                self.assertContains(directory, f'href="{path}"')
                self.assertEqual(entries[canonical], page['date_modified'])
                self.assertNotContains(response, '"datePublished": "2026-10-27"')
                self.assertIn(slug, {
                    section['related_guide']['slug'] for section in source.context['editorial_guide']['sections']
                    if section.get('related_guide')
                })

    def test_homepage_describes_the_reply_tool_and_offers_a_native_example(self):
        response = self.client.get(reverse('home'), {'utm_source': 'test'})
        self.assertContains(response, '<title>AI Text Reply Generator for Dating &amp; DMs | TryAgainText</title>')
        self.assertContains(response, '<summary>Try an example</summary>', count=1)
        self.assertContains(response, 'Fictional chat and sample replies')
        self.assertEqual(PageElements(response.content.decode()).canonicals, ['https://www.tryagaintext.com/'])

    def test_rewrites_have_shareable_sections_and_a_canonical_sitemap_entry(self):
        path = reverse('dating_text_rewrites')
        canonical = 'https://www.tryagaintext.com' + path
        response = self.client.get(path, {'utm_source': 'test'})
        elements = PageElements(response.content.decode())
        self.assertEqual(elements.canonicals, [canonical])
        self.assertContains(response, '"@type": "Article"')
        self.assertContains(response, '<h3>Before</h3>', count=10)
        self.assertContains(response, '<h3>After</h3>', count=10)
        self.assertEqual(len(elements.ids), len(set(elements.ids)))
        for example in text_rewrites.EXAMPLES:
            self.assertIn(example['slug'], elements.ids)
            self.assertIn('#' + example['slug'], elements.links)
        self.assertContains(self.client.get(reverse('situation_index')), f'href="{path}"')
        self.assertContains(self.client.get('/situations/what-to-say-next-over-text/'), f'href="{path}"')
        sitemap = ElementTree.fromstring(self.client.get(reverse('sitemap_xml')).content)
        entries = {entry.find('{*}loc').text: entry.findtext('{*}lastmod') for entry in sitemap}
        self.assertEqual(entries[canonical], text_rewrites.REVIEWED_ON)

    @override_settings(WEB_ANALYTICS_ENABLED=True)
    def test_new_resources_render_link_and_keep_their_analytics_path(self):
        directory = self.client.get(reverse('situation_index'))
        sitemap = self.client.get(reverse('sitemap_xml'))
        for name, heading in (
            ('reply_decision_guide', 'Should You Reply, Clarify, or Wait?'),
            ('first_date_texting_checklist', 'First-Date Texting Checklist'),
        ):
            with self.subTest(name=name):
                path = reverse(name)
                page = self.client.get(path)
                canonical = 'https://www.tryagaintext.com' + path
                self.assertContains(page, heading)
                self.assertEqual(PageElements(page.content.decode()).canonicals, [canonical])
                self.assertEqual(page.context['analytics_location'], canonical)
                self.assertContains(directory, f'href="{path}"')
                self.assertContains(sitemap, f'<loc>{canonical}</loc>')

    def test_priority_content_uses_the_matching_tool_or_builder(self):
        for slug, scenario in (
            ('how-to-respond-to-a-compliment-over-text', 'reply_to_compliment'),
            ('how-to-respond-to-dry-texts', 'dry_reply'),
        ):
            with self.subTest(slug=slug):
                guide = self.client.get(reverse('situation_landing', args=[slug]))
                self.assertContains(guide, f'data-reply-entry="guide_intro" data-tool-situation="{scenario}"')
                self.assertContains(guide, f'<option value="{scenario}" selected>')
        instagram = self.client.get(reverse('pickup_line_detail', args=['dating-apps', 'instagram-dm-opener']))
        hinge = self.client.get(reverse('pickup_line_detail', args=['dating-apps', 'hinge-prompt-answers']))
        pilates = self.client.get(reverse('pickup_line_detail', args=['hobbies', 'pilates']))
        self.assertContains(instagram, 'aria-label="Choose an Instagram message"')
        self.assertContains(hinge, 'id="hinge-answer-builder"')
        self.assertNotContains(hinge, 'id="chatForm"')
        self.assertContains(pilates, 'data-reply-entry="pickup_examples"')

    def test_organic_publisher_dry_run_backup_restore_and_preserves_later_edits(self):
        topic = PickupTopic.objects.get(category__slug='hobbies', slug='fishing')
        unrelated = PickupTopic.objects.get(category__slug='hobbies', slug='cooking')
        unrelated.title = 'Admin text to preserve'
        unrelated.save()
        topic.title = 'Before publication'
        topic.save()
        with TemporaryDirectory() as folder:
            backup = Path(folder) / 'before.json'
            call_command('refresh_search_content', batch='organic', dry_run=True, backup=backup, stdout=StringIO())
            self.assertFalse(backup.exists())
            with self.assertRaises(CommandError):
                call_command('refresh_search_content', batch='organic', stdout=StringIO())
            call_command('refresh_search_content', batch='organic', backup=backup, stdout=StringIO())
            topic.refresh_from_db()
            self.assertNotEqual(topic.title, 'Before publication')
            topic.title = 'Subsequent admin edit'
            topic.save()
            call_command('refresh_search_content', batch='organic', backup=Path(folder) / 'second.json', stdout=StringIO())
            topic.refresh_from_db()
            self.assertEqual(topic.title, 'Subsequent admin edit')
            call_command('refresh_search_content', batch='organic', restore=backup, stdout=StringIO())
            topic.refresh_from_db()
            self.assertEqual(topic.title, 'Before publication')
            bad = json.loads(backup.read_text())
            bad['topics'][0]['fields']['is_active'] = False
            invalid = Path(folder) / 'invalid.json'
            invalid.write_text(json.dumps(bad))
            with self.assertRaises(CommandError):
                call_command('refresh_search_content', batch='organic', restore=invalid, stdout=StringIO())
        unrelated.refresh_from_db()
        self.assertEqual(unrelated.title, 'Admin text to preserve')
