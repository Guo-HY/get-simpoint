#!/usr/bin/env python3

import sys
import os

def invoke(cmd:str):
    ret = os.system(cmd)
    # if (ret):
        # exit(ret)

java_dir = sys.argv[1]
dacapo_jar = sys.argv[2]
bench_dir = sys.argv[3]
bench_name = sys.argv[4]
base_ramfs_dir = sys.argv[5]
out_dir = sys.argv[6]
ld_so = sys.argv[7]
rate_num = 1

pre_cmd ="" #"/usr/bin/strace -ff -tt -T "

ramfs_name = bench_name
ramfs_dir = os.path.join(out_dir, ramfs_name)
print(f"generating {ramfs_name}")
invoke(f"mkdir -p {ramfs_dir}")
invoke(f"rm -rf  {ramfs_dir}")
invoke(f"cp -r {base_ramfs_dir} {ramfs_dir}")
invoke(f"mkdir {ramfs_dir}/tmp")
invoke(f"mkdir {ramfs_dir}/run")
invoke(f"mkdir {ramfs_dir}/dev")
invoke(f"touch {ramfs_dir}/dev/console")
with open(os.path.join(ramfs_dir, "init.cmd"), 'w') as f:
    print(f"o {bench_name}.out",file=f)
    print(f"e {bench_name}.err",file=f)
    print(f"d run",file=f)
    print(f"r 1",file=f)
    java_path = './' + os.path.basename(java_dir) + '/bin/java'
    dacapo_jar_path = os.path.basename(dacapo_jar)
    cmd = pre_cmd + java_path + ' -jar ' + dacapo_jar_path + ' -f 9999999 ' + bench_name + ' -n 2 '
    print(f"c {cmd}",file=f)
    
invoke(f"cp -r {java_dir} {ramfs_dir}/run")
invoke(f"cp -r {dacapo_jar} {ramfs_dir}/run")
dacapo_name = os.path.basename(bench_dir)
bench_dat_dir = f"{ramfs_dir}/run/{dacapo_name}/dat"
bench_jar_dir = f"{ramfs_dir}/run/{dacapo_name}/jar"
bench_launchers_dir = f"{ramfs_dir}/run/{dacapo_name}/launchers"
invoke(f"mkdir -p {bench_dat_dir}")
invoke(f"mkdir -p {bench_jar_dir}")
invoke(f"mkdir -p {bench_launchers_dir}")
invoke(f"mkdir -p {ramfs_dir}/run/scratch")
invoke(f"cp -r {bench_dir}/dat/{bench_name} {bench_dat_dir}")
invoke(f"cp -r {bench_dir}/dat/lib {bench_dat_dir}")
invoke(f"cp -r {bench_dir}/dat/logging.properties {bench_dat_dir}")
invoke(f"cp -r {bench_dir}/jar/{bench_name} {bench_jar_dir}")
invoke(f"cp -r {bench_dir}/jar/lib {bench_jar_dir}")
invoke(f"cp -r {bench_dir}/jar/bccagent.jar {bench_jar_dir}")
invoke(f"cp -r {bench_dir}/jar/java-allocation-instrumenter-3.3.4.jar {bench_jar_dir}")
invoke(f"cp -r {bench_dir}/launchers/{bench_name}.jar {bench_launchers_dir}")
for i in range(rate_num):
    invoke(f"ln -sf run {ramfs_dir}/run.{i}")
    invoke(f"(cd {ramfs_dir} && find . | cpio -o -H newc) | gzip -3 > {out_dir}/{ramfs_name}.cpio.gz")
