import os
from flask import Flask, request, render_template, send_file, redirect, url_for, session

app = Flask(__name__)
app.secret_key = 'your_secret_key'  # 用于会话管理，生产环境应使用强密钥

# 配置试卷存储根路径
DATA_DIR = os.path.join(os.path.dirname(__file__), 'data', '题库根目录')

# 简单管理员认证（示例用admin/password，生产环境需使用数据库和哈希）
ADMIN_CREDENTIALS = {'username': 'admin', 'password': 'password'}

# 确保存储目录存在
if not os.path.exists(DATA_DIR):
    os.makedirs(DATA_DIR)
    # 初始化默认文件夹（根据图片）
    default_folders = ['语文', '数学', '英语', '历史', '政治', '七年级上', '七年级下']
    for folder in default_folders:
        os.makedirs(os.path.join(DATA_DIR, folder), exist_ok=True)

# 首页：选择客户端或管理员端
@app.route('/')
def index():
    return '''
    <h1>试卷下载平台</h1>
    <p><a href="/client">客户端（下载试卷）</a></p>
    <p><a href="/admin/login">管理员端（上传管理）</a></p>
    '''

# 客户端界面：浏览和下载试卷
@app.route('/client')
def client():
    # 获取当前路径（从查询参数，默认为根目录）
    current_path = request.args.get('path', '')
    full_path = os.path.join(DATA_DIR, current_path)
    
    # 检查路径是否有效
    if not os.path.exists(full_path) or not full_path.startswith(DATA_DIR):
        return "路径无效", 400
    
    items = []
    # 列出目录内容
    for item in os.listdir(full_path):
        item_path = os.path.join(full_path, item)
        rel_path = os.path.relpath(item_path, DATA_DIR)
        if os.path.isdir(item_path):
            items.append({'name': item, 'type': 'folder', 'path': rel_path})
        else:
            items.append({'name': item, 'type': 'file', 'path': rel_path})
    
    return render_template('client.html', items=items, current_path=current_path, root_dir=DATA_DIR)

# 文件下载处理
@app.route('/download/<path:filename>')
def download_file(filename):
    file_path = os.path.join(DATA_DIR, filename)
    if os.path.exists(file_path) and os.path.isfile(file_path):
        return send_file(file_path, as_attachment=True)
    return "文件不存在", 404

# 管理员登录页
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        if username == ADMIN_CREDENTIALS['username'] and password == ADMIN_CREDENTIALS['password']:
            session['admin_logged_in'] = True
            return redirect(url_for('admin_dashboard'))
        else:
            return "登录失败，请重试", 401
    return render_template('login.html')

# 管理员仪表板（需登录）
@app.route('/admin')
def admin_dashboard():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    
    current_path = request.args.get('path', '')
    full_path = os.path.join(DATA_DIR, current_path)
    
    if not os.path.exists(full_path) or not full_path.startswith(DATA_DIR):
        return "路径无效", 400
    
    items = []
    for item in os.listdir(full_path):
        item_path = os.path.join(full_path, item)
        rel_path = os.path.relpath(item_path, DATA_DIR)
        if os.path.isdir(item_path):
            items.append({'name': item, 'type': 'folder', 'path': rel_path})
        else:
            items.append({'name': item, 'type': 'file', 'path': rel_path})
    
    return render_template('admin.html', items=items, current_path=current_path)

# 管理员功能：新建文件夹
@app.route('/admin/new_folder', methods=['POST'])
def new_folder():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    
    current_path = request.form.get('current_path', '')
    folder_name = request.form['folder_name']
    if folder_name:
        new_folder_path = os.path.join(DATA_DIR, current_path, folder_name)
        os.makedirs(new_folder_path, exist_ok=True)
    return redirect(url_for('admin_dashboard', path=current_path))

# 管理员功能：删除文件夹或文件
@app.route('/admin/delete', methods=['POST'])
def delete_item():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    
    item_path = request.form['item_path']
    full_path = os.path.join(DATA_DIR, item_path)
    current_path = request.form.get('current_path', '')
    
    if os.path.exists(full_path) and full_path.startswith(DATA_DIR):
        if os.path.isdir(full_path):
            os.rmdir(full_path)  # 只删除空文件夹；非空需递归删除，但需谨慎
        else:
            os.remove(full_path)
    return redirect(url_for('admin_dashboard', path=current_path))

# 管理员功能：上传试卷
@app.route('/admin/upload', methods=['POST'])
def upload_file():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    
    current_path = request.form.get('current_path', '')
    file = request.files['file']
    if file and file.filename:
        filename = file.filename
        save_path = os.path.join(DATA_DIR, current_path, filename)
        file.save(save_path)
    return redirect(url_for('admin_dashboard', path=current_path))

if __name__ == '__main__':
    app.run(debug=True)