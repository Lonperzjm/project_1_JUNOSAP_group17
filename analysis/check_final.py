#!/usr/bin/env python3
import h5py

# 检查最终生成的数据
with h5py.File('data.h5', 'r') as f:
    print("Keys:", list(f.keys()))
    
    particles = f['ParticleTruth']
    pes = f['PETruth']
    
    print(f"Final results: {len(particles)} particles, {len(pes)} PE hits")
    print(f"Average PE per event: {len(pes)/len(particles):.1f}")
    
    # 检查数据范围
    print("\nData ranges:")
    print(f"Vertex x: {particles['x'].min():.1f} to {particles['x'].max():.1f} mm")
    print(f"Vertex y: {particles['y'].min():.1f} to {particles['y'].max():.1f} mm") 
    print(f"Vertex z: {particles['z'].min():.1f} to {particles['z'].max():.1f} mm")
    print(f"PE time: {pes['PETime'].min():.1f} to {pes['PETime'].max():.1f} ns")
    print(f"Channel IDs: {pes['ChannelID'].min()} to {pes['ChannelID'].max()}")
