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
