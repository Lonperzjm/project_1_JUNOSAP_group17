#!/usr/bin/env python3
"""
调试光学透射问题
"""
import numpy as np

# 物理常数
LIQUID_SCINT_RADIUS = 17700  # mm
PMT_RADIUS = 19500  # mm  
LS_REFRACTIVE_INDEX = 1.48
WATER_REFRACTIVE_INDEX = 1.33

# 计算临界角
n1, n2 = LS_REFRACTIVE_INDEX, WATER_REFRACTIVE_INDEX
sin_critical = n2 / n1
critical_angle_deg = np.degrees(np.arcsin(sin_critical))
cos_critical = np.sqrt(1 - sin_critical**2)

print(f"=== 光学参数分析 ===")
print(f"液闪折射率: {n1}")
print(f"水折射率: {n2}")
print(f"临界角: {critical_angle_deg:.1f}°")
print(f"临界角余弦值: {cos_critical:.3f}")
print()

# 测试几个典型位置的光学透射
def test_optical_transmission(vertex_pos, pmt_pos):
    """测试光学透射"""
    vertex_distance = np.linalg.norm(vertex_pos)
    
    if vertex_distance >= LIQUID_SCINT_RADIUS:
        return 0.0
    
    # 计算光线方向
    light_direction = pmt_pos - vertex_pos
    light_distance = np.linalg.norm(light_direction)
    light_unit = light_direction / light_distance
    
    # 找到出射点
    a = 1.0
    b = 2 * np.dot(vertex_pos, light_unit)
    c = vertex_distance**2 - LIQUID_SCINT_RADIUS**2
    
    discriminant = b**2 - 4*a*c
    if discriminant < 0:
        return 0.0
    
    t = (-b + np.sqrt(discriminant)) / (2*a)
    if t <= 0:
        return 0.0
    
    exit_point = vertex_pos + t * light_unit
    exit_normal = exit_point / LIQUID_SCINT_RADIUS
    
    # 入射角余弦值
    cos_incident = np.dot(light_unit, exit_normal)
    
    print(f"顶点: ({vertex_pos[0]/1000:.1f}, {vertex_pos[1]/1000:.1f}, {vertex_pos[2]/1000:.1f})m")
    print(f"  入射角余弦: {cos_incident:.3f}")
    print(f"  临界余弦: {cos_critical:.3f}")
    print(f"  是否透射: {'是' if cos_incident > cos_critical else '否'}")
    print()
    
    return 1.0 if cos_incident > cos_critical else 0.0

# 测试不同位置
print("=== 测试不同顶点位置 ===")

# 球心
test_optical_transmission(np.array([0, 0, 0]), np.array([0, 0, PMT_RADIUS]))

# 球心附近
test_optical_transmission(np.array([1000, 0, 0]), np.array([0, 0, PMT_RADIUS]))

# 中等距离  
test_optical_transmission(np.array([8000, 0, 0]), np.array([0, 0, PMT_RADIUS]))

# 靠近边缘
test_optical_transmission(np.array([15000, 0, 0]), np.array([0, 0, PMT_RADIUS]))

# 测试其他PMT方向
test_optical_transmission(np.array([8000, 0, 0]), np.array([PMT_RADIUS, 0, 0]))

print("=== 结论 ===")
print("问题：严格几何光学导致大部分光线全反射")
print("原因：球形几何中，远离中心的顶点很容易产生大入射角")
print("建议：适当放宽条件或使用混合模型")
