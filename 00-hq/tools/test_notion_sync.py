#!/usr/bin/env python3
"""Tests for notion_sync.py (no network)."""
import contextlib, io, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import notion_sync as ns


def pr(n, title, branch, draft=True, state='open', merged=None, closed=None):
    return {'number': n, 'title': title, 'head': {'ref': branch}, 'draft': draft, 'state': state,
            'merged_at': merged, 'closed_at': closed or merged, 'updated_at': '2026-12-22T10:00:00Z'}


class T(unittest.TestCase):
    def test_product_and_owner(self):
        r = ns.row_for(pr(176, 'Deploy recipe: bundle Map Story functions', 'b11-stage-bundle-mapstory', False))
        self.assertEqual((r['product'], r['owner'], r['status']), ('Map Story', 'Deploy team', 'Open PR'))
        r = ns.row_for(pr(169, 'Proposed motion kit: 20 small transitions', 'ui/motion-20-reels'))
        self.assertEqual(r['product'], 'Website')
        r = ns.row_for(pr(4, 'b2 A449: Kalpa Thali calorie tracker', 'b2-thali'))
        self.assertEqual((r['product'], r['owner']), ('Micro-apps', 'Micro-apps team'))
        r = ns.row_for(pr(131, 'Gold bot: loss audit', 'gold-loss-audit'))
        self.assertEqual((r['product'], r['owner']), ('Gold bot', 'Trading team'))

    def test_clean_strips_links_and_keys(self):
        t = ns.clean('Fix see https://github.com/x/y and gitlab.com/a token ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789')
        self.assertNotIn('http', t)
        self.assertNotIn('github', t)
        self.assertNotIn('gitlab', t)
        self.assertNotIn('ABCDEFGHIJ', t)

    def test_plan_create_update_close(self):
        existing = {'pr-1': {'id': 'a', 'status': 'Draft PR'}, 'pr-2': {'id': 'b', 'status': 'Open PR'},
                    'pr-3': {'id': 'c', 'status': 'Done'}, 'task-x': {'id': 'd', 'status': 'Waiting on Sir'}}
        closed = {2: pr(2, 'Kits thing', 'kits/x', False, 'closed', '2026-12-22T11:00:00Z')}
        looked = []
        def lookup(n):
            looked.append(n)
            return closed.get(n)
        out = ns.plan(existing, [pr(1, 'Tab Lifeboat 2.7', 'feat/tab-lifeboat'), pr(9, 'New site page', 'site/x')], lookup)
        acts = {(a, pid, r['key'], r['status']) for a, pid, r in out}
        self.assertIn(('update', 'a', 'pr-1', 'Draft PR'), acts)
        self.assertIn(('create', None, 'pr-9', 'Draft PR'), acts)
        self.assertIn(('update', 'b', 'pr-2', 'Done'), acts)
        self.assertEqual(looked, [2])  # done rows and task rows are never touched

    def test_props_shape(self):
        p = ns.notion_props(ns.row_for(pr(5, 'x', 'y')))
        self.assertEqual(p['PR number'], {'number': 5})
        self.assertEqual(p['Sync key']['rich_text'][0]['text']['content'], 'pr-5')

    def test_plan_adds_a_row_for_a_pr_that_opened_and_merged_between_two_runs(self):
        # 1 Jan 2027: 123 pull requests since 22 Dec never got a row, because only open ones were listed.
        existing = {'pr-3': {'id': 'c', 'status': 'Done'}}
        quick = [pr(7, 'Site fix', 'site/x', False, 'closed', '2026-12-22T11:00:00Z'),
                 pr(8, 'Dropped idea', 'site/y', True, 'closed', None, '2026-12-22T11:30:00Z'),
                 pr(3, 'Old one', 'site/z', False, 'closed', '2026-12-20T11:00:00Z')]
        out = ns.plan(existing, [], lambda n: None, quick)
        acts = {(a, pid, r['key'], r['status']) for a, pid, r in out}
        self.assertEqual(acts, {('create', None, 'pr-7', 'Done'), ('create', None, 'pr-8', 'Closed')})

    def test_recently_closed_keeps_only_the_last_days(self):
        prs = [pr(7, 'a', 'x', False, 'closed', '2027-01-01T06:00:00Z'),
               pr(6, 'b', 'x', False, 'closed', None, '2026-12-30T05:00:00Z'),
               pr(5, 'c', 'x', False, 'closed', '2026-12-25T06:00:00Z')]
        kept = ns.recently_closed(prs, '2027-01-01T12:00:00Z', days=3)
        self.assertEqual([p['number'] for p in kept], [7, 6])

    def test_no_token_is_quiet(self):
        os.environ.pop('NOTION_TOKEN', None)
        said = io.StringIO()  # kept out of the job's log: that line made a working secret look missing
        with contextlib.redirect_stdout(said):
            self.assertEqual(ns.main(), 0)
        self.assertIn('NOTION_TOKEN secret is not set', said.getvalue())


if __name__ == '__main__':
    unittest.main()
