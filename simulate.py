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
    这里使用接受-拒绝采样方法，sigma是一个参数，用于控制采样池的大小，通常取3
    这个方法在photon_count大于e7的时候效率不如逆变换采样法，详情查看how_to_calc.ipynb
    """
    sigma = 3
    rng = np.random.default_rng()
    accept_prob = TAU_D / (TAU_D + TAU_R)  # 接受概率，计算过程在下一个代码框
    t_values = np.array([])
    while len(t_values) < photon_count:
        need_size = photon_count - len(t_values)
        pool_size = int((need_size + sigma * (need_size * (1 - accept_prob))**0.5) /
                        accept_prob) + 1
        # 从指数分布中采样
        t_samples = rng.exponential(TAU_D, pool_size)
        # 接受-拒绝采样
        u_samples = rng.uniform(0, 1, pool_size)
        accept_prob_arr = np.exp(-t_samples / TAU_R)
        accepted_samples = t_samples[u_samples < accept_prob_arr]
        if len(t_values) == 0:
            t_values = accepted_samples
        else:
            t_values = np.concatenate((t_values, accepted_samples))
    if len(t_values) > photon_count:
        t_values = t_values[:photon_count]
    return t_values

def generate_vertices(events_count):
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
    while len(vertices) < events_count:
        need_size = events_count - len(vertices)
        pool_size = int((need_size + sigma * (need_size * (1 - accept_prob)) ** 0.5) / accept_prob) + 1
        x, y, z = rng.uniform(-LIQUID_SCINT_RADIUS, LIQUID_SCINT_RADIUS, (3,pool_size))
        r = np.sqrt(x**2 + y**2 + z**2)
        mask = r <= LIQUID_SCINT_RADIUS
        acep_coord = np.column_stack((x[mask], y[mask], z[mask]))
        if len(vertices) == 0:
            vertices = acep_coord
        else:
            vertices = np.vstack((vertices, acep_coord))
    if len(vertices) > events_count:
        vertices = vertices[:events_count]
    return np.array(vertices)

def frame_transform(vertex_d_pos, pmt_pos):
    """
    将顶点的坐标从笛卡尔坐标系转化为以pmt为极轴的球坐标，方便光学计算
    输入：顶点位置(x, y, z)的列表，形状为(N, 3); pmt位置(theta, phi)或其列表，形状为(M, 2)
    输出：顶点位置(r, theta)的列表，形状为(M, N, 2)
    """
    # 实现笛卡尔坐标到球坐标的转换
    r_arr = np.linalg.norm(vertex_d_pos, axis=1)
    pmt_pos_triangle = np.concatenate((np.sin(pmt_pos), np.cos(pmt_pos)), axis=1)
    pmt_pos_mat = PMT_RADIUS * np.array([pmt_pos_triangle[:,0] * pmt_pos_triangle[:,3],
                                         pmt_pos_triangle[:,0] * pmt_pos_triangle[:,1],
                                         pmt_pos_triangle[:,2]]).T
    rela_pos_mat = vertex_d_pos[None,:,:] - pmt_pos_mat[:,None,:]
    d_arr = np.linalg.norm(rela_pos_mat, axis=2)
    cos_theta_arr = np.clip((r_arr[None,:]**2 + PMT_RADIUS**2 - d_arr**2)/
                            (2 * r_arr[None,:] * PMT_RADIUS), -1, 1)
    theta_arr = np.arccos(cos_theta_arr)
    return np.stack((d_arr, theta_arr),axis=2)


def probe(vertex_pos, photon_gen=PHOTONS_PER_VERTEX, pmt_radius=PMT_RADIUS):
    """
    计算从顶点到PMT的光学过程，
    需要考虑顶点与PMT的几何关系、液闪和水的折射等
    输入：顶点位置(r, theta)的列表，形状为(..., 2)
    输出：光子从顶点位置到PMT的时长(ns)，以及顶点产生的光子到达PMT的期望数(个)，形状为(..., 2)
    """
    # 以下是一段用平方反比简单估计光子到达PMT的期望数的代码
    d_arr = np.sqrt(vertex_pos[..., 0]**2 + pmt_radius**2-
                    2 * vertex_pos[..., 0] * pmt_radius * np.cos(vertex_pos[..., 1]))
    t_arr = d_arr / (LIGHT_SPEED * LS_REFRACTIVE_INDEX)
    photon_exp = photon_gen * (PMT_DIAMETER / 4 / d_arr)**2
    # TODO: 实现对PMT光学过程的计算，记得删除上面的估算代码
    return np.stack((t_arr, photon_exp), axis=2)

if __name__ == "__main__":
    # 处理命令行
    parser = argparse.ArgumentParser()
    parser.add_argument("-n", dest="n", type=int, help="Number of events")
    parser.add_argument("-g", "--geo", dest="geo", type=str, help="Geometry file")
    parser.add_argument("-o", "--output", dest="opt", type=str, help="Output file")
    args = parser.parse_args()

    with h5.File(args.geo, "r") as geo:
        geometry = geo["Geometry"][PMT_CHANNEL_ID]
        pmt_position = np.radians([geometry["theta"], geometry["phi"]]).T

    # 输出
    with h5.File(args.opt, "w") as opt:
        vertex_d_positions = generate_vertices(args.n)
        events_indices = np.arange(args.n)

        vertex_s_positions = frame_transform(vertex_d_positions, pmt_position)
        optical_results = probe(vertex_s_positions)
        geo_time, photon_expected = optical_results[..., 0], optical_results[..., 1]
        photon_received = np.random.poisson(photon_expected)
        photon_gen_times = sample_emission_times(photon_received.sum())
        pe_indices = np.array(np.meshgrid(events_indices, PMT_CHANNEL_ID,
                                          indexing='xy')).transpose(1, 2, 0)
        pe_indices = pe_indices.reshape(-1, 2).repeat(photon_received.reshape(-1), axis=0)
        pe_time_arr = geo_time.repeat(photon_received.reshape(-1)) + photon_gen_times
        print("Simulation completed. Writing output file...")

        # 创建ParticleTruth数据集
        particle_data = np.zeros(args.n, dtype=[
            ("EventID", "<i4"),
            ("x", "<f8"),
            ("y", "<f8"),
            ("z", "<f8"),
            ("p", "<f8")
        ])
        particle_data["EventID"] = events_indices
        particle_data["x"], particle_data["y"], particle_data["z"] = vertex_d_positions.T
        particle_data["p"] = MOMENTUM_MEV
        opt.create_dataset("ParticleTruth", data=particle_data)

        # 创建PETruth数据集
        pe_data = np.zeros(len(pe_time_arr), dtype=[
            ("EventID", "<i4"),
            ("ChannelID", "<i4"),
            ("PETime", "<f8")
        ])
        pe_data["EventID"], pe_data["ChannelID"] = pe_indices.T
        pe_data["PETime"] = pe_time_arr
        opt.create_dataset("PETruth", data=pe_data)

        print(f"Wrote {len(particle_data)} particle events and {len(pe_data)} PE hits")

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
