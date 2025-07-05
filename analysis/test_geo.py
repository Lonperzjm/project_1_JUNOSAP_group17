#!/usr/bin/env python3
import h5py
import numpy as np

# 检查几何文件
with h5py.File('geo.h5', 'r') as f:
    print("Keys:", list(f.keys()))
    g = f['Geometry']
    print("Shape:", g.shape)
    print("Dtype:", g.dtype)
    print("First 5 entries:")
    for i in range(5):
        print(f"PMT {i}: ChannelID={g[i][0]}, theta={g[i][1]}, phi={g[i][2]}")
    print(f"Total PMTs: {len(g)}")
    
    # 检查角度范围
    thetas = g['theta']
    phis = g['phi']
    print(f"Theta range: {np.min(thetas)} to {np.max(thetas)}")
    print(f"Phi range: {np.min(phis)} to {np.max(phis)}")
