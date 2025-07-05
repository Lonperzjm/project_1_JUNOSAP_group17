#!/usr/bin/env python3
"""
分析PMT方向性问题
"""

import numpy as np

# 物理常数
LIQUID_SCINT_RADIUS = 17700  # mm
PMT_RADIUS = 19500  # mm

def test_pmt_direction():
    """测试PMT方向性计算"""
    
    # 顶部PMT位置
    pmt_pos = np.array([0, 0, 19500])
    pmt_normal = -pmt_pos / np.linalg.norm(pmt_pos)  # 指向球心
    print(f"顶部PMT位置: {pmt_pos}")
    print(f"PMT法向量 (指向球心): {pmt_normal}")
    
    # 测试几个典型的顶点位置
    test_vertices = [
        np.array([0, 0, 8000]),      # 球心上方
        np.array([0, 0, -8000]),     # 球心下方  
        np.array([8000, 0, 0]),      # 球心侧面
        np.array([0, 0, 0]),         # 球心
    ]
    
    for i, vertex in enumerate(test_vertices):
        # 计算光线方向
        light_direction = pmt_pos - vertex
        light_unit = light_direction / np.linalg.norm(light_direction)
        
        # 计算夹角
        cos_angle = np.dot(light_unit, pmt_normal)
        angle_deg = np.degrees(np.arccos(abs(cos_angle)))
        
        print(f"\n顶点 {i+1}: {vertex}")
        print(f"光线方向: {light_unit}")
        print(f"cos(角度): {cos_angle:.4f}")
        print(f"角度: {angle_deg:.2f}°")
        print(f"是否能被接收: {'是' if cos_angle > 0 else '否'}")

def analyze_geometry():
    """分析几何关系"""
    print("\n=== 几何分析 ===")
    print("对于球体内的任何顶点，发出的光线到达球面上的PMT时：")
    print("- 光线方向：从顶点指向PMT")
    print("- PMT法向量：从PMT指向球心")
    print("- 这两个向量应该夹角 < 90°，即点积 > 0")
    print()
    print("但是我们当前的计算可能有问题...")
    
    # 重新思考：
    # PMT在球面上，朝向球心。它能接收的光线应该是：
    # 从球内射向它的光线，即光线与PMT法向量夹角 < 90°
    
    print("修正后的理解：")
    print("- PMT位置在球面上")
    print("- PMT法向量指向球心（接收面朝向球心）")  
    print("- 球内顶点发出的光线方向：顶点 → PMT")
    print("- 只有当光线与PMT法向量夹角 < 90° 时才能被接收")

if __name__ == "__main__":
    test_pmt_direction()
    analyze_geometry()
