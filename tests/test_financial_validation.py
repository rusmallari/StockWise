import tempfile
import unittest
from pathlib import Path

import stockwise_app as stockwise


class FinancialValidationTests(unittest.TestCase):
    def setUp(self):
        # Use a separate database for every test.
        self.temp = tempfile.TemporaryDirectory()
        self.old_db = stockwise.DB_PATH
        self.old_testing = stockwise.app.config['TESTING']
        stockwise.DB_PATH = str(Path(self.temp.name) / 'test.db')
        stockwise.app.config['TESTING'] = True
        stockwise.init_db()

        conn = stockwise.get_db()
        conn.execute("INSERT INTO users (id, username, password_hash, created_at) VALUES (1, 'test', 'unused', '2026-11-01')")
        conn.execute("INSERT INTO categories (id, user_id, name, monthly_limit) VALUES (1, 1, 'Food', 100)")
        conn.execute("INSERT INTO transactions (id, user_id, name, amount, category, date) VALUES (1, 1, 'Lunch', 20, 'Food', '2026-11-01')")
        conn.commit()
        conn.close()

        self.client = stockwise.app.test_client()
        with self.client.session_transaction() as session:
            session['user_id'] = 1
            session['_csrf_token'] = 'test-token'

    def tearDown(self):
        stockwise.DB_PATH = self.old_db
        stockwise.app.config['TESTING'] = self.old_testing
        self.temp.cleanup()

    def post(self, path, data):
        return self.client.post(path, data=dict(data, csrf_token='test-token'))

    def rows(self, query):
        conn = stockwise.get_db()
        rows = [tuple(row) for row in conn.execute(query).fetchall()]
        conn.close()
        return rows

    def transactions(self):
        return self.rows('SELECT id, name, amount, category, date FROM transactions ORDER BY id')

    def budgets(self):
        return self.rows('SELECT id, name, monthly_limit FROM categories ORDER BY id')

    def transaction_data(self, **changes):
        data = {'name': 'Groceries', 'amount': '15.50',
                'category': 'Food', 'date': '2026-11-02'}
        data.update(changes)
        return data

    def invalid_transactions(self):
        return [
            ('negative amount', {'amount': '-10'}),
            ('zero amount', {'amount': '0'}),
            ('non-numeric amount', {'amount': 'abc'}),
            ('NaN amount', {'amount': 'nan'}),
            ('infinite amount', {'amount': 'inf'}),
            ('empty name', {'name': '   '}),
            ('invalid date', {'date': '2026-02-30'}),
            ('unknown category', {'category': 'Not a category'}),
        ]

    def test_valid_transaction(self):
        response = self.post('/transactions/add', self.transaction_data())
        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(self.transactions()), 2)
        self.assertEqual(self.transactions()[-1][1:],
                         ('Groceries', 15.50, 'Food', '2026-11-02'))

    def test_valid_budget_changes(self):
        response = self.post('/budget-settings', {'limit_1': '150',
                             'new_category': 'Travel', 'new_category_limit': '0'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.budgets(), [(1, 'Food', 150), (2, 'Travel', 0)])
        self.post('/budget-settings', {'limit_1': '0'})
        self.assertEqual(self.budgets()[0], (1, 'Food', 0))

    def test_invalid_add_transaction(self):
        for label, changes in self.invalid_transactions():
            with self.subTest(case=label):
                before = self.transactions()
                response = self.post('/transactions/add', self.transaction_data(**changes))
                self.assertLess(response.status_code, 500)
                self.assertEqual(self.transactions(), before)

    def test_invalid_edit_transaction(self):
        for label, changes in self.invalid_transactions():
            with self.subTest(case=label):
                before = self.transactions()
                response = self.post('/transactions/1/edit', self.transaction_data(**changes))
                self.assertLess(response.status_code, 500)
                self.assertEqual(self.transactions(), before)

    def test_invalid_existing_budget(self):
        for value in ('-10', 'abc', 'nan', 'inf'):
            with self.subTest(limit=value):
                self.post('/budget-settings', {'limit_1': '100'})
                before = self.budgets()
                response = self.post('/budget-settings', {'limit_1': value})
                self.assertLess(response.status_code, 500)
                self.assertEqual(self.budgets(), before)

    def test_invalid_new_budget(self):
        for value in ('-10', 'abc', 'nan', 'inf'):
            with self.subTest(limit=value):
                before = self.budgets()
                response = self.post('/budget-settings', {
                    'new_category': 'Travel ' + value, 'new_category_limit': value})
                self.assertLess(response.status_code, 500)
                self.assertEqual(self.budgets(), before)

    def test_invalid_budget_does_not_save_other_changes(self):
        before = self.budgets()
        response = self.post('/budget-settings', {'limit_1': '150',
                             'new_category': 'Travel', 'new_category_limit': '-10'})
        self.assertLess(response.status_code, 500)
        self.assertEqual(self.budgets(), before)


if __name__ == '__main__':
    unittest.main()
