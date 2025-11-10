import subprocess
import os
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed

DEPS="/home/guohongyu/ghy/benchmark/get-simpoint-dacapo/deps"
QEMU=os.path.join(DEPS,"qemu-loongarch64")
LA64TC_HOME=os.path.join(DEPS,"x86_64-cross-tools-loongarch64-binutils_2.44-gcc_15.1.0-glibc_2.41")
SYSROOT=os.path.join(DEPS,"sysroot_binutils2.44_gcc15.1.0_glibc2.41")
QEMU_FLAG = f"-L {SYSROOT} -E LD_LIBRARY_PATH={SYSROOT}/usr/lib:{SYSROOT}/usr/lib64 -s 1000000000 -strace"
JAVA21=os.path.join(DEPS,"jdk-21.0.8/bin/java")
JAVA11=os.path.join(DEPS,"jdk-11.0.28/bin/java")
JAVA_FLAG ="" #"-XX:ActiveProcessorCount=1 -XX:ParallelGCThreads=1  -XX:ConcGCThreads=1  -XX:+UseSerialGC -Djava.util.concurrent.ForkJoinPool.common.parallelism=1"
DACAPO_JAR=os.path.join(DEPS,"dacapo-23.11-MR2-chopin.jar")

TEST_LIST = [
    "avrora","batik","biojava","cassandra","eclipse","fop","graphchi","h2","h2o","jme",
    "jython","kafka","luindex","lusearch","pmd","spring","sunflow","tomcat","tradebeans",
    "tradesoap","xalan","zxing"
]

PER_BENCH_JVM_ARGS = {
    # "cassandra": "-Djava.security.manager=allow",
    
}

def run_test(test_name: str) -> tuple[str, int]:
    workdir = os.path.abspath(test_name)
    os.makedirs(workdir, exist_ok=False)

    jvm_opts = PER_BENCH_JVM_ARGS.get(test_name, "")
    command = f"{QEMU} {QEMU_FLAG} {JAVA11} {JAVA_FLAG} {jvm_opts} -jar {DACAPO_JAR} {test_name} -p"
    with open(os.path.join(workdir, "command.txt"), "w", encoding="utf-8") as fcmd:
        fcmd.write(command + "\n")

    try:
        result = subprocess.run(
            command,
            shell=True,
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            cwd=workdir
        )
        with open(os.path.join(workdir, "stdout.log"), "w", encoding="utf-8") as fo:
            fo.write(result.stdout)
        with open(os.path.join(workdir, "stderr.log"), "w", encoding="utf-8") as fe:
            fe.write(result.stderr)
        with open(os.path.join(workdir, "returncode.txt"), "w", encoding="utf-8") as fr:
            fr.write(str(result.returncode) + "\n")
        return test_name, result.returncode

    except Exception as e:
        with open(os.path.join(workdir, "stderr.log"), "a", encoding="utf-8") as fe:
            fe.write(f"\n[runner-exception] {repr(e)}\n")
        return test_name, -9999

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--jobs", "-j", type=int, default=None,
                        help="并发任务数（默认=min(测试数, CPU核数)）")
    parser.add_argument("--tests", nargs="*", default=None,
                        help="只跑给定测试名（默认跑内置列表）")
    args = parser.parse_args()

    tests = args.tests if args.tests else TEST_LIST
    if not tests:
        print("没有测试可跑")
        return

    max_workers = args.jobs or min(len(tests), os.cpu_count() or 1)
    print(f"并发度: {max_workers}; 计划运行 {len(tests)} 项测试")

    success, failed = [], []
    with ThreadPoolExecutor(max_workers=max_workers) as ex:
        future_map = {ex.submit(run_test, t): t for t in tests}
        for fut in as_completed(future_map):
            name, rc = fut.result()
            if rc == 0:
                print(f"[✓] {name} OK")
                success.append(name)
            else:
                print(f"[✗] {name} RC={rc}")
                failed.append(name)

    print("\n==== Summary ====")
    print(f"Success ({len(success)}): {', '.join(success) if success else '-'}")
    print(f"Failed  ({len(failed)}): {', '.join(failed) if failed else '-'}")

if __name__ == "__main__":
    main()


# 假设下载了 freetype2-2.13.3-3-loong64.pkg.tar.zst
# bsdtar -xvf freetype2-*.pkg.tar.zst -C <LA64_SYSROOT>
# 里面会有 usr/lib/libfreetype.so.6*