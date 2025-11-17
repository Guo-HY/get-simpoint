#!/usr/bin/env python3
import os
import argparse
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed

parser = argparse.ArgumentParser(description="Convert simpoint checkpoint to pc_trace")
parser.add_argument("--json", required=True, help="simpoint checkpoint json path")
parser.add_argument("--la-emu", required=True, help="la_emu dir")
parser.add_argument(
    "-j", "--jobs",
    type=int,
    default=os.cpu_count(),
    help="number of parallel simpoints (default: cpu count)"
)
parser.add_argument("target", help="target dir")


def run_simpoint(workload_name, workload_dir, simpoint,
                 sm_interval, warmup_num, la_emu, lib_pc_trace):
    """跑单个 simpoint 的 pc_trace 任务"""
    interval = simpoint["interval"]

    first = str((int(interval) - 1) * int(sm_interval))
    second = str(int(interval) * int(sm_interval))

    first_dir = os.path.join(workload_dir, first, "0")
    second_dir = os.path.join(workload_dir, second, "0")
    os.makedirs(first_dir, exist_ok=True)
    os.makedirs(second_dir, exist_ok=True)

    first_trace = os.path.join(first_dir, "pc_trace.gz")
    second_trace = os.path.join(second_dir, "pc_trace.gz")

    cmd = [
        la_emu,
        "-m", "16",
        "-z",
        "-k", simpoint["path"],
        "-x", str(int(sm_interval) * (int(warmup_num) + 1)),
        "-p", f"{lib_pc_trace},name={first_trace},warmup_num={str(int(warmup_num) * int(sm_interval))},name2={second_trace}",
    ]

    sp_id = str(simpoint.get("id", interval))  # 没有 id 就用 interval 兜底
    print(f"[workload {workload_name}, simpoint {sp_id}] try run: {cmd}")

    stdout_path = os.path.join(workload_dir, f"{workload_name}_{sp_id}.stdout")
    stderr_path = os.path.join(workload_dir, f"{workload_name}_{sp_id}.stderr")

    with open(stdout_path, "a") as fout, open(stderr_path, "a") as ferr:
        subprocess.run(cmd, stdout=fout, stderr=ferr, text=True, check=False)


def main():
    args = parser.parse_args()

    with open(args.json, "r") as f:
        json_info = json.load(f)

    sm_interval = json_info["sm_interval"]
    warmup_num = json_info["warmup_num"]
    assert int(warmup_num) == 1

    la_emu = os.path.join(args.la_emu, "build/la_emu_kernel")
    lib_pc_trace = os.path.join(args.la_emu, "plugins/libpc_trace.so")

    target = args.target
    os.makedirs(target, exist_ok=True)

    # 写 setting
    setting_path = os.path.join(target, "setting")
    with open(setting_path, "w") as f:
        print(f"interval={sm_interval}", file=f)
        print(f"preheat={warmup_num}", file=f)
        print("cpu_num=1", file=f)

    workloads = json_info["workloads"]

    max_workers = max(1, args.jobs or 1)
    print(f"Running simpoints with up to {max_workers} parallel jobs...")

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = []

        for workload in workloads:
            name = workload["name"]
            if '.' in name:
                base, ext = name.rsplit('.', 1)
                safe_name = f"{base}_{ext}"
            else:
                safe_name = name
            icount = workload["icount"]

            workload_dir = os.path.join(target, safe_name)
            os.makedirs(workload_dir, exist_ok=True)

            # 写 stat-trace.csv（每个 workload 一份）
            stat_path = os.path.join(workload_dir, "stat-trace.csv")
            with open(stat_path, "w") as f:
                print("instructions", file=f)
                print(icount, file=f)

            # 写 sample.list（每个 workload 一份）
            sample_list_path = os.path.join(workload_dir, "sample.list")
            with open(sample_list_path, "w") as sample_list:
                for simpoint in workload["simpoints"]:
                    interval = simpoint["interval"]
                    print(interval, file=sample_list)

            # 为该 workload 的每个 simpoint 提交一个任务
            for simpoint in workload["simpoints"]:
                futures.append(
                    executor.submit(
                        run_simpoint,
                        name,
                        workload_dir,
                        simpoint,
                        sm_interval,
                        warmup_num,
                        la_emu,
                        lib_pc_trace,
                    )
                )

        # 等所有 simpoint 完成，同时把异常抛出来
        for fut in as_completed(futures):
            fut.result()


if __name__ == "__main__":
    main()
