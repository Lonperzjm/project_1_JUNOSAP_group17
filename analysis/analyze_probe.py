#!/usr/bin/env python3
import h5py
import numpy as np

# 读取数据并分析Probe函数的数值分布
with h5py.File('data.h5', 'r') as f:
    particles = f['ParticleTruth']
    pes = f['PETruth']
    
    print(f"总事件数: {len(particles)}")
    print(f"总PE数: {len(pes)}")
    
    # 统计每个事件的PE数量
    pe_per_event = []
    for event_id in range(len(particles)):
        pe_count = np.sum(pes['EventID'] == event_id)
        pe_per_event.append(pe_count)
    
    pe_per_event = np.array(pe_per_event)
    
    # 分析PE分布
    zero_pe_events = np.sum(pe_per_event == 0)
    print(f"没有PE的事件数: {zero_pe_events} ({zero_pe_events/len(particles)*100:.1f}%)")
    print(f"PE数量范围: {pe_per_event.min()} 到 {pe_per_event.max()}")
    print(f"平均PE数: {pe_per_event.mean():.2f}")
    print(f"PE数量分布:")
    for i in range(0, min(21, pe_per_event.max()+1)):
        count = np.sum(pe_per_event == i)
        if count > 0:
            print(f"  {i} PE: {count} 事件 ({count/len(particles)*100:.1f}%)")
    
    # 检查最多PE的情况
    max_pe = pe_per_event.max()
    if max_pe > 20:
        high_pe_events = np.sum(pe_per_event > 20)
        print(f"  >20 PE: {high_pe_events} 事件 ({high_pe_events/len(particles)*100:.1f}%)")
