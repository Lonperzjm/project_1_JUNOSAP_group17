#!/usr/bin/env python3
"""
分析PMT方向性问题
"""
import numpy as np

# 物理常数
PMT_RADIUS = 19500  # mm

def analyze_pmt_direction():
    """分析PMT方向性"""
    print("=== PMT方向性分析 ===")
    
    # 考虑一个典型的PMT位置：北极
    pmt_pos = np.array([0, 0, PMT_RADIUS])
    print(f"PMT位置: {pmt_pos/1000}")
    
    # PMT法向量：朝向球心
    pmt_normal = -pmt_pos / np.linalg.norm(pmt_pos)
    print(f"PMT法向量(朝向球心): {pmt_normal}")
    
    # 测试几个顶点位置
    test_vertices = [
        np.array([0, 0, 0]),      # 球心
        np.array([5000, 0, 0]),   # x轴上
        np.array([0, 0, 10000]),  # z轴上，接近PMT
    ]
    
    for i, vertex_pos in enumerate(test_vertices):
        print(f"\n顶点 {i+1}: {vertex_pos/1000}")
        
        # 光线方向：从顶点到PMT
        light_direction = pmt_pos - vertex_pos
        light_unit = light_direction / np.linalg.norm(light_direction)
        print(f"光线方向: {light_unit}")
        
        # 检查是否打在PMT正面
        cos_angle = np.dot(light_unit, pmt_normal)
        print(f"cos(光线,PMT法向): {cos_angle:.3f}")
        print(f"是否打在正面: {'是' if cos_angle > 0 else '否'}")
        
        # README说：只有朝向中心的半球面可以接收光
        # 这意味着光线需要从"外侧"(远离球心的方向)入射
        # 而不是从球心内部入射
        
    print("\n=== 问题分析 ===")
    print("问题：我理解错了PMT的方向性")
    print("PMT在球外，应该接收从球内发出的光")
    print("光线方向应该是从顶点指向PMT，这是正确的")
    print("PMT法向量应该指向球心，这样从球内来的光cos角度为正")
    print("但实际计算显示cos角度为负，说明理解有误")
    
    print("\n=== 重新理解 ===")
    print("PMT位于球外，朝向球心的半球面接收光")
    print("从球内任意点发出的光线，到达PMT时，应该都能被接收")
    print("因为所有这样的光线都是'从内向外'的")
    print("可能我把方向搞反了...")

if __name__ == "__main__":
    analyze_pmt_direction()
