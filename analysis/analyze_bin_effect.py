#!/usr/bin/env python3
"""
快速检查修改bin后的顶点密度分布图效果
"""

import h5py as h5
import numpy as np
import matplotlib.pyplot as plt

def analyze_vertex_density():
    """分析顶点密度分布"""
    with h5.File('data.h5', 'r') as f:
        simtruth = f['ParticleTruth']
        x = simtruth['x'][:]
        y = simtruth['y'][:]
        z = simtruth['z'][:]
    
    # 计算距离
    radii = np.sqrt(x**2 + y**2 + z**2)
    
    print("=== 顶点分布分析 ===")
    print(f"总顶点数: {len(radii)}")
    print(f"半径统计:")
    print(f"  最小值: {np.min(radii):.1f} mm")
    print(f"  最大值: {np.max(radii):.1f} mm")
    print(f"  均值: {np.mean(radii):.1f} mm")
    print(f"  中位数: {np.median(radii):.1f} mm")
    
    # 检查是否有顶点超出液闪球
    liquid_radius = 17700  # mm
    outside_count = np.sum(radii > liquid_radius)
    print(f"超出液闪球的顶点: {outside_count} ({outside_count/len(radii)*100:.2f}%)")
    
    # 检查分布均匀性
    # 理想情况下，r^3分布应该是均匀的
    r_cubed = (radii / liquid_radius) ** 3
    
    # 用KS检验检查均匀性
    from scipy import stats
    ks_stat, p_value = stats.kstest(r_cubed, 'uniform')
    print(f"均匀性检验 (KS test):")
    print(f"  KS统计量: {ks_stat:.4f}")
    print(f"  p值: {p_value:.4f}")
    if p_value > 0.05:
        print("  ✅ 分布接近均匀 (p > 0.05)")
    else:
        print("  ⚠️ 分布可能不够均匀 (p ≤ 0.05)")
    
    # 比较不同bin数量的效果
    bin_counts = [50, 100, 200]
    
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    
    for i, n_bins in enumerate(bin_counts):
        ax = axes[i]
        
        # 创建径向bins
        bin_edges = np.linspace(0, liquid_radius, n_bins + 1)
        bin_centers = (bin_edges[:-1] + bin_edges[1:]) / 2
        
        # 计算每个bin的体积
        volumes = (4/3) * np.pi * (bin_edges[1:]**3 - bin_edges[:-1]**3)
        
        # 统计每个bin中的顶点数
        counts, _ = np.histogram(radii, bins=bin_edges)
        
        # 计算数体积密度
        densities = counts / volumes
        
        # 绘图
        ax.plot(bin_centers, densities, 'b-', linewidth=2)
        ax.set_xlabel('Radius (mm)')
        ax.set_ylabel('Number Volume Density (1/mm³)')
        ax.set_title(f'Vertex Density ({n_bins} bins)')
        ax.grid(True, alpha=0.3)
        
        # 计算变异系数（标准差/均值）
        cv = np.std(densities) / np.mean(densities)
        ax.text(0.05, 0.95, f'CV: {cv:.3f}', transform=ax.transAxes, 
                bbox=dict(boxstyle="round", facecolor='white', alpha=0.8))
    
    plt.tight_layout()
    plt.savefig('vertex_density_comparison.png', dpi=150, bbox_inches='tight')
    print(f"\n密度分布对比图已保存为: vertex_density_comparison.png")
    
    return radii

def check_pe_statistics():
    """检查PE统计"""
    with h5.File('data.h5', 'r') as f:
        petruth = f['PETruth']
        pe_times = petruth['PETime'][:]
        event_ids = petruth['EventID'][:]
        channel_ids = petruth['ChannelID'][:]
    
    print(f"\n=== PE统计分析 ===")
    print(f"总PE数: {len(pe_times):,}")
    print(f"覆盖事件数: {len(np.unique(event_ids))}")
    print(f"激活PMT数: {len(np.unique(channel_ids))}")
    print(f"平均每事件PE数: {len(pe_times)/len(np.unique(event_ids)):.1f}")
    print(f"PE时间统计:")
    print(f"  均值: {np.mean(pe_times):.2f} ns")
    print(f"  标准差: {np.std(pe_times):.2f} ns")
    print(f"  中位数: {np.median(pe_times):.2f} ns")

if __name__ == "__main__":
    try:
        radii = analyze_vertex_density()
        check_pe_statistics()
        
        print(f"\n=== 总结 ===")
        print(f"✅ 修改bin数量后的顶点密度图已生成")
        print(f"✅ figures.pdf应该显示更平滑的密度分布")
        print(f"✅ 可以查看 vertex_density_comparison.png 对比不同bin数量的效果")
        
    except Exception as e:
        print(f"分析出错: {e}")
        print("请确保 data.h5 文件存在且包含正确的数据")
