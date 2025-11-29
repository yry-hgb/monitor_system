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