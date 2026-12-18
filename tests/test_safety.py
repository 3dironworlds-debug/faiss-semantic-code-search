import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import core
from preferences import read_language, save_language
from app import TEXT, ERROR_FA

class SafetyTests(unittest.TestCase):
    def test_language_roundtrip_and_invalid_preference(self):
        with tempfile.TemporaryDirectory() as work:
            p=Path(work)/'nested'/'preferences.json'
            self.assertEqual(read_language(p),'en')
            self.assertTrue(save_language(p,'fa'));self.assertEqual(read_language(p),'fa')
            self.assertEqual(json.loads(p.read_text()),{'language':'fa'})
            self.assertFalse(save_language(p,'invalid'));self.assertEqual(read_language(p),'fa')
            p.write_text('{broken',encoding='utf-8');self.assertEqual(read_language(p),'en')

    def test_model_fingerprint_moved_and_modified(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work);a=root/'a';b=root/'b';a.mkdir();b.mkdir()
            for model in (a,b):
                (model/'config.json').write_text('{}');(model/'weights.bin').write_bytes(b'test model')
            fingerprint=core.fingerprint_model(a)
            self.assertTrue(core.verify_model_identity({'model_fingerprint':fingerprint},b))
            (b/'weights.bin').write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'Model files differ'):core.verify_model_identity({'model_fingerprint':fingerprint},b)
            self.assertFalse(core.verify_model_identity({},b))
            with self.assertRaisesRegex(ValueError,'Invalid model fingerprint'):core.verify_model_identity({'model_fingerprint':'bad'},b)
            with self.assertRaises(core.Cancelled):core.fingerprint_model(a,cancel=lambda:True)

    def test_unity_folders_and_portable_paths(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work)
            (root/'Assets').mkdir();(root/'Assets'/'Agent.cs').write_text('class Agent {}')
            for name in ('Library','Temp','obj','Logs','UserSettings'):
                (root/name).mkdir();(root/name/'extra.txt').write_text('not indexed')
            docs,meta,_=core.collect(root,root/'db')
            self.assertEqual(docs,['class Agent {}']);self.assertEqual(meta[0]['path'],'Assets/Agent.cs')
            self.assertEqual(core.source_file(root,r'Assets\Agent.cs'),root/'Assets'/'Agent.cs')
            for path in ('../outside.txt',r'..\outside.txt',r'C:\private.txt','/etc/passwd',r'\\host\share'):
                with self.subTest(path=path),self.assertRaises(ValueError):core.relative_parts(path)

    def test_metadata_validated_before_native_read(self):
        cfg={'format':2,'count':1,'dimension':2,'metric':'squared_l2_normalized','model_path':'model','source_root':'source'}
        row={'filename':'a.cs','path':'dir/a.cs','start':0,'end':10}
        core.validate_metadata(cfg,[row])
        for bad in ([dict(row,path='../a.cs')],[dict(row,filename='other.cs')],[dict(row,end=0)],[],[None]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):core.validate_metadata(cfg,bad)

    def test_exclusive_publication_never_overwrites(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work);staged=root/'staged';staged.mkdir();out=root/'out';out.mkdir()
            (out/'sentinel').write_text('preserve')
            for name in ('index.faiss','metadata.json','config.json'):(staged/name).write_text(name)
            with self.assertRaises(FileExistsError):core.publish_staged(staged,out)
            self.assertEqual((out/'sentinel').read_text(),'preserve')
            second=root/'second';core.publish_staged(staged,second)
            self.assertEqual({p.name for p in second.iterdir()},{'index.faiss','metadata.json','config.json'})
            (staged/'metadata.json').unlink();third=root/'third'
            with self.assertRaises(FileNotFoundError):core.publish_staged(staged,third)
            self.assertFalse(third.exists())

    def test_known_localized_messages(self):
        self.assertTrue(all(len(v)==2 and all(v) for v in TEXT.values()))
        self.assertIn('Model files differ from the indexed model; select the correct model or rebuild',ERROR_FA)
        self.assertIn('Invalid relative source path',ERROR_FA)

if __name__=='__main__':unittest.main()
