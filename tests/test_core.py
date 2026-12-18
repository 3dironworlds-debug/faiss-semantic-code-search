import unittest
from unittest.mock import patch
import tempfile
from pathlib import Path
import numpy as np
import core

class CoreTests(unittest.TestCase):
    def test_chunk_overlap(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'a.cs').write_text('abcdefghijklmnop',encoding='utf-8')
            docs,meta,skipped=core.collect(root,root/'db',chunk_size=6,overlap=2)
            self.assertEqual(docs,['abcdef','efghij','ijklmn','mnop']);self.assertEqual([m['start'] for m in meta],[0,4,8,12]);self.assertEqual(skipped,0)
    def test_exclusions_and_unicode(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'سلام.txt').write_text('سلام جهان',encoding='utf-8');(root/'secret.json').write_text('private');(root/'.env').write_text('private');(root/'node_modules').mkdir();(root/'node_modules/a.js').write_text('skip');(root/'model').mkdir();(root/'model/config.json').write_text('{}')
            docs,meta,_=core.collect(root,root/'db',exclude=(root/'model',));self.assertEqual(docs,['سلام جهان']);self.assertEqual(meta[0]['path'],'سلام.txt')
    def test_bad_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'a.txt').write_bytes(b'\xff\xfe');(root/'b.py').write_text('print(1)');_,_,skipped=core.collect(root,root/'db');self.assertEqual(skipped,1)
    def test_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):core.collect(tmp,Path(tmp)/'db')
    def test_cancel_scan(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'x.py').write_text('x=1');
            with self.assertRaises(core.Cancelled):core.collect(p,p/'db',cancel=lambda:True)
    def test_normalize(self):np.testing.assert_allclose(core.normalized([[3,4],[0,2]]),[[.6,.8],[0,1]],atol=1e-6)
    def test_invalid_vectors(self):
        for x in ([[0,0]],[[np.nan,1]],[],[1,2]):
            with self.subTest(x=x),self.assertRaises(ValueError):core.normalized(x)
    def test_cosine_and_mapping(self):
        meta=[{'path':'a'},{'path':'b'},{'path':'c'}]
        rows=core.result_rows(meta,[2,0,1,-1,9],[0,2,4,0,0]);self.assertEqual([(i,m['path'],s) for i,m,s in rows],[(2,'c',1),(0,'a',0),(1,'b',-1)])
    def test_source_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'a.cs').write_text('class A{}');self.assertEqual(core.source_file(p,'a.cs'),p/'a.cs')
            with self.assertRaises(ValueError):core.source_file(p,'../missing')
    def test_search_bounds_and_dimension(self):
        class Model:
            def encode(self,*a,**kw):return [[1,0]]
        class Index:
            d=2;ntotal=2
            def search(self,q,k):
                assert k==2;return np.array([[0,2]]),np.array([[1,0]])
        self.assertEqual(core.search(Index(),[{'path':'a'},{'path':'b'}],Model(),'code',100)[0][1]['path'],'b')
        with self.assertRaises(ValueError):core.search(Index(),[],Model(),' ',1)
        Index.d=3
        with self.assertRaises(ValueError):core.search(Index(),[],Model(),'code',1)

try:import faiss
except ImportError:faiss=None
@unittest.skipIf(faiss is None,'FAISS unavailable')
class FaissIntegrationTests(unittest.TestCase):
    def test_three_real_indexes(self):
        rng=np.random.default_rng(17);v=core.normalized(rng.normal(size=(160,8)))
        for kind in ('Flat','IVF','HNSW'):
            with self.subTest(kind=kind):
                index,gpu=core.make_index(v,kind);d,i=index.search(v[:1],3);self.assertEqual(i[0,0],0);self.assertAlmostEqual(d[0,0],0,places=4);self.assertFalse(gpu)
    def test_build_load_search_with_test_embeddings(self):
        class Model:
            def encode(self,docs,**kwargs):return [[1,0] if 'unity' in x else [0,1] for x in docs]
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);src=p/'source';src.mkdir();(src/'a.cs').write_text('unity');(src/'b.py').write_text('python');model=p/'model';model.mkdir();(model/'config.json').write_text('{}');out=p/'index'
            with patch.object(core,'load_model',return_value=(Model(),'cpu')):cfg=core.build(src,out,model)
            cfg2,meta,index=core.read_database(out);self.assertEqual(cfg,cfg2);self.assertTrue(core.verify_model_identity(cfg2,model));self.assertEqual(core.search(index,meta,Model(),'unity',1)[0][1]['path'],'a.cs')
            with self.assertRaises(FileExistsError):core.build(src,out,model)
            with patch.object(core,'load_model',return_value=(Model(),'cpu')):
                with self.assertRaises(core.Cancelled):core.build(src,p/'cancelled',model,cancel=lambda:True)
            self.assertFalse((p/'cancelled').exists())
if __name__=='__main__':unittest.main()
