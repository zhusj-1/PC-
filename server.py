#!/usr/bin/env python3
import http.server
import socketserver
import os
import sys

os.chdir(os.path.dirname(os.path.abspath(__file__)))

PORT = 3000

Handler = http.server.SimpleHTTPRequestHandler
Handler.extensions_map.update({
    '.html': 'text/html',
    '.css': 'text/css',
    '.js': 'application/javascript',
})

print(f"启动服务器: http://localhost:{PORT}")
print("按 Ctrl+C 停止")

try:
    with socketserver.TCPServer(("", PORT), Handler) as httpd:
        httpd.serve_forever()
except KeyboardInterrupt:
    print("\n服务器已停止")
except OSError as e:
    print(f"端口 {PORT} 可能已被占用，尝试其他端口...")
    for p in [3001, 3002, 8080, 8000]:
        try:
            with socketserver.TCPServer(("", p), Handler) as httpd:
                print(f"启动服务器: http://localhost:{p}")
                httpd.serve_forever()
                break
        except:
            continue
