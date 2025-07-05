# 项目文件结构

本项目使用以下文件结构组织代码和数据：

## 📁 根目录文件 (Makefile需要)

```
├── Makefile              # 构建脚本
├── README.md             # 项目说明
├── HONOR-CODE.md         # 学术诚信声明
├── PROJECT_STRUCTURE.md  # 项目结构文档
├── .gitignore           # Git忽略文件配置
├── simulate.py          # 主要模拟程序 (Makefile需要)
├── draw.py              # 绘图程序 (Makefile需要)
├── test.py              # 测试绘图程序 (Makefile需要)
├── geo.h5               # 几何文件 (Makefile需要)
├── data.h5              # 生成的模拟数据 (make生成)
├── figures.pdf          # 生成的图像文件 (make生成)
└── test.pdf             # 生成的测试图像 (make test生成)
```

## 📁 组织文件夹

### `src/` - 源代码
- `simulate.py` (副本)
- `simulate_fast.py` - 高性能版本
- `draw.py` (副本)
- `create_fast_version.py` - 快速版本创建脚本

### `data/` - 数据文件
- `geo.h5` (副本)
- `data*.h5` - 各种模拟数据文件
- `test*.h5` - 测试数据文件

### `results/` - 结果文件
- `figures*.pdf` - 生成的图像文件
- `*.png` - 分析结果图像

### `analysis/` - 分析脚本
- `analyze_*.py` - 各种分析脚本
- `check_*.py` - 检查和验证脚本
- `juno_comparison.py` - JUNO对比分析

### `debug/` - 调试脚本
- `debug_*.py` - 各种调试和测试脚本

### `docs/` - 文档
- `FINAL_CORRECTION_REPORT.md` - 完整修正报告
- `project_summary.md` - 项目总结
- `report.md` - 实验报告

### `images/` - 图像资源
- 项目相关的图像文件

## 🚀 使用方法

### 基本命令

```bash
# 生成完整模拟结果
make all

# 或者等价的
make figures.pdf

# 运行测试并生成test.pdf
make test

# 清理生成的文件
make clean
```

### 自定义参数
```bash
# 使用不同PMT数量
python simulate.py -n 4000 -g geo.h5 -o data.h5 --n-pmts 5000

# 生成图像
python draw.py data.h5 -g geo.h5 -o figures.pdf
```

## 📝 重要说明

1. **Makefile兼容性**: 为了保持Makefile正常工作，核心文件(`simulate.py`, `draw.py`, `geo.h5`)保留在根目录
2. **文件组织**: 其他文件按功能分类存放在相应文件夹中
3. **Git管理**: `.gitignore`配置了合理的忽略规则，避免提交大文件和临时文件
4. **数据备份**: 重要文件在多个位置有副本，确保不丢失
