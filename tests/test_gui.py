import os
import unittest
import tkinter as tk
from unittest.mock import patch
from app import App
@unittest.skipUnless(os.environ.get('DISPLAY') or os.name=='nt','Display unavailable')
class GuiTests(unittest.TestCase):
    def setUp(self):self.root=tk.Tk();self.app=App(self.root);self.root.update()
    def tearDown(self):self.root.destroy()
    def test_language_and_fields(self):
        self.app.vars['source'].set('example');self.app.change(lang='fa');self.assertEqual(self.app.t('build'),'ساخت ایندکس');self.assertEqual(self.app.vars['source'].get(),'example');self.app.change(lang='en');self.assertEqual(self.app.t('build'),'Build index')
    def test_exact_result_selection(self):
        a=self.app;a.change(tab='search');a.rows=[(5,{'filename':'x.cs','path':'dir/x.cs'},.8),(1,{'filename':'y.cs','path':'dir/y.cs'},.6)];a.db=({'source_root':'root'},None,None,None,None);a.draw_rows();a.tree.selection_set('0')
        with patch('app.core.source_file',return_value=__import__('pathlib').Path('/tmp/x.cs')) as f,patch('app.subprocess.Popen'):
            a.open_result();f.assert_called_once_with('root','dir/x.cs')
    def test_queue_updates(self):
        a=self.app;a.busy=True;a.events.put(('progress',('embed',55)));a.events.put(('done',('built',('new-index',{'count':3,'embedding_device':'cpu','index_gpu_used':False,'skipped':0}))));a.poll();self.assertEqual(a.progress.get(),55);self.assertFalse(a.busy);self.assertEqual(a.vars['db'].get(),'new-index')
