"""
简单的测试绘图脚本，用于生成 test.pdf
"""
import h5py as h5
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import argparse

def main():
    parser = argparse.ArgumentParser(description='Generate test figures')
    parser.add_argument('data_file', help='Input data file (.h5)')
    parser.add_argument('-g', '--geo', required=True, help='Geometry file (.h5)')
    parser.add_argument('-o', '--output', required=True, help='Output file (.pdf)')
    
    args = parser.parse_args()
    
    # 读取数据
    with h5.File(args.data_file, 'r') as f:
        simtruth = f["ParticleTruth"]
        petruth = f["PETruth"]
        
        # 创建简单的测试图
        with PdfPages(args.output) as pdf:
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
            
            # 图1: 顶点分布测试
            x = simtruth['x'][:]
            y = simtruth['y'][:]
            z = simtruth['z'][:]
            radii = np.sqrt(x**2 + y**2 + z**2)
            
            ax1.hist(radii, bins=50, alpha=0.7, edgecolor='black')
            ax1.set_xlabel('Radius (mm)')
            ax1.set_ylabel('Count')
            ax1.set_title('Vertex Radial Distribution Test')
            ax1.grid(True, alpha=0.3)
            
            # 图2: PE时间分布测试
            pe_time = petruth['time'][:]
            ax2.hist(pe_time, bins=50, alpha=0.7, edgecolor='black')
            ax2.set_xlabel('Time (ns)')
            ax2.set_ylabel('Count')
            ax2.set_title('PE Time Distribution Test')
            ax2.grid(True, alpha=0.3)
            
            plt.tight_layout()
            pdf.savefig(fig, bbox_inches='tight')
            plt.close()
    
    print(f"Test figures saved to {args.output}")

if __name__ == "__main__":
    main()
