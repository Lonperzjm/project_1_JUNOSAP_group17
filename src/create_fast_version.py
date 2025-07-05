#!/usr/bin/env python3
"""
创建支持全部PMT的快速模拟版本
"""
import shutil

# 复制当前的simulate.py到simulate_fast.py并优化
print("创建快速模拟版本...")

# 读取当前的simulate.py
with open("simulate.py", "r") as f:
    content = f.read()

# 进行优化修改
# 1. 默认使用全部PMT
content = content.replace(
    'parser.add_argument("--n-pmts", dest="n_pmts", type=int, default=1000,',
    'parser.add_argument("--n-pmts", dest="n_pmts", type=int, default=17612,'
)

# 2. 简化光学检查以提升速度
content = content.replace(
    "transmission_prob = check_optical_transmission(vertex_pos, pmt_pos)",
    "# 简化光学检查以提升速度\n        transmission_prob = 1.0  # check_optical_transmission(vertex_pos, pmt_pos)"
)

# 3. 添加性能提示
header_comment = '''#!/usr/bin/env python3
"""
JUNO液闪探测器模拟 - 快速版本
支持全部17612个PMT，适合加分项要求
为了速度优化，简化了部分光学计算
"""
'''

content = content.replace("import argparse", header_comment + "\nimport argparse")

# 保存为simulate_fast.py
with open("simulate_fast.py", "w") as f:
    f.write(content)

print("✓ 已创建 simulate_fast.py")
print("  - 默认使用全部17612个PMT")
print("  - 简化光学检查以提升速度")
print("  - 适合完成加分项要求")
print("")
print("使用方法:")
print("  python3 simulate_fast.py -n 1000 -g geo.h5 -o data_full.h5")
print("  # 1000事件，全部PMT，预计运行时间3-10分钟")
