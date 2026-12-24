import tempfile, unittest, time
from types import SimpleNamespace
from http.cookies import SimpleCookie
from unittest.mock import patch
from server import main as m

class Portal(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        scope=patch.multiple(m,DB=temp.name+'/test.db',DATABASE_URL=None,PG_POOL=None,DEMO=True)
        scope.start()
        self.addCleanup(scope.stop)
        m.init_db()
        res=m.Response()
        data={'email':'demo@example.org','password':'correct-horse-battery'}
        req=SimpleNamespace(cookies={},headers={},client=SimpleNamespace(host='127.0.0.1'))
        m.register(req,data,res)
        self.req=SimpleNamespace(cookies={'p24':SimpleCookie(res.headers['set-cookie'])['p24'].value},headers={},client=SimpleNamespace(host='127.0.0.1'))

    def test_flow(self):
        req=self.req
        job=m.jobs()[0]
        m.profile(req,m.Profile(name='Test',phone='+919000000000',skills=job['skills'],stream='CSE',year=2027,cgpa=8))
        m.settings(req,{'bookmark':job['id']})
        self.assertIn(job['id'],m.state(req)['user']['saved'])
        payload=dict(ids=[job['id']],bulk=True)
        with self.assertRaises(m.HTTPException): m.apply(req,payload)
        payload['consent']=True
        m.apply(req,payload)
        with self.assertRaises(m.HTTPException): m.apply(req,payload)
        app=m.state(req)['user']['apps'][0]
        self.assertEqual(app['match'],100)
        token={'token':app['token']}
        questions=m.test(req,token)['questions']
        self.assertEqual(len(questions),5)
        self.assertNotIn('order',m.state(req)['user']['apps'][0])
        answers=[q['options'].index(row[2]) for q,row in zip(questions,m.exam.BANK[0])]
        m.test(req,dict(token,answers=answers))
        self.assertEqual(m.state(req)['user']['apps'][0]['status'],'Passed')
        m.logout(req,m.Response(),{'erase':True})
        self.assertIsNone(m.state(req)['user'])

    def test_catalog(self):
        job=m.jobs()[0]
        self.assertTrue(all(0<=time.time()-j['posted']<86400 for j in m.jobs()))
        with patch.multiple(m,DEMO=False,feed=[job,dict(job,posted=time.time()-86401)]):
            self.assertEqual(m.jobs(),[job])
        row=dict(title='Junior Software Engineer',location='India',publishedAt=time.time(),jobUrl='https://jobs.ashbyhq.com/test',descriptionPlain='React')
        self.assertEqual(m.c.normalize(row,'Ashby','Test')['skills'],['React'])
        self.assertIsNone(m.c.normalize(dict(row,jobUrl='https://example.org'),'Ashby','Test'))

    def test_resume(self):
        result=m.exam.parse(b'Test\nCSE 2027 CGPA: 8.5\nNode.js React SQL','txt')
        self.assertEqual(result['cgpa'],'8.5')
        self.assertEqual(len(result['skills']),3)

    def test_postgres_query_placeholders(self):
        class Connection:
            def execute(self,sql,params):
                self.query=(sql,params)
                return self
        connection=Connection()
        with patch.object(m,'DATABASE_URL','postgresql://example'):
            m.execute(connection,'select * from users where email=?',('demo@example.org',))
        self.assertEqual(connection.query,('select * from users where email=%s',('demo@example.org',)))
