from flask import Flask, request, jsonify, send_file, render_template
from flask_cors import CORS
import requests
from bs4 import BeautifulSoup
import cssutils
import htmlmin
import jsmin
import os
import shutil
import sqlite3
import uuid
from datetime import datetime
from urllib.parse import urljoin, urlparse, urlunparse

# 处理CSS中的相对路径
def update_css_paths(css_content, base_url, css_url, project_dir):
    # 提取CSS中的图片和字体路径
    import re
    # 匹配CSS中的url()函数
    url_pattern = re.compile(r'url\(([^)]+)\)')
    
    def replace_url(match):
        url = match.group(1).strip('"\'')
        if not url.startswith(('http://', 'https://', 'data:', '//')):
            # 构建完整URL
            full_url = urljoin(css_url, url)
            # 下载资源
            try:
                response = requests.get(full_url)
                response.raise_for_status()
                # 保存资源到项目目录
                filename = os.path.basename(urlparse(full_url).path)
                if not filename:
                    filename = f'resource_{uuid.uuid4()[:8]}'
                resource_path = os.path.join(project_dir, filename)
                with open(resource_path, 'wb') as f:
                    f.write(response.content)
                # 返回相对路径
                return f'url({filename})'
            except:
                return match.group(0)
        return match.group(0)
    
    return url_pattern.sub(replace_url, css_content)

# 处理JS中的相对路径
def update_js_paths(js_content, base_url, js_url, project_dir):
    # 提取JS中的相对路径
    import re
    # 匹配JS中的相对路径
    path_pattern = re.compile(r'["\']([^"\'http][^"\']*)["\']')
    
    def replace_path(match):
        path = match.group(1)
        if not path.startswith(('http://', 'https://', 'data:', '//')):
            # 构建完整URL
            full_url = urljoin(js_url, path)
            # 下载资源
            try:
                response = requests.get(full_url)
                response.raise_for_status()
                # 保存资源到项目目录
                filename = os.path.basename(urlparse(full_url).path)
                if not filename:
                    filename = f'resource_{uuid.uuid4()[:8]}'
                resource_path = os.path.join(project_dir, filename)
                with open(resource_path, 'wb') as f:
                    f.write(response.content)
                # 返回相对路径
                return f'"{filename}"'
            except:
                return match.group(0)
        return match.group(0)
    
    return path_pattern.sub(replace_path, js_content)

# 处理HTML中的图片资源
def download_images(soup, base_url, project_dir):
    images = []
    for img in soup.find_all('img'):
        img_url = img.get('src')
        if img_url:
            # 构建完整的图片URL
            full_img_url = urljoin(base_url, img_url)
            try:
                img_response = requests.get(full_img_url)
                img_response.raise_for_status()
                # 保存图片到项目目录
                img_filename = os.path.basename(urlparse(full_img_url).path)
                if not img_filename:
                    img_filename = f'image_{uuid.uuid4()[:8]}'
                img_path = os.path.join(project_dir, img_filename)
                with open(img_path, 'wb') as f:
                    f.write(img_response.content)
                images.append(img_filename)
                # 更新HTML中的图片路径
                img['src'] = img_filename
            except:
                pass
    return images

app = Flask(__name__)
CORS(app)

# 确保上传和项目目录存在
UPLOAD_DIR = os.path.join('static', 'uploads')
PROJECTS_DIR = os.path.join('static', 'projects')
for dir_path in [UPLOAD_DIR, PROJECTS_DIR]:
    if not os.path.exists(dir_path):
        os.makedirs(dir_path)

# 初始化数据库
def init_db():
    conn = sqlite3.connect('projects.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS projects
                 (id TEXT PRIMARY KEY, name TEXT, created_at TEXT, status TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS project_history
                 (id TEXT PRIMARY KEY, project_id TEXT, action TEXT, timestamp TEXT, data TEXT)''')
    conn.commit()
    conn.close()

init_db()

# 抓取URL内容
@app.route('/api/fetch', methods=['POST'])
def fetch_url():
    data = request.json
    url = data.get('url')
    if not url:
        return jsonify({'error': 'URL is required'}), 400
    
    try:
        response = requests.get(url)
        response.raise_for_status()
        
        # 生成项目ID
        project_id = str(uuid.uuid4())
        project_dir = os.path.join(PROJECTS_DIR, project_id)
        os.makedirs(project_dir)
        
        # 保存HTML
        html_content = response.text
        with open(os.path.join(project_dir, 'index.html'), 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        # 解析HTML，提取并保存CSS和JS
        soup = BeautifulSoup(html_content, 'lxml')
        
        # 处理CSS
        css_files = []
        for link in soup.find_all('link', rel='stylesheet'):
            css_url = link.get('href')
            if css_url:
                # 构建完整的CSS URL
                full_css_url = urljoin(url, css_url)
                try:
                    css_response = requests.get(full_css_url)
                    css_response.raise_for_status()
                    css_content = css_response.text
                    css_filename = os.path.basename(urlparse(full_css_url).path) or 'style.css'
                    css_path = os.path.join(project_dir, css_filename)
                    
                    # 处理CSS中的相对路径
                    css_content = update_css_paths(css_content, url, full_css_url, project_dir)
                    
                    with open(css_path, 'w', encoding='utf-8') as f:
                        f.write(css_content)
                    css_files.append(css_filename)
                    # 更新HTML中的CSS路径
                    link['href'] = css_filename
                except:
                    pass
        
        # 处理JS
        js_files = []
        for script in soup.find_all('script', src=True):
            js_url = script.get('src')
            if js_url:
                # 构建完整的JS URL
                full_js_url = urljoin(url, js_url)
                try:
                    js_response = requests.get(full_js_url)
                    js_response.raise_for_status()
                    js_content = js_response.text
                    js_filename = os.path.basename(urlparse(full_js_url).path) or 'script.js'
                    js_path = os.path.join(project_dir, js_filename)
                    
                    # 处理JS中的相对路径
                    js_content = update_js_paths(js_content, url, full_js_url, project_dir)
                    
                    with open(js_path, 'w', encoding='utf-8') as f:
                        f.write(js_content)
                    js_files.append(js_filename)
                    # 更新HTML中的JS路径
                    script['src'] = js_filename
                except:
                    pass
        
        # 处理图片资源
        images = download_images(soup, url, project_dir)
        
        # 保存更新后的HTML
        with open(os.path.join(project_dir, 'index.html'), 'w', encoding='utf-8') as f:
            f.write(str(soup))
        
        # 保存项目到数据库
        conn = sqlite3.connect('projects.db')
        c = conn.cursor()
        c.execute("INSERT INTO projects VALUES (?, ?, ?, ?)", 
                  (project_id, url, datetime.now().isoformat(), 'created'))
        conn.commit()
        conn.close()
        
        # 读取保存的HTML代码
        with open(os.path.join(project_dir, 'index.html'), 'r', encoding='utf-8') as f:
            html_content = f.read()
        
        return jsonify({
            'success': True,
            'project_id': project_id,
            'html': html_content,
            'files': {
                'html': 'index.html',
                'css': css_files,
                'js': js_files,
                'images': images
            }
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# 上传文件
@app.route('/api/upload', methods=['POST'])
def upload_files():
    try:
        # 生成项目ID
        project_id = str(uuid.uuid4())
        project_dir = os.path.join(PROJECTS_DIR, project_id)
        os.makedirs(project_dir)
        
        # 保存上传的文件
        files = request.files.getlist('files')
        html_files = []
        css_files = []
        js_files = []
        images = []
        
        for file in files:
            if file.filename.endswith('.html'):
                file_path = os.path.join(project_dir, 'index.html')
                file.save(file_path)
                html_files.append('index.html')
            elif file.filename.endswith('.css'):
                file_path = os.path.join(project_dir, file.filename)
                file.save(file_path)
                css_files.append(file.filename)
            elif file.filename.endswith('.js'):
                file_path = os.path.join(project_dir, file.filename)
                file.save(file_path)
                js_files.append(file.filename)
            else:
                # 保存其他文件（如图片）
                file_path = os.path.join(project_dir, file.filename)
                file.save(file_path)
                images.append(file.filename)
        
        # 处理HTML中的相对路径
        if html_files:
            html_path = os.path.join(project_dir, 'index.html')
            with open(html_path, 'r', encoding='utf-8') as f:
                html_content = f.read()
            
            soup = BeautifulSoup(html_content, 'lxml')
            
            # 更新CSS路径
            for link in soup.find_all('link', rel='stylesheet'):
                css_url = link.get('href')
                if css_url and not css_url.startswith(('http://', 'https://', '//')):
                    css_filename = os.path.basename(css_url)
                    link['href'] = css_filename
            
            # 更新JS路径
            for script in soup.find_all('script', src=True):
                js_url = script.get('src')
                if js_url and not js_url.startswith(('http://', 'https://', '//')):
                    js_filename = os.path.basename(js_url)
                    script['src'] = js_filename
            
            # 更新图片路径
            for img in soup.find_all('img'):
                img_url = img.get('src')
                if img_url and not img_url.startswith(('http://', 'https://', '//')):
                    img_filename = os.path.basename(img_url)
                    img['src'] = img_filename
            
            # 保存更新后的HTML
            with open(html_path, 'w', encoding='utf-8') as f:
                f.write(str(soup))
        
        # 保存项目到数据库
        conn = sqlite3.connect('projects.db')
        c = conn.cursor()
        c.execute("INSERT INTO projects VALUES (?, ?, ?, ?)", 
                  (project_id, 'Uploaded Files', datetime.now().isoformat(), 'created'))
        conn.commit()
        conn.close()
        
        # 读取保存的HTML代码
        html_content = ''
        if html_files:
            with open(os.path.join(project_dir, 'index.html'), 'r', encoding='utf-8') as f:
                html_content = f.read()
        
        return jsonify({
            'success': True,
            'project_id': project_id,
            'html': html_content,
            'files': {
                'html': html_files[0] if html_files else None,
                'css': css_files,
                'js': js_files,
                'images': images
            }
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# 优化代码
@app.route('/api/optimize', methods=['POST'])
def optimize_code():
    data = request.json
    project_id = data.get('project_id')
    if not project_id:
        return jsonify({'error': 'Project ID is required'}), 400
    
    project_dir = os.path.join(PROJECTS_DIR, project_id)
    if not os.path.exists(project_dir):
        return jsonify({'error': 'Project not found'}), 404
    
    try:
        # 优化HTML
        html_path = os.path.join(project_dir, 'index.html')
        with open(html_path, 'r', encoding='utf-8') as f:
            html_content = f.read()
        minified_html = htmlmin.minify(html_content, remove_comments=True, remove_empty_space=True)
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(minified_html)
        
        # 优化CSS
        for file in os.listdir(project_dir):
            if file.endswith('.css'):
                css_path = os.path.join(project_dir, file)
                with open(css_path, 'r', encoding='utf-8') as f:
                    css_content = f.read()
                # 使用cssutils解析和优化CSS
                parser = cssutils.CSSParser()
                sheet = parser.parseString(css_content)
                minified_css = sheet.cssText.decode('utf-8')
                with open(css_path, 'w', encoding='utf-8') as f:
                    f.write(minified_css)
        
        # 优化JS
        for file in os.listdir(project_dir):
            if file.endswith('.js'):
                js_path = os.path.join(project_dir, file)
                with open(js_path, 'r', encoding='utf-8') as f:
                    js_content = f.read()
                minified_js = jsmin.jsmin(js_content)
                with open(js_path, 'w', encoding='utf-8') as f:
                    f.write(minified_js)
        
        # 记录历史
        conn = sqlite3.connect('projects.db')
        c = conn.cursor()
        c.execute("INSERT INTO project_history VALUES (?, ?, ?, ?, ?)", 
                  (str(uuid.uuid4()), project_id, 'optimize', datetime.now().isoformat(), '{}'))
        conn.commit()
        conn.close()
        
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# 替换路径
@app.route('/api/replace-paths', methods=['POST'])
def replace_paths():
    data = request.json
    project_id = data.get('project_id')
    old_path = data.get('old_path')
    new_path = data.get('new_path')
    
    if not all([project_id, old_path, new_path]):
        return jsonify({'error': 'Project ID, old path, and new path are required'}), 400
    
    project_dir = os.path.join(PROJECTS_DIR, project_id)
    if not os.path.exists(project_dir):
        return jsonify({'error': 'Project not found'}), 404
    
    try:
        # 替换HTML中的路径
        html_path = os.path.join(project_dir, 'index.html')
        with open(html_path, 'r', encoding='utf-8') as f:
            html_content = f.read()
        updated_html = html_content.replace(old_path, new_path)
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(updated_html)
        
        # 替换CSS中的路径
        for file in os.listdir(project_dir):
            if file.endswith('.css'):
                css_path = os.path.join(project_dir, file)
                with open(css_path, 'r', encoding='utf-8') as f:
                    css_content = f.read()
                updated_css = css_content.replace(old_path, new_path)
                with open(css_path, 'w', encoding='utf-8') as f:
                    f.write(updated_css)
        
        # 替换JS中的路径
        for file in os.listdir(project_dir):
            if file.endswith('.js'):
                js_path = os.path.join(project_dir, file)
                with open(js_path, 'r', encoding='utf-8') as f:
                    js_content = f.read()
                updated_js = js_content.replace(old_path, new_path)
                with open(js_path, 'w', encoding='utf-8') as f:
                    f.write(updated_js)
        
        # 记录历史
        conn = sqlite3.connect('projects.db')
        c = conn.cursor()
        c.execute("INSERT INTO project_history VALUES (?, ?, ?, ?, ?)", 
                  (str(uuid.uuid4()), project_id, 'replace_paths', datetime.now().isoformat(), 
                   f'{"old_path": "{old_path}", "new_path": "{new_path}"}'))
        conn.commit()
        conn.close()
        
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# 重置到之前的状态
@app.route('/api/reset', methods=['POST'])
def reset_project():
    data = request.json
    project_id = data.get('project_id')
    if not project_id:
        return jsonify({'error': 'Project ID is required'}), 400
    
    # 这里简化处理，实际应该根据历史记录进行回溯
    # 目前只是返回成功
    return jsonify({'success': True})

# 转换为移动端适配
@app.route('/api/convert', methods=['POST'])
def convert_to_mobile():
    data = request.json
    project_id = data.get('project_id')
    style = data.get('style', 1)
    
    if not project_id:
        return jsonify({'error': 'Project ID is required'}), 400
    
    project_dir = os.path.join(PROJECTS_DIR, project_id)
    if not os.path.exists(project_dir):
        return jsonify({'error': 'Project not found'}), 404
    
    try:
        # 读取HTML
        html_path = os.path.join(project_dir, 'index.html')
        with open(html_path, 'r', encoding='utf-8') as f:
            html_content = f.read()
        
        soup = BeautifulSoup(html_content, 'lxml')
        
        # 添加viewport元标签
        if not soup.find('meta', {'name': 'viewport'}):
            meta = soup.new_tag('meta')
            meta['name'] = 'viewport'
            meta['content'] = 'width=device-width, initial-scale=1.0'
            head = soup.find('head')
            if head:
                head.insert(0, meta)
        
        # 根据风格添加媒体查询
        css_content = ''
        if style == 1:
            # 风格1：基础响应式
            css_content = '''
            @media (max-width: 768px) {
                * {
                    box-sizing: border-box;
                }
                body {
                    font-size: 16px;
                    line-height: 1.5;
                }
                .container {
                    width: 100%;
                    padding: 0 15px;
                }
                img {
                    max-width: 100%;
                    height: auto;
                }
                table {
                    width: 100%;
                    overflow-x: auto;
                    display: block;
                }
            }
            '''
        elif style == 2:
            # 风格2：现代简约
            css_content = '''
            @media (max-width: 768px) {
                * {
                    box-sizing: border-box;
                }
                body {
                    font-size: 14px;
                    line-height: 1.6;
                    margin: 0;
                    padding: 0;
                }
                .container {
                    width: 100%;
                    padding: 0 10px;
                }
                img {
                    max-width: 100%;
                    height: auto;
                    border-radius: 4px;
                }
                nav {
                    display: flex;
                    flex-direction: column;
                }
                nav a {
                    padding: 10px;
                    border-bottom: 1px solid #eee;
                }
            }
            '''
        elif style == 3:
            # 风格3：移动优先
            css_content = '''
            /* 移动优先基础样式 */
            * {
                box-sizing: border-box;
            }
            body {
                font-size: 16px;
                line-height: 1.5;
                margin: 0;
                padding: 0;
            }
            .container {
                width: 100%;
                padding: 0 15px;
            }
            img {
                max-width: 100%;
                height: auto;
            }
            
            /* 平板和桌面样式 */
            @media (min-width: 768px) {
                .container {
                    max-width: 768px;
                    margin: 0 auto;
                }
            }
            
            @media (min-width: 992px) {
                .container {
                    max-width: 992px;
                }
            }
            '''
        
        # 添加CSS到HTML
        style_tag = soup.new_tag('style')
        style_tag.string = css_content
        head = soup.find('head')
        if head:
            head.append(style_tag)
        
        # 保存转换后的HTML
        mobile_dir = os.path.join(project_dir, f'mobile_style_{style}')
        if not os.path.exists(mobile_dir):
            os.makedirs(mobile_dir)
        
        # 复制所有文件到移动目录
        for file in os.listdir(project_dir):
            if file not in [f'mobile_style_1', f'mobile_style_2', f'mobile_style_3']:
                src = os.path.join(project_dir, file)
                dst = os.path.join(mobile_dir, file)
                if os.path.isfile(src):
                    shutil.copy2(src, dst)
        
        # 保存更新后的HTML
        mobile_html_path = os.path.join(mobile_dir, 'index.html')
        with open(mobile_html_path, 'w', encoding='utf-8') as f:
            f.write(str(soup))
        
        # 记录历史
        conn = sqlite3.connect('projects.db')
        c = conn.cursor()
        c.execute("INSERT INTO project_history VALUES (?, ?, ?, ?, ?)", 
                  (str(uuid.uuid4()), project_id, 'convert', datetime.now().isoformat(), 
                   f'{"style": {style}}'))
        conn.commit()
        conn.close()
        
        # 读取转换后的HTML代码
        with open(mobile_html_path, 'r', encoding='utf-8') as f:
            mobile_html_content = f.read()
        
        return jsonify({
            'success': True,
            'mobile_path': f'mobile_style_{style}',
            'mobile_html': mobile_html_content
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# 获取项目文件
@app.route('/api/project/<project_id>/files', methods=['GET'])
def get_project_files(project_id):
    project_dir = os.path.join(PROJECTS_DIR, project_id)
    if not os.path.exists(project_dir):
        return jsonify({'error': 'Project not found'}), 404
    
    files = {
        'html': None,
        'css': [],
        'js': []
    }
    
    for file in os.listdir(project_dir):
        if file == 'index.html':
            files['html'] = file
        elif file.endswith('.css'):
            files['css'].append(file)
        elif file.endswith('.js'):
            files['js'].append(file)
    
    return jsonify(files)

# 下载项目
@app.route('/api/download/<project_id>', methods=['GET'])
def download_project(project_id):
    project_dir = os.path.join(PROJECTS_DIR, project_id)
    if not os.path.exists(project_dir):
        return jsonify({'error': 'Project not found'}), 404
    
    # 创建压缩包
    import zipfile
    import tempfile
    
    with tempfile.NamedTemporaryFile(suffix='.zip', delete=False) as tmp:
        zip_path = tmp.name
    
    with zipfile.ZipFile(zip_path, 'w') as zf:
        for root, dirs, files in os.walk(project_dir):
            for file in files:
                file_path = os.path.join(root, file)
                arcname = os.path.relpath(file_path, project_dir)
                zf.write(file_path, arcname)
    
    return send_file(zip_path, as_attachment=True, download_name=f'project_{project_id}.zip')

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
