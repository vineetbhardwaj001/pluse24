import unittest
from unittest.mock import Mock
from server import developer

class RecentLearningTests(unittest.TestCase):
    def test_recent_lookup_uses_account_and_latest_timestamp(self):
        execute=Mock()
        execute.return_value.fetchall.return_value=[('frontend',1,12),('backend',0,10)]
        self.assertEqual(developer.recent_learning(None,execute,'account@example.com'),{'course':'frontend','module':1,'updated':12})
        args=execute.call_args.args
        self.assertEqual(args[2],('account@example.com','account@example.com'))
        self.assertIn('ORDER BY updated DESC',args[1])
        self.assertIn('UNION ALL',args[1])
    def test_invalid_old_course_is_ignored(self):
        execute=Mock()
        execute.return_value.fetchall.return_value=[('removed',0,20),('backend',999,15),('ai',0,10)]
        self.assertEqual(developer.recent_learning(None,execute,'account@example.com')['course'],'ai')
    def test_empty_history(self):
        execute=Mock()
        execute.return_value.fetchall.return_value=[]
        self.assertIsNone(developer.recent_learning(None,execute,'account@example.com'))
