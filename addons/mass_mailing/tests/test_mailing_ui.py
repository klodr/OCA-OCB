# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo.addons.base.tests.common import HttpCaseWithUserDemo
from odoo.addons.mass_mailing.tests.common import MassMailCommon
from odoo.tests import tagged


@tagged('-at_install', 'post_install')
class TestMailingUi(MassMailCommon, HttpCaseWithUserDemo):

    @classmethod
    def setUpClass(cls):
        super(TestMailingUi, cls).setUpClass()

        cls.user_marketing.write({
            'groups_id': [
                (4, cls.env.ref('mail.group_mail_template_editor').id),
            ],
        })
        cls.user_demo.write({
            'groups_id': [
                (4, cls.env.ref('mass_mailing.group_mass_mailing_campaign').id),
                (4, cls.env.ref('mass_mailing.group_mass_mailing_user').id),
            ],
        })

    def test_mailing_campaign_tour(self):
        # self.env.ref('base.group_user').write({'implied_ids': [(4, self.env.ref('mass_mailing.group_mass_mailing_campaign').id)]})
        campaign = self.env['utm.campaign'].create({
            'name': 'Test Newsletter',
            'user_id': self.env.ref("base.user_admin").id,
            'tag_ids': [(4, self.env.ref('utm.utm_tag_1').id)],
        })
        self.env['mailing.mailing'].create({
            'name': 'First Mailing to disply x2many',
            'subject': 'Bioutifoul mailing',
            'state': 'draft',
            'campaign_id': campaign.id,
        })
        self.env['mailing.list'].create({
            'name': 'Test Newsletter',
        })
        self.user_marketing.write({
            'groups_id': [
                (4, self.env.ref('mass_mailing.group_mass_mailing_campaign').id),
            ],
        })
        self.start_tour("/odoo", 'mailing_campaign', login="user_marketing")

    def test_mailing_editor_tour(self):
        mailing = self.env['mailing.mailing'].search([('subject', '=', 'TestFromTour')], limit=1)
        self.assertFalse(mailing)
        self.start_tour("/odoo", 'mailing_editor', login="user_marketing")

        # The tour created and saved a mailing. The edited version should be
        # saved in body_arch, and its transpiled version (see convert_inline)
        # for email client compatibility should be saved in body_html. This
        # ensures both fields have different values (the mailing body should
        # have been converted to a table in body_html).
        mailing = self.env['mailing.mailing'].search([('subject', '=', 'TestFromTour')], limit=1)
        self.assertTrue(mailing)
        self.assertIn('data-snippet="s_title"', mailing.body_arch)
        self.assertTrue(mailing.body_arch.startswith('<div'))
        self.assertIn('data-snippet="s_title"', mailing.body_html)
        self.assertTrue(mailing.body_html.startswith('<table'))

    def test_mailing_editor_theme_tour(self):
        self.start_tour('/odoo', 'mailing_editor_theme', login="demo")

    def test_snippets_mailing_menu_tabs_tour(self):
        self.start_tour("/odoo", 'snippets_mailing_menu_tabs', login="demo")

    def test_snippets_mailing_menu_toolbar_tour(self):
        self.start_tour("/odoo", 'snippets_mailing_menu_toolbar', login="demo")

    def test_snippets_mailing_menu_toolbar_mobile_tour(self):
        self.start_tour("/odoo", 'snippets_mailing_menu_toolbar_mobile', login="demo")

    def test_mass_mailing_code_view_tour(self):
        self.start_tour("/odoo?debug=tests", 'mass_mailing_code_view_tour', login="demo")

    def test_mailing_readonly_inline_placeholders(self):
        """A sent mailing with a <t> wrapping elements opens without error and
        only the <t> with inline contents are marked as inline."""
        mailing = self.env['mailing.mailing'].create({
            'subject': 'Sent mailing with a conditional line',
            'mailing_model_id': self.env['ir.model']._get_id('res.partner'),
            'state': 'done',
            'body_arch': (
                '<div class="o_layout"><p>'
                '<t t-if="object.city" class="o_test_inline">City: <t t-out="object.city"></t><br></t>'
                '</p><t t-if="object.street" class="o_test_block"><div>block</div></t></div>'
            ),
        })
        self.browser_js(
            f'/odoo/action-mass_mailing.mailing_mailing_action_mail/{mailing.id}',
            """
            const check = () => {
                const frame = document.querySelector(".o_field_widget[name='body_arch'] iframe");
                const body = frame && frame.contentDocument.body;
                if (!body || !body.querySelector("t.o_test_inline[data-oe-t-inline]")) {
                    setTimeout(check, 100);
                } else if (body.querySelector("t.o_test_block[data-oe-t-inline]")) {
                    console.error("a <t> holding a block element is marked inline");
                } else {
                    console.log("test successful");
                }
            };
            check();
            """,
            ready="!!document.querySelector('.o_form_view')",
            login='admin',
        )
