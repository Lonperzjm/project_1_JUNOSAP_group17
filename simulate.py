import argparse
import numpy as np
import h5py as h5
from tqdm import tqdm

# 物理常数
LIQUID_SCINT_RADIUS = 17700  # mm, 液闪球半径
PMT_RADIUS = 19500  # mm, PMT到球心距离
WATER_REFRACTIVE_INDEX = 1.33
LS_REFRACTIVE_INDEX = 1.48
LIGHT_SPEED = 2.998e2  # mm/ns, 光速
PHOTONS_PER_VERTEX = 10000  # 每个顶点产生的光子数（按题目要求）
PMT_DIAMETER = 508  # mm, PMT直径
MOMENTUM_MEV = 1.0  # MeV, 顶点动量
PMT_CHANNEL_ID = np.arange(1) # 考虑的PMT的通道ID的序列, 所有PMT：np.arange(17612)

# 双指数函数参数
TAU_D = 10.0  # ns, 衰减时间常数
TAU_R = 5.0   # ns, 上升时间常数

def sample_emission_times(photon_count):
    """
    光子发射时间采样，服从双指数分布：
    P(t) ∝ exp(-t/τ_d) * (1 - exp(-t/τ_r))
    一共产生phothon_count个光子的发射时间，返回一个长度为phothon_count的数组
    使用逆变换采样法从双指数分布中采样光子发射时间
    通过数值计算估计双指数分布的CDF
    """
    rng = np.random.default_rng()
    t_max = 15 * TAU_D
    t_values = np.linspace(0, t_max, 10000)
    pdf_values = np.exp(-t_values/TAU_D) * (1 - np.exp(-t_values/TAU_R))
    pdf_values = pdf_values / np.trapz(pdf_values, t_values)
    cdf_values = np.cumsum(pdf_values) * np.diff(t_values)[0]
    cdf_values = cdf_values / cdf_values[-1]
    u_samples = rng.uniform(0, 1, photon_count)
    return np.interp(u_samples, cdf_values, t_values)

def generate_events(events_count):
    """
    在液闪球内生成数体积密度均匀的顶点
    产生events_count个顶点位置(x,y,z)，返回一个形状为(evnets_count, 3)的数组
    通过在立方体中均匀采样，然后筛选出位于液闪球内的顶点来实现
    sigma是一个参数，用于控制采样池的大小，通常取3
    """
    sigma = 3
    rng = np.random.default_rng()
    accept_prob = np.pi / 6 # 球体积与立方体体积的比值（生成的顶点在球内的概率）
    vertices = np.array([])
    particle_data = np.zeros(events_count, dtype=[
        ("EventID", "<i4"),
        ("x", "<f8"),
        ("y", "<f8"),
        ("z", "<f8"),
        ("p", "<f8")
        ])
    size = 0
    particle_data["p"] = MOMENTUM_MEV
    while size < events_count:
        need_size = events_count - size
        pool_size = int((need_size + sigma * (need_size * (1 - accept_prob)) ** 0.5) /
                        accept_prob) + 1
        x, y, z = rng.uniform(-LIQUID_SCINT_RADIUS, LIQUID_SCINT_RADIUS, (3, pool_size))
        r = np.sqrt(x**2 + y**2 + z**2)
        mask = r <= LIQUID_SCINT_RADIUS
        accept_size = np.sum(mask)
        if size + accept_size > events_count:
            particle_data["EventID"][size:] = np.arange(size, events_count)
            particle_data["x"][size:] = x[mask][:events_count - size]
            particle_data["y"][size:] = y[mask][:events_count - size]
            particle_data["z"][size:] = z[mask][:events_count - size]
            break
        else:
            particle_data["EventID"][size:size + accept_size] = np.arange(size, size + accept_size)
            particle_data["x"][size:size + accept_size] = x[mask]
            particle_data["y"][size:size + accept_size] = y[mask]
            particle_data["z"][size:size + accept_size] = z[mask]
            size += accept_size
    return particle_data

def generate_emission_from_vertices(vertices, photon_gen=PHOTONS_PER_VERTEX):
    """
    从顶点位置生成光子
    输入：顶点位置的列表，长度为顶点数，每个顶点的数据为(EventID:int, x:float, y:float, z:float, p:float)
    输出：光子数据列表，长度为光子数，
    每个光子的数据结构为(EventID:int, Time:float, x:float, y:float, z:float, xd:float, yd:float, zd:float)
    其中x, y, z为光子目前的位置，xd, yd, zd为光子的方向向量。
    """
    emission_data = np.zeros(len(vertices) * photon_gen, dtype=[
        ("EventID", "<i4"),
        ("Time", "<f8"),
        ("x", "<f8"),
        ("y", "<f8"),
        ("z", "<f8"),
        ("xd", "<f8"),
        ("yd", "<f8"),
        ("zd", "<f8")
    ])
    rng = np.random.default_rng()
    emission_data["EventID"] = vertices["EventID"].repeat(photon_gen)
    emission_data["Time"] = sample_emission_times(len(emission_data))
    emission_data["x"] = vertices["x"].repeat(photon_gen)
    emission_data["y"] = vertices["y"].repeat(photon_gen)
    emission_data["z"] = vertices["z"].repeat(photon_gen)
    theta = rng.uniform(0, 2 * np.pi, len(emission_data))
    phi = rng.uniform(0, np.pi, len(emission_data))
    emission_data["xd"] = np.sin(phi) * np.cos(theta)
    emission_data["yd"] = np.sin(phi) * np.sin(theta)
    emission_data["zd"] = np.cos(phi)
    return emission_data

def simulate(photon_data, pmt_positions):
    """
    模拟光子从顶点到PMT的过程
    输入：光子数据，长度为顶点产生的光子总数，每个光子包含(EventID, Time, x, y, z, xd, yd, zd)
    输出：每个到达PMT的光子数据，包含(EventID, PMT_ID, Time)
    """
    results_chunks = []
    for photons in tqdm(np.array_split(photon_data, 100), desc="Simulating photons"):
        # TODO: 实现光子到PMT的模拟过程
        results_chunks.append(np.zeros(len(photons), dtype=[
            ("EventID", "<i4"),
            ("ChannelID", "<i4"),
            ("PETime", "<f8")
        ]))
    results = np.concatenate(results_chunks, axis=0)
    return results

if __name__ == "__main__":
    # 处理命令行
    parser = argparse.ArgumentParser()
    parser.add_argument("-n", dest="n", type=int, help="Number of events")
    parser.add_argument("-g", "--geo", dest="geo", type=str, help="Geometry file")
    parser.add_argument("-o", "--output", dest="opt", type=str, help="Output file")
    args = parser.parse_args()

    # 读取PMT位置数据
    with h5.File(args.geo, "r") as geo:
        pmt_positions = geo["Geometry"][PMT_CHANNEL_ID]

    # 输出
    with h5.File(args.opt, "w") as opt:
        events_data = generate_events(args.n)
        optical_result = []
        photons_data = generate_emission_from_vertices(events_data)
        results = simulate(photons_data, pmt_positions)
        print("Simulation completed. Writing output file...")

        # 创建ParticleTruth数据集
        opt.create_dataset("ParticleTruth", data=events_data)

        # 创建PETruth数据集
        opt.create_dataset("PETruth", data=results)

        print(f"Wrote {len(events_data)} particle events and {len(results)} PE hits")

## 多次反射光学模拟
def is_pmt_hit(origin, direction, pmt_position, radius=PMT_DIAMETER/2):
    rel = origin - pmt_position
    b = 2 * np.dot(direction, rel)
    c = np.dot(rel, rel) - radius ** 2
    return b**2 - 4 * c >= 0

def refract_or_reflect(incident, normal, n1, n2):
    cos_i = -np.dot(incident, normal)
    sin_t2 = (n1 / n2)**2 * (1 - cos_i**2)
    if sin_t2 > 1:
        return None  # 全反射
    cos_t = np.sqrt(1 - sin_t2)
    return (n1 / n2) * incident + (n1 / n2 * cos_i - cos_t) * normal

def trace_ray(vertex, direction, pmt_positions, n_max_reflect=3):
    pos = vertex.copy()
    dir_vec = direction / np.linalg.norm(direction)
    medium = "LS"
    n_current = LS_REFRACTIVE_INDEX
    total_dist = 0

    for _ in range(n_max_reflect):
        if medium == "LS":
            radius = LIQUID_SCINT_RADIUS
            n_next = WATER_REFRACTIVE_INDEX
        else:
            radius = PMT_RADIUS
            n_next = LS_REFRACTIVE_INDEX

        b = 2 * np.dot(pos, dir_vec)
        c = np.dot(pos, pos) - radius ** 2
        delta = b**2 - 4 * c
        if delta < 0:
            return None, None
        t = (-b + np.sqrt(delta)) / 2
        if t <= 1e-6:
            return None, None

        next_pos = pos + t * dir_vec
        total_dist += t

        for idx, pmt in enumerate(pmt_positions):
            if is_pmt_hit(pos, dir_vec, pmt) and np.linalg.norm(pmt - pos) < t:
                return idx, total_dist + np.linalg.norm(pmt - pos)

        normal = next_pos / np.linalg.norm(next_pos)
        refracted = refract_or_reflect(dir_vec, normal, n_current, n_next)
        if refracted is not None:
            dir_vec = refracted / np.linalg.norm(refracted)
            pos = next_pos
            medium = "WATER" if medium == "LS" else "LS"
            n_current = n_next
        else:
            dir_vec = dir_vec + 2 * np.dot(-dir_vec, normal) * normal
            dir_vec /= np.linalg.norm(dir_vec)
            pos = next_pos

    return None, None
