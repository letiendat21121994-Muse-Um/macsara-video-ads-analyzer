"""Open a chosen local creative folder in the persistent Studio. No downloads."""
import argparse, json, os, urllib.request, urllib.error, webbrowser
from pathlib import Path
from flexible_app import Project, Handler, ThreadingHTTPServer, secrets

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root');parser.add_argument('--port',type=int,default=8766)
    args=parser.parse_args()
    root=args.root
    if not root:
        import tkinter as tk
        from tkinter import filedialog
        window=tk.Tk();window.withdraw()
        root=filedialog.askdirectory(title='Choose your creative folder (excluded folders are skipped)')
        window.destroy()
        if not root:return
    resolved=str(Path(root).resolve())
    url=f'http://127.0.0.1:{args.port}/'
    # Reuse only a server for exactly the requested root. No proxy/network calls.
    try:
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(url+'api/state',timeout=2) as response:data=json.load(response)
        if os.path.normcase(data.get('project',{}).get('root',''))==os.path.normcase(resolved):
            webbrowser.open(url);return
    except (OSError,ValueError,KeyError):pass
    project=Project(resolved)
    try:server=ThreadingHTTPServer(('127.0.0.1',args.port),Handler)
    except OSError:server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    server.project=project;server.token=secrets.token_urlsafe(32)
    url=f'http://127.0.0.1:{server.server_port}/'
    # This private registry contains paths, so it is stored outside the repository.
    (project.directory/'server.json').write_text(json.dumps({'url':url,'root':resolved}),encoding='utf-8')
    webbrowser.open(url)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()

if __name__=='__main__':
    try:main()
    except Exception as error:
        import tkinter as tk
        from tkinter import messagebox
        window=tk.Tk();window.withdraw();messagebox.showerror('Macsara Studio',str(error));window.destroy()
        raise
