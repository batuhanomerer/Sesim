"""Local tests with generated tones and a temporary library. No personal recordings."""
import base64
import io
import os
import tempfile
import unittest
import zipfile
from unittest.mock import patch
import numpy as np


class LocalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        with patch.dict(os.environ, SESIM_HOME=cls.tmp.name):
            import studio
            cls.app=studio
        assert str(studio.home)==os.path.realpath(cls.tmp.name)
    def test_library(self):
        app=self.app
        self.assertEqual(app.state()['refs'],[])
        self.assertEqual(app.state()['trained'],0)
        with self.assertRaises(ValueError):
            app.action('/generate',dict(text='Merhaba'))
        tone=np.round(10000*np.sin(np.arange(120000)*.052)).astype('<i2')
        args=dict(name='test tone',lang='en',pcm=base64.b64encode(tone).decode())
        with self.assertRaises(ValueError):
            app.action('/ref',args)
        id=app.action('/ref',dict(args,own_voice=True))['id']
        self.assertEqual(len(app.state()['refs']),1)
        with zipfile.ZipFile(io.BytesIO(app.export())) as archive:
            self.assertIn('wavs/'+id+'.wav',archive.namelist())
        with self.assertRaises(ValueError):
            app.action('/delete',{'kind':'refs','id':'../invalid'})
        app.action('/delete',{'kind':'refs','id':id})
        self.assertEqual(app.state()['refs'],[])
    def test_all_profile_sizes(self):
        from voice import Speaker
        from unittest.mock import Mock
        s=Speaker.__new__(Speaker)
        s.last=None
        s.encoder=Mock()
        def encode(_,args):
            n=s.encoder.run.call_count
            return (np.ones((1,3,4),"f"),np.full((1,90),n,"int64"),
                    np.ones((1,8),"f"),np.full((1,180,80),n,"f"))
        s.encoder.run.side_effect=encode
        tone=np.sin(np.arange(96000)*.05).astype("f")*.25
        for size in (8,16,32,64):
            s.encoder.run.reset_mock()
            _,codes,_,mel=s.condition([tone]*size)
            self.assertEqual(s.encoder.run.call_count,size)
            self.assertEqual(codes.shape,(1,240))
            self.assertEqual(mel.shape,(1,480,80))
            self.assertEqual(set(codes[0]),set(range(1,size+1)))
            np.testing.assert_array_equal(np.repeat(codes,2,axis=1),mel[:,:,0])
            self.assertLessEqual(np.ptp(np.unique(codes,return_counts=True)[1]),1)
    def test_limit_and_prompts(self):
        import json
        from locations import ROOT
        p=json.loads((ROOT/'prompts.json').read_text('utf8'))
        for lang in ('tr','en'):
            self.assertEqual(len(set(p[lang])),64)
        with patch.object(self.app,'entries',return_value=[{'id':'x'}]*64):
            with self.assertRaisesRegex(ValueError,"64"):
                self.app.action('/ref',dict(own_voice=True))
    def test_timing_and_text(self):
        from reading import time_phrases,spoken,mismatch
        from voice import prepare_ref
        self.assertEqual(spoken('24 kHz'),'twenty four kilohertz')
        self.assertEqual(mismatch('twenty four','24'),0)
        with self.assertRaises(ValueError):
            prepare_ref(np.zeros(120000))
        tone=(.2*np.sin(np.arange(48000)*.052)).astype('f')
        out,natural=time_phrases([tone,tone],[.24],4.5)
        self.assertEqual(len(out),108000)
        self.assertEqual(natural,4.24)
        with self.assertRaises(ValueError):
            time_phrases([tone],[],.1)

if __name__=='__main__':
    unittest.main()
