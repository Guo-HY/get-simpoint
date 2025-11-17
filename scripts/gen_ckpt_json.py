import os
import sys
import argparse
import re
import json

parser = argparse.ArgumentParser(description="Generate simpoint checkpoint json file")
parser.add_argument("--name", required=True, help="name of the output file")
parser.add_argument("--checkpoint", required=True, help="simpoint checkpoint dir path")
parser.add_argument("--sm-interval", required=True, help="simpoint interval")
parser.add_argument("--warmup-num", required=True, help="warmup interval num")
parser.add_argument("--coverage", type=float, required=True, help="simpoint coverage")

output = {}
workload_infos = []

def read_weights(weights_path):
    id2weights = {}
    with open(weights_path, 'r') as f:
        for line in f:
            value, key = line.strip().split()
            key = int(key)
            value = float(value)
            id2weights[key] = value
    return id2weights

def read_simpoints(simpoints_path):
    id2interval = {}
    with open(simpoints_path, 'r') as f:
        for line in f:
            value, key = line.strip().split()
            key = int(key)
            value = int(value)
            id2interval[key] = value
    return id2interval

def extract_ckpt_id(checkpoint_name):
    pattern = r"w([0-9\.]+)_(\d+)_icount_(\d+)"
    match = re.match(pattern, checkpoint_name)
    if match:
        weight = float(match.group(1))
        id = int(match.group(2))
        real_icount = int(match.group(3))
    else:
        print("extract_ckpt_id no match, exit")
        exit(1)
    return id

def get_icount(workload_path):
    kern_inst = None
    user_inst = None

    log_path = os.path.join(workload_path, "bbv_naive.log")
    with open(log_path, "rt") as f:
        for line in f:
            if line.startswith("kern, COUNTER_INST:"):
                kern_inst = int(line.split(":", 1)[1].strip())
            elif line.startswith("user, COUNTER_INST:"):
                user_inst = int(line.split(":", 1)[1].strip())

    if kern_inst is None or user_inst is None:
        raise ValueError("Cannot find kern/user COUNTER_INST in log")

    return kern_inst + user_inst
    
def main():
    args = parser.parse_args()
    
    output["sm_interval"] = args.sm_interval
    output["warmup_num"] = args.warmup_num
    
    coverage = args.coverage

    root_dir = args.checkpoint

    workloads = [d for d in os.listdir(root_dir) if os.path.isdir(os.path.join(root_dir, d))]

    for workload in workloads:
        workload_path = os.path.join(root_dir, workload)
        simpoints_path = os.path.join(workload_path, "simpoints")
        weights_path = os.path.join(workload_path, "weights")
        id2interval = read_simpoints(simpoints_path)
        id2weights = read_weights(weights_path)
        ckpt_infos = []
        
        checkpoints = [d for d in os.listdir(workload_path) if os.path.isdir(os.path.join(workload_path, d))]
        if len(checkpoints) == 0:
            continue
        for checkpoint in checkpoints:
            checkpoint_path = os.path.abspath(os.path.join(workload_path, checkpoint))
            ckpt_id = extract_ckpt_id(checkpoint)
            ckpt_info = {
                "id" : ckpt_id,
                "path" : checkpoint_path,
                "weight" : id2weights[ckpt_id],
                "interval" : id2interval[ckpt_id]
            }
            ckpt_infos.append(ckpt_info)
        
        ckpt_infos = sorted(
            ckpt_infos,
            key=lambda x: float(x['weight']),
            reverse=True
        )
        
        accum_weight = 0.0
        select_ckpt_infos = []
        for info in ckpt_infos:
            accum_weight += float(info['weight'])
            select_ckpt_infos.append(info)
            if accum_weight >= coverage:
                break

        workload_info = {
            "name" : workload,
            "icount" : get_icount(workload_path),
            "coverage": accum_weight,
            "simpoints" : select_ckpt_infos
        }
        workload_infos.append(workload_info)
    
    output["workloads"] = workload_infos
    
    with open(args.name, 'w') as file:
        json.dump(output, file, indent=4)


if __name__ == "__main__":
    main()
