"""Bilingual Tkinter front end for the local FAISS toolkit."""
import argparse
import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import core
from rtl import visual
from preferences import preference_path, read_language, save_language

TEXT = {
 'title':('FAISS Semantic Code Search  •  v1.0.1','جست‌وجوی معنایی کد با FAISS  •  نسخه ۱.۰.۱'),
 'subtitle':('LOCAL VECTOR INDEXING  /  IRON CROW','ایندکس برداری محلی  /  Iron Crow'),
 'build':('Build index','ساخت ایندکس'),'search':('Search index','جست‌وجوی ایندکس'),
 'source':('Source folder','پوشه کد و اسناد'),'output':('New index folder','پوشه جدید ایندکس'),
 'model':('Local model folder','پوشه مدل محلی'),'browse':('Browse…','انتخاب…'),
 'kind':('Index type','نوع ایندکس'),'device':('Embedding device','دستگاه بردارسازی'),'batch':('Batch size','اندازه دسته'),
 'start':('Build database','ساخت پایگاه داده'),'cancel':('Cancel','لغو'),
 'db':('Trusted index folder','پوشه ایندکس مورد اعتماد'),'load':('Load index','بارگذاری ایندکس'),
 'query':('Semantic query','عبارت جست‌وجو'),'top':('Results','تعداد نتایج'),'run':('Search','جست‌وجو'),
 'rank':('Rank','رتبه'),'file':('File','فایل'),'path':('Relative path','مسیر نسبی'),'score':('Cosine similarity','شباهت کسینوسی'),
 'ready':('Ready','آماده'),'scan':('Scanning source files…','در حال گردآوری فایل‌ها…'),'embed':('Embedding chunks…','تبدیل قطعه‌ها به بردار…'),
 'index':('Building FAISS index…','ساخت ایندکس FAISS…'),'save':('Saving index…','ذخیره ایندکس…'),'complete':('Index saved','ایندکس ذخیره شد'),
 'loading':('Loading local model and index…','بارگذاری مدل محلی و ایندکس…'),'model_load':('Loading model…','بارگذاری مدل…'),
 'loaded':('Loaded {count} vectors | {device}','تعداد بردار: {count} | {device}'),
 'built':('Saved {count} vectors | embeddings: {device} | FAISS GPU: {gpu} | skipped: {skipped}','ذخیره {count} بردار | دستگاه: {device} | FAISS GPU: {gpu} | رد شده: {skipped}'),
 'found':('{count} matching chunks','{count} قطعه مرتبط'), 'searching':('Searching…','در حال جست‌وجو…'),
 'error':('Error','خطا'),'cancelled':('Cancelled before publishing an index','لغو پیش از انتشار ایندکس'),
 'cancelling':('Cancellation requested; waiting for current operation…','درخواست لغو؛ در انتظار پایان عملیات جاری…'),
 'missing':('Select all required folders.','همه پوشه‌های مورد نیاز را انتخاب کنید.'),
 'hint':('Use a local Sentence Transformers model. Only trusted indexes should be opened.','از مدل محلی Sentence Transformers استفاده کنید. فقط ایندکس مورد اعتماد را باز کنید.'),
 'buildhint':('Chunked UTF-8 source files • Flat / IVF / HNSW • CPU or CUDA embeddings','قطعه‌بندی فایل‌های UTF-8 • Flat / IVF / HNSW • بردارسازی CPU یا CUDA'),
 'searchhint':('Double-click a result to reveal the exact source file. Scores range from −1 to 1.','برای نمایش فایل دقیق روی نتیجه دوبار کلیک کنید. امتیاز بین منفی یک و یک است.'),
 'preview':('SCREENSHOT PREVIEW — synthetic rows, no live model','پیش‌نمایش تصویر — ردیف‌های آزمایشی، بدون مدل واقعی'),
 'close':('A task is running. Wait before closing (building can be cancelled).','عملیات در حال اجرا است؛ پیش از خروج منتظر بمانید (ساخت ایندکس قابل لغو است).'),
 'reload':('Index, model or device changed. Load the index again.','ایندکس، مدل یا دستگاه تغییر کرد. دوباره ایندکس را بارگذاری کنید.'),
 'loaded_legacy':('Loaded {count} vectors | {device} | old index: model identity unverified','تعداد بردار: {count} | {device} | ایندکس قدیمی: هویت مدل تأیید نشده'),
 'yes':('Yes','بله'),'no':('No','خیر'),
 'preference_fail':('Language changed; could not save the preference.','زبان تغییر کرد؛ ذخیره تنظیم زبان ممکن نشد.'),
 'invalid_query':('Enter a query and choose 1–100 results','عبارت جست‌وجو و تعداد نتایج بین ۱ تا ۱۰۰ را وارد کنید.'),
 'invalid_batch':('Batch must be 1–512','اندازه دسته باید بین ۱ تا ۵۱۲ باشد.'),
 'trust_legacy':('Older indexes without a model fingerprint cannot verify model identity. Rebuilding is recommended.','ایندکس قدیمی بدون شناسه محتوایی مدل نمی‌تواند هویت مدل را تأیید کند. بازسازی پیشنهاد می‌شود.'),

 'dependencies':('Install requirements.txt first.','ابتدا وابستگی‌های requirements.txt را نصب کنید.'),
 'trust':('Open only indexes you built or trust. Continue?','فقط ایندکس ساخته‌شده توسط خودتان یا منبع مورد اعتماد را باز کنید. ادامه؟'),
}
ERROR_FA = {
 'Source folder does not exist':'پوشه منبع وجود ندارد.',
 'Invalid chunk size or overlap':'اندازه قطعه یا هم‌پوشانی نامعتبر است.',
 'Source folder must differ from the model folder':'پوشه منبع و مدل باید متفاوت باشند.',
 'No readable supported source files':'فایل پشتیبانی‌شده و خوانایی یافت نشد.',
 'Invalid embeddings':'بردارهای نامعتبر.',
 'Zero-length embedding':'بردار با طول صفر یا نامعتبر.',
 'Unsupported index type':'نوع ایندکس پشتیبانی نمی‌شود.',
 'Select a local Sentence Transformers model folder':'پوشه محلی مدل Sentence Transformers را انتخاب کنید.',
 'Unsupported embedding device':'دستگاه بردارسازی پشتیبانی نمی‌شود.',
 'CUDA is unavailable; choose CPU or Auto':'CUDA در دسترس نیست؛ CPU یا Auto را انتخاب کنید.',
 'Choose a new output folder; existing indexes are never overwritten':'پوشه خروجی جدید انتخاب کنید؛ ایندکس موجود بازنویسی نمی‌شود.',
 'Batch must be 1–512':'اندازه دسته باید بین ۱ تا ۵۱۲ باشد.',
 'Output folder already exists':'پوشه خروجی قبلاً وجود دارد.',
 'Rebuild legacy indexes using this version':'ایندکس قدیمی را با این نسخه بازسازی کنید.',
 'Index and metadata do not match':'ایندکس و فراداده تطابق ندارند.',
 'Invalid index metadata row':'ردیف فراداده ایندکس نامعتبر است.',
 'Invalid relative source path':'مسیر نسبی فایل نامعتبر است.',
 'Enter a query and choose 1–100 results':'عبارت جست‌وجو و تعداد نتایج بین ۱ تا ۱۰۰ را وارد کنید.',
 'Model dimension differs from index':'ابعاد بردار مدل با ایندکس متفاوت است.',
 'Source file not available or outside the source directory':'فایل منبع موجود نیست یا خارج از پوشه منبع است.',
 'Model folder contains a linked directory':'پوشه مدل حاوی پوشه پیوندی است.',
 'Model folder contains an unreadable file':'پوشه مدل حاوی فایل ناخوانا است.',
 'Model folder contains no files':'پوشه مدل خالی است.',
 'Invalid model fingerprint':'شناسه محتوایی مدل نامعتبر است.',
 'Model files differ from the indexed model; select the correct model or rebuild':'فایل‌های مدل با مدل ایندکس متفاوت‌اند؛ مدل درست را انتخاب کنید یا ایندکس را بازسازی کنید.',
}
FONT='Tahoma' if os.name=='nt' else 'DejaVu Sans'
BG='#101722'; PANEL='#172334'; FIELD='#22334a'; FG='#edf3fb'; MUTED='#a7b8cd'; ACCENT='#38bdf8'

class App:
    def __init__(self,root,lang='en',tab='build',preview=False,settings_path=None):
        self.root=root; self.lang=lang; self.preview=preview; self.tab=tab; self.settings_path=None if preview else settings_path; self.identity_verified=False
        self.events=queue.Queue(); self.busy=False; self.cancel_flag=threading.Event(); self.db=None; self.rows=[]
        self.vars={k:tk.StringVar(value=v) for k,v in {'source':'','output':'','model':'','db':'','query':'','kind':'Flat','device':'auto','batch':'32','top':'10'}.items()}
        self.status=tk.StringVar(); self.progress=tk.IntVar(); self.status_key='ready'; self.status_args={}
        self.root.geometry('1100x690'); self.root.minsize(850,580); self.root.configure(bg=BG)
        style=ttk.Style(); style.theme_use('clam'); style.configure('Treeview',background=FIELD,fieldbackground=FIELD,foreground=FG,rowheight=34,borderwidth=0,font=(FONT,10)); style.configure('Treeview.Heading',background=PANEL,foreground=FG,font=(FONT,10,'bold')); style.map('Treeview',background=[('selected','#176b98')]); style.configure('Horizontal.TProgressbar',background=ACCENT,troughcolor=FIELD,bordercolor=FIELD)
        self.render()
        for key in ('db','model','device'):
            self.vars[key].trace_add('write',self.invalidate_index)
        self.poll_id=root.after(80,self.poll); root.protocol('WM_DELETE_WINDOW',self.close)
    def invalidate_index(self,*_):
        if self.db is None:return
        self.db=None;self.rows=[];self.identity_verified=False
        self.draw_rows()
        if not self.busy:self.status_set('reload')
        self.controls()
    def editable_widget(self,widget,state='normal'):
        self.editable.append((widget,state));return widget
    def error_message(self,text):
        return visual(ERROR_FA.get(text,text) if self.lang=='fa' else text)
    def t(self,key): return TEXT[key][self.lang=='fa']
    def status_set(self,key,**kw):
        self.status_key=key;self.status_args=kw
        args={k:(self.t('yes' if v else 'no') if isinstance(v,bool) else v) for k,v in kw.items()}
        self.status.set(visual(self.t(key).format(**args)))
    def label(self,p,text,**kw): return tk.Label(p,text=visual(text),bg=kw.pop('bg',PANEL),fg=kw.pop('fg',FG),font=kw.pop('font',(FONT,11)),**kw)
    def button(self,p,text,command,primary=False): return tk.Button(p,text=visual(text),command=command,bg=ACCENT if primary else FIELD,fg=BG if primary else FG,activebackground='#82d9ff',activeforeground=BG,relief='flat',padx=15,pady=8,font=(FONT,10,'bold'),cursor='hand2')
    def entry(self,p,key): return self.editable_widget(tk.Entry(p,textvariable=self.vars[key],bg=FIELD,fg=FG,insertbackground=FG,relief='flat',font=(FONT,11),justify='right' if self.lang=='fa' and key=='query' else 'left'))
    def change(self,lang=None,tab=None):
        if self.busy: return
        saved=True
        if lang:
            self.lang=lang
            if self.settings_path is not None:saved=save_language(self.settings_path,lang)
        if tab: self.tab=tab
        self.render()
        if not saved:self.status_set('preference_fail')
    def render(self):
        for child in self.root.winfo_children(): child.destroy()
        self.editable=[]
        self.root.title(visual(self.t('title'))); rtl=self.lang=='fa'; side='right' if rtl else 'left'; opposite='left' if rtl else 'right'; anchor='e' if rtl else 'w'
        head=tk.Frame(self.root,bg=BG); head.pack(fill='x',padx=26,pady=(20,10))
        titles=tk.Frame(head,bg=BG); titles.pack(side=side)
        self.label(titles,self.t('subtitle'),bg=BG,fg=ACCENT,font=(FONT,10,'bold')).pack(anchor=anchor)
        self.label(titles,self.t('title'),bg=BG,font=(FONT,22,'bold')).pack(anchor=anchor,pady=(4,0))
        self.button(head,'English' if rtl else 'فارسی',lambda:self.change(lang='en' if rtl else 'fa')).pack(side=opposite)
        nav=tk.Frame(self.root,bg=BG); nav.pack(fill='x',padx=26,pady=8)
        for key in ('build','search'): self.button(nav,self.t(key),lambda k=key:self.change(tab=k),self.tab==key).pack(side=side,padx=3)
        if self.preview: self.label(nav,self.t('preview'),bg=BG,fg='#fbbf24',font=(FONT,10)).pack(side=opposite)
        self.body=tk.Frame(self.root,bg=PANEL,padx=20,pady=18); self.body.pack(fill='both',expand=True,padx=26,pady=8)
        if self.tab=='build': self.render_build(side,opposite,anchor)
        else: self.render_search(side,opposite,anchor)
        footer=tk.Frame(self.root,bg=BG); footer.pack(side='bottom',fill='x',padx=26,pady=(0,14),before=self.body)
        self.label(footer,self.t('hint'),bg=BG,fg=MUTED,font=(FONT,9),wraplength=1000,justify='right' if rtl else 'left').pack(anchor=anchor)
        tk.Label(footer,textvariable=self.status,bg=BG,fg=ACCENT,font=(FONT,11),wraplength=1000).pack(anchor=anchor,pady=(6,0))
        self.status_set(self.status_key,**self.status_args)
        self.controls()
    def folder_row(self,p,key,side,opposite,anchor):
        row=tk.Frame(p,bg=PANEL); row.pack(fill='x',pady=6)
        self.label(row,self.t(key),width=22,anchor=anchor).pack(side=side)
        self.editable_widget(self.button(row,self.t('browse'),lambda:self.choose(key))).pack(side=opposite)
        self.entry(row,key).pack(side=side,fill='x',expand=True,padx=8,ipady=8)
    def choose(self,key):
        if self.busy:return
        if key=='output':
            from tkinter import simpledialog
            parent=filedialog.askdirectory(title=visual(self.t('output')),parent=self.root);
            if not parent:return
            name=simpledialog.askstring(self.t('output'),self.t('output'),initialvalue='faiss_db',parent=self.root)
            if name and Path(name).name==name and name not in ('.','..'):self.vars[key].set(str(Path(parent)/name))
        else:
            path=filedialog.askdirectory(title=visual(self.t(key)),parent=self.root)
            if path:self.vars[key].set(path)
            if path and key=='source' and not self.vars['output'].get():self.vars['output'].set(str(Path(path)/'faiss_db'))
    def render_build(self,side,opposite,anchor):
        self.label(self.body,self.t('buildhint'),fg=MUTED).pack(anchor=anchor,pady=(0,10))
        for k in ('source','output','model'): self.folder_row(self.body,k,side,opposite,anchor)
        settings=tk.Frame(self.body,bg=PANEL);settings.pack(fill='x',pady=16)
        for k,vals in [('kind',('Flat','IVF','HNSW')),('device',('auto','cpu','cuda')),('batch',('8','16','32','64','128'))]:
            group=tk.Frame(settings,bg=PANEL);group.pack(side=side,padx=8,fill='x',expand=True)
            self.label(group,self.t(k),fg=MUTED).pack(anchor=anchor)
            self.editable_widget(ttk.Combobox(group,textvariable=self.vars[k],values=vals,state='readonly',width=12),'readonly').pack(fill='x',pady=5)
        self.label(self.body,' • '.join(core.MODELS),fg=MUTED,font=(FONT,9),wraplength=980).pack(anchor=anchor,pady=12)
        ttk.Progressbar(self.body,variable=self.progress,maximum=100).pack(fill='x',pady=12)
        row=tk.Frame(self.body,bg=PANEL);row.pack(fill='x',pady=8)
        self.action=self.button(row,self.t('start'),self.start_build,True);self.action.pack(side=side,padx=4)
        self.cancel_btn=self.button(row,self.t('cancel'),self.cancel); self.cancel_btn.pack(side=side,padx=4)
    def render_search(self,side,opposite,anchor):
        self.folder_row(self.body,'db',side,opposite,anchor);self.folder_row(self.body,'model',side,opposite,anchor)
        loadrow=tk.Frame(self.body,bg=PANEL);loadrow.pack(fill='x',pady=6)
        self.load_btn=self.button(loadrow,self.t('load'),self.start_load);self.load_btn.pack(side=side)
        self.label(loadrow,self.t('device'),fg=MUTED).pack(side=side,padx=7)
        self.editable_widget(ttk.Combobox(loadrow,textvariable=self.vars['device'],values=('auto','cpu','cuda'),state='readonly',width=12),'readonly').pack(side=side)
        row=tk.Frame(self.body,bg=PANEL);row.pack(fill='x',pady=6)
        self.label(row,self.t('query'),fg=MUTED).pack(side=side,padx=7)
        ent=self.entry(row,'query');ent.pack(side=side,fill='x',expand=True,ipady=8);ent.bind('<Return>',lambda e:self.start_search())
        self.label(row,self.t('top'),fg=MUTED).pack(side=side,padx=7);self.editable_widget(ttk.Spinbox(row,from_=1,to=100,textvariable=self.vars['top'],width=4)).pack(side=side)
        self.action=self.button(row,self.t('run'),self.start_search,True);self.action.pack(side=opposite,padx=5)
        cols=('rank','file','path','score'); self.tree=ttk.Treeview(self.body,columns=cols,displaycolumns=tuple(reversed(cols)) if self.lang=='fa' else cols,show='headings',height=7)
        for c,w in zip(cols,(65,200,440,150)):self.tree.heading(c,text=visual(self.t(c)));self.tree.column(c,width=w,anchor='center' if c in ('rank','score') else 'w')
        self.tree.pack(fill='both',expand=True,pady=10); self.tree.bind('<Double-1>',self.open_result)
        self.label(self.body,self.t('searchhint'),fg=MUTED,font=(FONT,10)).pack(anchor=anchor)
        self.draw_rows()
    def controls(self):
        for widget,state in self.editable:widget.config(state='disabled' if self.busy else state)
        self.action.config(state='disabled' if self.busy or (self.tab=='search' and self.db is None) or self.preview else 'normal')
        if self.tab=='build':self.cancel_btn.config(state='normal' if self.busy else 'disabled')
        else:self.load_btn.config(state='disabled' if self.busy or self.preview else 'normal')
    def task(self,work):
        if self.busy or self.preview:return
        self.busy=True;self.cancel_flag.clear();self.controls()
        def run():
            try:self.events.put(('done',work()))
            except core.Cancelled:self.events.put(('cancelled',None))
            except Exception as e:self.events.put(('error',str(e)))
        threading.Thread(target=run,daemon=True).start()
    def start_build(self):
        if self.busy or self.preview:return
        p=[self.vars[k].get().strip() for k in ('source','output','model')]
        if not all(p):messagebox.showerror(visual(self.t('error')),visual(self.t('missing')),parent=self.root);return
        kind,device,batch=(self.vars[k].get() for k in ('kind','device','batch'))
        try:
            batch=int(batch)
            if not 1<=batch<=512:raise ValueError()
        except ValueError:messagebox.showerror(visual(self.t('error')),visual(self.t('invalid_batch')),parent=self.root);return
        self.progress.set(0);self.status_set('scan')
        self.task(lambda:('built',(p[1],core.build(*p,kind=kind,device=device,batch=int(batch),cancel=self.cancel_flag.is_set,progress=lambda k,v:self.events.put(('progress',(k,v)))))))
    def start_load(self):
        if self.busy or self.preview:return
        folder=self.vars['db'].get().strip(); model=self.vars['model'].get().strip(); device=self.vars['device'].get()
        if not folder:messagebox.showerror(visual(self.t('error')),visual(self.t('missing')),parent=self.root);return
        if not messagebox.askyesno(visual(self.t('load')),visual(self.t('trust')),parent=self.root):return
        self.db=None;self.rows=[];self.draw_rows();self.status_set('loading')
        def work():
            cfg,meta,index=core.read_database(folder)
            model_path=model or cfg['model_path']
            verified=core.verify_model_identity(cfg,model_path)
            m,d=core.load_model(model_path,device)
            if m.get_sentence_embedding_dimension()!=index.d:raise ValueError('Model dimension differs from index')
            return 'loaded',((cfg,meta,index,m,d),verified)
        self.task(work)
    def start_search(self):
        if self.db is None or self.busy:return
        cfg,meta,index,m,d=self.db;q=self.vars['query'].get()
        try:
            k=int(self.vars['top'].get())
            if not q.strip() or not 1<=k<=100:raise ValueError()
        except ValueError:messagebox.showerror(visual(self.t('error')),visual(self.t('invalid_query')),parent=self.root);return
        self.status_set('searching');self.rows=[];self.draw_rows()
        self.task(lambda:('found',core.search(index,meta,m,q,int(k))))
    def draw_rows(self):
        if not hasattr(self,'tree') or not self.tree.winfo_exists():return
        self.tree.delete(*self.tree.get_children())
        for rank,(idx,m,score) in enumerate(self.rows,1):self.tree.insert('', 'end',iid=str(rank-1),values=(rank,m['filename'],m['path'],f'{score:.4f}'))
    def open_result(self,event=None):
        if self.preview or self.busy or not self.db or not self.tree.selection():return
        try:
            m=self.rows[int(self.tree.selection()[0])][1];f=core.source_file(self.db[0]['source_root'],m['path'])
            if sys.platform=='win32':subprocess.Popen(['explorer.exe','/select,',str(f)])
            elif sys.platform=='darwin':subprocess.Popen(['open','-R',str(f)])
            else:subprocess.Popen(['xdg-open',str(f.parent)])
        except Exception as e:messagebox.showerror(visual(self.t('error')),self.error_message(str(e)),parent=self.root)
    def cancel(self):
        if self.busy:self.cancel_flag.set();self.status_set('cancelling')
    def poll(self):
        while True:
            try:k,v=self.events.get_nowait()
            except queue.Empty:break
            if k=='progress':self.progress.set(v[1]);self.status_set('model_load' if v[0]=='model' else v[0]);continue
            self.busy=False
            if k=='cancelled':self.status_set('cancelled')
            elif k=='error':self.status_set('error');messagebox.showerror(visual(self.t('error')),self.error_message(v),parent=self.root)
            else:
                what,data=v
                if what=='built':
                    dest,cfg=data;self.vars['db'].set(dest);self.status_set('built',count=cfg['count'],device=cfg['embedding_device'],gpu=cfg['index_gpu_used'],skipped=cfg['skipped'])
                elif what=='loaded':
                    self.db,self.identity_verified=data
                    self.status_set('loaded' if self.identity_verified else 'loaded_legacy',count=self.db[0]['count'],device=self.db[4])
                    if not self.identity_verified:messagebox.showwarning(visual(self.t('title')),visual(self.t('trust_legacy')),parent=self.root)
                elif what=='found':self.rows=data;self.draw_rows();self.status_set('found',count=len(data))
            self.controls()
        if hasattr(self,'poll_id'):
            try:self.root.after_cancel(self.poll_id)
            except tk.TclError:pass
        self.poll_id=self.root.after(80,self.poll)
    def close(self):
        if self.busy:messagebox.showinfo(visual(self.t('title')),visual(self.t('close')),parent=self.root)
        else:
            self.root.after_cancel(self.poll_id);self.root.destroy()

def main(default_tab='build'):
    p=argparse.ArgumentParser();p.add_argument('--lang',choices=('en','fa'));p.add_argument('--tab',choices=('build','search'),default=default_tab);a=p.parse_args();settings=preference_path();root=tk.Tk();App(root,a.lang or read_language(settings),a.tab,settings_path=settings);root.mainloop()
if __name__=='__main__':main()
