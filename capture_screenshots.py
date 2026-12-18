"""Capture actual application windows with synthetic, visibly labelled data."""
import argparse
import os
from pathlib import Path
import tkinter as tk
from PIL import ImageGrab
from app import App

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output-dir',type=Path,default=Path(__file__).resolve().parent/'assets')
    args=parser.parse_args();out=args.output_dir
    out.mkdir(parents=True,exist_ok=True)
    if os.name=='nt':
        try:
            import ctypes
            ctypes.windll.user32.SetProcessDPIAware()
        except (AttributeError,OSError):
            pass
    for lang in ('en','fa'):
        root=tk.Tk()
        try:
            app=App(root,lang,'build',preview=True)
            width=min(1100,root.winfo_screenwidth()-60)
            height=min(690,root.winfo_screenheight()-90)
            if width<850 or height<580:raise RuntimeError('Screen too small for a complete application screenshot')
            root.geometry(f'{width}x{height}+20+20')
            root.attributes('-topmost',True);root.lift()
            app.vars['source'].set('C:/Example/UnityProject')
            app.vars['output'].set('C:/Example/Indexes/code-v1')
            app.vars['model'].set('C:/Example/Models/MiniLM')
            app.vars['kind'].set('HNSW')
            def capture(name):
                root.update_idletasks();root.update();root.after(350);root.update()
                x,y=root.winfo_rootx(),root.winfo_rooty()
                image=ImageGrab.grab(bbox=(x,y,x+root.winfo_width(),y+root.winfo_height()))
                if image.width<850 or image.height<580:raise RuntimeError('Incomplete screenshot')
                image.save(out/name)
            capture(f'builder-{lang}.png')
            app.vars['db'].set('C:/Example/Indexes/code-v1')
            app.vars['query'].set('enemy pathfinding' if lang=='en' else 'مسیریابی دشمن')
            app.rows=[(2,{'filename':'EnemyNavigator.cs','path':'Assets/AI/EnemyNavigator.cs'},.8732),
                      (7,{'filename':'AStar.cs','path':'Assets/Navigation/AStar.cs'},.8021),
                      (1,{'filename':'PatrolAgent.cs','path':'Assets/AI/PatrolAgent.cs'},.7165)]
            app.change(tab='search');app.status_set('found',count=len(app.rows))
            capture(f'search-{lang}.png')
        finally:
            if 'app' in locals() and hasattr(app,'poll_id'):
                try:root.after_cancel(app.poll_id)
                except tk.TclError:pass
            root.destroy()
    (out/'SCREENSHOTS.md').write_text(
        '# Actual v1.0.1 application screenshots\n\n'
        'Actual Tkinter preview windows. Example paths and scores are synthetic; no embedding model was run.\n\n'
        '## English\n\n![Builder](builder-en.png)\n\n![Search](search-en.png)\n\n'
        '## فارسی\n\n![ساخت ایندکس](builder-fa.png)\n\n![جست‌وجو](search-fa.png)\n',
        encoding='utf-8',newline='\n')
    print('Four actual bilingual preview screenshots saved.')

if __name__=='__main__':main()
