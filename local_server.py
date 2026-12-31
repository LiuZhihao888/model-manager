# -*- coding: utf-8 -*-
"""模型统一管理器本地服务：只监听 127.0.0.1，提供静态文件与直接写库文件夹的接口。"""
import http.server, socketserver, os, sys, json, urllib.parse, threading, webbrowser, socket

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # 库根目录
PORT = 8765

def pick_port():
    for p in [PORT] + list(range(8766, 8786)) + [0]:
        try:
            s = socket.socket()
            s.bind(('127.0.0.1', p))
            got = s.getsockname()[1]
            s.close()
            return got
        except OSError:
            continue
    return 0

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    def log_message(self, fmt, *a):
        if '/__' in (self.path or ''):
            sys.stderr.write((fmt % a) + '\n')

    def _json(self, obj, code=200):
        data = json.dumps(obj, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(data)

    def _allowed_origin(self):
        o = self.headers.get('Origin')
        if not o:
            return True
        port = self.server.server_address[1]
        return o in ('http://127.0.0.1:%d' % port, 'http://localhost:%d' % port)

    def do_GET(self):
        p = urllib.parse.urlparse(self.path).path
        if p == '/__env':
            if not self._allowed_origin():
                return self._json({'error': 'origin'}, 403)
            return self._json({'localServer': True})
        return super().do_GET()

    def do_POST(self):
        p = urllib.parse.urlparse(self.path).path
        if p != '/__save':
            return self._json({'error': 'not found'}, 404)
        if not self._allowed_origin():
            return self._json({'error': 'origin'}, 403)
        try:
            n = int(self.headers.get('Content-Length') or '0')
            body = json.loads(self.rfile.read(n).decode('utf-8'))
            rel = body.get('rel', '')
            text = body.get('text', '')
            no_overwrite = bool(body.get('noOverwrite'))
            if not isinstance(rel, str) or not isinstance(text, str):
                raise ValueError('参数错误')
            rel = rel.replace('\\', '/').strip('/')
            parts = [x for x in rel.split('/') if x]
            if (not parts or parts[0] not in ('模型', '项目')
                    or any(x in ('.', '..') or ':' in x or '\x00' in x for x in parts)):
                raise ValueError('路径不受支持')
            dest = os.path.join(ROOT, '模型统一管理器', *parts)
            if not os.path.abspath(dest).startswith(os.path.abspath(ROOT) + os.sep):
                raise ValueError('路径越界')
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            if no_overwrite and os.path.exists(dest):
                return self._json({'ok': False, 'exists': True}, 409)
            with open(dest, 'w', encoding='utf-8', newline='') as f:
                f.write(text)
            return self._json({'ok': True, 'rel': '/'.join(parts)})
        except Exception as e:
            return self._json({'ok': False, 'error': str(e)}, 400)

class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

def main():
    port = pick_port()
    path = '/模型统一管理器/模型统一管理器.html'
    url = 'http://127.0.0.1:%d%s' % (port, path)
    srv = Server(('127.0.0.1', port), Handler)
    print('本地服务已就绪：' + url, flush=True)
    print('写库目录：' + os.path.join(ROOT, '模型统一管理器'), flush=True)
    print('拖入文件将直接写入「模型统一管理器/模型/」或「模型统一管理器/项目/」，无需再选文件夹。关闭本窗口即停止服务。', flush=True)
    threading.Timer(0.6, lambda: webbrowser.open(urllib.parse.quote(url, safe=':/'))).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()

if __name__ == '__main__':
    main()
