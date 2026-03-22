#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PC转移动端适配工具 - 本地代理服务器
用于解决浏览器跨域限制，抓取任意网页源码

使用方法:
1. 确保已安装 Python 3.6+
2. 运行: python proxy.py
3. 在工具中使用: http://localhost:8081/目标网址
   例如: http://localhost:8081/https://example.com
4. 按 Ctrl+C 停止服务器
"""

import http.server
import urllib.request
import ssl
import sys

PORT = 8081

class ProxyHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        """处理 GET 请求，转发到目标 URL"""
        url = self.path[1:]  # 去掉开头的 /
        
        if not url.startswith('http'):
            self.send_response(400)
            self.end_headers()
            self.wfile.write(b'Invalid URL. Must start with http:// or https://')
            return
        
        try:
            # 创建 SSL 上下文，忽略证书验证
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            
            # 设置请求头，模拟浏览器
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            }
            
            req = urllib.request.Request(url, headers=headers)
            
            # 发送请求并获取响应
            with urllib.request.urlopen(req, context=ctx, timeout=30) as resp:
                content = resp.read()
                content_type = resp.headers.get('Content-Type', 'text/html')
                
                # 发送成功响应
                self.send_response(200)
                self.send_header('Access-Control-Allow-Origin', '*')
                self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
                self.send_header('Access-Control-Allow-Headers', 'Content-Type')
                self.send_header('Content-Type', content_type)
                self.end_headers()
                self.wfile.write(content)
                
        except urllib.error.HTTPError as e:
            self.send_response(e.code)
            self.end_headers()
            self.wfile.write(f'HTTP Error: {e.code} {e.reason}'.encode())
        except urllib.error.URLError as e:
            self.send_response(500)
            self.end_headers()
            self.wfile.write(f'URL Error: {e.reason}'.encode())
        except Exception as e:
            self.send_response(500)
            self.end_headers()
            self.wfile.write(f'Error: {str(e)}'.encode())
    
    def do_OPTIONS(self):
        """处理 OPTIONS 预检请求"""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
    
    def log_message(self, format, *args):
        """自定义日志输出"""
        print(f"[代理] {args[0]}")


def main():
    print(f"=" * 60)
    print(f"PC转移动端适配工具 - 本地代理服务器")
    print(f"=" * 60)
    print(f"服务器地址: http://localhost:{PORT}")
    print(f"\n使用方法:")
    print(f"  1. 在工具中输入: http://localhost:{PORT}/目标网址")
    print(f"  2. 例如: http://localhost:{PORT}/https://example.com")
    print(f"\n按 Ctrl+C 停止服务器")
    print(f"=" * 60)
    
    try:
        server = http.server.HTTPServer(('127.0.0.1', PORT), ProxyHandler)
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n\n服务器已停止")
        sys.exit(0)
    except OSError as e:
        if '10022' in str(e) or '10048' in str(e):
            print(f"\n错误: 端口 {PORT} 可能已被占用或网络问题")
            print(f"请尝试其他端口或检查防火墙设置")
        else:
            print(f"\n错误: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
