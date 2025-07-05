#!/usr/bin/env python3
"""
调试PE生成问题
"""
import numpy as np
import h5py as h5

# 物理常数
LIQUID_SCINT_RADIUS = 17700  # mm
PMT_RADIUS = 19500  # mm  
LS_REFRACTIVE_INDEX = 1.48
WATER_REFRACTIVE_INDEX = 1.33
PHOTONS_PER_VERTEX = 10000
PMT_DIAMETER = 508  # mm

def generate_uniform_vertex():
    """在液闪球内生成数体积密度均匀的顶点"""
    u = np.random.uniform(0, 1)
    r = LIQUID_SCINT_RADIUS * np.power(u, 1/3)
    
    cos_theta = np.random.uniform(-1, 1)
    theta = np.arccos(cos_theta)
    
    phi = np.random.uniform(0, 2*np.pi)
    
    x = r * np.sin(theta) * np.cos(phi)
    y = r * np.sin(theta) * np.sin(phi)
    z = r * np.cos(theta)
    
    return np.array([x, y, z])

def pmt_position_from_angles(theta_deg, phi_deg):
    """从球坐标角度计算PMT的笛卡尔坐标"""
    theta_rad = np.radians(theta_deg)
    phi_rad = np.radians(phi_deg)
    
    x = PMT_RADIUS * np.sin(theta_rad) * np.cos(phi_rad)
    y = PMT_RADIUS * np.sin(theta_rad) * np.sin(phi_rad)
    z = PMT_RADIUS * np.cos(theta_rad)
    
    return np.array([x, y, z])

def debug_pe_calculation():
    """调试PE计算过程"""
    print("=== 调试PE计算过程 ===")
    
    # 生成一个测试顶点
    vertex_pos = generate_uniform_vertex()
    print(f"测试顶点位置: ({vertex_pos[0]/1000:.1f}, {vertex_pos[1]/1000:.1f}, {vertex_pos[2]/1000:.1f}) m")
    
    # 加载几个PMT
    with h5.File('geo.h5', 'r') as geo:
        geometry = geo['Geometry']
        
        pe_count = 0
        for i in range(min(10, len(geometry))):  # 测试前10个PMT
            pmt_data = geometry[i]
            channel_id = pmt_data[0]
            theta = pmt_data[1]
            phi = pmt_data[2]
            
            pmt_pos = pmt_position_from_angles(theta, phi)
            
            # 计算光线方向
            light_direction = pmt_pos - vertex_pos
            distance = np.linalg.norm(light_direction)
            light_unit = light_direction / distance
            
            # PMT方向性检查
            pmt_normal = -pmt_pos / np.linalg.norm(pmt_pos)
            cos_pmt_angle = np.dot(light_unit, pmt_normal)
            
            print(f"PMT {channel_id}: 距离={distance/1000:.1f}m, cos_pmt_angle={cos_pmt_angle:.3f}")
            
            if cos_pmt_angle <= 0:
                print(f"  -> 被PMT方向性阻挡 (光线打在背面)")
                continue
            
            # 简化的光学透射检查
            # 先简化，只检查是否在球内
            vertex_distance = np.linalg.norm(vertex_pos)
            if vertex_distance < LIQUID_SCINT_RADIUS:
                transmission_prob = 1.0  # 暂时简化
            else:
                transmission_prob = 0.0
                
            print(f"  -> 透射概率: {transmission_prob}")
            
            if transmission_prob < 1e-6:
                continue
            
            # 计算检测概率
            pmt_effective_area = np.pi * (PMT_DIAMETER/2)**2
            sphere_area_at_distance = 4 * np.pi * distance**2
            solid_angle_coverage = pmt_effective_area / sphere_area_at_distance
            detection_prob = solid_angle_coverage * transmission_prob
            
            print(f"  -> 立体角覆盖度: {solid_angle_coverage:.2e}")
            print(f"  -> 检测概率: {detection_prob:.2e}")
            
            if detection_prob > 1e-8:
                expected_pe = detection_prob * PHOTONS_PER_VERTEX
                n_pe = np.random.poisson(expected_pe)
                pe_count += n_pe
                print(f"  -> 期望PE: {expected_pe:.1f}, 实际PE: {n_pe}")
            
        print(f"总PE数: {pe_count}")

if __name__ == "__main__":
    debug_pe_calculation()
