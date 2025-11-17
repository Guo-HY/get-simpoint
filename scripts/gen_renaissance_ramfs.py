#!/usr/bin/env python3

import sys
import os

def invoke(cmd:str):
    ret = os.system(cmd)
    # if (ret):
        # exit(ret)

java_dir = sys.argv[1]
renaissance_jar = sys.argv[2]
bench_name = sys.argv[3]
base_ramfs_dir = sys.argv[4]
out_dir = sys.argv[5]
ld_so = sys.argv[6]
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
    print(f"d run/tmpfs",file=f)
    print(f"r 1",file=f)
    java_path = '../' + os.path.basename(java_dir) + '/bin/java'
    renaissance_jar_path = os.path.basename(renaissance_jar)
    cmd = pre_cmd + java_path + ' -jar ../' + renaissance_jar_path + ' ' + bench_name + ' -r 5 '
    print(f"c {cmd}",file=f)
    
invoke(f"cp -r {java_dir} {ramfs_dir}/run")
invoke(f"cp -r {renaissance_jar} {ramfs_dir}/run")
for i in range(rate_num):
    invoke(f"(cd {ramfs_dir} && find . | cpio -o -H newc) | gzip -3 > {out_dir}/{ramfs_name}.cpio.gz")
