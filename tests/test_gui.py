import os
import unittest
import tkinter as tk
from unittest.mock import patch
from app import App
@unittest.skipUnless(os.environ.get('DISPLAY') or os.name=='nt','Display unavailable')
class GuiTests(unittest.TestCase):
    def setUp(self):self.root=tk.Tk();self.app=App(self.root);self.root.update()
    def tearDown(self):self.root.after_cancel(self.app.poll_id);self.root.destroy()
    def test_language_and_fields(self):
        self.app.vars['source'].set('example');self.app.change(lang='fa');self.assertEqual(self.app.t('build'),'ساخت ایندکس');self.assertEqual(self.app.vars['source'].get(),'example');self.app.change(lang='en');self.assertEqual(self.app.t('build'),'Build index')
    def test_exact_result_selection(self):
        a=self.app;a.change(tab='search');a.rows=[(5,{'filename':'x.cs','path':'dir/x.cs'},.8),(1,{'filename':'y.cs','path':'dir/y.cs'},.6)];a.db=({'source_root':'root'},None,None,None,None);a.draw_rows();a.tree.selection_set('0')
        with patch('app.core.source_file',return_value=__import__('pathlib').Path('/tmp/x.cs')) as f,patch('app.subprocess.Popen'):
            a.open_result();f.assert_called_once_with('root','dir/x.cs')
    def test_queue_updates(self):
        a=self.app;a.busy=True;a.events.put(('progress',('embed',55)));a.events.put(('done',('built',('new-index',{'count':3,'embedding_device':'cpu','index_gpu_used':False,'skipped':0}))));a.poll();self.assertEqual(a.progress.get(),55);self.assertFalse(a.busy);self.assertEqual(a.vars['db'].get(),'new-index')

    def test_changed_index_invalidates_loaded_rows(self):
        a=self.app;a.change(tab='search')
        a.db=({'source_root':'root'},None,None,None,None)
        a.rows=[(1,{'filename':'a.cs','path':'a.cs'},.7)];a.draw_rows();a.controls()
        a.vars['db'].set('different')
        self.assertIsNone(a.db);self.assertEqual(a.rows,[])
        self.assertEqual(a.action.cget('state'),'disabled');self.assertEqual(a.status_key,'reload')
    def test_bilingual_column_order_and_busy_inputs(self):
        a=self.app;a.change(tab='search',lang='fa')
        self.assertEqual(tuple(a.tree.tk.splitlist(a.tree.cget('displaycolumns'))),('score','path','file','rank'))
        a.busy=True;a.controls()
        self.assertTrue(all(str(widget.cget('state'))=='disabled' for widget,_ in a.editable))
        a.busy=False;a.controls()
        self.assertTrue(all(str(widget.cget('state'))==state for widget,state in a.editable))
