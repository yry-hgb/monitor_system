#monitor_system
# monitor_system
## 项目名称：服务器实时监控数据大屏系统



## **原理及各代码的文件的作用总结如下：**

### 核心应用文件

**app.py** - Flask主应用（路由控制器）
**database.py** - 数据库操作模块（数据存储）
**ssh_monitor.py** - SSH监控模块（数据采集）
**simple_auth.py** - 简化认证模块（登录验证）

### 前端模板文件

**base.html** - 基础模板（页面布局框架）
**index.html** - 监控大屏页面（主仪表板）
**dashboard.html** - 监控图表页面（ECharts图表）
**hosts.html** - 主机管理页面（服务器管理）
**settings.html** - 系统设置页面（配置管理）
**login.html** - 用户登录页面（身份验证）

### 配置和部署文件

**requirements.txt** - Python依赖列表（环境配置）
**Dockerfile** - Docker镜像构建（容器化部署）
**docker-compose.yml** - Docker编排配置（服务管理）
**style.css** - 样式表文件（页面美化）

### 数据文件（自动生成）

**data/hosts.json** - 主机配置数据
**data/metrics.json** - 监控指标数据
**data/users.json** - 用户账户数据

### 工作流程

1. **app.py** 接收请求 → 调用相应模块
2. **ssh_monitor.py** 采集数据 → **database.py** 存储
3. 模板文件渲染页面 → 用户界面展示
4. **simple_auth.py** 验证登录权限



### 创建项目根目录

```
mkdir monitor-system
cd monitor-system
```

### 创建必备的文件和目录

```
mkdir -p templates static data
touch Dockerfile docker-compose.yml requirements.txt app.py database.py ssh_monitor.py
touch templates/index.html templates/hosts.html templates/base.html
touch static/style.css settings.html 
```

### 逐一创建文件

### 1.Dockerfile

```
root@yry:~/monitor-system# cat Dockerfile
FROM python:3.9-slim

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件并安装
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制应用代码
COPY . .

# 创建数据目录
RUN mkdir -p data

# 暴露端口
EXPOSE 5002

# 启动命令
CMD ["python", "app.py"]
```

![image-20251129210555314](C:\Users\wly31\AppData\Roaming\Typora\typora-user-images\image-20251129210555314.png)

### **2. docker-compose.yml**

```
FROM python:3.9-slim

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件并安装
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制应用代码
COPY . .

# 创建数据目录
RUN mkdir -p data

# 暴露端口
EXPOSE 5002

# 启动命令
CMD ["python", "app.py"]

```

![image-20251129210625487](C:\Users\wly31\AppData\Roaming\Typora\typora-user-images\image-20251129210625487.png)

### 3.requirements.txt

```
Flask==2.3.3
paramiko==3.2.0
python-dotenv==1.0.0
flask-babel==3.1.0
Flask-Login==0.6.3
Werkzeug==2.3.7
```

![image-20251129210717765](C:\Users\wly31\AppData\Roaming\Typora\typora-user-images\image-20251129210717765.png)

### 4.app.py

```
from flask import Flask, render_template, request, jsonify, redirect, url_for, send_file, send_from_directory, session
import json
import os
import csv
import io
from datetime import datetime
from ssh_monitor import SSHMonitor
from database import Database

app = Flask(__name__)
app.secret_key = 'monitor-system-secret-key-2024'  # 重要：必须设置secret_key

# 初始化数据库
db = Database()
monitor = SSHMonitor()

# 静态文件路由
@app.route('/static/<path:filename>')
def static_files(filename):
    return send_from_directory('static', filename)

# 告警阈值配置
ALERT_THRESHOLDS = {
    'cpu': 80,      # CPU使用率告警阈值
    'memory': 85,   # 内存使用率告警阈值  
    'disk': 90      # 磁盘使用率告警阈值
}

# 确保数据目录存在
os.makedirs('data', exist_ok=True)

# 登录相关功能
def check_login():
    """检查用户是否登录"""
    return session.get('logged_in', False)

def get_current_user():
    """获取当前用户"""
    return session.get('username', 'Guest')

def login_required(f):
    """登录要求装饰器"""
    from functools import wraps
    
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not check_login():
            return redirect(url_for('login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function

# 密码验证函数
def verify_user(username, password):
    """验证用户登录"""
    # 简单硬编码验证
    if username == 'admin' and password == 'admin123':
        return True
    return False

# 登录页面路由
@app.route('/login', methods=['GET', 'POST'])
def login():
    """登录页面"""
    # 如果已经登录，直接跳转到首页
    if check_login():
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if verify_user(username, password):
            session['logged_in'] = True
            session['username'] = username
            next_page = request.args.get('next')
            return redirect(next_page or url_for('index'))
        else:
            return render_template('login.html', error='用户名或密码错误')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    """退出登录"""
    session.clear()
    return redirect(url_for('login'))

def check_alerts(metrics):
    """检查监控数据是否触发告警"""
    alerts = []
    
    if metrics['cpu_usage'] > ALERT_THRESHOLDS['cpu']:
        alerts.append({
            'type': 'cpu',
            'host': metrics['hostname'],
            'value': metrics['cpu_usage'],
            'threshold': ALERT_THRESHOLDS['cpu'],
            'message': f"CPU使用率过高: {metrics['cpu_usage']}% > {ALERT_THRESHOLDS['cpu']}%",
            'level': 'high'
        })
    
    if metrics['memory_usage'] > ALERT_THRESHOLDS['memory']:
        alerts.append({
            'type': 'memory',
            'host': metrics['hostname'],
            'value': metrics['memory_usage'],
            'threshold': ALERT_THRESHOLDS['memory'],
            'message': f"内存使用率过高: {metrics['memory_usage']}% > {ALERT_THRESHOLDS['memory']}%",
            'level': 'high'
        })
    
    if metrics['disk_usage'] > ALERT_THRESHOLDS['disk']:
        alerts.append({
            'type': 'disk',
            'host': metrics['hostname'],
            'value': metrics['disk_usage'],
            'threshold': ALERT_THRESHOLDS['disk'],
            'message': f"磁盘使用率过高: {metrics['disk_usage']}% > {ALERT_THRESHOLDS['disk']}%",
            'level': 'high'
        })
    
    return alerts

@app.route('/')
@login_required
def index():
    """监控大屏首页"""
    hosts = db.get_all_hosts()
    metrics = []
    alerts = []
    
    for host in hosts:
        host_metrics = db.get_latest_metrics(host['ip'])
        if host_metrics:
            # 检查告警
            host_alerts = check_alerts(host_metrics)
            if host_alerts:
                alerts.extend(host_alerts)
            metrics.append(host_metrics)
    
    return render_template('index.html', 
                         hosts=hosts, 
                         metrics=metrics, 
                         alerts=alerts,
                         thresholds=ALERT_THRESHOLDS,
                         current_user=get_current_user())

@app.route('/dashboard')
@login_required
def dashboard():
    """监控仪表盘页面 - 包含ECharts图表"""
    print("🚀 /dashboard 路由被访问!")
    
    hosts = db.get_all_hosts()
    print(f"📊 找到 {len(hosts)} 个主机")
    
    try:
        # 检查模板文件是否存在
        import os
        template_path = 'templates/dashboard.html'
        if not os.path.exists(template_path):
            print(f"❌ 错误: 模板文件 {template_path} 不存在!")
            return f"模板文件不存在: {template_path}", 500
            
        print("✅ 模板文件存在，开始渲染...")
        return render_template('dashboard.html', 
                             hosts=hosts, 
                             thresholds=ALERT_THRESHOLDS, 
                             current_user=get_current_user())
        
    except Exception as e:
        print(f"❌ 渲染错误: {str(e)}")
        import traceback
        traceback.print_exc()
        return f"渲染错误: {str(e)}", 500

@app.route('/api/metrics/history/<ip>')
@login_required
def get_host_metrics_history(ip):
    """获取指定主机的历史监控数据（用于图表）"""
    metrics = db.get_host_metrics(ip, limit=60)  # 获取最近60条数据
    chart_data = {
        'timestamps': [],
        'cpu_usage': [],
        'memory_usage': [],
        'disk_usage': []
    }
    
    for metric in metrics:
        chart_data['timestamps'].append(metric['timestamp'].strftime('%H:%M:%S'))
        chart_data['cpu_usage'].append(metric['cpu_usage'])
        chart_data['memory_usage'].append(metric['memory_usage'])
        chart_data['disk_usage'].append(metric['disk_usage'])
    
    return jsonify(chart_data)

@app.route('/api/metrics/realtime')
@login_required
def get_realtime_metrics():
    """获取实时监控数据（用于图表实时更新）"""
    hosts = db.get_all_hosts()
    realtime_data = {}
    
    for host in hosts:
        metrics = db.get_latest_metrics(host['ip'])
        if metrics:
            realtime_data[host['ip']] = {
                'hostname': metrics['hostname'],
                'cpu_usage': metrics['cpu_usage'],
                'memory_usage': metrics['memory_usage'],
                'disk_usage': metrics['disk_usage'],
                'load_avg': metrics['load_avg'],
                'timestamp': metrics['timestamp'].strftime('%H:%M:%S')
            }
    
    return jsonify(realtime_data)

@app.route('/hosts')
@login_required
def hosts_management():
    """主机管理页面"""
    hosts = db.get_all_hosts()
    return render_template('hosts.html', hosts=hosts, current_user=get_current_user())

@app.route('/settings')
@login_required
def settings():
    """设置页面"""
    return render_template('settings.html', thresholds=ALERT_THRESHOLDS, current_user=get_current_user())

@app.route('/api/hosts', methods=['POST'])
@login_required
def add_host():
    """添加主机API"""
    data = request.form
    host_info = {
        'ip': data.get('ip'),
        'username': data.get('username'),
        'password': data.get('password'),
        'port': data.get('port', 22),
        'name': data.get('name', '')
    }
    
    # 测试连接
    try:
        success = monitor.test_connection(host_info)
        if success:
            db.add_host(host_info)
            return jsonify({'success': True, 'message': '主机添加成功！'})
        else:
            return jsonify({'success': False, 'message': 'SSH连接测试失败'})
    except Exception as e:
        return jsonify({'success': False, 'message': f'连接错误: {str(e)}'})

@app.route('/api/hosts/<ip>', methods=['DELETE'])
@login_required
def delete_host(ip):
    """删除主机API"""
    db.delete_host(ip)
    return jsonify({'success': True, 'message': '主机删除成功！'})
    
@app.route('/api/metrics')
@login_required
def get_metrics():
    """获取监控数据API"""
    hosts = db.get_all_hosts()
    all_metrics = []
    all_alerts = []
    
    for host in hosts:
        try:
            metrics = monitor.collect_metrics(host)
            if metrics:
                db.save_metrics(metrics)
                # 检查告警
                host_alerts = check_alerts(metrics)
                if host_alerts:
                    all_alerts.extend(host_alerts)
                all_metrics.append(metrics)
        except Exception as e:
            print(f"采集 {host['ip']} 数据失败: {str(e)}")
            # 返回最后保存的数据
            last_metrics = db.get_latest_metrics(host['ip'])
            if last_metrics:
                all_metrics.append(last_metrics)
    
    return jsonify({
        'metrics': all_metrics,
        'alerts': all_alerts
    })

@app.route('/api/metrics/<ip>')
@login_required
def get_host_metrics(ip):
    """获取指定主机的监控数据"""
    metrics = db.get_host_metrics(ip, limit=50)  # 增加限制到50条用于图表显示
    return jsonify(metrics)

@app.route('/api/export/csv')
@login_required
def export_csv():
    """导出监控数据为CSV"""
    hosts = db.get_all_hosts()
    all_metrics = []
    
    for host in hosts:
        metrics = db.get_host_metrics(host['ip'], limit=50)  # 导出最近50条数据
        all_metrics.extend(metrics)
    
    # 创建CSV文件
    output = io.StringIO()
    writer = csv.writer(output)
    
    # 写入表头
    writer.writerow(['主机名', 'IP地址', 'CPU使用率%', '内存使用率%', '磁盘使用率%', '系统负载', '时间戳'])
    
    # 写入数据
    for metric in all_metrics:
        writer.writerow([
            metric['hostname'],
            metric['ip'],
            metric['cpu_usage'],
            metric['memory_usage'],
            metric['disk_usage'],
            metric['load_avg']['1min'],
            metric['timestamp']
        ])
    
    # 返回文件下载
    output.seek(0)
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'monitor_data_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
    )

@app.route('/api/settings/thresholds', methods=['POST'])
@login_required
def update_thresholds():
    """更新告警阈值"""
    global ALERT_THRESHOLDS
    data = request.json
    
    if 'cpu' in data:
        ALERT_THRESHOLDS['cpu'] = float(data['cpu'])
    if 'memory' in data:
        ALERT_THRESHOLDS['memory'] = float(data['memory'])
    if 'disk' in data:
        ALERT_THRESHOLDS['disk'] = float(data['disk'])
    
    return jsonify({'success': True, 'message': '阈值更新成功', 'thresholds': ALERT_THRESHOLDS})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5002, debug=True)
```

![image-20251129210806028](C:\Users\wly31\AppData\Roaming\Typora\typora-user-images\image-20251129210806028.png)

### 5.database.py

```
import json
import os
from datetime import datetime

class Database:
    def __init__(self):
        self.hosts_file = 'data/hosts.json'
        self.metrics_file = 'data/metrics.json'
        self.init_database()
    
    def init_database(self):
        """初始化数据库文件"""
        if not os.path.exists(self.hosts_file):
            with open(self.hosts_file, 'w') as f:
                json.dump([], f)
        
        if not os.path.exists(self.metrics_file):
            with open(self.metrics_file, 'w') as f:
                json.dump([], f)
    
    def get_all_hosts(self):
        """获取所有主机"""
        try:
            with open(self.hosts_file, 'r') as f:
                return json.load(f)
        except:
            return []
    
    def add_host(self, host_info):
        """添加主机"""
        hosts = self.get_all_hosts()
        
        # 检查是否已存在
        for host in hosts:
            if host['ip'] == host_info['ip']:
                return False
        
        hosts.append(host_info)
        with open(self.hosts_file, 'w') as f:
            json.dump(hosts, f, indent=2)
        return True
    
    def delete_host(self, ip):
        """删除主机"""
        hosts = self.get_all_hosts()
        hosts = [host for host in hosts if host['ip'] != ip]
        
        with open(self.hosts_file, 'w') as f:
            json.dump(hosts, f, indent=2)
    
    def save_metrics(self, metrics):
        """保存监控数据"""
        all_metrics = self.get_all_metrics()
        all_metrics.append(metrics)
        
        # 只保留最近1000条记录
        if len(all_metrics) > 1000:
            all_metrics = all_metrics[-1000:]
        
        with open(self.metrics_file, 'w') as f:
            json.dump(all_metrics, f, indent=2)
    
    def get_all_metrics(self):
        """获取所有监控数据"""
        try:
            with open(self.metrics_file, 'r') as f:
                return json.load(f)
        except:
            return []
    
    def get_latest_metrics(self, ip):
        """获取指定主机的最新监控数据"""
        all_metrics = self.get_all_metrics()
        host_metrics = [m for m in all_metrics if m['ip'] == ip]
        
        if host_metrics:
            return sorted(host_metrics, key=lambda x: x['timestamp'])[-1]
        return None
    
    def get_host_metrics(self, ip, limit=10):
        """获取指定主机的历史监控数据"""
        all_metrics = self.get_all_metrics()
        host_metrics = [m for m in all_metrics if m['ip'] == ip]
        
        # 按时间排序并限制数量
        host_metrics = sorted(host_metrics, key=lambda x: x['timestamp'])[-limit:]
        return host_metrics

```

![image-20251129210834545](C:\Users\wly31\AppData\Roaming\Typora\typora-user-images\image-20251129210834545.png)

### 6.settings.html

```
{% extends "base.html" %}


{% block content %}
<div class="settings-management">
    <h2>系统设置</h2>
    
     <!-- 数据导出部分 -->
     <div class="settings-card">
        <h3>数据导出</h3>
        <div class="data-actions">
            <a href="/api/export/csv" class="btn-export-large">导出监控数据 (CSV)</a>
            <p class="help-text">导出所有主机的监控数据，包含CPU、内存、磁盘使用率等信息</p>
        </div>
    </div>
    
    <!-- 告警阈值设置 -->
    <div class="settings-card">
        <h3>告警阈值设置</h3>
        <form id="thresholdForm">
            <div class="form-group">
                <label>CPU使用率告警阈值 (%):</label>
                <input type="number" id="cpuThreshold" name="cpu" value="{{ thresholds.cpu }}" min="0" max="100" step="1" required>
                <small>当CPU使用率超过此值时触发告警</small>
            </div>
            
            <div class="form-group">
                <label>内存使用率告警阈值 (%):</label>
                <input type="number" id="memoryThreshold" name="memory" value="{{ thresholds.memory }}" min="0" max="100" step="1" required>
                <small>当内存使用率超过此值时触发告警</small>
            </div>
            
            <div class="form-group">
                <label>磁盘使用率告警阈值 (%):</label>
                <input type="number" id="diskThreshold" name="disk" value="{{ thresholds.disk }}" min="0" max="100" step="1" required>
                <small>当磁盘使用率超过此值时触发告警</small>
            </div>
            
            <button type="submit" class="btn-primary">保存设置</button>
        </form>
    </div>

    <!-- 数据管理 -->
    <div class="settings-card">
        <h3>数据管理</h3>
        <div class="data-actions">
            <a href="/api/export/csv" class="btn-export">导出监控数据 (CSV)</a>
            <p class="help-text">导出最近50条监控记录，包含所有主机的CPU、内存、磁盘使用率等数据</p>
        </div>
    </div>
</div>
{% endblock %}

{% block scripts %}
<script>
// 保存阈值设置
document.getElementById('thresholdForm').addEventListener('submit', async function(e) {
    e.preventDefault();
    
    const formData = {
        cpu: parseFloat(document.getElementById('cpuThreshold').value),
        memory: parseFloat(document.getElementById('memoryThreshold').value),
        disk: parseFloat(document.getElementById('diskThreshold').value)
    };
    
    try {
        const response = await fetch('/api/settings/thresholds', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(formData)
        });
        
        const result = await response.json();
        
        if (result.success) {
            alert('阈值设置保存成功！');
        } else {
            alert('保存失败: ' + result.message);
        }
    } catch (error) {
        alert('保存失败: ' + error.message);
    }
});
</script>
{% endblock %}

```

![image-20251129210918373](C:\Users\wly31\AppData\Roaming\Typora\typora-user-images\image-20251129210918373.png)

### 7.base.html

```
root@yry:~/monitor-system# cat database.py 
import json
import os
from datetime import datetime

class Database:
    def __init__(self):
        self.hosts_file = 'data/hosts.json'
        self.metrics_file = 'data/metrics.json'
        self.init_database()
    
    def init_database(self):
        """初始化数据库文件"""
        if not os.path.exists(self.hosts_file):
            with open(self.hosts_file, 'w') as f:
                json.dump([], f)
        
        if not os.path.exists(self.metrics_file):
            with open(self.metrics_file, 'w') as f:
                json.dump([], f)
    
    def get_all_hosts(self):
        """获取所有主机"""
        try:
            with open(self.hosts_file, 'r') as f:
                return json.load(f)
        except:
            return []
    
    def add_host(self, host_info):
        """添加主机"""
        hosts = self.get_all_hosts()
        
        # 检查是否已存在
        for host in hosts:
            if host['ip'] == host_info['ip']:
                return False
        
        hosts.append(host_info)
        with open(self.hosts_file, 'w') as f:
            json.dump(hosts, f, indent=2)
        return True
    
    def delete_host(self, ip):
        """删除主机"""
        hosts = self.get_all_hosts()
        hosts = [host for host in hosts if host['ip'] != ip]
        
        with open(self.hosts_file, 'w') as f:
            json.dump(hosts, f, indent=2)
    
    def save_metrics(self, metrics):
        """保存监控数据"""
        all_metrics = self.get_all_metrics()
        all_metrics.append(metrics)
        
        # 只保留最近1000条记录
        if len(all_metrics) > 1000:
            all_metrics = all_metrics[-1000:]
        
        with open(self.metrics_file, 'w') as f:
            json.dump(all_metrics, f, indent=2)
    
    def get_all_metrics(self):
        """获取所有监控数据"""
        try:
            with open(self.metrics_file, 'r') as f:
                return json.load(f)
        except:
            return []
    
    def get_latest_metrics(self, ip):
        """获取指定主机的最新监控数据"""
        all_metrics = self.get_all_metrics()
        host_metrics = [m for m in all_metrics if m['ip'] == ip]
        
        if host_metrics:
            return sorted(host_metrics, key=lambda x: x['timestamp'])[-1]
        return None
    
    def get_host_metrics(self, ip, limit=10):
        """获取指定主机的历史监控数据"""
        all_metrics = self.get_all_metrics()
        host_metrics = [m for m in all_metrics if m['ip'] == ip]
        
        # 按时间排序并限制数量
        host_metrics = sorted(host_metrics, key=lambda x: x['timestamp'])[-limit:]
        return host_metrics
root@yry:~/monitor-system# cat settings.html 
{% extends "base.html" %}

{% block content %}
<div class="settings-management">
    <h2>系统设置</h2>
    
    <!-- 告警阈值设置 -->
    <div class="settings-card">
        <h3>告警阈值设置</h3>
        <form id="thresholdForm">
            <div class="form-group">
                <label>CPU使用率告警阈值 (%):</label>
                <input type="number" id="cpuThreshold" name="cpu" value="{{ thresholds.cpu }}" min="0" max="100" step="1" required>
                <small>当CPU使用率超过此值时触发告警</small>
            </div>
            
            <div class="form-group">
                <label>内存使用率告警阈值 (%):</label>
                <input type="number" id="memoryThreshold" name="memory" value="{{ thresholds.memory }}" min="0" max="100" step="1" required>
                <small>当内存使用率超过此值时触发告警</small>
            </div>
            
            <div class="form-group">
                <label>磁盘使用率告警阈值 (%):</label>
                <input type="number" id="diskThreshold" name="disk" value="{{ thresholds.disk }}" min="0" max="100" step="1" required>
                <small>当磁盘使用率超过此值时触发告警</small>
            </div>
            
            <button type="submit" class="btn-primary">保存设置</button>
        </form>
    </div>

    <!-- 数据管理 -->
    <div class="settings-card">
        <h3>数据管理</h3>
        <div class="data-actions">
            <a href="/api/export/csv" class="btn-export">导出监控数据 (CSV)</a>
            <p class="help-text">导出最近50条监控记录，包含所有主机的CPU、内存、磁盘使用率等数据</p>
        </div>
    </div>
</div>
{% endblock %}

{% block scripts %}
<script>
// 保存阈值设置
document.getElementById('thresholdForm').addEventListener('submit', async function(e) {
    e.preventDefault();
    
    const formData = {
        cpu: parseFloat(document.getElementById('cpuThreshold').value),
        memory: parseFloat(document.getElementById('memoryThreshold').value),
        disk: parseFloat(document.getElementById('diskThreshold').value)
    };
    
    try {
        const response = await fetch('/api/settings/thresholds', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(formData)
        });
        
        const result = await response.json();
        
        if (result.success) {
            alert('阈值设置保存成功！');
        } else {
            alert('保存失败: ' + result.message);
        }
    } catch (error) {
        alert('保存失败: ' + error.message);
    }
});
</script>
{% endblock %}
root@yry:~/monitor-system# cd templates/
root@yry:~/monitor-system/templates# cat base.html 
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>服务器监控系统</title>
    <link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}">
</head>
<body>
    <nav class="navbar">
        <div class="nav-container">
            <h1 class="nav-title">🚀 服务器监控系统</h1>
            <ul class="nav-menu">
                <li><a href="{{ url_for('index') }}">监控大屏</a></li>
                <li><a href="{{ url_for('hosts_management') }}">主机管理</a></li>
                <li><a href="{{ url_for('settings') }}">系统设置</a></li>
            </ul>
        </div>
    </nav>

    <div class="container">
        {% block content %}{% endblock %}
    </div>

    {% block scripts %}{% endblock %}
</body>
</html>
```

![image-20251129210954485](C:\Users\wly31\AppData\Roaming\Typora\typora-user-images\image-20251129210954485.png)

#### 8.hosts.html

```
{% extends "base.html" %}

{% block content %}
<div class="hosts-management">
    <h2>主机管理</h2>
    
    <!-- 添加主机表单 -->
    <div class="add-host-form">
        <h3>添加被监控主机</h3>
        <form id="addHostForm">
            <div class="form-group">
                <label>主机名称:</label>
                <input type="text" name="name" placeholder="可选，如：Web服务器">
            </div>
            <div class="form-group">
                <label>IP地址:</label>
                <input type="text" name="ip" placeholder="192.168.1.100" required>
            </div>
            <div class="form-group">
                <label>SSH端口:</label>
                <input type="number" name="port" value="22" required>
            </div>
            <div class="form-group">
                <label>用户名:</label>
                <input type="text" name="username" placeholder="root" required>
            </div>
            <div class="form-group">
                <label>密码:</label>
                <input type="password" name="password" placeholder="SSH密码" required>
            </div>
            <button type="submit" class="btn-primary">添加主机</button>
        </form>
    </div>

    <!-- 主机列表 -->
    <div class="hosts-list">
        <h3>已监控主机列表</h3>
        <div id="hostsContainer">
            {% if hosts %}
                {% for host in hosts %}
                <div class="host-card" id="host-{{ host.ip }}">
                    <div class="host-info">
                        <h4>{{ host.name or host.ip }}</h4>
                        <p>IP: {{ host.ip }}:{{ host.port }}</p>
                        <p>用户: {{ host.username }}</p>
                    </div>
                    <div class="host-actions">
                        <button class="btn-danger" onclick="deleteHost('{{ host.ip }}')">删除</button>
                    </div>
                </div>
                {% endfor %}
            {% else %}
                <p class="no-hosts">暂无监控主机</p>
            {% endif %}
        </div>
    </div>
</div>
{% endblock %}

{% block scripts %}
<script>
// 添加主机
document.getElementById('addHostForm').addEventListener('submit', async function(e) {
    e.preventDefault();
    
    const formData = new FormData(this);
    const response = await fetch('/api/hosts', {
        method: 'POST',
        body: formData
    });
    
    const result = await response.json();
    
    if (result.success) {
        alert('主机添加成功！');
        location.reload();
    } else {
        alert('添加失败: ' + result.message);
    }
});

// 删除主机
async function deleteHost(ip) {
    if (!confirm('确定要删除这个主机吗？')) return;
    
    const response = await fetch(`/api/hosts/${ip}`, {
        method: 'DELETE'
    });
    
    const result = await response.json();
    
    if (result.success) {
        document.getElementById(`host-${ip}`).remove();
        alert('主机删除成功！');
    } else {
        alert('删除失败: ' + result.message);
    }
}
</script>
{% endblock %}

```

![image-20251129211026041](C:\Users\wly31\AppData\Roaming\Typora\typora-user-images\image-20251129211026041.png)

### 9.index.html

```
{% extends "base.html" %}

{% block content %}
<div class="monitor-dashboard">
    <h2>服务器监控大屏</h2>
    
    <div class="dashboard-controls">
        <button id="refreshBtn" class="btn-primary">手动刷新数据</button>
        <button id="autoRefreshBtn" class="btn-secondary">自动刷新: 关闭</button>
        <a href="/api/export/csv" class="btn-export">导出CSV</a>
        <a href="/dashboard" class="btn btn-primary">查看详细仪表盘</a>
    </div>

    <!-- 告警显示区域 -->
    {% if alerts %}
    <div class="alerts-container">
        <h3> 系统告警</h3>
        {% for alert in alerts %}
        <div class="alert-item alert-{{ alert.level }}">
            <strong>{{ alert.host }}</strong>: {{ alert.message }}
        </div>
        {% endfor %}
    </div>
    {% endif %}

    <div id="metricsContainer" class="metrics-container">
        {% if metrics %}
            <div class="metrics-cards">
                {% for metric in metrics %}
                <div class="metric-card">
                    <h3>{{ metric.hostname }}</h3>
                    <div class="metric-grid">
                        <!-- CPU使用率进度条 -->
                        <div class="metric-item">
                            <div class="metric-label">CPU使用率:</div>
                            <div class="progress-container">
                                <div class="progress-bar">
                                    <div class="progress-fill {% if metric.cpu_usage > thresholds.cpu %}progress-high{% elif metric.cpu_usage > 60 %}progress-medium{% else %}progress-normal{% endif %}" 
                                         style="width: {{ metric.cpu_usage }}%"></div>
                                </div>
                                <span class="progress-value {% if metric.cpu_usage > thresholds.cpu %}value-high{% elif metric.cpu_usage > 60 %}value-medium{% endif %}">
                                    {{ "%.1f"|format(metric.cpu_usage) }}%
                                </span>
                            </div>
                            {% if metric.cpu_usage > thresholds.cpu %}
                            <div class="alert-indicator"> 超过阈值 {{ thresholds.cpu }}%</div>
                            {% endif %}
                        </div>

                        <!-- 内存使用率进度条 -->
                        <div class="metric-item">
                            <div class="metric-label">内存使用率:</div>
                            <div class="progress-container">
                                <div class="progress-bar">
                                    <div class="progress-fill {% if metric.memory_usage > thresholds.memory %}progress-high{% elif metric.memory_usage > 70 %}progress-medium{% else %}progress-normal{% endif %}" 
                                         style="width: {{ metric.memory_usage }}%"></div>
                                </div>
                                <span class="progress-value {% if metric.memory_usage > thresholds.memory %}value-high{% elif metric.memory_usage > 70 %}value-medium{% endif %}">
                                    {{ "%.1f"|format(metric.memory_usage) }}%
                                </span>
                            </div>
                            {% if metric.memory_usage > thresholds.memory %}
                            <div class="alert-indicator"> 超过阈值 {{ thresholds.memory }}%</div>
                            {% endif %}
                        </div>

                        <!-- 磁盘使用率进度条 -->
                        <div class="metric-item">
                            <div class="metric-label">磁盘使用率:</div>
                            <div class="progress-container">
                                <div class="progress-bar">
                                    <div class="progress-fill {% if metric.disk_usage > thresholds.disk %}progress-high{% elif metric.disk_usage > 80 %}progress-medium{% else %}progress-normal{% endif %}" 
                                         style="width: {{ metric.disk_usage }}%"></div>
                                </div>
                                <span class="progress-value {% if metric.disk_usage > thresholds.disk %}value-high{% elif metric.disk_usage > 80 %}value-medium{% endif %}">
                                    {{ "%.1f"|format(metric.disk_usage) }}%
                                </span>
                            </div>
                            {% if metric.disk_usage > thresholds.disk %}
                            <div class="alert-indicator"> 超过阈值 {{ thresholds.disk }}%</div>
                            {% endif %}
                        </div>
                        <!-- 系统负载 -->
                        <div class="metric-item">
                            <div class="metric-label">系统负载:</div>
                            <div class="load-value">
                                {{ "%.2f"|format(metric.load_avg['1min']) }}
                            </div>
                        </div>
                    </div>
                    <div class="metric-time">
                        更新时间: {{ metric.timestamp }}
                    </div>
                </div>
                {% endfor %}
            </div>
        {% else %}
            <div class="no-metrics">
                <p>暂无监控数据，请先<a href="{{ url_for('hosts_management') }}">添加主机</a></p>
            </div>
        {% endif %}
    </div>
</div>
{% endblock %}

{% block scripts %}
<script>
let autoRefreshInterval = null;

// 手动刷新数据
document.getElementById('refreshBtn').addEventListener('click', refreshMetrics);

// 自动刷新切换
document.getElementById('autoRefreshBtn').addEventListener('click', function() {
    if (autoRefreshInterval) {
        clearInterval(autoRefreshInterval);
        autoRefreshInterval = null;
        this.textContent = '自动刷新: 关闭';
        this.classList.remove('btn-primary');
        this.classList.add('btn-secondary');
    } else {
        autoRefreshInterval = setInterval(refreshMetrics, 5000);
        this.textContent = '自动刷新: 开启';
        this.classList.remove('btn-secondary');
        this.classList.add('btn-primary');
    }
});

// 刷新监控数据
async function refreshMetrics() {
    try {
        const response = await fetch('/api/metrics');
        const data = await response.json();
        
        if (data.metrics && data.metrics.length > 0) {
            updateMetricsDisplay(data.metrics, data.alerts);
        }
    } catch (error) {
        console.error('刷新数据失败:', error);
    }
}

// 更新数据显示
function updateMetricsDisplay(metrics, alerts) {
    const container = document.getElementById('metricsContainer');
    
    if (metrics.length === 0) {
        container.innerHTML = '<div class="no-metrics"><p>暂无监控数据，请先<a href="/hosts">添加主机</a></p></div>';
        return;
    }
    
    // 更新告警显示
    updateAlertsDisplay(alerts);
    
    let html = '<div class="metrics-cards">';
    
    metrics.forEach(metric => {
        const cpuThreshold = 80;
        const memoryThreshold = 85;
        const diskThreshold = 90;
        
        html += `
            <div class="metric-card">
                <h3>${metric.hostname}</h3>
                <div class="metric-grid">
                    <!-- CPU使用率进度条 -->
                    <div class="metric-item">
                        <div class="metric-label">CPU使用率:</div>
                        <div class="progress-container">
                            <div class="progress-bar">
                                <div class="progress-fill ${getProgressClass(metric.cpu_usage, cpuThreshold)}" 
                                     style="width: ${Math.min(metric.cpu_usage, 100)}%"></div>
                            </div>
                            <span class="progress-value ${getValueClass(metric.cpu_usage, cpuThreshold)}">
                                ${metric.cpu_usage.toFixed(1)}%
                            </span>
                        </div>
                        ${metric.cpu_usage > cpuThreshold ? `<div class="alert-indicator">⚠️ 超过阈值 ${cpuThreshold}%</div>` : ''}
                    </div>

                    <!-- 内存使用率进度条 -->
                    <div class="metric-item">
                        <div class="metric-label">内存使用率:</div>
                        <div class="progress-container">
                            <div class="progress-bar">
                                <div class="progress-fill ${getProgressClass(metric.memory_usage, memoryThreshold)}" 
                                     style="width: ${Math.min(metric.memory_usage, 100)}%"></div>
                            </div>
                            <span class="progress-value ${getValueClass(metric.memory_usage, memoryThreshold)}">
                                ${metric.memory_usage.toFixed(1)}%
                            </span>
                        </div>
                        ${metric.memory_usage > memoryThreshold ? `<div class="alert-indicator">⚠️ 超过阈值 ${memoryThreshold}%</div>` : ''}
                    </div>

                    <!-- 磁盘使用率进度条 -->
                    <div class="metric-item">
                        <div class="metric-label">磁盘使用率:</div>
                        <div class="progress-container">
                            <div class="progress-bar">
                                <div class="progress-fill ${getProgressClass(metric.disk_usage, diskThreshold)}" 
                                     style="width: ${Math.min(metric.disk_usage, 100)}%"></div>
                            </div>
                            <span class="progress-value ${getValueClass(metric.disk_usage, diskThreshold)}">
                                ${metric.disk_usage.toFixed(1)}%
                            </span>
                        </div>
                        ${metric.disk_usage > diskThreshold ? `<div class="alert-indicator">⚠️ 超过阈值 ${diskThreshold}%</div>` : ''}
                    </div>

                    <!-- 系统负载 -->
                    <div class="metric-item">
                        <div class="metric-label">系统负载:</div>
                        <div class="load-value">
                            ${metric.load_avg['1min'].toFixed(2)}
                        </div>
                    </div>
                </div>
                <div class="metric-time">
                    更新时间: ${metric.timestamp}
                </div>
            </div>
        `;
    });
    
    html += '</div>';
    container.innerHTML = html;
}

// 更新告警显示
function updateAlertsDisplay(alerts) {
    const alertsContainer = document.querySelector('.alerts-container');
    
    if (alerts && alerts.length > 0) {
        let alertsHtml = '<h3> 系统告警</h3>';
        alerts.forEach(alert => {
            alertsHtml += `
                <div class="alert-item alert-${alert.level}">
                    <strong>${alert.host}</strong>: ${alert.message}
                </div>
            `;
        });
        
        if (alertsContainer) {
            alertsContainer.innerHTML = alertsHtml;
        } else {
            // 插入告警容器
            const dashboard = document.querySelector('.monitor-dashboard');
            const controls = document.querySelector('.dashboard-controls');
            const newAlertsContainer = document.createElement('div');
            newAlertsContainer.className = 'alerts-container';
            newAlertsContainer.innerHTML = alertsHtml;
            dashboard.insertBefore(newAlertsContainer, controls.nextSibling);
        }
    } else if (alertsContainer) {
        alertsContainer.remove();
    }
}

// 根据使用率获取进度条CSS类
function getProgressClass(usage, threshold) {
    if (usage > threshold) return 'progress-high';
    if (usage > 60) return 'progress-medium';
    return 'progress-normal';
}

// 根据使用率获取数值CSS类
function getValueClass(usage, threshold) {
    if (usage > threshold) return 'value-high';
    if (usage > 60) return 'value-medium';
    return '';
}

// 页面加载时刷新一次数据
document.addEventListener('DOMContentLoaded', refreshMetrics);
</script>
{% endblock %}
```

![image-20251129211056169](C:\Users\wly31\AppData\Roaming\Typora\typora-user-images\image-20251129211056169.png)

### 10.style.css

```
* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
    background-color: #f5f5f5;
    color: #333;
}

.navbar {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
    padding: 1rem 0;
    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
}

.nav-container {
    max-width: 1200px;
    margin: 0 auto;
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0 2rem;
}

.nav-title {
    font-size: 1.5rem;
    font-weight: bold;
}

.nav-menu {
    display: flex;
    list-style: none;
    gap: 2rem;
}

.nav-menu a {
    color: white;
    text-decoration: none;
    padding: 0.5rem 1rem;
    border-radius: 4px;
    transition: background-color 0.3s;
}

.nav-menu a:hover {
    background-color: rgba(255,255,255,0.2);
}

.container {
    max-width: 1200px;
    margin: 2rem auto;
    padding: 0 2rem;
}

/* 按钮样式 */
.btn-primary {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
    border: none;
    padding: 0.75rem 1.5rem;
    border-radius: 6px;
    cursor: pointer;
    font-size: 1rem;
    transition: transform 0.2s;
}

.btn-primary:hover {
    transform: translateY(-2px);
}

.btn-secondary {
    background: #6c757d;
    color: white;
    border: none;
    padding: 0.75rem 1.5rem;
    border-radius: 6px;
    cursor: pointer;
    font-size: 1rem;
    transition: background-color 0.3s;
}

.btn-secondary:hover {
    background: #545b62;
}

.btn-danger {
    background: #dc3545;
    color: white;
    border: none;
    padding: 0.5rem 1rem;
    border-radius: 4px;
    cursor: pointer;
    transition: background-color 0.3s;
}

.btn-danger:hover {
    background: #c82333;
}

/* 导出按钮 */
.btn-export {
    background: #28a745;
    color: white;
    border: none;
    padding: 0.75rem 1.5rem;
    border-radius: 6px;
    cursor: pointer;
    text-decoration: none;
    display: inline-block;
    font-size: 1rem;
    transition: background-color 0.3s;
}

.btn-export:hover {
    background: #218838;
    color: white;
    text-decoration: none;
}

/* 大型导出按钮 */
.btn-export-large {
    background: #28a745;
    color: white;
    border: none;
    padding: 1rem 2rem;
    border-radius: 8px;
    cursor: pointer;
    text-decoration: none;
    display: inline-block;
    font-size: 1.1rem;
    transition: all 0.3s;
    font-weight: 600;
    text-align: center;
}

.btn-export-large:hover {
    background: #218838;
    transform: translateY(-2px);
    box-shadow: 0 6px 12px rgba(40, 167, 69, 0.3);
    color: white;
    text-decoration: none;
}

/* 监控大屏样式 */
.monitor-dashboard h2 {
    margin-bottom: 2rem;
    color: #333;
    text-align: center;
}

.dashboard-controls {
    margin-bottom: 2rem;
    display: flex;
    gap: 1rem;
    align-items: center;
    flex-wrap: wrap;
}

/* 卡片布局 */
.metrics-cards {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
    gap: 1.5rem;
}

.metric-card {
    background: white;
    padding: 1.5rem;
    border-radius: 8px;
    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
    transition: transform 0.3s;
    border: 1px solid #e9ecef;
}

.metric-card:hover {
    transform: translateY(-5px);
    box-shadow: 0 4px 15px rgba(0,0,0,0.15);
}

.metric-card h3 {
    margin-bottom: 1rem;
    color: #333;
    border-bottom: 2px solid #667eea;
    padding-bottom: 0.5rem;
    text-align: center;
}

.metric-grid {
    display: flex;
    flex-direction: column;
    gap: 1.5rem;
}

.metric-item {
    display: flex;
    flex-direction: column;
    gap: 0.5rem;
}

.metric-label {
    font-weight: bold;
    color: #333;
    font-size: 1rem;
}

/* 进度条样式 */
.progress-container {
    display: flex;
    align-items: center;
    gap: 15px;
    width: 100%;
}

.progress-bar {
    flex: 1;
    height: 24px;
    background: #e9ecef;
    border-radius: 12px;
    overflow: hidden;
    position: relative;
    border: 1px solid #ddd;
    box-shadow: inset 0 1px 3px rgba(0,0,0,0.1);
}

.progress-fill {
    height: 100%;
    border-radius: 12px;
    transition: width 0.3s ease;
    min-width: 5px;
}

.progress-normal {
    background: linear-gradient(90deg, #67e0e3, #37a2da);
}

.progress-medium {
    background: linear-gradient(90deg, #37a2da, #fd666d);
}

.progress-high {
    background: linear-gradient(90deg, #fd666d, #dc3545);
}

.progress-value {
    font-weight: bold;
    min-width: 60px;
    text-align: right;
    font-size: 1rem;
}

.value-high {
    color: #dc3545;
    font-weight: bold;
}

.value-medium {
    color: #ffc107;
    font-weight: bold;
}

/* 告警指示器 */
.alert-indicator {
    color: #dc3545;
    font-size: 0.85rem;
    margin-top: 5px;
    font-weight: bold;
    background: #f8d7da;
    padding: 4px 8px;
    border-radius: 4px;
    border-left: 3px solid #dc3545;
}

/* 系统负载显示 */
.load-value {
    font-weight: bold;
    font-size: 1.2rem;
    color: #333;
    padding: 8px 12px;
    background: #f8f9fa;
    border-radius: 6px;
    text-align: center;
    border: 1px solid #e9ecef;
}

.metric-time {
    margin-top: 1rem;
    padding-top: 1rem;
    border-top: 1px solid #e9ecef;
    color: #666;
    font-size: 0.9rem;
    text-align: center;
    font-style: italic;
}

/* 告警容器 */
.alerts-container {
    background: #f8d7da;
    border: 1px solid #f5c6cb;
    border-radius: 8px;
    padding: 1rem;
    margin-bottom: 2rem;
}

.alerts-container h3 {
    color: #721c24;
    margin-bottom: 0.5rem;
}

.alert-item {
    padding: 0.75rem;
    margin: 0.5rem 0;
    border-radius: 6px;
    background: #f8d7da;
    border-left: 4px solid #dc3545;
    color: #721c24;
}

.alert-item.alert-high {
    background: #f8d7da;
    border-left-color: #dc3545;
}

.no-metrics {
    text-align: center;
    padding: 3rem;
    color: #666;
    font-style: italic;
    background: white;
    border-radius: 8px;
    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
}

.no-metrics a {
    color: #667eea;
    text-decoration: none;
    font-weight: bold;
}

.no-metrics a:hover {
    text-decoration: underline;
}

/* 响应式设计 */
@media (max-width: 768px) {
    .nav-container {
        flex-direction: column;
        gap: 1rem;
    }
    
    .container {
        padding: 0 1rem;
    }
    
    .metrics-cards {
        grid-template-columns: 1fr;
    }
    
    .dashboard-controls {
        flex-direction: column;
        align-items: stretch;
    }
    
    .progress-container {
        flex-direction: column;
        align-items: stretch;
        gap: 8px;
    }
    
    .progress-value {
        text-align: left;
    }
    
    .metric-card {
        padding: 1rem;
    }
}
```

![image-20251129211149234](C:\Users\wly31\AppData\Roaming\Typora\typora-user-images\image-20251129211149234.png)

### **12.login.html**

```
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>登录 - 服务器监控系统</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        body {
            font-family: Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .login-container {
            background: white;
            padding: 2rem;
            border-radius: 10px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.3);
            width: 100%;
            max-width: 400px;
        }
        .login-header {
            text-align: center;
            margin-bottom: 2rem;
        }
        .login-header h1 {
            color: #333;
            margin-bottom: 0.5rem;
        }
        .login-header p {
            color: #666;
        }
        .form-group {
            margin-bottom: 1rem;
        }
        .form-group label {
            display: block;
            margin-bottom: 0.5rem;
            color: #333;
            font-weight: bold;
        }
        .form-group input {
            width: 100%;
            padding: 0.75rem;
            border: 2px solid #ddd;
            border-radius: 5px;
            font-size: 1rem;
            transition: border-color 0.3s;
        }
        .form-group input:focus {
            outline: none;
            border-color: #667eea;
        }
        .btn-login {
            width: 100%;
            padding: 0.75rem;
            background: linear-gradient(135deg, #667eea, #764ba2);
            color: white;
            border: none;
            border-radius: 5px;
            font-size: 1rem;
            cursor: pointer;
            transition: transform 0.2s;
        }
        .btn-login:hover {
            transform: translateY(-2px);
        }
        .alert {
            padding: 0.75rem;
            border-radius: 5px;
            margin-bottom: 1rem;
        }
        .alert-error {
            background: #fee;
            border: 1px solid #fcc;
            color: #c33;
        }
        /* 移除默认账户信息样式 */
        .default-account {
            display: none; /* 隐藏默认账户信息 */
        }
    </style>
</head>
<body>
    <div class="login-container">
        <div class="login-header">
            <h1>🚀 服务器监控系统</h1>
            <p>请登录以继续</p>
        </div>
        
        {% if error %}
        <div class="alert alert-error">
            {{ error }}
        </div>
        {% endif %}
        
        <form method="POST">
            <div class="form-group">
                <label for="username">用户名:</label>
                <input type="text" id="username" name="username" required placeholder="请输入用户名">
            </div>
            
            <div class="form-group">
                <label for="password">密码:</label>
                <input type="password" id="password" name="password" required placeholder="请输入密码">
            </div>
            
            <button type="submit" class="btn-login">登录</button>
        </form>
        
        <!-- 默认账户信息已隐藏 -->
    </div>
</body>
</html>
```

![image-20251129212218006](C:\Users\wly31\AppData\Roaming\Typora\typora-user-images\image-20251129212218006.png)

#### 13.simple_auth.py

```
import hashlib
import json
import os
from functools import wraps
from flask import request, redirect, url_for, session

class SimpleAuth:
    def __init__(self, users_file='data/users.json'):
        self.users_file = users_file
        self._ensure_users_file()

    def _ensure_users_file(self):
        """确保用户文件存在"""
        os.makedirs('data', exist_ok=True)
        if not os.path.exists(self.users_file):
            # 创建默认管理员用户
            default_users = [
                {
                    'username': 'admin',
                    'password_hash': self._hash_password('admin123')
                }
            ]
            with open(self.users_file, 'w') as f:
                json.dump(default_users, f, indent=2)

    def _hash_password(self, password):
        """简单密码哈希"""
        return hashlib.sha256(password.encode()).hexdigest()

    def verify_user(self, username, password):
        """验证用户"""
        try:
            with open(self.users_file, 'r') as f:
                users = json.load(f)

            for user in users:
                if user['username'] == username:
                    return user['password_hash'] == self._hash_password(password)
        except:
            pass
        return False

# 创建认证实例
auth = SimpleAuth()

```

![image-20251129212259034](C:\Users\wly31\AppData\Roaming\Typora\typora-user-images\image-20251129212259034.png)

#### 14.ssh_monitor.py

```
import paramiko
import re

class SSHMonitor:
    def __init__(self):
        self.ssh_timeout = 10
    
    def test_connection(self, host_info):
        """测试SSH连接"""
        try:
            ssh = paramiko.SSHClient()
            ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            ssh.connect(
                hostname=host_info['ip'],
                username=host_info['username'],
                password=host_info['password'],
                port=int(host_info['port']),
                timeout=self.ssh_timeout
            )
            ssh.close()
            return True
        except Exception as e:
            print(f"SSH连接测试失败: {str(e)}")
            return False
    
    def collect_metrics(self, host_info):
        """采集监控数据"""
        try:
            ssh = paramiko.SSHClient()
            ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            ssh.connect(
                hostname=host_info['ip'],
                username=host_info['username'],
                password=host_info['password'],
                port=int(host_info['port']),
                timeout=self.ssh_timeout
            )
            
            # 获取CPU使用率
            stdin, stdout, stderr = ssh.exec_command("top -bn1 | grep 'Cpu(s)'")
            cpu_output = stdout.read().decode()
            cpu_usage = self.parse_cpu_usage(cpu_output)
            
            # 获取内存使用率
            stdin, stdout, stderr = ssh.exec_command("free | grep Mem")
            mem_output = stdout.read().decode()
            mem_usage = self.parse_memory_usage(mem_output)
            
            # 获取磁盘使用率
            stdin, stdout, stderr = ssh.exec_command("df -h / | tail -1")
            disk_output = stdout.read().decode()
            disk_usage = self.parse_disk_usage(disk_output)
            
            # 获取系统负载
            stdin, stdout, stderr = ssh.exec_command("cat /proc/loadavg")
            load_output = stdout.read().decode()
            load_avg = self.parse_load_avg(load_output)
            
            ssh.close()
            
            return {
                'ip': host_info['ip'],
                'hostname': host_info.get('name', host_info['ip']),
                'cpu_usage': cpu_usage,
                'memory_usage': mem_usage,
                'disk_usage': disk_usage,
                'load_avg': load_avg,
                'timestamp': self.get_timestamp()
            }
            
        except Exception as e:
            print(f"采集 {host_info['ip']} 数据失败: {str(e)}")
            return None
    
    def parse_cpu_usage(self, output):
        """解析CPU使用率"""
        match = re.search(r'(\d+\.\d+) id', output)
        if match:
            idle = float(match.group(1))
            return round(100 - idle, 2)
        return 0
    
    def parse_memory_usage(self, output):
        """解析内存使用率"""
        parts = output.split()
        if len(parts) >= 7:
            total = int(parts[1])
            used = int(parts[2])
            return round((used / total) * 100, 2)
        return 0
    
    def parse_disk_usage(self, output):
        """解析磁盘使用率"""
        parts = output.split()
        if len(parts) >= 5:
            usage = parts[4].replace('%', '')
            return float(usage)
        return 0
    
    def parse_load_avg(self, output):
        """解析系统负载"""
        parts = output.split()
        if len(parts) >= 3:
            return {
                '1min': float(parts[0]),
                '5min': float(parts[1]),
                '15min': float(parts[2])
            }
        return {'1min': 0, '5min': 0, '15min': 0}
    
    def get_timestamp(self):
        """获取当前时间戳"""
        from datetime import datetime
        return datetime.now().strftime('%Y-%m-%d %H:%M:%S')

```

![image-20251129212324179](C:\Users\wly31\AppData\Roaming\Typora\typora-user-images\image-20251129212324179.png)
