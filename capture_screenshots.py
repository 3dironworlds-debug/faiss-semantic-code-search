"""Capture the actual application windows using synthetic, visibly labeled UI data."""
from pathlib import Path
import tkinter as tk
from PIL import ImageGrab
from app import App

def main():
    out=Path(__file__).resolve().parent/'assets';out.mkdir(exist_ok=True)
    for lang in ('en','fa'):
        root=tk.Tk();root.geometry('1100x690+20+20');app=App(root,lang,'build',preview=True);root.geometry('1100x690+20+20')
        app.vars['source'].set('C:/Example/UnityProject');app.vars['output'].set('C:/Example/Indexes/code-v1');app.vars['model'].set('C:/Models/all-MiniLM-L6-v2')
        app.vars['kind'].set('HNSW');root.update_idletasks();root.update()
        def capture(name):
            root.update_idletasks();root.update();root.after(250);root.update();x,y=root.winfo_rootx(),root.winfo_rooty();ImageGrab.grab(bbox=(x,y,x+root.winfo_width(),y+root.winfo_height())).save(out/name)
        capture(f'builder-{lang}.png')
        app.vars['db'].set('C:/Example/Indexes/code-v1');app.vars['query'].set('enemy pathfinding')
        app.rows=[(2,{'filename':'EnemyNavigator.cs','path':'Assets/AI/EnemyNavigator.cs'},.8732),(7,{'filename':'AStar.cs','path':'Assets/Navigation/AStar.cs'},.8021),(1,{'filename':'PatrolAgent.cs','path':'Assets/AI/PatrolAgent.cs'},.7165)]
        app.change(tab='search');app.status_set('found',count=len(app.rows));capture(f'search-{lang}.png');root.destroy()
if __name__=='__main__':main()
