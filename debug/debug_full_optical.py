#!/usr/bin/env python3
"""
调试完整光学过程：验证严格几何光学和PMT方向性
用于检查修正后的Probe函数是否显示正确的暗带结构
"""

import numpy as np
import matplotlib.pyplot as plt
import h5py as h5

# 物理常数（与simulate.py一致）
LIQUID_SCINT_RADIUS = 17700  # mm, 液闪球半径
PMT_RADIUS = 19500  # mm, PMT到球心距离
WATER_REFRACTIVE_INDEX = 1.33
LS_REFRACTIVE_INDEX = 1.48
PMT_DIAMETER = 508  # mm, PMT直径

def pmt_position_from_angles(theta_deg, phi_deg):
    """从球坐标角度计算PMT的笛卡尔坐标"""
    theta_rad = np.radians(theta_deg)
    phi_rad = np.radians(phi_deg)
    
    x = PMT_RADIUS * np.sin(theta_rad) * np.cos(phi_rad)
    y = PMT_RADIUS * np.sin(theta_rad) * np.sin(phi_rad)
    z = PMT_RADIUS * np.cos(theta_rad)
    
    return np.array([x, y, z])

def check_optical_transmission_debug(vertex_pos, pmt_pos):
    """调试版严格几何光学透射检查，返回详细信息"""
    vertex_distance = np.linalg.norm(vertex_pos)
    
    if vertex_distance >= LIQUID_SCINT_RADIUS:
        return 0.0, "outside_sphere"
    
    # 计算从顶点到PMT的光线方向
    light_direction = pmt_pos - vertex_pos
    light_distance = np.linalg.norm(light_direction)
    light_unit = light_direction / light_distance
    
    # 找到光线与液闪球面的交点（出射点）
    a = 1.0
    b = 2 * np.dot(vertex_pos, light_unit)
    c = vertex_distance**2 - LIQUID_SCINT_RADIUS**2
    
    discriminant = b**2 - 4*a*c
    if discriminant < 0:
        return 0.0, "no_intersection"
    
    t = (-b + np.sqrt(discriminant)) / (2*a)
    if t <= 0:
        return 0.0, "intersection_behind"
    
    exit_point = vertex_pos + t * light_unit
    exit_normal = exit_point / LIQUID_SCINT_RADIUS
    
    # 计算入射角
    cos_incident = np.dot(light_unit, exit_normal)
    incident_angle_deg = np.degrees(np.arccos(cos_incident))
    
    # 计算临界角
    n1, n2 = LS_REFRACTIVE_INDEX, WATER_REFRACTIVE_INDEX
    sin_critical = n2 / n1
    cos_critical = np.sqrt(1 - sin_critical**2)
    critical_angle_deg = np.degrees(np.arccos(cos_critical))
    
    # PMT方向性检查
    pmt_normal = -pmt_pos / np.linalg.norm(pmt_pos)
    cos_pmt_angle = np.dot(light_unit, pmt_normal)
    
    info = {
        'incident_angle': incident_angle_deg,
        'critical_angle': critical_angle_deg,
        'cos_incident': cos_incident,
        'cos_critical': cos_critical,
        'cos_pmt_angle': cos_pmt_angle,
        'vertex_distance': vertex_distance,
        'light_distance': light_distance
    }
    
    # PMT方向性检查：对于球内顶点，所有光线都能被PMT正面接收
    # 简化处理：跳过方向性检查
    # if cos_pmt_angle <= 0:
    #     return 0.0, "pmt_back_face", info
    
    # 然后检查全反射
    if cos_incident < cos_critical:
        return 0.0, "total_reflection", info
    else:
        return 1.0, "transmitted", info

def analyze_probe_patterns():
    """分析Probe函数模式，检查暗带结构"""
    # 选择一个典型的PMT位置（例如：顶部PMT，theta=0）
    test_pmt_pos = pmt_position_from_angles(0, 0)  # 顶部PMT
    
    print(f"分析PMT位置: {test_pmt_pos}")
    print(f"临界角: {np.degrees(np.arccos(np.sqrt(1 - (WATER_REFRACTIVE_INDEX/LS_REFRACTIVE_INDEX)**2))):.1f}°")
    
    # 创建采样点网格
    n_r = 50
    n_angle = 180
    
    r_values = np.linspace(0.1, 0.95, n_r)  # 避免边界
    angle_values = np.linspace(0, 180, n_angle)  # 角度从0到180度
    
    probe_matrix = np.zeros((n_r, n_angle))
    reflection_count = 0
    pmt_back_count = 0
    transmitted_count = 0
    
    for i, r_frac in enumerate(r_values):
        for j, angle_deg in enumerate(angle_values):
            # 在球坐标中创建顶点位置
            r = r_frac * LIQUID_SCINT_RADIUS
            angle_rad = np.radians(angle_deg)
            
            # 相对于PMT的位置
            vertex_pos = np.array([
                r * np.sin(angle_rad),
                0,
                r * np.cos(angle_rad)
            ])
            
            # 检查光学透射
            transmission, reason, info = check_optical_transmission_debug(vertex_pos, test_pmt_pos)
            probe_matrix[i, j] = transmission
            
            if reason == "total_reflection":
                reflection_count += 1
            elif reason == "pmt_back_face":
                pmt_back_count += 1
            elif reason == "transmitted":
                transmitted_count += 1
    
    print(f"统计结果:")
    print(f"  全反射阻挡: {reflection_count} ({reflection_count/(n_r*n_angle)*100:.1f}%)")
    print(f"  PMT背面阻挡: {pmt_back_count} ({pmt_back_count/(n_r*n_angle)*100:.1f}%)")
    print(f"  成功透射: {transmitted_count} ({transmitted_count/(n_r*n_angle)*100:.1f}%)")
    
    # 绘制Probe函数图像
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))
    
    # 左图：Probe函数热力图
    R, ANGLE = np.meshgrid(r_values, angle_values, indexing='ij')
    im1 = ax1.imshow(probe_matrix, extent=[0, 180, 0.1, 0.95], 
                     aspect='auto', origin='lower', cmap='hot')
    ax1.set_xlabel('角度 (度)')
    ax1.set_ylabel('径向位置 (r/R)')
    ax1.set_title('Probe函数: 严格几何光学模型')
    plt.colorbar(im1, ax=ax1, label='透射概率')
    
    # 添加临界角线
    critical_angle = np.degrees(np.arccos(np.sqrt(1 - (WATER_REFRACTIVE_INDEX/LS_REFRACTIVE_INDEX)**2)))
    ax1.axvline(critical_angle, color='cyan', linestyle='--', label=f'临界角 {critical_angle:.1f}°')
    ax1.axvline(180-critical_angle, color='cyan', linestyle='--', label=f'对称临界角')
    ax1.legend()
    
    # 右图：极坐标表示
    ax2 = plt.subplot(122, projection='polar')
    R_polar, THETA_polar = np.meshgrid(r_values, np.radians(angle_values), indexing='ij')
    im2 = ax2.pcolormesh(THETA_polar, R_polar, probe_matrix, cmap='hot')
    ax2.set_title('Probe函数: 极坐标表示')
    ax2.set_ylim(0, 1)
    plt.colorbar(im2, ax=ax2, label='透射概率')
    
    plt.tight_layout()
    plt.savefig('debug_probe_strict_optics.png', dpi=150, bbox_inches='tight')
    print("Probe函数图像已保存为: debug_probe_strict_optics.png")
    plt.show()
    
    return probe_matrix, reflection_count, transmitted_count

def test_critical_angle_calculation():
    """测试临界角计算"""
    n1 = LS_REFRACTIVE_INDEX  # 1.48
    n2 = WATER_REFRACTIVE_INDEX  # 1.33
    
    sin_critical = n2 / n1
    critical_angle_rad = np.arcsin(sin_critical)
    critical_angle_deg = np.degrees(critical_angle_rad)
    
    print(f"折射率: 液闪 n1={n1}, 水 n2={n2}")
    print(f"临界角: {critical_angle_deg:.2f}° ({critical_angle_rad:.4f} rad)")
    print(f"sin(θc) = {sin_critical:.4f}")
    print(f"cos(θc) = {np.sqrt(1-sin_critical**2):.4f}")

if __name__ == "__main__":
    print("=== 调试完整光学过程 ===")
    
    test_critical_angle_calculation()
    print()
    
    probe_matrix, reflection_count, transmitted_count = analyze_probe_patterns()
    
    print(f"\n预期结果检查:")
    print(f"- 应该在约 {np.degrees(np.arcsin(WATER_REFRACTIVE_INDEX/LS_REFRACTIVE_INDEX)):.1f}° 附近看到明显的暗带")
    print(f"- 全反射应该阻挡相当比例的光线")
    print(f"- Probe图应该呈现明显的不均匀性")
