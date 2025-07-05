#!/usr/bin/env python3
"""
调试光学模型，检查全反射条件
"""
import numpy as np

# 物理常数
LIQUID_SCINT_RADIUS = 17700  # mm
LS_REFRACTIVE_INDEX = 1.48
WATER_REFRACTIVE_INDEX = 1.33

def debug_optical_model():
    print("=== 光学模型调试 ===\n")
    
    # 计算临界角
    n1, n2 = LS_REFRACTIVE_INDEX, WATER_REFRACTIVE_INDEX
    critical_angle_rad = np.arcsin(n2 / n1)
    critical_angle_deg = np.degrees(critical_angle_rad)
    
    print(f"折射率: 液闪 n1={n1}, 水 n2={n2}")
    print(f"临界角: {critical_angle_deg:.1f}°")
    
    print(f"\n结论:")
    print(f"- 临界角 {critical_angle_deg:.1f}° 相对较小")
    print(f"- 说明很多光线都能透射出液闪球")
    print(f"- 如果PE数量为0，可能是其他问题")

if __name__ == "__main__":
    debug_optical_model()

vertex_pos = np.array([5000, 5000, 5000])  # 在液闪内的一个点
pmt_pos = np.array([0, 0, PMT_RADIUS])     # 一个PMT位置

distance = np.linalg.norm(pmt_pos - vertex_pos)
print(f"Distance: {distance:.1f} mm")

base_prob = 1.0 / (distance**2) * 1e8
print(f"Base prob: {base_prob}")

to_pmt = pmt_pos - vertex_pos
to_pmt_unit = to_pmt / distance
pmt_normal = -pmt_pos / np.linalg.norm(pmt_pos)

geometric_factor = max(0, np.dot(to_pmt_unit, pmt_normal))
print(f"Geometric factor: {geometric_factor}")

detection_prob = base_prob * geometric_factor
print(f"Detection prob: {detection_prob}")

# 测试生成PE
PHOTONS_PER_VERTEX = 100
n_pe = np.random.poisson(detection_prob * PHOTONS_PER_VERTEX)
print(f"Expected PE: {n_pe}")
