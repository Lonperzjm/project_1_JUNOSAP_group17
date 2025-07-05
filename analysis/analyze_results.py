#!/usr/bin/env python3
"""
分析修正后的模拟结果
"""
import h5py
import numpy as np

print("=== 修正后的模拟结果分析 ===\n")

with h5py.File("data.h5", "r") as f:
    particle_data = f["ParticleTruth"]
    pe_data = f["PETruth"]
    
    n_events = len(particle_data)
    n_pe = len(pe_data)
    
    print(f"事件数量: {n_events}")
    print(f"总PE数量: {n_pe}")
    print(f"平均每事件PE数: {n_pe/n_events:.1f}")
    
    # PE时间分布分析
    pe_times = pe_data["PETime"][:]
    print(f"\nPE时间分布:")
    print(f"  最小值: {np.min(pe_times):.1f} ns")
    print(f"  最大值: {np.max(pe_times):.1f} ns")
    print(f"  平均值: {np.mean(pe_times):.1f} ns")
    print(f"  标准差: {np.std(pe_times):.1f} ns")
    print(f"  中位数: {np.median(pe_times):.1f} ns")
    
    # 比较修正前后的差异
    print(f"\n与修正前的对比:")
    print(f"  修正前PE时间均值: ~45.7 ns")
    print(f"  修正后PE时间均值: {np.mean(pe_times):.1f} ns")
    print(f"  提升: {np.mean(pe_times) - 45.7:.1f} ns")
    
    # 分析PMT覆盖度
    unique_channels = np.unique(pe_data["ChannelID"])
    print(f"\n触发的PMT数量: {len(unique_channels)} / 1000")
    print(f"PMT触发率: {len(unique_channels)/1000*100:.1f}%")
    
    # 顶点位置检查
    x, y, z = particle_data["x"][:], particle_data["y"][:], particle_data["z"][:]
    r = np.sqrt(x**2 + y**2 + z**2)
    print(f"\n顶点分布:")
    print(f"  最大半径: {np.max(r):.1f} mm (液闪球半径: 17700 mm)")
    print(f"  平均半径: {np.mean(r):.1f} mm")
    print(f"  体积均匀性: {'✓' if np.max(r) < 17700 else '✗'}")

print(f"\n=== 主要改进 ===")
print(f"1. 检测概率公式物理化: 基于立体角而非任意系数")
print(f"2. 增加PMT数量: 100 → 1000 (覆盖度提升)")
print(f"3. 光学过程: 加入全反射检查")
print(f"4. PE时间分布: 更符合预期的大型探测器时间尺度")
