#!/usr/bin/env python3
"""
快速分析修正后的模拟结果
检查PE Hit Time分布、检测概率改善、全反射效果等
"""

import h5py as h5
import numpy as np
import matplotlib.pyplot as plt

def analyze_pe_timing(filename):
    """分析PE击中时间分布"""
    with h5.File(filename, 'r') as f:
        pe_data = f['PETruth']
        hit_times = pe_data['PETime'][:]
        
    print(f"=== {filename} PE时间分析 ===")
    print(f"总PE数量: {len(hit_times):,}")
    print(f"PE Hit Time 统计:")
    print(f"  均值: {np.mean(hit_times):.2f} ns")
    print(f"  标准差: {np.std(hit_times):.2f} ns")
    print(f"  最小值: {np.min(hit_times):.2f} ns")
    print(f"  最大值: {np.max(hit_times):.2f} ns")
    print(f"  50%分位数: {np.percentile(hit_times, 50):.2f} ns")
    print(f"  90%分位数: {np.percentile(hit_times, 90):.2f} ns")
    
    return hit_times

def compare_results():
    """对比不同版本的结果"""
    print("=" * 60)
    print("对比分析：修正前后的差异")
    print("=" * 60)
    
    # 分析原版本（如果存在）
    try:
        hit_times_original = analyze_pe_timing('data.h5')
    except:
        print("未找到 data.h5，跳过原版本分析")
        hit_times_original = None
    
    print()
    
    # 分析修正版本（1000 PMT）
    try:
        hit_times_strict = analyze_pe_timing('data_strict.h5')
    except:
        print("未找到 data_strict.h5")
        hit_times_strict = None
    
    print()
    
    # 分析完整版本（5000 PMT）
    try:
        hit_times_full = analyze_pe_timing('data_full.h5')
    except:
        print("未找到 data_full.h5")
        hit_times_full = None
    
    # 生成对比图
    fig, axes = plt.subplots(2, 2, figsize=(15, 12))
    
    # 子图1：PE时间分布对比
    ax1 = axes[0, 0]
    if hit_times_original is not None:
        ax1.hist(hit_times_original, bins=50, alpha=0.7, label='原版本', density=True)
    if hit_times_strict is not None:
        ax1.hist(hit_times_strict, bins=50, alpha=0.7, label='修正版本(1K PMT)', density=True)
    if hit_times_full is not None:
        ax1.hist(hit_times_full, bins=50, alpha=0.7, label='完整版本(5K PMT)', density=True)
    ax1.set_xlabel('PE Hit Time (ns)')
    ax1.set_ylabel('密度')
    ax1.set_title('PE击中时间分布对比')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    
    # 子图2：累积分布
    ax2 = axes[0, 1]
    if hit_times_original is not None:
        sorted_times = np.sort(hit_times_original)
        cumulative = np.arange(1, len(sorted_times) + 1) / len(sorted_times)
        ax2.plot(sorted_times, cumulative, label='原版本', alpha=0.8)
    if hit_times_strict is not None:
        sorted_times = np.sort(hit_times_strict)
        cumulative = np.arange(1, len(sorted_times) + 1) / len(sorted_times)
        ax2.plot(sorted_times, cumulative, label='修正版本(1K PMT)', alpha=0.8)
    if hit_times_full is not None:
        sorted_times = np.sort(hit_times_full)
        cumulative = np.arange(1, len(sorted_times) + 1) / len(sorted_times)
        ax2.plot(sorted_times, cumulative, label='完整版本(5K PMT)', alpha=0.8)
    ax2.set_xlabel('PE Hit Time (ns)')
    ax2.set_ylabel('累积概率')
    ax2.set_title('PE击中时间累积分布')
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    
    # 子图3：统计对比
    ax3 = axes[1, 0]
    versions = []
    means = []
    stds = []
    counts = []
    
    if hit_times_original is not None:
        versions.append('原版本')
        means.append(np.mean(hit_times_original))
        stds.append(np.std(hit_times_original))
        counts.append(len(hit_times_original))
    
    if hit_times_strict is not None:
        versions.append('修正版本\n(1K PMT)')
        means.append(np.mean(hit_times_strict))
        stds.append(np.std(hit_times_strict))
        counts.append(len(hit_times_strict))
    
    if hit_times_full is not None:
        versions.append('完整版本\n(5K PMT)')
        means.append(np.mean(hit_times_full))
        stds.append(np.std(hit_times_full))
        counts.append(len(hit_times_full))
    
    x_pos = np.arange(len(versions))
    ax3.bar(x_pos, means, yerr=stds, capsize=5, alpha=0.7, color=['blue', 'orange', 'green'][:len(versions)])
    ax3.set_xlabel('版本')
    ax3.set_ylabel('PE Hit Time 均值 (ns)')
    ax3.set_title('不同版本PE时间均值对比')
    ax3.set_xticks(x_pos)
    ax3.set_xticklabels(versions)
    ax3.grid(True, alpha=0.3)
    
    # 添加数值标签
    for i, (mean, count) in enumerate(zip(means, counts)):
        ax3.text(i, mean + stds[i] + 2, f'{mean:.1f}ns\n({count:,} PE)', 
                ha='center', va='bottom', fontsize=9)
    
    # 子图4：PE数量对比
    ax4 = axes[1, 1]
    ax4.bar(x_pos, counts, alpha=0.7, color=['blue', 'orange', 'green'][:len(versions)])
    ax4.set_xlabel('版本')
    ax4.set_ylabel('PE总数量')
    ax4.set_title('不同版本PE数量对比')
    ax4.set_xticks(x_pos)
    ax4.set_xticklabels(versions)
    ax4.grid(True, alpha=0.3)
    
    # 添加数值标签
    for i, count in enumerate(counts):
        ax4.text(i, count + max(counts)*0.02, f'{count:,}', 
                ha='center', va='bottom', fontsize=10, fontweight='bold')
    
    plt.tight_layout()
    plt.savefig('comparison_analysis.png', dpi=150, bbox_inches='tight')
    print(f"\n对比分析图已保存为: comparison_analysis.png")
    
    # 物理合理性检查
    print("\n=== 物理合理性检查 ===")
    expected_mean_time = estimate_expected_hit_time()
    print(f"理论预期PE Hit Time均值: {expected_mean_time:.1f} ns")
    
    for i, (version, mean) in enumerate(zip(versions, means)):
        deviation = abs(mean - expected_mean_time) / expected_mean_time * 100
        print(f"{version}: {mean:.1f} ns (偏差: {deviation:.1f}%)")

def estimate_expected_hit_time():
    """估算理论预期的PE Hit Time均值"""
    # 液闪球半径: 17.7 m
    # PMT半径: 19.5 m  
    # 液闪折射率: 1.48
    # 光速: 3e8 m/s
    
    LIQUID_SCINT_RADIUS = 17.7  # m
    PMT_RADIUS = 19.5  # m
    LS_REFRACTIVE_INDEX = 1.48
    LIGHT_SPEED = 3e8  # m/s
    TAU_D = 10.0  # ns, 发射时间常数
    
    # 估算平均传播距离
    # 从球心到PMT的距离作为代表性距离
    avg_distance = PMT_RADIUS  # m
    
    # 光在液闪中的速度
    light_speed_in_ls = LIGHT_SPEED / LS_REFRACTIVE_INDEX
    
    # 平均传播时间
    avg_travel_time = avg_distance / light_speed_in_ls * 1e9  # ns
    
    # 平均发射时间（双指数分布的均值）
    avg_emission_time = TAU_D * 1.0  # 近似值
    
    # 总的平均击中时间
    expected_mean = avg_emission_time + avg_travel_time
    
    print(f"估算细节:")
    print(f"  平均传播距离: {avg_distance:.1f} m")
    print(f"  平均传播时间: {avg_travel_time:.1f} ns")  
    print(f"  平均发射时间: {avg_emission_time:.1f} ns")
    
    return expected_mean

if __name__ == "__main__":
    compare_results()
