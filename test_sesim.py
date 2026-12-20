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
