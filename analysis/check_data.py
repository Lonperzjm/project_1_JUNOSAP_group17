#!/usr/bin/env python3
import h5py
import numpy as np

# 检查生成的数据
with h5py.File('test_data.h5', 'r') as f:
    print("Keys:", list(f.keys()))
    
    if 'ParticleTruth' in f:
        particles = f['ParticleTruth']
        print(f"Particle events: {len(particles)}")
        for i in range(min(3, len(particles))):
            p = particles[i]
            print(f"Event {p[0]}: pos=({p[1]:.1f}, {p[2]:.1f}, {p[3]:.1f}), p={p[4]:.1f} MeV")
    
    if 'PETruth' in f:
        pes = f['PETruth']
        print(f"PE hits: {len(pes)}")
        if len(pes) > 0:
            for i in range(min(5, len(pes))):
                pe = pes[i]
                print(f"PE: EventID={pe[0]}, ChannelID={pe[1]}, Time={pe[2]:.2f} ns")
