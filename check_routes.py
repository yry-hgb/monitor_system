from app import app

print("=== 所有注册的路由 ===")
for rule in app.url_map.iter_rules():
    if rule.endpoint != 'static':  # 排除静态文件路由
        print(f"路径: {rule.rule} -> 端点: {rule.endpoint}")1
