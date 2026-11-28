import unittest, tempfile, subprocess, sys, os, json, time, socket
from pathlib import Path
from urllib.request import build_opener, HTTPCookieProcessor, Request
from urllib.error import HTTPError
from http.cookiejar import CookieJar
ROOT=Path(__file__).resolve().parents[1]
NAME='FixMyCity'
class Client:
    def __init__(self,base): self.base=base;self.op=build_opener(HTTPCookieProcessor(CookieJar()));self.csrf=''
    def req(self,path,data=None,status=200):
        req=Request(self.base+'/api/'+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json','X-CSRF':self.csrf})
        try:r=self.op.open(req,timeout=5)
        except HTTPError as e:r=e
        with r: code=r.code;out=json.load(r)
        assert code==status,(path,code,out,status)
        return out
    def login(self,email):
        v=self.req('login',{'email':email,'password':NAME+'123!'});self.csrf=v['csrf'];return v['user']
class Integration(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); s=socket.socket();s.bind(('127.0.0.1',0));port=s.getsockname()[1];s.close();self.base=f'http://127.0.0.1:{port}'
        self.proc=subprocess.Popen([sys.executable,str(ROOT/'app.py'),'--port',str(port)],env={**os.environ,'APP_DB':str(Path(self.temp.name)/'test.db'),'APP_DEMO':'1'},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        for _ in range(100):
            try: self.a=Client(self.base);self.a.req('config');break
            except OSError:time.sleep(.05)
        else:self.fail('Server did not start')
        self.b=Client(self.base)
    def tearDown(self):self.proc.terminate();self.proc.wait(timeout=5);self.temp.cleanup()
    def test_auth(self):
        self.a.req('state',status=401);self.a.req('login',{'email':'bad@example.com','password':'wrong'},401);r=self.a.req('register',{'name':'New Test','email':'new@example.com','password':'StrongPass123!'});self.assertEqual(r['user']['role'],'member');self.a.req('state');self.a.req('logout',{},403);self.a.csrf=r['csrf'];self.a.req('logout',{});self.a.req('state',status=401)
    def test_workflow(self):
        self.a.login('citizen@fixmycity.demo');self.b.login('officer@fixmycity.demo');self.a.req('report',{'title':'Test road','category':'Road damage','description':'Pothole','location':'Public street','lat':7.2,'lon':80.5,'photo':''});i=self.a.req('state')['reports'][0]['id'];self.a.req('status',{'id':i,'status':'in_review','note':'Testing'},403);self.a.req('vote',{'id':i});self.assertEqual(self.a.req('state')['reports'][0]['votes'],1);self.a.req('comment',{'id':i,'body':'Please repair'});self.b.req('status',{'id':i,'status':'resolved','note':'Skip'},409)
        for status in ['in_review','in_progress','resolved']:self.b.req('status',{'id':i,'status':status,'note':'Updated'})
        r=self.a.req('state')['reports'][0];self.assertEqual(r['status'],'resolved');self.assertEqual(len(r['history']),4)
    def test_admin_triage_notifications_and_moderation(self):
        self.a.login('citizen@fixmycity.demo'); self.b.login('admin@fixmycity.demo'); officer=Client(self.base); uid=officer.login('officer@fixmycity.demo')['id']; other=Client(self.base); other.login('jihaa@fixmycity.demo')
        rid=self.a.req('report',{'title':'Test leak','category':'Water leak','description':'Public pipe','location':'Kandy','lat':None,'lon':None})['id']
        self.a.req('triage',{'id':rid,'priority':'urgent','assigned':uid},403); self.a.req('notice',{'title':'Test','body':'Test bulletin'},403)
        self.b.req('triage',{'id':rid,'priority':'urgent','assigned':uid}); self.assertEqual(self.a.req('state')['reports'][0]['priority'],'urgent'); self.assertTrue(any(n['report']==rid for n in officer.req('state')['notifications']))
        self.a.req('watch',{'id':rid}); self.assertEqual(self.a.req('state')['reports'][0]['watched'],1); other.req('status',{'id':rid,'status':'in_review','note':'Verified'}); self.assertEqual(self.a.req('state')['reports'][0]['assigned'],uid)
        self.a.req('comment',{'id':rid,'body':'Please fix'}); cid=self.a.req('state')['reports'][0]['comments'][0]['id']; self.a.req('moderate',{'id':rid,'comment_id':cid},403);self.b.req('moderate',{'id':rid,'comment_id':cid});self.assertEqual(self.a.req('state')['reports'][0]['comments'],[])
        self.b.req('notice',{'title':'Road repair','body':'Works scheduled'}); self.assertEqual(self.a.req('state')['notices'][0]['title'],'Road repair');self.assertTrue(self.b.req('state')['audit']);self.assertEqual(self.a.req('state')['audit'],[])
        self.a.req('notifications/read',{}); self.assertTrue(all(n['seen'] for n in self.a.req('state')['notifications']))
if __name__=='__main__':unittest.main()
