import argparse
import numpy as np
import h5py as h5
from tqdm import tqdm

# 处理命令行
parser = argparse.ArgumentParser()
parser.add_argument("-n", dest="n", type=int, help="Number of events")
parser.add_argument("-g", "--geo", dest="geo", type=str, help="Geometry file")
parser.add_argument("-o", "--output", dest="opt", type=str, help="Output file")
parser.add_argument("--n-pmts", dest="n_pmts", type=int, default=17612, 
                   help="Number of PMTs to use (default: 17612 for full coverage, can reduce for speed)")
args = parser.parse_args()

# 物理常数
LIQUID_SCINT_RADIUS = 17700  # mm, 液闪球半径
PMT_RADIUS = 19500  # mm, PMT到球心距离
WATER_REFRACTIVE_INDEX = 1.33
LS_REFRACTIVE_INDEX = 1.48
LIGHT_SPEED = 2.998e8  # m/s
PHOTONS_PER_VERTEX = 10000  # 每个顶点产生的光子数（按题目要求）
PMT_DIAMETER = 508  # mm, PMT直径
MOMENTUM_MEV = 1.0  # MeV, 顶点动量

# 双指数函数参数
TAU_D = 10.0  # ns, 衰减时间常数
TAU_R = 5.0   # ns, 上升时间常数

def sample_emission_time():
    """采样双指数分布的发射时间
    P(t) ∝ exp(-t/τ_d) * (1 - exp(-t/τ_r))
    归一化使得在[0,∞)积分为PHOTONS_PER_VERTEX对应的时间尺度
    """
    while True:
        # 先从衰减指数分布采样
        t = np.random.exponential(TAU_D)
        # 计算上升部分的接受概率
        accept_prob = 1 - np.exp(-t / TAU_R)
        if np.random.uniform(0, 1) < accept_prob:
            return t

def generate_uniform_vertex():
    """在液闪球内生成数体积密度均匀的顶点"""
    # 正确的球体内均匀采样方法
    # r的分布应该按r^2分布，即u^(1/3)
    u = np.random.uniform(0, 1)
    r = LIQUID_SCINT_RADIUS * np.power(u, 1/3)
    
    # theta的cos值应该均匀分布
    cos_theta = np.random.uniform(-1, 1)
    theta = np.arccos(cos_theta)
    
    # phi均匀分布
    phi = np.random.uniform(0, 2*np.pi)
    
    # 转换为笛卡尔坐标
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

def check_optical_transmission(vertex_pos, pmt_pos):
    """严格几何光学透射检查：精确计算全反射条件
    返回透射概率 (0: 全反射阻挡, 1: 完全透射)
    严格的全反射判断，无渐变过渡
    """
    vertex_distance = np.linalg.norm(vertex_pos)
    
    # 如果顶点在液闪球外，返回0
    if vertex_distance >= LIQUID_SCINT_RADIUS:
        return 0.0
    
    # 计算从顶点到PMT的光线方向
    light_direction = pmt_pos - vertex_pos
    light_distance = np.linalg.norm(light_direction)
    light_unit = light_direction / light_distance
    
    # 找到光线与液闪球面的交点（出射点）
    # 射线方程: vertex_pos + t * light_unit
    # 球面方程: |point|^2 = LIQUID_SCINT_RADIUS^2
    a = 1.0  # |light_unit|^2 = 1
    b = 2 * np.dot(vertex_pos, light_unit)
    c = vertex_distance**2 - LIQUID_SCINT_RADIUS**2
    
    discriminant = b**2 - 4*a*c
    if discriminant < 0:
        return 0.0  # 无交点
    
    # 取正向的解（出射点）
    t = (-b + np.sqrt(discriminant)) / (2*a)
    if t <= 0:
        return 0.0  # 交点在顶点后方
    
    exit_point = vertex_pos + t * light_unit
    
    # 计算出射点的法向量（径向向外）
    exit_normal = exit_point / LIQUID_SCINT_RADIUS
    
    # 计算入射角的余弦值（光线与法向量的夹角）
    cos_incident = np.dot(light_unit, exit_normal)
    
    # 计算临界角
    n1, n2 = LS_REFRACTIVE_INDEX, WATER_REFRACTIVE_INDEX
    sin_critical = n2 / n1  # sin(θc) = n2/n1 = 1.33/1.48 ≈ 0.899
    cos_critical = np.sqrt(1 - sin_critical**2)  # cos(θc) ≈ 0.437
    
    # 严格几何光学判断：完全二元化
    if cos_incident < cos_critical:
        return 0.0  # 全反射，光线完全无法透射
    else:
        return 1.0  # 完全透射，无损失

def simplified_pe_simulation(vertex_pos, pmt_positions, channel_ids):
    """简化的PE模拟，加入光学过程"""
    pe_data = []
    
    # 对于每个PMT计算PE响应
    for i, (pmt_pos, channel_id) in enumerate(zip(pmt_positions, channel_ids)):
        # 计算光线方向（从顶点到PMT）
        light_direction = pmt_pos - vertex_pos
        distance = np.linalg.norm(light_direction)
        light_unit = light_direction / distance
        
        # PMT方向性检查：只有朝向探测器中心的半球面可以接收光
        # 对于球内的顶点，所有光线都是"从内向外"射向PMT的
        # 因此球内顶点发出的光线都能被PMT正面接收
        # 简化处理：由于所有顶点都在液闪球内，跳过方向性检查
        
        # 检查光学透射（严格几何光学全反射模型）
        transmission_prob = check_optical_transmission(vertex_pos, pmt_pos)
        if transmission_prob < 1e-6:
            continue  # 被全反射阻挡，跳过此PMT
        
        # 正确的检测概率计算：基于物理原理
        # 1. PMT的有效接收面积（只有朝向中心的半球面）
        pmt_effective_area = np.pi * (PMT_DIAMETER/2)**2  # mm^2
        
        # 2. 在distance处的球面面积
        sphere_area_at_distance = 4 * np.pi * distance**2  # mm^2
        
        # 3. PMT对该顶点的立体角覆盖度
        solid_angle_coverage = pmt_effective_area / sphere_area_at_distance
        
        # 4. 每个顶点发出的光子会有这个比例到达该PMT
        # 考虑光学透射概率
        detection_prob = solid_angle_coverage * transmission_prob
        
        # 物理合理性检查：近距离PMT的检测概率可以接近1
        # 移除之前的0.5上限限制，因为题目假设光电效应概率为100%
        
        # 根据泊松分布生成PE数量
        if detection_prob > 1e-8:  # 降低阈值以避免数值误差
            expected_pe = detection_prob * PHOTONS_PER_VERTEX
            n_pe = np.random.poisson(expected_pe)
            
            if n_pe > 0:  # 只有当确实有PE时才处理
                for _ in range(n_pe):
                    # 生成发射时间（双指数分布）
                    emission_time = sample_emission_time()
                    
                    # 计算光传播时间
                    # 大部分光路在液闪中，使用液闪折射率
                    distance_m = distance / 1000  # 转换为米
                    light_speed_in_ls = LIGHT_SPEED / LS_REFRACTIVE_INDEX  # 液闪中的光速
                    travel_time = distance_m / light_speed_in_ls * 1e9  # ns
                    
                    # 总击中时间 = 发射时间 + 传播时间
                    hit_time = emission_time + travel_time
                    
                    pe_data.append((channel_id, hit_time))
    
    return pe_data

# 读入几何文件
pmt_positions = []
channel_ids = []

with h5.File(args.geo, "r") as geo:
    geometry = geo["Geometry"]
    print(f"Loading {len(geometry)} PMTs...")
    
    # 可配置PMT数量：为了性能，可以选择加载更多PMT
    # 基础要求：至少1个PMT
    # 加分项：17612个PMT
    n_pmts = min(args.n_pmts, len(geometry))  # 使用命令行参数
    print(f"Using {n_pmts} PMTs for simulation")
    
    for i in range(n_pmts):
        pmt_data = geometry[i]
        channel_id = pmt_data[0]
        theta = pmt_data[1]
        phi = pmt_data[2]
        
        pmt_pos = pmt_position_from_angles(theta, phi)
        pmt_positions.append(pmt_pos)
        channel_ids.append(channel_id)

pmt_positions = np.array(pmt_positions)
channel_ids = np.array(channel_ids)
print(f"Loaded {len(pmt_positions)} PMT positions")

# 初始化数据存储
particle_data = []
pe_data = []

# 输出
with h5.File(args.opt, "w") as opt:
    print(f"Starting simulation of {args.n} events...")
    
    # 循环模拟
    for event_id in tqdm(range(args.n)):
        # 生成顶点位置
        vertex_pos = generate_uniform_vertex()
        
        # 存储粒子真实信息
        particle_data.append((event_id, vertex_pos[0], vertex_pos[1], vertex_pos[2], MOMENTUM_MEV))
        
        # 简化的PE模拟
        event_pe_data = simplified_pe_simulation(vertex_pos, pmt_positions, channel_ids)
        
        # 添加事件ID并存储PE数据
        for channel_id, hit_time in event_pe_data:
            pe_data.append((event_id, channel_id, hit_time))
    
    print("Simulation completed. Writing output file...")
    
    # 创建ParticleTruth数据集
    particle_array = np.array(particle_data, dtype=[
        ("EventID", "<i4"),
        ("x", "<f8"),
        ("y", "<f8"),
        ("z", "<f8"),
        ("p", "<f8")
    ])
    opt.create_dataset("ParticleTruth", data=particle_array)
    
    # 创建PETruth数据集
    if pe_data:
        pe_array = np.array(pe_data, dtype=[
            ("EventID", "<i4"),
            ("ChannelID", "<i4"),
            ("PETime", "<f8")
        ])
        opt.create_dataset("PETruth", data=pe_array)
    else:
        # 创建空数据集
        empty_pe = np.array([], dtype=[
            ("EventID", "<i4"),
            ("ChannelID", "<i4"),
            ("PETime", "<f8")
        ])
        opt.create_dataset("PETruth", data=empty_pe)
    
    print(f"Wrote {len(particle_data)} particle events and {len(pe_data)} PE hits")
