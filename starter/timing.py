"""CP5 · Thời gian (slide 41–50, 52).

Mỗi điểm LiDAR được đo lúc t_point = scan_stamp − tau + t_rel. Driver gắn scan_stamp lúc nhận dữ liệu,
nên scan_stamp trễ hơn thời điểm bắt đầu thật của vòng quét một khoảng tau; tau là đại lượng cần tìm.
Camera đo lúc t_meas (giữa lúc phơi sáng).
odom: dict các mảng t, x, y, yaw (100 Hz) là pose của {B} trong {W}.
"""
from __future__ import annotations

import numpy as np

from lib.metrics import line_rms
from lib.poles import scan_centers

from . import camera, frames


class ExtrapolationError(ValueError):
    """Thời điểm truy vấn nằm ngoài khoảng có dữ liệu pose (không ngoại suy, giống tf2)."""


def interp_pose(t_query, odom: dict):
    """Pose (x, y, yaw) của robot tại t_query (vô hướng hoặc mảng), nội suy tuyến tính theo timestamp.

    Phải unwrap yaw (np.unwrap) trước khi nội suy, để góc không bị nhảy 2π khi đi qua ±π.
    Ném ExtrapolationError nếu có t_query ngoài [odom["t"][0], odom["t"][-1]].
    Trả ba mảng cùng hình dạng với t_query.
    Ví dụ (slide 45): x = 1,00 tại 2,20 s; 1,30 tại 2,40 s → x(2,30) = 1,15.
    """
    t_query = np.asarray(t_query, dtype=float)
    t_odom = np.asarray(odom["t"], dtype=float)
    if t_query.size and (
        np.any(t_query < t_odom[0]) or np.any(t_query > t_odom[-1])
    ):
        raise ExtrapolationError("t_query lies outside the odometry time range")

    yaw = np.unwrap(np.asarray(odom["yaw"], dtype=float))
    x = np.interp(t_query, t_odom, np.asarray(odom["x"], dtype=float))
    y = np.interp(t_query, t_odom, np.asarray(odom["y"], dtype=float))
    yaw_interp = np.interp(t_query, t_odom, yaw)
    return x, y, yaw_interp


def project_center_at_camera_time(c_L, t_point, t_cam, calib: dict, odom: dict) -> np.ndarray:
    """Chuỗi slide 49 cho N tâm cọc: {L} lúc t_point → {B} → {W} (pose lúc t_point) → {B} (pose lúc t_cam)
    → {C} → pixel. Trả uv (N, 2).

    c_L (N, 3); t_point, t_cam (N,). Dùng interp_pose, frames.transform, frames.inv_T, camera.project.
    Pose của {B} trong {W} ở thời điểm t là: p_W = rot_z(yaw)·p_B + (x, y, 0); chiều ngược lại
    p_B = rot_z(yaw)ᵀ·(p_W − (x, y, 0)). Có thể dùng lib_rot_z_batch(yaw) để có (N, 3, 3).
    """
    c_L = np.asarray(c_L, dtype=float)
    if c_L.ndim == 1:
        c_L = c_L.reshape(1, 3)
    t_point = np.asarray(t_point, dtype=float).reshape(-1)
    t_cam = np.asarray(t_cam, dtype=float).reshape(-1)
    if c_L.shape[0] != t_point.size or t_point.size != t_cam.size:
        raise ValueError("c_L, t_point and t_cam must have matching lengths")

    c_B = frames.transform(calib["T_B_L"], c_L)

    px, py, pyaw = interp_pose(t_point, odom)
    R_point = lib_rot_z_batch(pyaw)
    p_W = np.einsum("nij,nj->ni", R_point, c_B)
    p_W[:, 0] += px
    p_W[:, 1] += py

    cx, cy, cyaw = interp_pose(t_cam, odom)
    R_cam = lib_rot_z_batch(cyaw)
    delta = p_W.copy()
    delta[:, 0] -= cx
    delta[:, 1] -= cy
    p_B_cam = np.einsum("nji,nj->ni", R_cam, delta)

    p_C = frames.transform(frames.inv_T(calib["T_B_C"]), p_B_cam)
    uv, _ = camera.project(calib["K"], p_C)
    return uv


def estimate_tau(log, calib: dict, grid_ms=None, segments=("S1", "S2", "S3")) -> tuple[float, dict]:
    """Ước lượng tau (s).

    Với mỗi tau trên grid_ms (mặc định −50…250 ms, bước 2 ms): gọi tau_cost cho từng đoạn, rồi cộng tổng bình
    phương sai số của mọi đoạn, tức sum(rms² · n). Chọn tau cho tổng này nhỏ nhất. Sau đó quét mịn ±3 ms quanh
    giá trị đó, bước 0,25 ms.

    Trả (tau_s, curves) với curves = {"grid_ms": [...], "<đoạn>": [rms...], "total": [rms...]}
    (đường cost trên lưới thô, rms tính bằng px).
    """
    if grid_ms is None:
        grid_ms = np.arange(-50.0, 251.0, 2.0)
    grid_ms = np.asarray(grid_ms, dtype=float).reshape(-1)

    curves = {segment: [] for segment in segments}
    totals = []

    def total_cost(tau_s):
        weighted = 0.0
        count = 0
        for segment in segments:
            rms, n = tau_cost(log, calib, tau_s, segment)
            if np.isfinite(rms) and n > 0:
                weighted += rms ** 2 * n
                count += n
        return weighted, count

    for tau_ms in grid_ms:
        tau_s = float(tau_ms) / 1000.0
        for segment in segments:
            rms, _ = tau_cost(log, calib, tau_s, segment)
            curves[segment].append(float(rms))
        weighted, count = total_cost(tau_s)
        totals.append(float(np.sqrt(weighted / count)) if count else float("inf"))

    coarse_index = int(np.nanargmin(totals))
    tau_coarse_ms = float(grid_ms[coarse_index])

    fine_ms = np.arange(tau_coarse_ms - 3.0, tau_coarse_ms + 3.0001, 0.25)
    fine_tau = []
    fine_rms = []
    for tau_ms in fine_ms:
        weighted, count = total_cost(float(tau_ms) / 1000.0)
        fine_tau.append(float(tau_ms))
        fine_rms.append(float(np.sqrt(weighted / count)) if count else float("inf"))
    fine_index = int(np.nanargmin(fine_rms))
    tau_s = fine_tau[fine_index] / 1000.0

    curves["grid_ms"] = grid_ms.tolist()
    curves["total"] = totals
    for segment in segments:
        curves[segment] = curves[segment]
    return float(tau_s), curves


def world_shift(log, calib: dict, tau: float) -> dict:
    """Đưa tâm cọc sang {W} bằng pose tại t_point = scan_stamp − tau + t_rel, trung bình theo cọc trong mỗi đoạn
    S0, S1, S2; độ dời dọc x của S1 và S2 so với S0 (trung bình trên các cọc có ở cả hai đoạn).

    Cọc đứng yên nên nếu tau đúng thì độ dời ≈ 0. Với tau sai một lượng Δ, độ dời ≈ v·Δ (slide 44).
    Trả {"dx_S1_m", "dx_S2_m", "v_S1", "v_S2" (tốc độ trung bình từ odom = quãng đường đầu–cuối / thời gian), "ratio" = dx_S1/dx_S2,
         "tau_S1_ms" = (tau + dx_S1/v_S1)·1000, "tau_S2_ms" tương tự}.
    """
    centers = scan_centers(log.lidar, float(calib["pole_radius"]))
    t_point = log.lidar["scan_stamp"][centers["scan_id"].astype(int)] + centers["t_rel"]
    c_B = frames.transform(calib["T_B_L"], centers["c_L"])

    x, y, yaw = interp_pose(t_point - float(tau), odom=log.odom)
    R = lib_rot_z_batch(yaw)
    c_W = np.einsum("nij,nj->ni", R, c_B)
    c_W[:, 0] += x
    c_W[:, 1] += y

    def centers_by_segment(segment):
        t0, t1 = log.segment(segment)
        mask = (t_point - float(tau) >= t0) & (t_point - float(tau) <= t1)
        grouped = {}
        ids = centers["pole_id"][mask].astype(int)
        for pole_id in np.unique(ids):
            grouped[int(pole_id)] = np.mean(c_W[mask][ids == pole_id], axis=0)
        return grouped

    s0 = centers_by_segment("S0")
    s1 = centers_by_segment("S1")
    s2 = centers_by_segment("S2")

    def segment_dx(current):
        common = sorted(set(s0) & set(current))
        if not common:
            return float("nan")
        dx = np.mean([
            current[pole_id][0] - s0[pole_id][0]
            for pole_id in common
        ])
        return float(dx)

    dx_s1 = segment_dx(s1)
    dx_s2 = segment_dx(s2)

    def average_velocity(segment):
        t0, t1 = log.segment(segment)
        x0, _, _ = interp_pose(np.array([t0]), log.odom)
        x1, _, _ = interp_pose(np.array([t1]), log.odom)
        duration = t1 - t0
        return float((x1[0] - x0[0]) / duration) if duration != 0 else 0.0

    v_s1 = average_velocity("S1")
    v_s2 = average_velocity("S2")
    tau_s1 = float(tau + dx_s1 / v_s1) * 1000.0 if v_s1 != 0 and np.isfinite(dx_s1) else float("nan")
    tau_s2 = float(tau + dx_s2 / v_s2) * 1000.0 if v_s2 != 0 and np.isfinite(dx_s2) else float("nan")
    ratio = dx_s1 / dx_s2 if dx_s2 != 0 and np.isfinite(dx_s1) and np.isfinite(dx_s2) else float("nan")

    return {
        "dx_S1_m": dx_s1,
        "dx_S2_m": dx_s2,
        "v_S1": v_s1,
        "v_S2": v_s2,
        "ratio": float(ratio),
        "tau_S1_ms": tau_s1,
        "tau_S2_ms": tau_s2,
    }


def deskew_scan(points_L, t_rel, t0: float, calib: dict, odom: dict) -> np.ndarray:
    """Đưa mọi điểm của một vòng quét về hệ {B} tại thời điểm t0 (đầu vòng quét thật) (slide 46).

    Điểm i đo lúc t0 + t_rel[i]: {L} → {B} (calib["T_B_L"]) → {W} (pose lúc t0 + t_rel[i]) → {B} (pose lúc t0).
    Trả (N, 3).
    """
    points_L = np.asarray(points_L, dtype=float)
    if points_L.ndim == 1:
        points_L = points_L.reshape(1, 3)
    t_rel = np.asarray(t_rel, dtype=float).reshape(-1)
    if points_L.shape[0] != t_rel.size:
        raise ValueError("points_L and t_rel must have matching lengths")

    t_point = float(t0) + t_rel
    p_B = frames.transform(calib["T_B_L"], points_L)

    x, y, yaw = interp_pose(t_point, odom)
    R = lib_rot_z_batch(yaw)
    p_W = np.einsum("nij,nj->ni", R, p_B)
    p_W[:, 0] += x
    p_W[:, 1] += y

    cx, cy, cyaw = interp_pose(np.full(t_rel.size, float(t0)), odom)
    R0 = lib_rot_z_batch(cyaw)
    delta = p_W.copy()
    delta[:, 0] -= cx
    delta[:, 1] -= cy
    return np.einsum("nji,nj->ni", R0, delta)


# ---------------------------------------------------------------- cho sẵn
def camera_time(cam: dict) -> np.ndarray:
    """Timestamp dùng để ghép số đo camera: thời điểm đo (giữa phơi sáng), không phải lúc nhận (slide 43). (cho sẵn)"""
    return cam["t_meas"]


def lib_rot_z_batch(yaw) -> np.ndarray:
    """(N, 3, 3) ma trận xoay quanh z cho từng góc. (cho sẵn)"""
    yaw = np.atleast_1d(np.asarray(yaw, float))
    c, s = np.cos(yaw), np.sin(yaw)
    R = np.zeros((yaw.size, 3, 3))
    R[:, 0, 0], R[:, 0, 1], R[:, 1, 0], R[:, 1, 1], R[:, 2, 2] = c, -s, s, c, 1.0
    return R


def pair_frames(log, calib: dict, segment: str) -> dict:
    """Ghép mỗi phát hiện camera trong đoạn với tâm cùng cọc ở vòng quét có (scan_stamp + t_rel) gần t_cam nhất.

    Trả dict: c_L (N, 3), t_point_raw = scan_stamp + t_rel (N,), t_cam (N,), uv_cam (N, 2). Cache trong log.cache.
    """
    key = ("pairs", segment, calib["pole_radius"], id(camera_time))
    if key in log.cache:
        return log.cache[key]
    t0, t1 = log.segment(segment)
    cen = scan_centers(log.lidar, calib["pole_radius"])
    t_raw = log.lidar["scan_stamp"][cen["scan_id"]] + cen["t_rel"]
    cam = log.camera
    tc = camera_time(cam)
    m = (tc >= t0) & (tc <= t1)
    rows = {"c_L": [], "t_point_raw": [], "t_cam": [], "uv_cam": []}
    for k in np.flatnonzero(m):
        idx = np.flatnonzero(cen["pole_id"] == cam["pole_id"][k])
        if idx.size == 0:
            continue
        j = idx[np.argmin(np.abs(t_raw[idx] - tc[k]))]
        if abs(t_raw[j] - tc[k]) > 0.1:
            continue
        rows["c_L"].append(cen["c_L"][j])
        rows["t_point_raw"].append(t_raw[j])
        rows["t_cam"].append(tc[k])
        rows["uv_cam"].append([cam["u"][k], cam["v"][k]])
    out = {k: np.asarray(v, float) for k, v in rows.items()}
    log.cache[key] = out
    return out


def tau_cost(log, calib: dict, tau: float, segment: str) -> tuple[float, int]:
    """RMS pixel (px) giữa LiDAR (đưa về mốc ảnh bằng pose nội suy) và camera trên một đoạn, với tau cho trước.
    Trả (rms, số cặp)."""
    p = pair_frames(log, calib, segment)
    if len(p["t_cam"]) == 0:
        return float("nan"), 0
    uv = project_center_at_camera_time(p["c_L"], p["t_point_raw"] - tau, p["t_cam"], calib, log.odom)
    d = np.sum((uv - p["uv_cam"]) ** 2, axis=1)
    d = d[np.isfinite(d)]
    return float(np.sqrt(np.mean(d))), int(d.size)


def deskew_report(log, calib: dict, tau: float, segment: str = "S3") -> dict:
    """Độ thẳng của tường (RMS khoảng cách tới đường thẳng fit, m) trước và sau deskew, trung vị trên các vòng quét."""
    t0, t1 = log.segment(segment)
    L = log.lidar
    before, after = [], []
    for s in np.flatnonzero((L["scan_stamp"] - tau >= t0) & (L["scan_stamp"] - tau + 0.1 <= t1)):
        m = (L["scan_id"] == s) & (L["label"] == 0)
        if m.sum() < 20:
            continue
        P = L["points"][m]
        naive = frames.transform(calib["T_B_L"], P[:, :3])
        fixed = deskew_scan(P[:, :3], P[:, 3], L["scan_stamp"][s] - tau, calib, log.odom)
        before.append(line_rms(naive[:, :2]))
        after.append(line_rms(fixed[:, :2]))
    return {"segment": segment, "n_scans": len(before),
            "wall_rms_before_m": float(np.median(before)) if before else float("nan"),
            "wall_rms_after_m": float(np.median(after)) if after else float("nan")}
