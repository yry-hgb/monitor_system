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
