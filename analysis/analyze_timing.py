#!/usr/bin/env python3
"""
更详细地分析光传播时间的合理性
"""

import numpy as np

# 当前代码中的常数
LIQUID_SCINT_RADIUS = 17700  # mm
PMT_RADIUS = 19500  # mm
LS_REFRACTIVE_INDEX = 1.48
LIGHT_SPEED = 2.998e8  # m/s
TAU_D = 10.0  # ns
TAU_R = 5.0   # ns

print("=== 光传播时间详细分析 ===\n")

light_speed_in_ls = LIGHT_SPEED / LS_REFRACTIVE_INDEX

# 不同距离的光传播时间
distances_mm = [
    0,  # 球心
    LIQUID_SCINT_RADIUS / 2,  # 液闪球中心到表面一半
    LIQUID_SCINT_RADIUS,      # 液闪球表面
    (LIQUID_SCINT_RADIUS + PMT_RADIUS) / 2,  # 中间位置
    PMT_RADIUS  # PMT位置
]

distance_names = [
    "球心到PMT",
    "液闪球一半处到PMT", 
    "液闪球表面到PMT",
    "中间位置到PMT",
    "PMT处到PMT"
]

print("典型距离的光传播时间:")
for i, (dist_mm, name) in enumerate(zip(distances_mm, distance_names)):
    pmt_dist = PMT_RADIUS - dist_mm if dist_mm < PMT_RADIUS else 0
    if i == 0:
        pmt_dist = PMT_RADIUS
    elif i == len(distances_mm) - 1:
        pmt_dist = 0
    else:
        pmt_dist = PMT_RADIUS - dist_mm
    
    # 简化：假设大部分路径在液闪中
    dist_m = pmt_dist / 1000
    travel_time = dist_m / light_speed_in_ls * 1e9
    
    print(f"  {name}: {pmt_dist:.0f}mm → {travel_time:.1f}ns (τ_d的{travel_time/TAU_D:.2f}倍)")

print(f"\n分析:")
print(f"1. 最短距离(液闪表面): {(PMT_RADIUS-LIQUID_SCINT_RADIUS)/1000*1e9/light_speed_in_ls:.1f}ns")
print(f"2. 最长距离(球心): {PMT_RADIUS/1000*1e9/light_speed_in_ls:.1f}ns") 
print(f"3. 发射时间常数τ_d: {TAU_D}ns")
print(f"4. 上升时间常数τ_r: {TAU_R}ns")

print(f"\n时间尺度比较:")
min_travel = (PMT_RADIUS-LIQUID_SCINT_RADIUS)/1000*1e9/light_speed_in_ls
max_travel = PMT_RADIUS/1000*1e9/light_speed_in_ls

print(f"传播时间范围: {min_travel:.1f}ns - {max_travel:.1f}ns")
print(f"发射时间特征尺度: ~{TAU_R:.0f}-{TAU_D:.0f}ns")

if max_travel > TAU_D:
    print(f"\n⚠️  警告: 最大传播时间({max_travel:.1f}ns) > τ_d({TAU_D}ns)")
    print("   这意味着几何传播延迟与发射时间分布在同一量级")
    print("   但这在大型探测器中是正常的物理现象")
else:
    print(f"\n✓ 传播时间({max_travel:.1f}ns) < τ_d({TAU_D}ns), 时间尺度合理")

print(f"\n结论:")
print("虽然光传播时间与发射时间常数在同一量级，但这是大型探测器(几十米尺度)的正常物理现象。")
print("JUNO探测器的直径约40米，光传播~100ns是合理的。")
print("代码中的常数设置是物理正确的。")
