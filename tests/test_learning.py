import unittest
from unittest.mock import patch
import httpx
from server import tutor, developer

class LearningTests(unittest.TestCase):
    def test_directory_covers_all_categories(self):
        self.assertEqual(len({g['category'] for g in developer.GUIDES}),8)
        self.assertEqual(len(developer.GUIDE_MAP),len(developer.GUIDES))
        for g in developer.GUIDES:
            self.assertTrue(g['steps'] and g['prompt'] and g['models'] and g['project'])
            self.assertTrue(g['docs'].startswith('https://'))

    @patch.dict('os.environ',{'GROQ_API_KEY':'test-key','GEMINI_API_KEY':'','GROQ_MODEL':'openai/gpt-oss-20b'},clear=False)
    @patch('server.tutor.httpx.post')
    def test_groq_contract(self,post):
        post.return_value=httpx.Response(200,json={'choices':[{'message':{'content':'Example explanation'}}]},request=httpx.Request('POST','https://api.groq.com'))
        result=tutor.answer('Explain HTTP','study context','English','groq')
        self.assertEqual(result['answer'],'Example explanation')
        self.assertEqual(result['provider'],'groq')
        args,kw=post.call_args
        self.assertEqual(args[0],'https://api.groq.com/openai/v1/chat/completions')
        self.assertNotIn('test-key',str(result))
        self.assertEqual(kw['json']['max_completion_tokens'],1000)

    @patch.dict('os.environ',{'GROQ_API_KEY':'test-groq','GEMINI_API_KEY':'test-gemini'},clear=False)
    @patch('server.tutor.httpx.post')
    def test_auto_falls_back_to_gemini(self,post):
        post.side_effect=[httpx.ConnectError('test failure'),httpx.Response(200,json={'steps':[{'type':'model_output','content':[{'type':'text','text':'Fallback answer'}]}]},request=httpx.Request('POST','https://generativelanguage.googleapis.com'))]
        self.assertEqual(tutor.answer('Explain SQL','lesson','Hinglish')['provider'],'gemini')
        self.assertEqual(post.call_count,2)

    @patch.dict('os.environ',{'GROQ_API_KEY':'','GEMINI_API_KEY':''},clear=False)
    def test_no_provider(self):
        with self.assertRaises(RuntimeError):
            tutor.answer('Explain SQL','lesson','English')
