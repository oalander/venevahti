import unittest
from dashboard_request import apply
class TestDashboard(unittest.TestCase):
    def setUp(self):
        self.data={'ads':[]};self.sources=[];self.today='2026-12-09'
    def act(self,cmd):return apply(self.data,self.sources,cmd,self.today)
    def test_add_remove_boats(self):
        b={'action':'add-boat','model':'Bavaria 36','country':'Finland','url':'https://example.com/boats/1','price':50000,'year':2000,'lengthFt':36,'permission':True}
        self.assertTrue(self.act(b));self.assertFalse(self.act(dict(b,url=b['url']+'?utm_source=x')))
        self.assertTrue(self.act(dict(b,url='https://example.com/boats/2')))
        self.assertEqual(len(self.data['ads']),2)
        self.assertTrue(self.act({'action':'remove-boat','id':self.data['ads'][0]['id']}))
        self.assertEqual(len(self.data['ads']),1)
    def test_source(self):
        s={'action':'add-source','name':'Broker','country':'Sweden','url':'https://example.com/','searchUrl':'https://example.com/sail'}
        self.assertTrue(self.act(s));self.assertFalse(self.act(s))
        self.assertTrue(self.act(dict(s,action='remove-source')));self.assertEqual(self.sources,[])
    def test_saved_search(self):
        s={'action':'add-source','name':'Broker','country':'Finland','url':'https://example.com/'}
        self.assertTrue(self.act(s))
        edit={'action':'edit-source-search','url':s['url'],'country':'Finland','searchUrl':'https://example.com/results?haku=P123&price=50000'}
        self.assertTrue(self.act(edit))
        self.assertEqual(self.sources[0]['searchUrl'],edit['searchUrl'])
        self.assertEqual(self.sources[0]['searchMode'],'saved')
        self.assertFalse(self.act(edit))
        with self.assertRaises(ValueError):self.act(dict(edit,searchUrl='https://example.com/?access_token=secret'))
        self.assertTrue(self.act(dict(edit,searchUrl='')))
        self.assertEqual(self.sources[0]['searchMode'],'manual')
    def test_reject(self):
        with self.assertRaises(ValueError):self.act({'action':'add-source','name':'bad','country':'Finland','url':'javascript:alert(1)'})
        with self.assertRaises(ValueError):self.act({'action':'add-boat','permission':False})
if __name__=='__main__':unittest.main()
