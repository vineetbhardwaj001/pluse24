import unittest
from unittest.mock import patch
from types import SimpleNamespace
from fastapi import HTTPException
from server import main

class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.request=SimpleNamespace(cookies={})
        self.account={'profile':{'education':'B.E.'},'threshold':60,'prefs':{'email':False,'whatsapp':False,'language':'Hinglish'}}
    @patch('server.main.rate_limit')
    @patch('server.main.save')
    @patch('server.main.user')
    def test_existing_language_survives_other_settings(self,user,save,limit):
        user.return_value=self.account
        main.settings(self.request,{'threshold':65,'email':True,'whatsapp':False})
        self.assertEqual(self.account['prefs']['language'],'Hinglish')
        self.assertTrue(self.account['prefs']['email'])
        save.assert_called_once_with(self.account)
    @patch('server.main.rate_limit')
    @patch('server.main.save')
    @patch('server.main.user')
    def test_language_validation(self,user,save,limit):
        user.return_value=self.account
        main.settings(self.request,{'threshold':60,'email':False,'whatsapp':False,'language':'English'})
        self.assertEqual(self.account['prefs']['language'],'English')
        with self.assertRaises(HTTPException):
            main.settings(self.request,{'threshold':60,'email':False,'whatsapp':False,'language':'invalid'})
    @patch('server.main.rate_limit')
    @patch('server.main.save')
    @patch('server.main.user')
    def test_resume_update_preserves_education(self,user,save,limit):
        user.return_value=self.account
        data=main.Profile(name='Test User',cgpa=8,stream='CSE',year=2027,skills=['SQL'],phone='+919876543210')
        main.profile(self.request,data)
        self.assertEqual(self.account['profile']['education'],'B.E.')
        new=main.Profile(name='Test User',education='B.Tech',cgpa=8,stream='CSE',year=2027,skills=['SQL'],phone='+919876543210')
        main.profile(self.request,new)
        self.assertEqual(self.account['profile']['education'],'B.Tech')
